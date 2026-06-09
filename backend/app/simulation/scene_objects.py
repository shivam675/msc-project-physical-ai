import math
import random

from app import config
from app.schemas.world import SceneObject


COLOR_RGBA = {
    "red": (0.86, 0.18, 0.18, 1.0),
    "blue": (0.12, 0.38, 0.95, 1.0),
    "green": (0.22, 0.72, 0.36, 1.0),
    "yellow": (0.95, 0.78, 0.20, 1.0),
    "purple": (0.62, 0.36, 0.92, 1.0),
}


DEFAULT_OBJECTS = [
    ("red_block", "red block", "box", "red", (0.50, -0.18), (0.055, 0.055, 0.055)),
    ("blue_cylinder", "blue cylinder", "cylinder", "blue", (0.66, 0.16), (0.06, 0.06, 0.08)),
    ("green_cube", "green cube", "box", "green", (0.72, -0.18), (0.055, 0.055, 0.055)),
    ("yellow_block", "yellow block", "box", "yellow", (0.48, 0.18), (0.06, 0.045, 0.05)),
    ("purple_sphere", "purple sphere", "sphere", "purple", (0.82, 0.02), (0.055, 0.055, 0.055)),
]


class KinematicObjectManager:
    def __init__(self):
        self.objects: dict[str, SceneObject] = {}

    def reset(self) -> None:
        self.objects.clear()
        for obj_id, label, obj_type, color, xy, size in DEFAULT_OBJECTS:
            self.create_object(obj_id, label, obj_type, color, xy, size)

    def create_object(
        self,
        obj_id: str,
        label: str,
        obj_type: str,
        color: str,
        xy: tuple[float, float],
        size: tuple[float, float, float],
    ) -> None:
        x, y = xy
        z = config.TABLE_Z + size[2] / 2
        self.objects[obj_id] = SceneObject(
            id=obj_id,
            label=label,
            type=obj_type,
            color=color,
            position=(x, y, z),
            orientation=(0.0, 0.0, 0.0, 1.0),
            size=size,
            graspable=True,
        )

    def replace_objects(self, objects: list[SceneObject]) -> None:
        self.objects = {obj.id: obj for obj in objects}

    def randomize(self) -> None:
        positions: list[tuple[float, float]] = []
        randomized: dict[str, SceneObject] = {}
        for obj in self.objects.values():
            x, y = self._sample_position(positions)
            positions.append((x, y))
            randomized[obj.id] = obj.model_copy(update={"position": (x, y, config.TABLE_Z + obj.size[2] / 2)})
        self.objects = randomized

    def _sample_position(self, existing: list[tuple[float, float]]) -> tuple[float, float]:
        for _ in range(80):
            x = random.uniform(config.TABLE_X_MIN + 0.04, config.TABLE_X_MAX - 0.04)
            y = random.uniform(config.TABLE_Y_MIN + 0.04, config.TABLE_Y_MAX - 0.04)
            if all(math.dist((x, y), point) >= 0.12 for point in existing):
                return x, y
        return random.uniform(0.45, 0.78), random.uniform(-0.25, 0.25)

    def get_scene_objects(self) -> list[SceneObject]:
        return list(self.objects.values())

    def get_object(self, obj_id: str) -> SceneObject | None:
        return self.objects.get(obj_id)

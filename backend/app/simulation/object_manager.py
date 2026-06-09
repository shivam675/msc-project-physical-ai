import math
import random

import pybullet as p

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


class ObjectManager:
    def __init__(self, client_id: int):
        self.client_id = client_id
        self.body_ids: dict[str, int] = {}
        self.metadata: dict[str, dict] = {}

    def reset(self) -> None:
        self.body_ids.clear()
        self.metadata.clear()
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
        rgba = COLOR_RGBA[color]
        if obj_type == "box":
            visual = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[size[0] / 2, size[1] / 2, size[2] / 2],
                rgbaColor=rgba,
                physicsClientId=self.client_id,
            )
            collision = p.createCollisionShape(
                p.GEOM_BOX,
                halfExtents=[size[0] / 2, size[1] / 2, size[2] / 2],
                physicsClientId=self.client_id,
            )
        elif obj_type == "cylinder":
            visual = p.createVisualShape(
                p.GEOM_CYLINDER,
                radius=size[0] / 2,
                length=size[2],
                rgbaColor=rgba,
                physicsClientId=self.client_id,
            )
            collision = p.createCollisionShape(
                p.GEOM_CYLINDER,
                radius=size[0] / 2,
                height=size[2],
                physicsClientId=self.client_id,
            )
        else:
            radius = size[0] / 2
            visual = p.createVisualShape(
                p.GEOM_SPHERE,
                radius=radius,
                rgbaColor=rgba,
                physicsClientId=self.client_id,
            )
            collision = p.createCollisionShape(
                p.GEOM_SPHERE,
                radius=radius,
                physicsClientId=self.client_id,
            )
        body_id = p.createMultiBody(
            baseMass=0.08,
            baseCollisionShapeIndex=collision,
            baseVisualShapeIndex=visual,
            basePosition=[x, y, z],
            physicsClientId=self.client_id,
        )
        self.body_ids[obj_id] = body_id
        self.metadata[obj_id] = {
            "id": obj_id,
            "label": label,
            "type": obj_type,
            "color": color,
            "size": size,
            "graspable": True,
        }

    def replace_objects(self, objects: list[SceneObject]) -> None:
        for body_id in self.body_ids.values():
            p.removeBody(body_id, physicsClientId=self.client_id)
        self.body_ids.clear()
        self.metadata.clear()
        for obj in objects:
            body_id = self._create_body(obj)
            self.body_ids[obj.id] = body_id
            self.metadata[obj.id] = {
                "id": obj.id,
                "label": obj.label,
                "type": obj.type,
                "color": obj.color,
                "size": obj.size,
                "graspable": obj.graspable,
            }

    def _create_body(self, obj: SceneObject) -> int:
        rgba = COLOR_RGBA.get(obj.color, (0.7, 0.75, 0.8, 1.0))
        if obj.type == "box":
            visual = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[obj.size[0] / 2, obj.size[1] / 2, obj.size[2] / 2],
                rgbaColor=rgba,
                physicsClientId=self.client_id,
            )
            collision = p.createCollisionShape(
                p.GEOM_BOX,
                halfExtents=[obj.size[0] / 2, obj.size[1] / 2, obj.size[2] / 2],
                physicsClientId=self.client_id,
            )
        elif obj.type == "cylinder":
            visual = p.createVisualShape(
                p.GEOM_CYLINDER,
                radius=obj.size[0] / 2,
                length=obj.size[2],
                rgbaColor=rgba,
                physicsClientId=self.client_id,
            )
            collision = p.createCollisionShape(
                p.GEOM_CYLINDER,
                radius=obj.size[0] / 2,
                height=obj.size[2],
                physicsClientId=self.client_id,
            )
        else:
            radius = obj.size[0] / 2
            visual = p.createVisualShape(
                p.GEOM_SPHERE,
                radius=radius,
                rgbaColor=rgba,
                physicsClientId=self.client_id,
            )
            collision = p.createCollisionShape(
                p.GEOM_SPHERE,
                radius=radius,
                physicsClientId=self.client_id,
            )
        return p.createMultiBody(
            baseMass=0.08,
            baseCollisionShapeIndex=collision,
            baseVisualShapeIndex=visual,
            basePosition=obj.position,
            baseOrientation=obj.orientation,
            physicsClientId=self.client_id,
        )

    def randomize(self) -> None:
        positions: list[tuple[float, float]] = []
        for obj_id in self.body_ids:
            size = self.metadata[obj_id]["size"]
            x, y = self._sample_position(positions)
            positions.append((x, y))
            p.resetBasePositionAndOrientation(
                self.body_ids[obj_id],
                [x, y, config.TABLE_Z + size[2] / 2],
                [0, 0, 0, 1],
                physicsClientId=self.client_id,
            )

    def _sample_position(self, existing: list[tuple[float, float]]) -> tuple[float, float]:
        for _ in range(80):
            x = random.uniform(config.TABLE_X_MIN + 0.04, config.TABLE_X_MAX - 0.04)
            y = random.uniform(config.TABLE_Y_MIN + 0.04, config.TABLE_Y_MAX - 0.04)
            if all(math.dist((x, y), point) >= 0.12 for point in existing):
                return x, y
        return random.uniform(0.45, 0.78), random.uniform(-0.25, 0.25)

    def get_scene_objects(self) -> list[SceneObject]:
        objects = []
        for obj_id, body_id in self.body_ids.items():
            pos, orn = p.getBasePositionAndOrientation(body_id, physicsClientId=self.client_id)
            meta = self.metadata[obj_id]
            objects.append(
                SceneObject(
                    id=obj_id,
                    label=meta["label"],
                    type=meta["type"],
                    color=meta["color"],
                    position=tuple(pos),
                    orientation=tuple(orn),
                    size=meta["size"],
                    graspable=meta["graspable"],
                )
            )
        return objects

    def get_object(self, obj_id: str) -> SceneObject | None:
        return next((obj for obj in self.get_scene_objects() if obj.id == obj_id), None)

    def body_id_for(self, obj_id: str) -> int | None:
        return self.body_ids.get(obj_id)

    def set_object_dynamic(self, obj_id: str, dynamic: bool) -> None:
        body_id = self.body_ids.get(obj_id)
        if body_id is None:
            return
        p.changeDynamics(body_id, -1, mass=0.08 if dynamic else 0.0, physicsClientId=self.client_id)
        if not dynamic:
            p.resetBaseVelocity(body_id, [0, 0, 0], [0, 0, 0], physicsClientId=self.client_id)

    def set_object_pose(self, obj_id: str, position: tuple[float, float, float]) -> None:
        body_id = self.body_ids.get(obj_id)
        if body_id is None:
            return
        p.resetBasePositionAndOrientation(
            body_id,
            position,
            [0, 0, 0, 1],
            physicsClientId=self.client_id,
        )

    def match_object(self, text: str) -> SceneObject | None:
        norm = text.lower().replace("blocks", "block").replace("objects", "object")
        objects = self.get_scene_objects()
        for obj in objects:
            if obj.id.replace("_", " ") in norm or obj.label in norm:
                return obj
        for obj in objects:
            if obj.color in norm and obj.type in norm:
                return obj
        for obj in objects:
            if obj.color in norm:
                return obj
        return None

from app.schemas.world import SceneObject
from app.simulation.object_manager import ObjectManager


class PerceptionProvider:
    def get_scene_objects(self) -> list[SceneObject]:
        raise NotImplementedError


class GroundTruthPerceptionProvider(PerceptionProvider):
    def __init__(self, object_manager: ObjectManager):
        self.object_manager = object_manager

    def get_scene_objects(self) -> list[SceneObject]:
        return self.object_manager.get_scene_objects()


class VLMPerceptionProvider(PerceptionProvider):
    def get_scene_objects(self) -> list[SceneObject]:
        raise NotImplementedError("VLM perception is planned after v1 ground-truth perception.")


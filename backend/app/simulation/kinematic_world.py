from app.schemas.world import ExecutionState, RobotState, WorldState
from app.simulation.scene_objects import KinematicObjectManager


class KinematicWorld:
    def __init__(self):
        self.object_manager = KinematicObjectManager()
        self.robot = RobotState(status="frontend-sim", end_effector_position=(0.42, 0.0, 0.96), holding_object_id=None)

    def connect(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.object_manager.reset()
        self.robot = RobotState(status="frontend-sim", end_effector_position=(0.42, 0.0, 0.96), holding_object_id=None)

    def randomize_scene(self) -> None:
        self.object_manager.randomize()

    def get_world_state(self, execution: ExecutionState) -> WorldState:
        return WorldState(objects=self.object_manager.get_scene_objects(), robot=self.robot, execution=execution)

    def shutdown(self) -> None:
        pass

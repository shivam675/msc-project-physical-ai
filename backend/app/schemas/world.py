from pydantic import BaseModel


class SceneObject(BaseModel):
    id: str
    label: str
    type: str
    color: str
    position: tuple[float, float, float]
    orientation: tuple[float, float, float, float]
    size: tuple[float, float, float]
    graspable: bool = True


class RobotState(BaseModel):
    status: str
    end_effector_position: tuple[float, float, float]
    holding_object_id: str | None = None


class ExecutionState(BaseModel):
    active: bool = False
    task_id: str | None = None
    step_index: int | None = None


class WorldState(BaseModel):
    objects: list[SceneObject]
    robot: RobotState
    execution: ExecutionState


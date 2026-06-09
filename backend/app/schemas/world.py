from pydantic import BaseModel, Field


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
    joint_positions: dict[str, float] = Field(default_factory=dict)
    end_effector_orientation: tuple[float, float, float, float] | None = None
    gripper_open: bool = True
    holding_object_id: str | None = None


class ExecutionState(BaseModel):
    active: bool = False
    task_id: str | None = None
    step_index: int | None = None


class WorldState(BaseModel):
    objects: list[SceneObject]
    robot: RobotState
    execution: ExecutionState
    ik_target: tuple[float, float, float] | None = None
    ik_error: float | None = None
    collision_pairs: list[tuple[str, str]] = Field(default_factory=list)
    last_error: str | None = None

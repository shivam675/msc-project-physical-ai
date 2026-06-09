from pydantic import BaseModel, Field

from app.schemas.world import RobotState, SceneObject


class CommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=300)
    scene_objects: list[SceneObject] | None = None
    robot_state: RobotState | None = None


class ExecuteRequest(BaseModel):
    task_id: str


class ParsedCommand(BaseModel):
    intent: str
    source_object_id: str | None = None
    target_object_id: str | None = None
    raw_command: str
    confidence: float = 1.0

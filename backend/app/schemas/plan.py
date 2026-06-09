from pydantic import BaseModel, Field


class PrimitiveStep(BaseModel):
    name: str
    description: str
    object_id: str | None = None
    target_object_id: str | None = None
    position: tuple[float, float, float] | None = None
    duration: float | None = None


class PathWaypoint(BaseModel):
    x: float
    y: float
    z: float
    label: str


class TaskPlan(BaseModel):
    task_id: str
    intent: str
    steps: list[PrimitiveStep]
    path_preview: list[PathWaypoint] = Field(default_factory=list)
    planner_notes: list[str] = Field(default_factory=list)

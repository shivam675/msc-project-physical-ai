from pydantic import BaseModel


class ExecutionEvent(BaseModel):
    type: str
    task_id: str | None = None
    step_index: int | None = None
    step_name: str | None = None
    message: str | None = None
    success: bool | None = None
    world: dict | None = None


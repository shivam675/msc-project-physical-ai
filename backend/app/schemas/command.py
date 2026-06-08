from pydantic import BaseModel, Field


class CommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=300)


class ExecuteRequest(BaseModel):
    task_id: str


class ParsedCommand(BaseModel):
    intent: str
    source_object_id: str | None = None
    target_object_id: str | None = None
    raw_command: str
    confidence: float = 1.0


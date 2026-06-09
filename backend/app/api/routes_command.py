import threading

from fastapi import APIRouter

from app.agents.ollama_planner import OllamaPlannerError
from app.schemas.command import CommandRequest, ExecuteRequest
from app.schemas.execution import ExecutionEvent
from app.state import get_state

router = APIRouter(prefix="/api/command")


@router.post("/plan")
def plan_command(request: CommandRequest) -> dict:
    state = get_state()
    with state.lock:
        objects = request.scene_objects or state.world.object_manager.get_scene_objects()
        state.world.object_manager.replace_objects(objects)
        try:
            parsed, plan = state.ollama.create_plan(request.command, objects, request.robot_state)
        except OllamaPlannerError as exc:
            return {"ok": False, "error": str(exc), "code": "OLLAMA_PLANNING_ERROR"}
        state.plans[plan.task_id] = plan
        return {"ok": True, "task_id": plan.task_id, "parsed": parsed.model_dump(), "plan": plan.model_dump()}


@router.post("/execute")
def execute_plan(request: ExecuteRequest) -> dict:
    state = get_state()
    with state.lock:
        plan = state.plans.get(request.task_id)
        if plan is None:
            return {"ok": False, "error": "Task plan not found. Generate a plan first.", "code": "PLAN_NOT_FOUND"}
        if state.executor.active:
            return {"ok": False, "error": "Robot is already executing.", "code": "EXECUTION_ACTIVE"}
    thread = threading.Thread(target=state.executor.execute, args=(plan,), daemon=True)
    thread.start()
    state.emit(ExecutionEvent(type="execution_started_backend", message="Execution started in PyBullet", task_id=plan.task_id))
    return {"ok": True, "message": "Execution started in PyBullet", "task_id": plan.task_id}


@router.post("/run")
def run_command(request: CommandRequest) -> dict:
    planned = plan_command(request)
    if not planned.get("ok") or not planned.get("task_id"):
        return planned
    executed = execute_plan(ExecuteRequest(task_id=planned["task_id"]))
    if not executed.get("ok"):
        return executed
    return {"ok": True, "task_id": planned["task_id"], "message": "Plan generated and execution started", "parsed": planned["parsed"], "plan": planned["plan"]}

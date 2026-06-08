import threading

from fastapi import APIRouter

from app.agents.command_parser import CommandParseError, CommandParser
from app.agents.perception import GroundTruthPerceptionProvider
from app.agents.task_planner import PlanningError, TaskPlanner
from app.schemas.command import CommandRequest, ExecuteRequest
from app.state import get_state

router = APIRouter(prefix="/api/command")


@router.post("/plan")
def plan_command(request: CommandRequest) -> dict:
    state = get_state()
    with state.lock:
        assert state.world.object_manager is not None
        perception = GroundTruthPerceptionProvider(state.world.object_manager)
        objects = perception.get_scene_objects()
        try:
            parsed = CommandParser().parse(request.command, objects)
            if parsed.intent == "reset_scene":
                return {"ok": True, "action": "reset_scene", "parsed": parsed.model_dump(), "plan": {"steps": [], "path_preview": []}}
            if parsed.intent == "randomize_scene":
                return {"ok": True, "action": "randomize_scene", "parsed": parsed.model_dump(), "plan": {"steps": [], "path_preview": []}}
            plan = TaskPlanner().create_plan(parsed, objects)
        except CommandParseError as exc:
            return {"ok": False, "error": str(exc), "code": "COMMAND_PARSE_ERROR", "suggestions": exc.suggestions}
        except PlanningError as exc:
            return {"ok": False, "error": str(exc), "code": "PLANNING_ERROR"}
        state.plans[plan.task_id] = plan
        return {"ok": True, "task_id": plan.task_id, "parsed": parsed.model_dump(), "plan": plan.model_dump()}


@router.post("/execute")
def execute_plan(request: ExecuteRequest) -> dict:
    state = get_state()
    with state.lock:
        plan = state.plans.get(request.task_id)
        if plan is None:
            return {"ok": False, "error": "Task plan not found. Generate a plan first.", "code": "PLAN_NOT_FOUND"}
        if state.executor is None:
            return {"ok": False, "error": "Executor not ready.", "code": "EXECUTOR_NOT_READY"}
        if state.executor.active:
            return {"ok": False, "error": "Robot is already executing another task.", "code": "EXECUTION_ACTIVE"}
        thread = threading.Thread(target=state.executor.execute, args=(plan,), daemon=True)
        thread.start()
    return {"ok": True, "message": "Execution started", "task_id": plan.task_id}


@router.post("/run")
def run_command(request: CommandRequest) -> dict:
    planned = plan_command(request)
    if not planned.get("ok") or not planned.get("task_id"):
        return planned
    executed = execute_plan(ExecuteRequest(task_id=planned["task_id"]))
    if not executed.get("ok"):
        return executed
    return {"ok": True, "task_id": planned["task_id"], "message": "Plan generated and execution started", "parsed": planned["parsed"], "plan": planned["plan"]}


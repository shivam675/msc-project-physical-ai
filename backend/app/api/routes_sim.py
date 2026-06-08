from fastapi import APIRouter

from app.schemas.execution import ExecutionEvent
from app.state import get_state

router = APIRouter(prefix="/api")


@router.get("/world")
def get_world() -> dict:
    state = get_state()
    with state.lock:
        return state.world.get_world_state(state.execution_state()).model_dump()


@router.post("/sim/reset")
def reset_sim() -> dict:
    state = get_state()
    with state.lock:
        state.world.reset()
        state.plans.clear()
    state.emit(ExecutionEvent(type="sim_reset", message="Simulation reset"))
    return {"ok": True, "message": "Simulation reset"}


@router.post("/sim/randomize")
def randomize_scene() -> dict:
    state = get_state()
    with state.lock:
        state.world.randomize_scene()
        objects = state.world.object_manager.get_scene_objects()
    state.emit(ExecutionEvent(type="scene_randomized", message="Scene randomized"))
    return {"ok": True, "message": "Scene randomized", "objects": [obj.model_dump() for obj in objects]}

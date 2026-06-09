from fastapi import APIRouter

from app.agents.ollama_planner import OllamaPlannerError, OllamaSettingsUpdate
from app.state import get_state

router = APIRouter(prefix="/api/settings")


@router.get("/ollama")
def get_ollama_settings() -> dict:
    state = get_state()
    with state.lock:
        return {"ok": True, "settings": state.ollama.settings().model_dump()}


@router.post("/ollama")
def update_ollama_settings(update: OllamaSettingsUpdate) -> dict:
    state = get_state()
    with state.lock:
        settings = state.ollama.update_settings(update)
    return {"ok": True, "settings": settings.model_dump()}


@router.post("/ollama/test")
def test_ollama_settings() -> dict:
    state = get_state()
    try:
        with state.lock:
            return state.ollama.test_connection()
    except OllamaPlannerError as exc:
        return {"ok": False, "error": str(exc), "code": "OLLAMA_CONNECTION_ERROR"}

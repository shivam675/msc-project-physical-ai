from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_camera import router as camera_router
from app.api.routes_command import router as command_router
from app.api.routes_health import router as health_router
from app.api.routes_settings import router as settings_router
from app.api.routes_sim import router as sim_router
from app.api.routes_ws import router as ws_router
from app.state import get_state

app = FastAPI(title="Voice-to-Kinematics UR5 Demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(sim_router)
app.include_router(command_router)
app.include_router(camera_router)
app.include_router(settings_router)
app.include_router(ws_router)


@app.on_event("startup")
def startup() -> None:
    get_state().ensure_started()


@app.on_event("shutdown")
def shutdown() -> None:
    get_state().shutdown()

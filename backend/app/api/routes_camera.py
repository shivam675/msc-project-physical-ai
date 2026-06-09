from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api/camera")


@router.get("/stream")
def camera_stream(
    view: str = "main",
    yaw: float | None = None,
    pitch: float | None = None,
    distance: float | None = None,
    target_x: float | None = None,
    target_y: float | None = None,
    target_z: float | None = None,
    fov: float | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=410,
        content={
            "ok": False,
            "code": "FRONTEND_SIM_ACTIVE",
            "message": "MJPEG PyBullet camera is disabled. The browser now renders the simulator directly.",
        },
    )

import time

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app import config
from app.state import get_state

router = APIRouter(prefix="/api/camera")


@router.get("/stream")
def camera_stream(view: str = "main") -> StreamingResponse:
    def frames():
        while True:
            state = get_state()
            with state.lock:
                assert state.world.camera is not None
                frame = state.world.camera.render_jpeg(view=view if view in {"main", "top"} else "main")
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
            time.sleep(1 / config.CAMERA_FPS)

    return StreamingResponse(frames(), media_type="multipart/x-mixed-replace; boundary=frame")


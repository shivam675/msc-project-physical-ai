from io import BytesIO
import math

import numpy as np
import pybullet as p
from PIL import Image


class CameraRenderer:
    def __init__(self, client_id: int):
        self.client_id = client_id

    def render_jpeg(
        self,
        view: str = "main",
        width: int = 960,
        height: int = 640,
        yaw: float | None = None,
        pitch: float | None = None,
        distance: float | None = None,
        target: tuple[float, float, float] | None = None,
        fov: float | None = None,
    ) -> bytes:
        if yaw is not None or pitch is not None or distance is not None or target is not None:
            target = target or (0.62, 0.0, 0.72)
            yaw = -58.0 if yaw is None else yaw
            pitch = 24.0 if pitch is None else max(min(pitch, 88.0), -5.0)
            distance = 1.12 if distance is None else max(min(distance, 2.2), 0.45)
            view_matrix = self._orbit_view_matrix(target, yaw, pitch, distance)
            fov = 55 if fov is None else fov
        elif view == "top":
            view_matrix = p.computeViewMatrix(
                cameraEyePosition=[0.62, 0.0, 1.65],
                cameraTargetPosition=[0.62, 0.0, 0.65],
                cameraUpVector=[1.0, 0.0, 0.0],
            )
            fov = 45
        else:
            view_matrix = p.computeViewMatrix(
                cameraEyePosition=[1.15, -0.85, 1.18],
                cameraTargetPosition=[0.55, 0.0, 0.70],
                cameraUpVector=[0.0, 0.0, 1.0],
            )
            fov = 55
        projection = p.computeProjectionMatrixFOV(fov=fov, aspect=width / height, nearVal=0.02, farVal=5.0)
        _, _, rgb, _, _ = p.getCameraImage(
            width=width,
            height=height,
            viewMatrix=view_matrix,
            projectionMatrix=projection,
            renderer=p.ER_BULLET_HARDWARE_OPENGL,
            physicsClientId=self.client_id,
        )
        rgb_array = np.reshape(rgb, (height, width, 4))
        image = Image.fromarray(rgb_array[:, :, :3].astype(np.uint8))
        buf = BytesIO()
        image.save(buf, format="JPEG", quality=82)
        return buf.getvalue()

    def _orbit_view_matrix(
        self,
        target: tuple[float, float, float],
        yaw: float,
        pitch: float,
        distance: float,
    ) -> list[float]:
        yaw_rad = math.radians(yaw)
        pitch_rad = math.radians(pitch)
        horizontal = distance * math.cos(pitch_rad)
        eye = [
            target[0] + horizontal * math.cos(yaw_rad),
            target[1] + horizontal * math.sin(yaw_rad),
            target[2] + distance * math.sin(pitch_rad),
        ]
        return p.computeViewMatrix(
            cameraEyePosition=eye,
            cameraTargetPosition=target,
            cameraUpVector=[0.0, 0.0, 1.0],
        )

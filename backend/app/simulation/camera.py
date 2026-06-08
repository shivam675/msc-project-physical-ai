from io import BytesIO

import numpy as np
import pybullet as p
from PIL import Image


class CameraRenderer:
    def __init__(self, client_id: int):
        self.client_id = client_id

    def render_jpeg(self, view: str = "main", width: int = 960, height: int = 640) -> bytes:
        if view == "top":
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

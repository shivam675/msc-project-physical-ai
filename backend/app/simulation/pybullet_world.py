import os
import time

import pybullet as p
import pybullet_data

from app import config
from app.schemas.world import ExecutionState, RobotState, WorldState
from app.simulation.camera import CameraRenderer
from app.simulation.object_manager import ObjectManager
from app.simulation.robot_controller import RobotController


class PyBulletWorld:
    def __init__(self):
        self.client_id: int | None = None
        self.robot_id: int | None = None
        self.table_id: int | None = None
        self.object_manager: ObjectManager | None = None
        self.robot: RobotController | None = None
        self.camera: CameraRenderer | None = None

    def connect(self) -> None:
        if self.client_id is not None:
            return
        mode = p.GUI if os.environ.get("PYBULLET_GUI") == "1" else p.DIRECT
        self.client_id = p.connect(mode)
        p.setAdditionalSearchPath(pybullet_data.getDataPath(), physicsClientId=self.client_id)
        p.setGravity(0, 0, -9.81, physicsClientId=self.client_id)
        p.setTimeStep(1 / config.SIM_HZ, physicsClientId=self.client_id)
        self.reset()

    def reset(self) -> None:
        assert self.client_id is not None
        p.resetSimulation(physicsClientId=self.client_id)
        p.setGravity(0, 0, -9.81, physicsClientId=self.client_id)
        p.setTimeStep(1 / config.SIM_HZ, physicsClientId=self.client_id)
        p.loadURDF("plane.urdf", physicsClientId=self.client_id)
        self._create_table()
        self.robot_id = p.loadURDF(
            str(config.UR5_URDF_PATH),
            basePosition=config.ROBOT_BASE_POSITION,
            useFixedBase=True,
            physicsClientId=self.client_id,
        )
        self.robot = RobotController(self.client_id, self.robot_id)
        self.robot.reset_home()
        self.object_manager = ObjectManager(self.client_id)
        self.object_manager.reset()
        self.camera = CameraRenderer(self.client_id)
        for _ in range(60):
            p.stepSimulation(physicsClientId=self.client_id)
            time.sleep(1 / config.SIM_HZ)

    def _create_table(self) -> None:
        assert self.client_id is not None
        half_extents = [0.34, 0.42, config.TABLE_THICKNESS / 2]
        visual = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=half_extents,
            rgbaColor=[0.46, 0.48, 0.50, 1],
            physicsClientId=self.client_id,
        )
        collision = p.createCollisionShape(
            p.GEOM_BOX,
            halfExtents=half_extents,
            physicsClientId=self.client_id,
        )
        self.table_id = p.createMultiBody(
            baseMass=0,
            baseCollisionShapeIndex=collision,
            baseVisualShapeIndex=visual,
            basePosition=[0.60, 0.0, config.TABLE_Z - config.TABLE_THICKNESS / 2],
            physicsClientId=self.client_id,
        )

    def randomize_scene(self) -> None:
        assert self.object_manager is not None
        self.object_manager.randomize()
        for _ in range(30):
            p.stepSimulation(physicsClientId=self.client_id)

    def get_world_state(self, execution: ExecutionState | None = None) -> WorldState:
        assert self.object_manager is not None and self.robot is not None
        return WorldState(
            objects=self.object_manager.get_scene_objects(),
            robot=RobotState(
                status=self.robot.status,
                end_effector_position=self.robot.get_end_effector_position(),
                holding_object_id=self.robot.holding_object_id,
            ),
            execution=execution or ExecutionState(),
        )

    def shutdown(self) -> None:
        if self.client_id is not None:
            p.disconnect(self.client_id)
        self.client_id = None


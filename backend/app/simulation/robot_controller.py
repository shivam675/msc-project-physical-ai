import math
import time

import pybullet as p

from app import config


class RobotController:
    def __init__(self, client_id: int, robot_id: int):
        self.client_id = client_id
        self.robot_id = robot_id
        self.controllable_joints = self._discover_joints()
        self.end_effector_link_index = self._find_end_effector_link()
        self.holding_object_id: str | None = None
        self.grasp_constraint_id: int | None = None
        self.status = "idle"
        self.target_orientation = p.getQuaternionFromEuler(config.EE_ORIENTATION_EULER)

    def _discover_joints(self) -> list[int]:
        joints = []
        for index in range(p.getNumJoints(self.robot_id, physicsClientId=self.client_id)):
            info = p.getJointInfo(self.robot_id, index, physicsClientId=self.client_id)
            if info[2] in (p.JOINT_REVOLUTE, p.JOINT_PRISMATIC):
                joints.append(index)
        return joints

    def _find_end_effector_link(self) -> int:
        for index in range(p.getNumJoints(self.robot_id, physicsClientId=self.client_id)):
            link_name = p.getJointInfo(self.robot_id, index, physicsClientId=self.client_id)[12].decode()
            if link_name == "ee_link":
                return index
        return p.getNumJoints(self.robot_id, physicsClientId=self.client_id) - 1

    def debug_joint_report(self) -> list[dict]:
        rows = []
        for index in range(p.getNumJoints(self.robot_id, physicsClientId=self.client_id)):
            info = p.getJointInfo(self.robot_id, index, physicsClientId=self.client_id)
            rows.append(
                {
                    "joint_index": index,
                    "joint_name": info[1].decode(),
                    "joint_type": info[2],
                    "link_name": info[12].decode(),
                    "controllable": index in self.controllable_joints,
                }
            )
        return rows

    def reset_home(self) -> None:
        for joint_index, value in zip(self.controllable_joints, config.HOME_JOINTS):
            p.resetJointState(self.robot_id, joint_index, value, physicsClientId=self.client_id)

    def get_end_effector_position(self) -> tuple[float, float, float]:
        state = p.getLinkState(
            self.robot_id,
            self.end_effector_link_index,
            computeForwardKinematics=True,
            physicsClientId=self.client_id,
        )
        return tuple(state[4])

    def move_to_pose(self, position: tuple[float, float, float], steps: int = 90) -> bool:
        self.status = "moving"
        target = p.calculateInverseKinematics(
            bodyUniqueId=self.robot_id,
            endEffectorLinkIndex=self.end_effector_link_index,
            targetPosition=position,
            physicsClientId=self.client_id,
        )
        target = target[: len(self.controllable_joints)]
        current = [
            p.getJointState(self.robot_id, joint, physicsClientId=self.client_id)[0]
            for joint in self.controllable_joints
        ]
        for step in range(1, steps + 1):
            alpha = step / steps
            eased = 0.5 - 0.5 * math.cos(math.pi * alpha)
            pose = [c + (t - c) * eased for c, t in zip(current, target)]
            for joint_index, joint_value in zip(self.controllable_joints, pose):
                p.resetJointState(self.robot_id, joint_index, joint_value, physicsClientId=self.client_id)
            p.stepSimulation(physicsClientId=self.client_id)
            time.sleep(1 / config.SIM_HZ)
        self.status = "idle"
        reached = self.get_end_effector_position()
        return math.dist(reached, position) <= 0.06

    def open_gripper(self) -> None:
        self.status = "idle"

    def close_gripper(self) -> None:
        self.status = "idle"

    def attach_object(self, obj_id: str, body_id: int) -> None:
        if self.grasp_constraint_id is not None:
            return
        self.grasp_constraint_id = p.createConstraint(
            parentBodyUniqueId=self.robot_id,
            parentLinkIndex=self.end_effector_link_index,
            childBodyUniqueId=body_id,
            childLinkIndex=-1,
            jointType=p.JOINT_FIXED,
            jointAxis=[0, 0, 0],
            parentFramePosition=[0, 0, -0.04],
            childFramePosition=[0, 0, 0],
            physicsClientId=self.client_id,
        )
        self.holding_object_id = obj_id

    def detach_object(self) -> None:
        if self.grasp_constraint_id is not None:
            p.removeConstraint(self.grasp_constraint_id, physicsClientId=self.client_id)
        self.grasp_constraint_id = None
        self.holding_object_id = None
        for _ in range(20):
            p.stepSimulation(physicsClientId=self.client_id)
            time.sleep(1 / config.SIM_HZ)

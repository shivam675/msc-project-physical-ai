import math
import time

import pybullet as p

from app import config


class RobotController:
    def __init__(self, client_id: int, robot_id: int):
        self.client_id = client_id
        self.robot_id = robot_id
        self.controllable_joints = self._discover_joints()
        self.joint_names = {
            index: p.getJointInfo(self.robot_id, index, physicsClientId=self.client_id)[1].decode()
            for index in self.controllable_joints
        }
        self.lower_limits, self.upper_limits, self.joint_ranges = self._joint_limits()
        self.end_effector_link_index = self._find_end_effector_link()
        self.holding_object_id: str | None = None
        self.grasp_constraint_id: int | None = None
        self.status = "idle"
        self.gripper_open = True
        self.target_orientation = p.getQuaternionFromEuler(config.EE_ORIENTATION_EULER)
        self.ik_target: tuple[float, float, float] | None = None
        self.ik_error: float | None = None
        self.collision_pairs: list[tuple[str, str]] = []
        self.last_error: str | None = None

    def _discover_joints(self) -> list[int]:
        joints = []
        for index in range(p.getNumJoints(self.robot_id, physicsClientId=self.client_id)):
            info = p.getJointInfo(self.robot_id, index, physicsClientId=self.client_id)
            if info[2] in (p.JOINT_REVOLUTE, p.JOINT_PRISMATIC):
                joints.append(index)
        return joints

    def _find_end_effector_link(self) -> int:
        links = {
            p.getJointInfo(self.robot_id, index, physicsClientId=self.client_id)[12].decode(): index
            for index in range(p.getNumJoints(self.robot_id, physicsClientId=self.client_id))
        }
        for link_name in ("tool0", "ee_link", "flange"):
            if link_name in links:
                return links[link_name]
        return p.getNumJoints(self.robot_id, physicsClientId=self.client_id) - 1

    def _joint_limits(self) -> tuple[list[float], list[float], list[float]]:
        lower_limits = []
        upper_limits = []
        joint_ranges = []
        for joint_index in self.controllable_joints:
            info = p.getJointInfo(self.robot_id, joint_index, physicsClientId=self.client_id)
            lower = float(info[8])
            upper = float(info[9])
            if lower >= upper:
                lower, upper = -math.pi, math.pi
            lower_limits.append(lower)
            upper_limits.append(upper)
            joint_ranges.append(upper - lower)
        return lower_limits, upper_limits, joint_ranges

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
        self.status = "idle"
        self.gripper_open = True
        self.ik_target = None
        self.ik_error = None
        self.collision_pairs = []
        self.last_error = None

    def get_end_effector_position(self) -> tuple[float, float, float]:
        return self.get_end_effector_pose()[0]

    def get_end_effector_pose(self) -> tuple[tuple[float, float, float], tuple[float, float, float, float]]:
        state = p.getLinkState(
            self.robot_id,
            self.end_effector_link_index,
            computeForwardKinematics=True,
            physicsClientId=self.client_id,
        )
        return tuple(state[4]), tuple(state[5])

    def get_joint_positions(self) -> dict[str, float]:
        return {
            self.joint_names[joint_index]: p.getJointState(self.robot_id, joint_index, physicsClientId=self.client_id)[0]
            for joint_index in self.controllable_joints
        }

    def move_to_pose(
        self,
        position: tuple[float, float, float],
        steps: int = 90,
        obstacles: dict[str, int] | None = None,
        allowed_body_ids: set[int] | None = None,
    ) -> bool:
        self.status = "moving"
        self.ik_target = tuple(position)
        self.ik_error = None
        self.collision_pairs = []
        self.last_error = None
        current = self._current_joint_values()
        target = p.calculateInverseKinematics(
            bodyUniqueId=self.robot_id,
            endEffectorLinkIndex=self.end_effector_link_index,
            targetPosition=position,
            lowerLimits=self.lower_limits,
            upperLimits=self.upper_limits,
            jointRanges=self.joint_ranges,
            restPoses=current,
            maxNumIterations=500,
            residualThreshold=1e-5,
            physicsClientId=self.client_id,
        )
        target = [float(value) for value in target[: len(self.controllable_joints)]]
        if not all(math.isfinite(value) for value in target):
            self.status = "idle"
            self.last_error = "IK produced non-finite joint values."
            return False

        reached = self._pose_end_effector(target)
        self.ik_error = math.dist(reached, position)
        if self.ik_error > config.GRASP_DISTANCE_THRESHOLD:
            self._apply_joint_values(current)
            self.status = "idle"
            self.last_error = f"IK missed target by {self.ik_error:.3f} m."
            return False

        ok = self._validate_trajectory(current, target, steps, obstacles or {}, allowed_body_ids or set())
        self._apply_joint_values(current)
        if not ok:
            self.status = "idle"
            return False

        for step in range(1, steps + 1):
            alpha = step / steps
            eased = 0.5 - 0.5 * math.cos(math.pi * alpha)
            pose = [c + (t - c) * eased for c, t in zip(current, target)]
            self._apply_joint_values(pose)
            p.stepSimulation(physicsClientId=self.client_id)
            time.sleep(1 / config.SIM_HZ)
        self.status = "idle"
        reached = self.get_end_effector_position()
        self.ik_error = math.dist(reached, position)
        return self.ik_error <= config.GRASP_DISTANCE_THRESHOLD

    def _current_joint_values(self) -> list[float]:
        return [
            p.getJointState(self.robot_id, joint, physicsClientId=self.client_id)[0]
            for joint in self.controllable_joints
        ]

    def _apply_joint_values(self, values: list[float]) -> None:
        for joint_index, joint_value in zip(self.controllable_joints, values):
            p.resetJointState(self.robot_id, joint_index, joint_value, physicsClientId=self.client_id)

    def _pose_end_effector(self, joint_values: list[float]) -> tuple[float, float, float]:
        current = self._current_joint_values()
        self._apply_joint_values(joint_values)
        position = self.get_end_effector_position()
        self._apply_joint_values(current)
        return position

    def _validate_trajectory(
        self,
        current: list[float],
        target: list[float],
        steps: int,
        obstacles: dict[str, int],
        allowed_body_ids: set[int],
    ) -> bool:
        for step in range(1, steps + 1):
            alpha = step / steps
            eased = 0.5 - 0.5 * math.cos(math.pi * alpha)
            pose = [c + (t - c) * eased for c, t in zip(current, target)]
            self._apply_joint_values(pose)
            p.performCollisionDetection(physicsClientId=self.client_id)
            collisions = self._collision_pairs(obstacles, allowed_body_ids)
            if collisions:
                self.collision_pairs = collisions
                self.last_error = f"Collision predicted between {collisions[0][0]} and {collisions[0][1]}."
                return False
        return True

    def _collision_pairs(self, obstacles: dict[str, int], allowed_body_ids: set[int]) -> list[tuple[str, str]]:
        pairs: list[tuple[str, str]] = []
        for name, body_id in obstacles.items():
            if body_id in allowed_body_ids:
                continue
            points = p.getClosestPoints(
                bodyA=self.robot_id,
                bodyB=body_id,
                distance=0.002,
                physicsClientId=self.client_id,
            )
            for point in points:
                link_index = point[3]
                if name == "table" and link_index in (-1, 0):
                    continue
                if point[8] <= 0.002:
                    link_name = "base" if link_index < 0 else p.getJointInfo(self.robot_id, link_index, physicsClientId=self.client_id)[12].decode()
                    pairs.append((link_name, name))
                    break
        return pairs

    def open_gripper(self) -> None:
        self.status = "idle"
        self.gripper_open = True

    def close_gripper(self) -> None:
        self.status = "idle"
        self.gripper_open = False

    def attach_object(self, obj_id: str, body_id: int) -> None:
        if self.grasp_constraint_id is not None:
            return
        ee_position, ee_orientation = self.get_end_effector_pose()
        object_position, object_orientation = p.getBasePositionAndOrientation(body_id, physicsClientId=self.client_id)
        inverse_position, inverse_orientation = p.invertTransform(ee_position, ee_orientation)
        parent_frame_position, parent_frame_orientation = p.multiplyTransforms(
            inverse_position,
            inverse_orientation,
            object_position,
            object_orientation,
        )
        self.grasp_constraint_id = p.createConstraint(
            parentBodyUniqueId=self.robot_id,
            parentLinkIndex=self.end_effector_link_index,
            childBodyUniqueId=body_id,
            childLinkIndex=-1,
            jointType=p.JOINT_FIXED,
            jointAxis=[0, 0, 0],
            parentFramePosition=parent_frame_position,
            parentFrameOrientation=parent_frame_orientation,
            childFramePosition=[0, 0, 0],
            childFrameOrientation=[0, 0, 0, 1],
            physicsClientId=self.client_id,
        )
        self.holding_object_id = obj_id

    def detach_object(self) -> None:
        if self.grasp_constraint_id is not None:
            p.removeConstraint(self.grasp_constraint_id, physicsClientId=self.client_id)
        self.grasp_constraint_id = None
        self.holding_object_id = None

import threading

from app.schemas.execution import ExecutionEvent
from app.schemas.plan import PrimitiveStep, TaskPlan
from app.simulation.pybullet_world import PyBulletWorld


class PrimitiveExecutor:
    def __init__(self, world: PyBulletWorld, emit):
        self.world = world
        self.emit = emit
        self._lock = threading.Lock()
        self.active = False
        self.task_id: str | None = None
        self.step_index: int | None = None
        self._pending_place_position: tuple[float, float, float] | None = None
        self._held_object_offset: tuple[float, float, float] | None = None
        self._recently_released_object_id: str | None = None

    def execute(self, plan: TaskPlan) -> None:
        with self._lock:
            if self.active:
                self.emit(ExecutionEvent(type="execution_failed", task_id=plan.task_id, success=False, message="Robot is already executing."))
                return
            self.active = True
            self.task_id = plan.task_id
            self.step_index = None
        try:
            self.emit(ExecutionEvent(type="execution_started", task_id=plan.task_id, message="Execution started"))
            for index, step in enumerate(plan.steps):
                self.step_index = index
                self.emit(ExecutionEvent(type="execution_step_started", task_id=plan.task_id, step_index=index, step_name=step.name, message=step.description))
                self._run_step(step)
                self.emit(ExecutionEvent(type="execution_step_completed", task_id=plan.task_id, step_index=index, step_name=step.name, message=step.description))
            self.emit(ExecutionEvent(type="execution_completed", task_id=plan.task_id, success=True, message="Execution completed"))
        except Exception as exc:
            self.emit(ExecutionEvent(type="execution_failed", task_id=plan.task_id, success=False, message=str(exc)))
        finally:
            with self._lock:
                self.active = False
                self.task_id = None
                self.step_index = None
                self._pending_place_position = None
                self._held_object_offset = None
                self._recently_released_object_id = None

    def _run_step(self, step: PrimitiveStep) -> None:
        assert self.world.robot is not None and self.world.object_manager is not None
        robot = self.world.robot
        objects = self.world.object_manager
        if step.name == "open_gripper":
            robot.open_gripper()
        elif step.name == "close_gripper":
            robot.close_gripper()
        elif step.name == "attach_object":
            if not step.object_id:
                raise RuntimeError("Attach step missing object id.")
            body_id = objects.body_id_for(step.object_id)
            if body_id is None:
                raise RuntimeError(f"Object {step.object_id} not found.")
            objects.set_object_dynamic(step.object_id, True)
            robot.attach_object(step.object_id, body_id)
            obj = objects.get_object(step.object_id)
            if obj is not None:
                ee = robot.get_end_effector_position()
                self._held_object_offset = tuple(obj.position[index] - ee[index] for index in range(3))
            self._recently_released_object_id = None
        elif step.name == "detach_object":
            self._recently_released_object_id = robot.holding_object_id
            robot.detach_object()
            if self._recently_released_object_id:
                objects.set_object_dynamic(self._recently_released_object_id, False)
            self._pending_place_position = None
            self._held_object_offset = None
        elif step.position is not None:
            target_position = self._end_effector_target_for_step(step)
            ok = robot.move_to_pose(
                target_position,
                obstacles=self._collision_obstacles(),
                allowed_body_ids=self._allowed_collision_bodies(step),
            )
            if not ok:
                raise RuntimeError(robot.last_error or f"IK movement missed target for {step.name}.")
            if step.name == "move_to_place_pose" and robot.holding_object_id:
                self._pending_place_position = step.position
        elif step.name == "wait":
            return

    def _end_effector_target_for_step(self, step: PrimitiveStep) -> tuple[float, float, float]:
        assert step.position is not None and self.world.robot is not None
        if step.name == "move_to_place_pose" and self.world.robot.holding_object_id:
            current_offset = self._current_held_object_offset()
            if current_offset is not None:
                return tuple(step.position[index] - current_offset[index] for index in range(3))
        return step.position

    def _current_held_object_offset(self) -> tuple[float, float, float] | None:
        assert self.world.robot is not None and self.world.object_manager is not None
        held = self.world.robot.holding_object_id
        if not held:
            return self._held_object_offset
        obj = self.world.object_manager.get_object(held)
        if obj is None:
            return self._held_object_offset
        ee = self.world.robot.get_end_effector_position()
        return tuple(obj.position[index] - ee[index] for index in range(3))

    def _collision_obstacles(self) -> dict[str, int]:
        assert self.world.object_manager is not None
        obstacles = {f"object:{obj_id}": body_id for obj_id, body_id in self.world.object_manager.body_ids.items()}
        if self.world.table_id is not None:
            obstacles["table"] = self.world.table_id
        return obstacles

    def _allowed_collision_bodies(self, step: PrimitiveStep) -> set[int]:
        assert self.world.robot is not None and self.world.object_manager is not None
        allowed_ids = set()
        for obj_id in (self.world.robot.holding_object_id, step.object_id, self._recently_released_object_id):
            if not obj_id:
                continue
            body_id = self.world.object_manager.body_id_for(obj_id)
            if body_id is not None:
                allowed_ids.add(body_id)
        if step.name not in {"retreat", "detach_object"}:
            self._recently_released_object_id = None
        return allowed_ids

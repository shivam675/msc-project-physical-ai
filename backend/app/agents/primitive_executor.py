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
            robot.attach_object(step.object_id, body_id)
        elif step.name == "detach_object":
            held_object_id = robot.holding_object_id
            robot.detach_object()
            if held_object_id and self._pending_place_position is not None:
                objects.set_object_pose(held_object_id, self._pending_place_position)
                self._pending_place_position = None
        elif step.position is not None:
            ok = robot.move_to_pose(step.position)
            if not ok:
                raise RuntimeError(f"IK movement missed target for {step.name}.")
            if step.name == "move_to_place_pose" and robot.holding_object_id:
                self._pending_place_position = step.position
        elif step.name == "wait":
            return

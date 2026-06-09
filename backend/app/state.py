import threading
from collections import deque

from app.agents.ollama_planner import OllamaPlanner
from app.agents.primitive_executor import PrimitiveExecutor
from app.schemas.execution import ExecutionEvent
from app.schemas.world import ExecutionState
from app.simulation.pybullet_world import PyBulletWorld


class AppState:
    def __init__(self):
        self.world = PyBulletWorld()
        self.lock = threading.RLock()
        self.plans = {}
        self.events: deque[ExecutionEvent] = deque(maxlen=200)
        self.executor = PrimitiveExecutor(self.world, self.emit)
        self.ollama = OllamaPlanner()

    def ensure_started(self) -> None:
        with self.lock:
            self.world.connect()

    def emit(self, event: ExecutionEvent) -> None:
        with self.lock:
            self.events.append(event)

    def pop_events(self, last_index: int) -> tuple[int, list[ExecutionEvent]]:
        with self.lock:
            events = list(self.events)
        return len(events), events[last_index:]

    def execution_state(self) -> ExecutionState:
        return ExecutionState(active=self.executor.active, task_id=self.executor.task_id, step_index=self.executor.step_index)

    def shutdown(self) -> None:
        self.world.shutdown()


_state = AppState()


def get_state() -> AppState:
    return _state

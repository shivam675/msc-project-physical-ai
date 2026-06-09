import time

from fastapi.testclient import TestClient

from app.schemas.plan import PrimitiveStep, TaskPlan
from app.schemas.world import RobotState
from app.simulation.pybullet_world import PyBulletWorld
from app.state import get_state
from main import app


def test_robot_state_serializes_v2_fields():
    state = RobotState(
        status="idle",
        end_effector_position=(0.1, 0.2, 0.3),
        joint_positions={"shoulder_pan_joint": 0.4},
        end_effector_orientation=(0.0, 0.0, 0.0, 1.0),
        gripper_open=False,
        holding_object_id="red_block",
    )

    data = state.model_dump()

    assert data["joint_positions"]["shoulder_pan_joint"] == 0.4
    assert data["end_effector_orientation"] == (0.0, 0.0, 0.0, 1.0)
    assert data["gripper_open"] is False


def test_pybullet_world_exposes_joint_positions():
    world = PyBulletWorld()
    world.connect()
    try:
        state = world.get_world_state()
    finally:
        world.shutdown()

    assert len(state.robot.joint_positions) >= 6
    assert "shoulder_pan_joint" in state.robot.joint_positions
    assert state.robot.end_effector_orientation is not None


def test_execute_route_returns_while_executor_is_active():
    with TestClient(app) as client:
        state = get_state()
        world = client.get("/api/world").json()
        current_ee = tuple(world["robot"]["end_effector_position"])
        plan = TaskPlan(
            task_id="task_route_smoke",
            intent="smoke",
            steps=[PrimitiveStep(name="move_above_object", description="Smoke move", position=current_ee)],
        )
        state.plans[plan.task_id] = plan

        started = time.perf_counter()
        response = client.post("/api/command/execute", json={"task_id": plan.task_id})
        elapsed = time.perf_counter() - started

        assert response.status_code == 200
        assert response.json()["ok"] is True
        assert elapsed < 0.25
        time.sleep(0.05)
        assert state.execution_state().active is True

        deadline = time.perf_counter() + 3
        while state.execution_state().active and time.perf_counter() < deadline:
            time.sleep(0.05)

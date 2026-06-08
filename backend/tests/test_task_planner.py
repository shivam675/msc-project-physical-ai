from app.agents.command_parser import CommandParser
from app.agents.task_planner import TaskPlanner
from app.schemas.world import SceneObject


def objects():
    return [
        SceneObject(id="red_block", label="red block", type="box", color="red", position=(0.5, 0, 0.675), orientation=(0, 0, 0, 1), size=(0.05, 0.05, 0.05)),
        SceneObject(id="blue_cylinder", label="blue cylinder", type="cylinder", color="blue", position=(0.66, 0.16, 0.69), orientation=(0, 0, 0, 1), size=(0.06, 0.06, 0.08)),
    ]


def test_stack_plan_has_preview():
    parsed = CommandParser().parse("Stack the red block on the blue cylinder", objects())
    plan = TaskPlanner().create_plan(parsed, objects())
    assert plan.intent == "stack"
    assert len(plan.steps) >= 9
    assert len(plan.path_preview) >= 5


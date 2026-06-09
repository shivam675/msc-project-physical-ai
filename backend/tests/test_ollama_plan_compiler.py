from app.agents.ollama_planner import OllamaPlanner
from app.schemas.world import SceneObject


def objects():
    return [
        SceneObject(id="red_block", label="red block", type="box", color="red", position=(0.5, -0.18, 0.6775), orientation=(0, 0, 0, 1), size=(0.055, 0.055, 0.055)),
        SceneObject(id="blue_cylinder", label="blue cylinder", type="cylinder", color="blue", position=(0.66, 0.16, 0.69), orientation=(0, 0, 0, 1), size=(0.06, 0.06, 0.08)),
        SceneObject(id="green_cube", label="green cube", type="box", color="green", position=(0.72, -0.18, 0.6775), orientation=(0, 0, 0, 1), size=(0.055, 0.055, 0.055)),
    ]


def test_compiler_turns_stack_goal_into_full_safe_motion():
    raw = {
        "intent": "stack",
        "source_object_id": "red_block",
        "target_object_id": "blue_cylinder",
        "tasks": [{"action": "stack", "source_object_id": "red_block", "target_object_id": "blue_cylinder"}],
    }
    plan = OllamaPlanner()._coerce_plan(raw, "Stack the red block on the blue cylinder", objects())
    names = [step.name for step in plan["steps"]]
    assert names == [
        "open_gripper",
        "move_above_object",
        "move_to_grasp_pose",
        "close_gripper",
        "attach_object",
        "lift_object",
        "move_to_transit_pose",
        "move_above_position",
        "move_to_place_pose",
        "open_gripper",
        "detach_object",
        "retreat",
    ]
    assert min(step.duration for step in plan["steps"] if step.position is not None) >= 0.65
    assert any(step.position and step.position[2] >= 1.1 for step in plan["steps"])


def test_compiler_keeps_multi_step_targets_separate():
    raw = {
        "intent": "multi_step",
        "tasks": [
            {"action": "stack", "source_object_id": "red_block", "target_object_id": "blue_cylinder"},
            {"action": "move_near", "source_object_id": "green_cube", "target_object_id": "blue_cylinder"},
        ],
    }
    plan = OllamaPlanner()._coerce_plan(raw, "Stack red on blue then move green near blue", objects())
    place_steps = [step for step in plan["steps"] if step.name == "move_to_place_pose"]
    assert len(place_steps) == 2
    assert place_steps[0].position != place_steps[1].position


def test_place_on_is_stack_not_near():
    raw = {
        "intent": "place_on",
        "tasks": [{"action": "place_on", "source_object_id": "red_block", "target_object_id": "blue_cylinder"}],
    }
    plan = OllamaPlanner()._coerce_plan(raw, "pick red cube and place it on the blue cylinder", objects())
    place = next(step.position for step in plan["steps"] if step.name == "move_to_place_pose")
    target = objects()[1]
    source = objects()[0]
    expected_z = target.position[2] + target.size[2] / 2 + source.size[2] / 2 + 0.015
    assert place[0] == target.position[0]
    assert place[1] == target.position[1]
    assert abs(place[2] - expected_z) < 0.001


def test_pick_then_place_on_collapses_to_one_pick_cycle_and_notes_are_not_characters():
    raw = {
        "intent": "multi_step",
        "tasks": [
            {"action": "pick", "source_object_id": "red_block"},
            {"action": "place_on", "source_object_id": "red_block", "target_object_id": "blue_cylinder"},
        ],
        "planner_notes": "The target is explicitly specified as the blue cylinder.",
    }
    plan = OllamaPlanner()._coerce_plan(raw, "pick red cube and place it on the blue cylinder", objects())
    names = [step.name for step in plan["steps"]]
    assert names.count("move_to_grasp_pose") == 1
    assert names.count("move_to_place_pose") == 1
    assert "The target is explicitly specified as the blue cylinder." in plan["planner_notes"]


def test_random_floor_scatter_does_not_stop_after_pick_steps():
    raw = {
        "intent": "scatter_floor",
        "tasks": [
            {"action": "pick", "source_object_id": "red_block"},
            {"action": "pick", "source_object_id": "blue_cylinder"},
            {"action": "pick", "source_object_id": "green_cube"},
        ],
    }
    plan = OllamaPlanner()._coerce_plan(raw, "get all the stacked items and place them randomly on the floor", objects())
    names = [step.name for step in plan["steps"]]
    assert names.count("move_to_place_pose") >= 3
    assert names.count("detach_object") >= 3
    assert plan["steps"][-1].name == "retreat"

from app.agents.command_parser import CommandParser
from app.schemas.world import SceneObject


def objects():
    return [
        SceneObject(id="red_block", label="red block", type="box", color="red", position=(0.5, 0, 0.68), orientation=(0, 0, 0, 1), size=(0.05, 0.05, 0.05)),
        SceneObject(id="blue_cylinder", label="blue cylinder", type="cylinder", color="blue", position=(0.7, 0, 0.69), orientation=(0, 0, 0, 1), size=(0.06, 0.06, 0.08)),
        SceneObject(id="green_cube", label="green cube", type="box", color="green", position=(0.6, 0.1, 0.68), orientation=(0, 0, 0, 1), size=(0.05, 0.05, 0.05)),
    ]


def test_parse_stack():
    parsed = CommandParser().parse("Stack the red block on the blue cylinder.", objects())
    assert parsed.intent == "stack"
    assert parsed.source_object_id == "red_block"
    assert parsed.target_object_id == "blue_cylinder"


def test_parse_move_near():
    parsed = CommandParser().parse("Move the red block near the green cube.", objects())
    assert parsed.intent == "move_near"
    assert parsed.target_object_id == "green_cube"


def test_parse_arrange_row():
    parsed = CommandParser().parse("Arrange all blocks in a row.", objects())
    assert parsed.intent == "arrange_row"


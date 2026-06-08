from uuid import uuid4

from app import config
from app.schemas.command import ParsedCommand
from app.schemas.plan import PathWaypoint, PrimitiveStep, TaskPlan
from app.schemas.world import SceneObject
from app.utils.geometry import clamp_to_table, is_inside_table, is_pose_reachable, object_top_z, table_place_z


class PlanningError(ValueError):
    pass


class TaskPlanner:
    def create_plan(self, parsed: ParsedCommand, objects: list[SceneObject]) -> TaskPlan:
        by_id = {obj.id: obj for obj in objects}
        task_id = f"task_{uuid4().hex[:8]}"
        if parsed.intent in ("reset_scene", "randomize_scene"):
            return TaskPlan(task_id=task_id, intent=parsed.intent, steps=[], path_preview=[])
        if parsed.intent == "arrange_row":
            return self._multi_place_plan(task_id, parsed.intent, self._row_targets(objects), objects)
        if parsed.intent == "arrange_by_color":
            sorted_objects = sorted(objects, key=lambda obj: obj.color)
            return self._multi_place_plan(task_id, parsed.intent, self._row_targets(sorted_objects), sorted_objects)
        if parsed.intent == "clear_table":
            clear_targets = [(0.82, -0.28, table_place_z(obj.size)) for obj in objects if obj.graspable]
            return self._multi_place_plan(task_id, parsed.intent, clear_targets, objects)

        source = self._require_object(parsed.source_object_id, by_id, "source")
        if not source.graspable:
            raise PlanningError(f"{source.label} is not graspable.")
        if parsed.intent == "pick":
            return self._pick_plan(task_id, parsed.intent, source)
        if parsed.intent == "place":
            return self._pick_place_plan(task_id, parsed.intent, source, (0.62, 0.0, table_place_z(source.size)), "center table")

        target = self._require_object(parsed.target_object_id, by_id, "target")
        target_position = self._target_position(parsed.intent, source, target)
        return self._pick_place_plan(task_id, parsed.intent, source, target_position, target.label, target.id)

    def _require_object(self, obj_id: str | None, by_id: dict[str, SceneObject], role: str) -> SceneObject:
        if not obj_id or obj_id not in by_id:
            raise PlanningError(f"The {role} object was not found.")
        return by_id[obj_id]

    def _pick_plan(self, task_id: str, intent: str, source: SceneObject) -> TaskPlan:
        above, grasp, lift = self._pick_points(source)
        steps = [
            PrimitiveStep(name="open_gripper", description="Open the gripper"),
            PrimitiveStep(name="move_above_object", object_id=source.id, description=f"Move above the {source.label}", position=above),
            PrimitiveStep(name="move_to_grasp_pose", object_id=source.id, description=f"Move down to grasp the {source.label}", position=grasp),
            PrimitiveStep(name="close_gripper", description="Close the gripper"),
            PrimitiveStep(name="attach_object", object_id=source.id, description=f"Attach the {source.label}"),
            PrimitiveStep(name="lift_object", object_id=source.id, description=f"Lift the {source.label}", position=lift),
        ]
        return TaskPlan(task_id=task_id, intent=intent, steps=steps, path_preview=self._waypoints([(above, f"above {source.label}"), (grasp, f"grasp {source.label}"), (lift, "lift")]))

    def _pick_place_plan(
        self,
        task_id: str,
        intent: str,
        source: SceneObject,
        target_position: tuple[float, float, float],
        target_label: str,
        target_object_id: str | None = None,
    ) -> TaskPlan:
        self._validate_target(target_position)
        above, grasp, lift = self._pick_points(source)
        place_above = (target_position[0], target_position[1], target_position[2] + config.APPROACH_HEIGHT)
        retreat = (target_position[0], target_position[1], target_position[2] + config.LIFT_HEIGHT)
        steps = [
            PrimitiveStep(name="open_gripper", description="Open the gripper"),
            PrimitiveStep(name="move_above_object", object_id=source.id, description=f"Move above the {source.label}", position=above),
            PrimitiveStep(name="move_to_grasp_pose", object_id=source.id, description=f"Move down to grasp the {source.label}", position=grasp),
            PrimitiveStep(name="close_gripper", description="Close the gripper"),
            PrimitiveStep(name="attach_object", object_id=source.id, description=f"Attach the {source.label}"),
            PrimitiveStep(name="lift_object", object_id=source.id, description=f"Lift the {source.label}", position=lift),
            PrimitiveStep(name="move_above_position", target_object_id=target_object_id, description=f"Move above {target_label}", position=place_above),
            PrimitiveStep(name="move_to_place_pose", target_object_id=target_object_id, description=f"Place at {target_label}", position=target_position),
            PrimitiveStep(name="open_gripper", description="Open the gripper"),
            PrimitiveStep(name="detach_object", object_id=source.id, description=f"Release the {source.label}"),
            PrimitiveStep(name="retreat", description="Move safely upward", position=retreat),
        ]
        points = [(above, f"above {source.label}"), (grasp, f"grasp {source.label}"), (lift, "lift"), (place_above, f"above {target_label}"), (target_position, "place"), (retreat, "retreat")]
        return TaskPlan(task_id=task_id, intent=intent, steps=steps, path_preview=self._waypoints(points))

    def _multi_place_plan(
        self,
        task_id: str,
        intent: str,
        targets: list[tuple[float, float, float]],
        objects: list[SceneObject],
    ) -> TaskPlan:
        steps: list[PrimitiveStep] = []
        preview: list[PathWaypoint] = []
        for obj, target in zip([obj for obj in objects if obj.graspable], targets):
            sub = self._pick_place_plan(task_id, intent, obj, target, "row target")
            steps.extend(sub.steps)
            preview.extend(sub.path_preview)
        return TaskPlan(task_id=task_id, intent=intent, steps=steps, path_preview=preview)

    def _pick_points(self, obj: SceneObject) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
        x, y, _ = obj.position
        top = object_top_z(obj.position, obj.size)
        above = (x, y, top + config.APPROACH_HEIGHT)
        grasp = (x, y, top + config.GRASP_MARGIN)
        lift = (x, y, top + config.LIFT_HEIGHT)
        for point in (above, grasp, lift):
            if not is_pose_reachable(point):
                raise PlanningError(f"Pose for {obj.label} is outside reachable workspace.")
        return above, grasp, lift

    def _target_position(self, intent: str, source: SceneObject, target: SceneObject) -> tuple[float, float, float]:
        tx, ty, _ = target.position
        offsets = {
            "move_near": (0.10, 0.00),
            "move_left_of": (0.00, 0.11),
            "move_right_of": (0.00, -0.11),
            "move_in_front_of": (0.11, 0.00),
            "move_behind": (-0.11, 0.00),
        }
        if intent == "stack":
            return (tx, ty, object_top_z(target.position, target.size) + source.size[2] / 2 + config.PLACE_MARGIN)
        dx, dy = offsets.get(intent, (0.10, 0.0))
        x, y = clamp_to_table(tx + dx, ty + dy)
        return (x, y, table_place_z(source.size))

    def _row_targets(self, objects: list[SceneObject]) -> list[tuple[float, float, float]]:
        start_x = 0.44
        spacing = 0.09
        return [(start_x + i * spacing, -0.28, table_place_z(obj.size)) for i, obj in enumerate(objects) if obj.graspable]

    def _validate_target(self, position: tuple[float, float, float]) -> None:
        if not is_inside_table(position):
            raise PlanningError("Target pose is outside table bounds.")
        if not is_pose_reachable(position):
            raise PlanningError("Target pose is outside reachable workspace.")

    def _waypoints(self, points: list[tuple[tuple[float, float, float], str]]) -> list[PathWaypoint]:
        return [PathWaypoint(x=position[0], y=position[1], z=position[2], label=label) for position, label in points]

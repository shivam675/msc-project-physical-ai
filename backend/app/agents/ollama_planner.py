import json
from uuid import uuid4

import httpx
from pydantic import BaseModel, Field

from app import config
from app.schemas.command import ParsedCommand
from app.schemas.plan import PathWaypoint, PrimitiveStep, TaskPlan
from app.schemas.world import RobotState, SceneObject
from app.utils.geometry import clamp_to_table, is_inside_table, is_pose_reachable, object_top_z, table_place_z


ALLOWED_PRIMITIVES = {
    "open_gripper",
    "move_above_object",
    "move_to_grasp_pose",
    "close_gripper",
    "attach_object",
    "lift_object",
    "move_to_transit_pose",
    "move_above_position",
    "move_to_place_pose",
    "detach_object",
    "retreat",
}

SAFE_TRANSIT_Z = 1.12
OBJECT_CLEARANCE = 0.09
FLOOR_Z = 0.02


class OllamaSettings(BaseModel):
    endpoint: str = "http://localhost:11434"
    model: str = "ministral-3:3b"
    has_bearer_token: bool = False
    verify_tls: bool = True


class OllamaSettingsUpdate(BaseModel):
    endpoint: str = Field(default="http://localhost:11434", min_length=1)
    model: str = Field(default="ministral-3:3b", min_length=1)
    bearer_token: str | None = None
    verify_tls: bool = True


class OllamaPlannerError(ValueError):
    pass


class OllamaPlanner:
    def __init__(self):
        self.endpoint = "http://localhost:11434"
        self.model = "ministral-3:3b"
        self._bearer_token: str | None = None
        self.verify_tls = True

    def settings(self) -> OllamaSettings:
        return OllamaSettings(
            endpoint=self.endpoint,
            model=self.model,
            has_bearer_token=bool(self._bearer_token),
            verify_tls=self.verify_tls,
        )

    def update_settings(self, update: OllamaSettingsUpdate) -> OllamaSettings:
        self.endpoint = update.endpoint.rstrip("/")
        self.model = update.model
        self.verify_tls = update.verify_tls
        if update.bearer_token is not None:
            token = update.bearer_token.strip()
            if token.lower().startswith("bearer "):
                token = token[7:].strip()
            self._bearer_token = token or None
        return self.settings()

    def test_connection(self) -> dict:
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [{"role": "user", "content": "Return exactly: ok"}],
            "options": {"temperature": 0},
        }
        data = self._post_chat(payload, timeout=20.0)
        content = data.get("message", {}).get("content", "")
        return {"ok": True, "model": self.model, "response": content[:120]}

    def create_plan(self, command: str, objects: list[SceneObject], robot_state: RobotState | None = None) -> tuple[ParsedCommand, TaskPlan]:
        raw = self._request_json(command, objects, robot_state)
        repaired = self._coerce_plan(raw, command, objects)
        parsed = ParsedCommand(
            intent=repaired["intent"],
            source_object_id=repaired.get("source_object_id"),
            target_object_id=repaired.get("target_object_id"),
            raw_command=command,
            confidence=float(repaired.get("confidence", 0.86)),
        )
        plan = TaskPlan(
            task_id=f"task_{uuid4().hex[:8]}",
            intent=parsed.intent,
            steps=repaired["steps"],
            path_preview=repaired["path_preview"],
            planner_notes=repaired["planner_notes"],
        )
        return parsed, plan

    def _request_json(self, command: str, objects: list[SceneObject], robot_state: RobotState | None) -> dict:
        scene = [obj.model_dump() for obj in objects]
        schema_hint = {
            "intent": "short intent such as stack, move_near, pick, place, clear_table, arrange_row, multi_step",
            "source_object_id": "object id or null",
            "target_object_id": "object id or null",
            "confidence": 0.0,
            "tasks": [
                {
                    "action": "pick, place, place_on, stack, scatter_random, scatter_floor, move_near, move_left_of, move_right_of, move_in_front_of, move_behind, arrange_row, clear_table",
                    "source_object_id": "object id or null",
                    "target_object_id": "object id or null",
                    "target_position": [0.5, 0.0, 0.68],
                }
            ],
            "planner_notes": ["short note explaining target choice"],
        }
        system = (
            "You are a robot task planner for a browser UR5 demo. "
            "Return only valid JSON, no markdown. "
            "Do not emit low-level robot primitives. Emit semantic tasks only. "
            "Use object ids exactly as given. Coordinates are meters. "
            "Use current robot_state and current scene_objects as the only source of truth. "
            "If the command has multiple requested outcomes, include all tasks in order. "
            "For 'on', 'onto', 'on top of', or 'place on', use action 'place_on' with the target_object_id. "
            "For 'get all stacked items and place randomly on the floor', use action 'scatter_floor' for each stacked source object. "
            "For suggestions like stacking, moving near, arranging, and clearing, preserve the exact requested source and target. "
            "Keep target positions inside table bounds. "
            "The backend will compile complete cinematic collision-avoiding waypoints."
        )
        user = json.dumps(
            {
                "command": command,
                "scene_objects": scene,
                "robot_state": robot_state.model_dump() if robot_state else None,
                "output_schema": schema_hint,
            }
        )
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "format": "json",
            "options": {"temperature": 0.1},
        }
        data = self._post_chat(payload, timeout=60.0)
        content = data.get("message", {}).get("content", "")
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return self._repair_json(content)

    def _repair_json(self, content: str) -> dict:
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": "Return only valid JSON. No markdown."},
                {"role": "user", "content": f"Repair this into valid JSON:\n{content}"},
            ],
            "format": "json",
            "options": {"temperature": 0},
        }
        data = self._post_chat(payload, timeout=30.0)
        try:
            return json.loads(data.get("message", {}).get("content", ""))
        except json.JSONDecodeError as exc:
            raise OllamaPlannerError("Ollama did not return valid JSON.") from exc

    def _post_chat(self, payload: dict, timeout: float) -> dict:
        headers = {"Content-Type": "application/json"}
        if self._bearer_token:
            headers["Authorization"] = f"Bearer {self._bearer_token}"
        url = f"{self.endpoint.rstrip('/')}/api/chat"
        try:
            response = httpx.post(url, json=payload, headers=headers, timeout=timeout, verify=self.verify_tls)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            raise OllamaPlannerError(f"Ollama request failed at {url}: {exc}") from exc

    def _coerce_plan(self, raw: dict, command: str, objects: list[SceneObject]) -> dict:
        by_id = {obj.id: obj for obj in objects}
        intent = str(raw.get("intent") or "general_task").strip() or "general_task"
        tasks = self._collapse_redundant_pick_tasks(self._normalize_tasks(raw, command, objects))
        if not tasks:
            raise OllamaPlannerError("Ollama plan did not identify a usable task.")
        steps, notes = self._compile_tasks(tasks, by_id)
        if not steps:
            raise OllamaPlannerError("Planner produced no executable steps.")
        first_task = tasks[0]
        source = by_id.get(first_task.get("source_object_id"))
        target = by_id.get(first_task.get("target_object_id"))
        path_preview = self._path_from_steps(steps)
        return {
            "intent": intent,
            "source_object_id": source.id if source else None,
            "target_object_id": target.id if target else None,
            "confidence": raw.get("confidence", 0.86),
            "steps": steps,
            "path_preview": path_preview,
            "planner_notes": [*notes, *self._normalize_notes(raw.get("planner_notes"))],
        }

    def _normalize_tasks(self, raw: dict, command: str, objects: list[SceneObject]) -> list[dict]:
        by_id = {obj.id: obj for obj in objects}
        command_norm = command.lower()
        if "random" in command_norm and ("floor" in command_norm or "scatter" in command_norm or "unstack" in command_norm):
            sources = self._stacked_objects(objects)
            if not sources and ("all" in command_norm or "items" in command_norm or "objects" in command_norm):
                sources = [obj for obj in objects if obj.graspable]
            if sources:
                action = "scatter_floor" if "floor" in command_norm else "scatter_random"
                return [{"action": action, "source_object_id": obj.id, "target_object_id": None, "target_position": None} for obj in sources]
        tasks = raw.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            tasks = [
                {
                    "action": raw.get("intent") or "place",
                    "source_object_id": raw.get("source_object_id"),
                    "target_object_id": raw.get("target_object_id"),
                    "target_position": raw.get("target_position"),
                }
            ]
        normalized = []
        for task in tasks:
            if not isinstance(task, dict):
                continue
            action = self._canonical_action(task.get("action") or task.get("intent") or "place")
            source_id = task.get("source_object_id")
            target_id = task.get("target_object_id")
            source = by_id.get(source_id) if source_id else self._infer_object(command, objects)
            target = by_id.get(target_id) if target_id else self._infer_target(command, objects, source.id if source else None)
            normalized.append(
                {
                    "action": action,
                    "source_object_id": source.id if source else None,
                    "target_object_id": target.id if target else None,
                    "target_position": task.get("target_position"),
                }
            )
        return normalized

    def _canonical_action(self, action: object) -> str:
        normalized = str(action).strip().lower().replace("-", "_").replace(" ", "_")
        on_actions = {"place_on", "put_on", "on", "onto", "on_top", "on_top_of", "put_onto", "place_onto", "stack_on"}
        if normalized in on_actions or normalized.endswith("_on") or "on_top" in normalized:
            return "stack"
        aliases = {
            "put_near": "move_near",
            "place_near": "move_near",
            "put_left_of": "move_left_of",
            "place_left_of": "move_left_of",
            "put_right_of": "move_right_of",
            "place_right_of": "move_right_of",
            "front": "move_in_front_of",
            "in_front_of": "move_in_front_of",
            "back": "move_behind",
        }
        return aliases.get(normalized, normalized)

    def _collapse_redundant_pick_tasks(self, tasks: list[dict]) -> list[dict]:
        collapsed = []
        for index, task in enumerate(tasks):
            next_task = tasks[index + 1] if index + 1 < len(tasks) else None
            same_source = next_task and task.get("source_object_id") == next_task.get("source_object_id")
            if task.get("action") == "pick" and same_source and next_task.get("action") != "pick":
                continue
            collapsed.append(task)
        return collapsed

    def _normalize_notes(self, notes: object) -> list[str]:
        if notes is None:
            return []
        if isinstance(notes, str):
            return [notes]
        if isinstance(notes, list):
            return [str(note) for note in notes if str(note).strip()]
        return [str(notes)]

    def _compile_tasks(self, tasks: list[dict], by_id: dict[str, SceneObject]) -> tuple[list[PrimitiveStep], list[str]]:
        steps: list[PrimitiveStep] = []
        notes: list[str] = []
        virtual_objects = dict(by_id)
        for task in tasks:
            action = str(task.get("action") or "place")
            if action in {"arrange_row", "arrange", "arrange_by_color"}:
                ordered = sorted(virtual_objects.values(), key=lambda obj: obj.color if action == "arrange_by_color" else obj.id)
                for index, obj in enumerate([obj for obj in ordered if obj.graspable]):
                    target = (0.44 + index * 0.09, -0.28, table_place_z(obj.size))
                    sub_steps, placed = self._pick_place_steps("arrange row", obj, target, f"row slot {index + 1}", None)
                    steps.extend(sub_steps)
                    virtual_objects[obj.id] = placed
                notes.append("Expanded arrange request into one pick-place per graspable object.")
                continue
            if action in {"clear_table", "clear"}:
                for index, obj in enumerate([obj for obj in virtual_objects.values() if obj.graspable]):
                    target = (0.42 + index * 0.09, 0.29, table_place_z(obj.size))
                    sub_steps, placed = self._pick_place_steps("clear table", obj, target, "clear zone", None)
                    steps.extend(sub_steps)
                    virtual_objects[obj.id] = placed
                notes.append("Expanded clear request into one safe pick-place per graspable object.")
                continue
            if action in {"scatter_random", "scatter_floor", "randomize_floor", "place_randomly", "unstack"}:
                source = virtual_objects.get(task.get("source_object_id"))
                if source is None:
                    continue
                target = self._scatter_target(source, list(virtual_objects.values()), len([step for step in steps if step.name == "move_to_place_pose"]), action == "scatter_floor")
                sub_steps, placed = self._pick_place_steps(action, source, target, "random floor spot" if action == "scatter_floor" else "random table spot", None)
                steps.extend(sub_steps)
                virtual_objects[source.id] = placed
                notes.append(f"Placed {source.label} at a random {'floor' if action == 'scatter_floor' else 'table'} spot.")
                continue

            source = virtual_objects.get(task.get("source_object_id"))
            if source is None:
                raise OllamaPlannerError(f"Task '{action}' has no valid source object.")
            if action == "pick":
                steps.extend(self._pick_only_steps(source))
                continue
            target = virtual_objects.get(task.get("target_object_id"))
            target_position, target_label = self._target_for_action(action, source, target, task.get("target_position"), list(virtual_objects.values()))
            sub_steps, placed = self._pick_place_steps(action, source, target_position, target_label, target.id if target else None)
            steps.extend(sub_steps)
            virtual_objects[source.id] = placed
            notes.append(f"Compiled '{action}' into full pick-lift-transit-place-retreat motion.")
        return steps, notes

    def _validated_steps(self, raw_steps: list[dict], by_id: dict[str, SceneObject]) -> list[PrimitiveStep]:
        steps = []
        for raw in raw_steps:
            name = raw.get("name")
            if name not in ALLOWED_PRIMITIVES:
                continue
            object_id = raw.get("object_id")
            target_object_id = raw.get("target_object_id")
            if object_id is not None and object_id not in by_id:
                continue
            if target_object_id is not None and target_object_id not in by_id:
                continue
            position = raw.get("position")
            if position is not None:
                if len(position) != 3:
                    continue
                position = tuple(float(v) for v in position)
                if not is_pose_reachable(position):
                    continue
                if name == "move_to_place_pose" and not is_inside_table(position):
                    x, y = clamp_to_table(position[0], position[1])
                    position = (x, y, position[2])
            steps.append(
                PrimitiveStep(
                    name=name,
                    description=str(raw.get("description") or name.replace("_", " ")),
                    object_id=object_id,
                    target_object_id=target_object_id,
                    position=position,
                    duration=raw.get("duration"),
                )
            )
        return steps

    def _pick_only_steps(self, source: SceneObject) -> list[PrimitiveStep]:
        sx, sy, _ = source.position
        source_top = object_top_z(source.position, source.size)
        above = (sx, sy, max(source_top + config.APPROACH_HEIGHT, source_top + OBJECT_CLEARANCE))
        grasp = (sx, sy, source_top + config.GRASP_MARGIN)
        lift = (sx, sy, SAFE_TRANSIT_Z)
        return [
            PrimitiveStep(name="open_gripper", description="Open the gripper", duration=0.45),
            PrimitiveStep(name="move_above_object", object_id=source.id, description=f"Move above {source.label}", position=above, duration=1.25),
            PrimitiveStep(name="move_to_grasp_pose", object_id=source.id, description=f"Descend to grasp {source.label}", position=grasp, duration=1.1),
            PrimitiveStep(name="close_gripper", description="Close the gripper", duration=0.5),
            PrimitiveStep(name="attach_object", object_id=source.id, description=f"Attach {source.label}", duration=0.2),
            PrimitiveStep(name="lift_object", object_id=source.id, description=f"Lift {source.label} to safe transit height", position=lift, duration=1.35),
        ]

    def _pick_place_steps(
        self,
        action: str,
        source: SceneObject,
        place: tuple[float, float, float],
        target_label: str,
        target_object_id: str | None,
    ) -> tuple[list[PrimitiveStep], SceneObject]:
        sx, sy, _ = source.position
        source_top = object_top_z(source.position, source.size)
        above = (sx, sy, max(source_top + config.APPROACH_HEIGHT, source_top + OBJECT_CLEARANCE))
        grasp = (sx, sy, source_top + config.GRASP_MARGIN)
        lift = (sx, sy, SAFE_TRANSIT_Z)
        transit = (place[0], place[1], SAFE_TRANSIT_Z)
        place_above = (place[0], place[1], max(SAFE_TRANSIT_Z, place[2] + config.APPROACH_HEIGHT))
        retreat = (place[0], place[1], SAFE_TRANSIT_Z)
        placed = source.model_copy(update={"position": place})
        return [
            PrimitiveStep(name="open_gripper", description="Open the gripper", duration=0.45),
            PrimitiveStep(name="move_above_object", object_id=source.id, description=f"Move above {source.label}", position=above, duration=1.25),
            PrimitiveStep(name="move_to_grasp_pose", object_id=source.id, description=f"Descend to grasp {source.label}", position=grasp, duration=1.1),
            PrimitiveStep(name="close_gripper", description="Close the gripper", duration=0.5),
            PrimitiveStep(name="attach_object", object_id=source.id, description=f"Attach {source.label}", duration=0.2),
            PrimitiveStep(name="lift_object", object_id=source.id, description=f"Lift {source.label} to safe height", position=lift, duration=1.35),
            PrimitiveStep(name="move_to_transit_pose", description="Transit above the table to avoid objects", position=transit, duration=1.55),
            PrimitiveStep(name="move_above_position", target_object_id=target_object_id, description=f"Hold above {target_label}", position=place_above, duration=0.65),
            PrimitiveStep(name="move_to_place_pose", target_object_id=target_object_id, description=f"Place {source.label} at {target_label}", position=place, duration=1.25),
            PrimitiveStep(name="open_gripper", description="Open the gripper", duration=0.5),
            PrimitiveStep(name="detach_object", object_id=source.id, description=f"Release {source.label}", duration=0.35),
            PrimitiveStep(name="retreat", description="Retreat to safe transit height", position=retreat, duration=1.0),
        ], placed

    def _target_for_action(
        self,
        action: str,
        source: SceneObject,
        target: SceneObject | None,
        target_position: list[float] | tuple[float, float, float] | None,
        objects: list[SceneObject],
    ) -> tuple[tuple[float, float, float], str]:
        if target is None:
            if target_position and len(target_position) == 3:
                x, y = clamp_to_table(float(target_position[0]), float(target_position[1]))
                z = max(float(target_position[2]), table_place_z(source.size))
                return (x, y, z), "requested position"
            return self._find_free_spot((0.62, 0.0), source, objects), "center table"
        tx, ty, _ = target.position
        if "stack" in action or action == "on":
            return (tx, ty, object_top_z(target.position, target.size) + source.size[2] / 2 + config.PLACE_MARGIN), target.label
        if target_position and len(target_position) == 3:
            x, y = clamp_to_table(float(target_position[0]), float(target_position[1]))
            z = max(float(target_position[2]), table_place_z(source.size))
            return (x, y, z), "requested position"
        offsets = {
            "move_near": (0.11, 0.00),
            "near": (0.11, 0.00),
            "move_left_of": (0.00, 0.12),
            "left_of": (0.00, 0.12),
            "move_right_of": (0.00, -0.12),
            "right_of": (0.00, -0.12),
            "move_in_front_of": (0.12, 0.00),
            "front_of": (0.12, 0.00),
            "move_behind": (-0.12, 0.00),
            "behind": (-0.12, 0.00),
        }
        dx, dy = offsets.get(action, (0.11, 0.0))
        return self._find_free_spot((tx + dx, ty + dy), source, objects), target.label

    def _stacked_objects(self, objects: list[SceneObject]) -> list[SceneObject]:
        stacked = []
        for obj in objects:
            table_z = table_place_z(obj.size)
            if obj.position[2] > table_z + 0.025:
                stacked.append(obj)
        return stacked

    def _scatter_target(self, source: SceneObject, objects: list[SceneObject], index: int, floor: bool) -> tuple[float, float, float]:
        if floor:
            spots = [(0.98, -0.42), (1.10, -0.18), (1.02, 0.10), (1.18, 0.34), (0.88, 0.46), (1.25, -0.02)]
            x, y = spots[index % len(spots)]
            return (x, y, FLOOR_Z + source.size[2] / 2)
        spots = [(0.42, -0.29), (0.54, -0.28), (0.66, -0.28), (0.78, -0.28), (0.42, 0.28), (0.54, 0.28)]
        for dx in range(len(spots)):
            x, y = spots[(index + dx) % len(spots)]
            if self._spot_is_clear(x, y, source, objects):
                return (x, y, table_place_z(source.size))
        x, y = spots[index % len(spots)]
        return (x, y, table_place_z(source.size))

    def _find_free_spot(self, preferred_xy: tuple[float, float], source: SceneObject, objects: list[SceneObject]) -> tuple[float, float, float]:
        candidates = [preferred_xy]
        for radius in (0.12, 0.16, 0.20):
            for dx, dy in ((radius, 0), (-radius, 0), (0, radius), (0, -radius), (radius, radius), (radius, -radius), (-radius, radius), (-radius, -radius)):
                candidates.append((preferred_xy[0] + dx, preferred_xy[1] + dy))
        for x, y in candidates:
            x, y = clamp_to_table(x, y)
            if self._spot_is_clear(x, y, source, objects):
                return (x, y, table_place_z(source.size))
        x, y = clamp_to_table(*preferred_xy)
        return (x, y, table_place_z(source.size))

    def _spot_is_clear(self, x: float, y: float, source: SceneObject, objects: list[SceneObject]) -> bool:
        for obj in objects:
            if obj.id == source.id:
                continue
            min_dist = max(source.size[0], source.size[1], obj.size[0], obj.size[1]) + 0.035
            if ((obj.position[0] - x) ** 2 + (obj.position[1] - y) ** 2) ** 0.5 < min_dist:
                return False
        return True

    def _path_from_steps(self, steps: list[PrimitiveStep]) -> list[PathWaypoint]:
        waypoints = []
        for step in steps:
            if step.position is None:
                continue
            x, y, z = step.position
            waypoints.append(PathWaypoint(x=x, y=y, z=z, label=step.name.replace("_", " ")))
        return waypoints

    def _infer_object(self, command: str, objects: list[SceneObject]) -> SceneObject | None:
        norm = command.lower()
        for obj in objects:
            if obj.id.replace("_", " ") in norm or obj.label in norm:
                return obj
        for obj in objects:
            if obj.color in norm:
                return obj
        return None

    def _infer_target(self, command: str, objects: list[SceneObject], source_id: str | None) -> SceneObject | None:
        norm = command.lower()
        matches = [obj for obj in objects if obj.id != source_id and (obj.id.replace("_", " ") in norm or obj.label in norm)]
        if matches:
            return matches[-1]
        color_matches = [obj for obj in objects if obj.id != source_id and obj.color in norm]
        return color_matches[-1] if color_matches else None

import re

from app.schemas.command import ParsedCommand
from app.schemas.world import SceneObject


class CommandParseError(ValueError):
    def __init__(self, message: str, suggestions: list[str] | None = None):
        super().__init__(message)
        self.suggestions = suggestions or []


class CommandParser:
    def parse(self, command: str, objects: list[SceneObject]) -> ParsedCommand:
        text = self._normalize(command)
        if "reset" in text:
            return ParsedCommand(intent="reset_scene", raw_command=command, confidence=1.0)
        if "random" in text:
            return ParsedCommand(intent="randomize_scene", raw_command=command, confidence=1.0)
        if "clear" in text and "table" in text:
            return ParsedCommand(intent="clear_table", raw_command=command, confidence=0.94)
        if "arrange" in text and "color" in text:
            return ParsedCommand(intent="arrange_by_color", raw_command=command, confidence=0.92)
        if "arrange" in text and "row" in text:
            return ParsedCommand(intent="arrange_row", raw_command=command, confidence=0.94)

        if "stack" in text or "on top of" in text:
            source, target = self._extract_pair(text, objects)
            return ParsedCommand(intent="stack", source_object_id=source.id, target_object_id=target.id, raw_command=command, confidence=0.95)

        directional = {
            "left of": "move_left_of",
            "right of": "move_right_of",
            "in front of": "move_in_front_of",
            "front of": "move_in_front_of",
            "behind": "move_behind",
            "near": "move_near",
        }
        for phrase, intent in directional.items():
            if phrase in text:
                source, target = self._extract_pair(text, objects)
                return ParsedCommand(intent=intent, source_object_id=source.id, target_object_id=target.id, raw_command=command, confidence=0.92)

        if "place" in text and (" on the table" in text or " to " in text):
            source = self._match_one(text, objects)
            return ParsedCommand(intent="place", source_object_id=source.id, raw_command=command, confidence=0.84)

        if "pick" in text or "grab" in text:
            source = self._match_one(text, objects)
            return ParsedCommand(intent="pick", source_object_id=source.id, raw_command=command, confidence=0.88)

        raise CommandParseError(
            "Command unclear. Try stack, pick, move near, arrange row, or clear table.",
            ["Stack the red block on the blue cylinder", "Move the yellow block near the green cube"],
        )

    def _normalize(self, command: str) -> str:
        return re.sub(r"\s+", " ", command.lower().strip().replace(".", ""))

    def _extract_pair(self, text: str, objects: list[SceneObject]) -> tuple[SceneObject, SceneObject]:
        matches = []
        for obj in objects:
            label = obj.label.lower()
            obj_id_text = obj.id.replace("_", " ")
            if label in text or obj_id_text in text or (obj.color in text and obj.type in text):
                index = min([i for i in (text.find(label), text.find(obj_id_text)) if i >= 0] or [text.find(obj.color)])
                matches.append((index, obj))
        dedup = []
        seen = set()
        for index, obj in sorted(matches, key=lambda item: item[0]):
            if obj.id not in seen:
                dedup.append(obj)
                seen.add(obj.id)
        if len(dedup) >= 2:
            return dedup[0], dedup[1]
        source = self._match_one(text, objects)
        raise CommandParseError(
            f"I found {source.label} but no target object.",
            [f"Stack the {source.label} on the blue cylinder", f"Move the {source.label} near the green cube"],
        )

    def _match_one(self, text: str, objects: list[SceneObject]) -> SceneObject:
        matches = []
        for obj in objects:
            if obj.label.lower() in text or obj.id.replace("_", " ") in text:
                matches.append(obj)
        if not matches:
            for obj in objects:
                if obj.color in text and (obj.type in text or "block" in text or "cube" in text or "cylinder" in text or "sphere" in text):
                    matches.append(obj)
        if not matches:
            for obj in objects:
                if obj.color in text:
                    matches.append(obj)
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            labels = ", ".join(obj.label for obj in matches)
            raise CommandParseError(f"I found multiple matches: {labels}. Please be more specific.")
        raise CommandParseError("I could not find a matching object in the scene.")


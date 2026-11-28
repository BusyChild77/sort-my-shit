class ToolArguments:
    """What Claude hands a tool, described to it and checked before anything is done with
    it. Arguments that do not fit raise ValueError, which goes back to Claude as an
    error to correct rather than running anything, see .claude/recipes/assistant.md:34.
    """

    NONE = {"type": "object", "properties": {}, "additionalProperties": False}

    @staticmethod
    def list_of(name: str, item_type: str) -> dict:
        """The schema of a tool taking one non-empty list, of item_type in JSON terms."""
        return {
            "type": "object",
            "properties": {name: {"type": "array", "items": {"type": item_type}, "minItems": 1}},
            "required": [name],
            "additionalProperties": False,
        }

    @classmethod
    def integers(cls, arguments: dict, name: str) -> list[int]:
        return cls.__values(arguments, name, int, "integers")

    @classmethod
    def strings(cls, arguments: dict, name: str) -> list[str]:
        return cls.__values(arguments, name, str, "strings")

    @staticmethod
    def __values(arguments: dict, name: str, kind: type, kind_name: str) -> list:
        """Each value once, in the order it was given."""
        values = arguments.get(name)

        if not isinstance(values, list) or not values or not all(isinstance(value, kind) for value in values):
            raise ValueError(f"{name} must be a non-empty list of {kind_name}")

        return list(dict.fromkeys(values))

from typing import Callable


class AssistantTool:
    """Something Claude may call during a conversation: a name and a description it
    reads, the JSON schema of what it passes in, and what runs when it does.

    run takes the arguments Claude sent and answers with the text handed back to it. It
    raises ValueError when the arguments do not fit, which goes back to Claude as an
    error for it to correct rather than running anything.
    """

    def __init__(self, name: str, description: str, input_schema: dict, run: Callable[[dict], str]):
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.run = run

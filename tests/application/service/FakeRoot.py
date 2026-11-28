from threading import current_thread


class FakeRoot:
    """Stands in for the Tk root MainThread attaches to, so the hand off between threads
    is tested without a display: what Tk would run after POLL_MS runs when the test
    calls tick(), and destroy() is the window closing. Every call into "Tk" records the
    thread it was made from."""

    WINDOW_CLASS = "Sortmyshit"

    def __init__(self):
        self.tk = self
        self.commands = {}
        self.scheduled = []
        self.destroy_handlers = []
        self.threads = []

    def register(self, function) -> str:
        self.threads.append(current_thread())
        name = f"command{len(self.commands)}"
        self.commands[name] = function
        return name

    def call(self, *arguments):
        self.threads.append(current_thread())
        self.scheduled.append(arguments)

    def winfo_class(self) -> str:
        return self.WINDOW_CLASS

    def bind_class(self, class_name: str, sequence: str, handler, add=None):
        self.threads.append(current_thread())
        self.destroy_handlers.append((class_name, sequence, handler))

    def tick(self):
        """Runs the command the last "after" scheduled."""
        _, _, name = self.scheduled.pop(0)
        self.commands[name]()

    def destroy(self):
        for class_name, sequence, handler in self.destroy_handlers:
            if class_name == self.WINDOW_CLASS and sequence == "<Destroy>":
                handler(None)

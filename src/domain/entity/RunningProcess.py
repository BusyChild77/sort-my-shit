class RunningProcess:
    """A process seen running on this computer.

    created tells it apart from a later process handed the same pid once this one has
    ended, and cpu_time is the processor time it has used so far, user and system
    together: two looks at it agreeing on that is what says it did nothing in between.
    memory is the resident memory in bytes, what ending it gives back.
    """

    def __init__(
        self,
        pid: int,
        name: str,
        username: str,
        memory: int,
        cpu_time: float,
        created: float,
        parent_pid: int,
    ):
        self.pid = pid
        self.name = name
        self.username = username
        self.memory = memory
        self.cpu_time = cpu_time
        self.created = created
        self.parent_pid = parent_pid

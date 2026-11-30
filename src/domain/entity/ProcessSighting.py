class ProcessSighting:
    """What watching one process has shown, see .claude/recipes/domain-layer.md:163.

    pid and created tell it apart from a later process handed the same pid, and
    cpu_time is the processor time it had used when it was last seen, at seen_at.

    It has not run since quiet_since: every look since then found the same processor
    time. It last ran some time after ran_after, which is the look before the one that
    found its processor time moved, or when it was created for a process that has not
    been seen moving. Every time here is in seconds since the epoch.
    """

    def __init__(
        self,
        pid: int,
        created: float,
        cpu_time: float,
        seen_at: float,
        ran_after: float,
        quiet_since: float,
    ):
        self.pid = pid
        self.created = created
        self.cpu_time = cpu_time
        self.seen_at = seen_at
        self.ran_after = ran_after
        self.quiet_since = quiet_since

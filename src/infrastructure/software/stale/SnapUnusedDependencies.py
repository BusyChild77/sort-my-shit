from json import loads

from src.domain.entity.StaleDependency import StaleDependency
from src.infrastructure.software.CommandRunner import CommandRunner
from src.infrastructure.software.stale.StaleDependencyCatalogInterface import StaleDependencyCatalogInterface


class SnapUnusedDependencies(StaleDependencyCatalogInterface):
    """The snaps that only exist for other snaps to use, and that none of them uses any
    more: a base no installed snap is built on, a content snap no other snap is
    connected to. snap has no autoremove; this is what one would remove.

    A snap is a dependency when it is a base, or when it shares content and has nothing
    for a person to run, services aside. An application never is, used or not: whether
    it is used is the unused software screen's question. Nor are the older revisions
    snapd keeps of every snap to roll back to, which are old versions of applications as
    much as of bases, and which snapd prunes itself.

    snapd's own API answers both questions without an administrator, through snap debug
    api. A reply snapd marks as an error raises, rather than reading as nothing unused."""

    SOURCE = "snap"
    SNAPS = "/v2/snaps"
    CONNECTIONS = "/v2/connections?select=all"
    BASES = ("base", "os")
    LEGACY_CORE = "core"

    def __init__(self, command_runner: CommandRunner):
        self.command_runner = command_runner

    def is_available(self) -> bool:
        return self.command_runner.locate("snap") is not None

    def fetch_all(self) -> list[StaleDependency]:
        snaps = self.__query(self.SNAPS)
        slots = self.__query(self.CONNECTIONS)["slots"]
        providers = {slot["snap"] for slot in slots if slot.get("interface") == "content"}
        used = self.__bases_in_use(snaps) | self.__connected(slots)

        return [
            StaleDependency(snap["name"], self.SOURCE, snap.get("version", ""), snap["name"])
            for snap in snaps
            if snap["name"] not in used and self.__is_dependency(snap, providers)
        ]

    def remove(self, dependencies: list[StaleDependency]) -> bool:
        """snap remove takes every snap in one run, behind one administrator prompt, and
        removes nothing it was not given."""
        return self.command_runner.execute(
            ["snap", "remove"] + [dependency.reference for dependency in dependencies], as_administrator=True
        )

    def __query(self, path: str):
        process = self.command_runner.read(["snap", "debug", "api", path])

        if process.returncode != 0:
            raise ValueError(process.stderr.strip() or f"snap debug api {path} failed")

        reply = loads(process.stdout)

        if not isinstance(reply, dict) or reply.get("type") != "sync":
            raise ValueError(f"snapd answered {path} with {reply.get('status') if isinstance(reply, dict) else reply}")

        return reply["result"]

    def __is_dependency(self, snap: dict, providers: set[str]) -> bool:
        if snap.get("type") in self.BASES:
            return True

        return snap.get("type") == "app" and snap["name"] in providers and all(app.get("daemon") for app in snap.get("apps", []))

    def __bases_in_use(self, snaps: list[dict]) -> set[str]:
        """A snap naming no base runs on the legacy core, which also carries snapd itself
        where the snapd snap is not installed."""
        bases = {snap.get("base") or self.LEGACY_CORE for snap in snaps if snap.get("type") not in self.BASES + ("snapd",)}

        if not any(snap.get("type") == "snapd" for snap in snaps):
            bases.add(self.LEGACY_CORE)

        return bases

    @staticmethod
    def __connected(slots: list[dict]) -> set[str]:
        return {
            slot["snap"]
            for slot in slots
            for connection in slot.get("connections", [])
            if connection.get("snap") != slot["snap"]
        }

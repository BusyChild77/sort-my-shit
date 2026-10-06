from codecs import encode
from os import environ
import ntpath
from unittest import TestCase
from unittest.mock import patch

from src.infrastructure.software.WindowsUserAssist import WindowsUserAssist
from tests.infrastructure.software.FakeRegistry import FakeRegistry


class WindowsUserAssistTest(TestCase):
    COUNT = "HKEY_CURRENT_USER\\" + WindowsUserAssist.KEY + "\\{CEBFF5CD-ACE2-4F4F-9178-9926F41749EA}\\Count"

    def setUp(self):
        self.user_assist = WindowsUserAssist()
        patch.dict(environ, {"ProgramW6432": "C:\\Program Files"}).start()
        self.addCleanup(patch.stopall)

    def test_given_a_program_started_from_a_known_folder_when_reading_last_runs_then_its_path_is_resolved(self):
        self.__given_registry({
            self.COUNT: {encode("{6D809377-6AF0-444B-8957-A3773F02200E}\\GIMP 2\\bin\\gimp.exe", "rot_13"): self.__entry(1700000000)},
        })

        runs = self.user_assist.last_runs()

        self.assertEqual(runs, {ntpath.normcase("C:\\Program Files\\GIMP 2\\bin\\gimp.exe"): 1700000000})

    def test_given_entries_never_run_or_too_short_when_reading_last_runs_then_they_are_left_out(self):
        self.__given_registry({
            self.COUNT: {
                encode("C:\\Tools\\never.exe", "rot_13"): self.__entry(None),
                encode("C:\\Tools\\short.exe", "rot_13"): b"\x00" * 16,
                encode("UEME_CTLSESSION", "rot_13"): 1,
            },
        })

        self.assertEqual(self.user_assist.last_runs(), {})

    def test_given_no_user_assist_key_when_reading_last_runs_then_nothing_is_recorded(self):
        self.__given_registry({})

        self.assertEqual(self.user_assist.last_runs(), {})

    @staticmethod
    def __given_registry(keys: dict):
        patch("src.infrastructure.software.WindowsUserAssist.winreg", FakeRegistry(keys)).start()

    @staticmethod
    def __entry(last_run: float | None) -> bytes:
        filetime = 0 if last_run is None else int((last_run + WindowsUserAssist.FILETIME_TO_UNIX_EPOCH) * 10_000_000)
        return b"\x00" * WindowsUserAssist.LAST_RUN_OFFSET + filetime.to_bytes(8, "little") + b"\x00" * 4

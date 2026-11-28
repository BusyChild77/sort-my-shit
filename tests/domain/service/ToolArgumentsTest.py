from unittest import TestCase

from src.domain.service.assist.ToolArguments import ToolArguments


class ToolArgumentsTest(TestCase):
    def test_given_a_list_of_integers_when_checking_it_then_each_comes_back_once_in_the_order_given(self):
        self.assertEqual(ToolArguments.integers({"pids": [3, 1, 3]}, "pids"), [3, 1])

    def test_given_anything_but_a_non_empty_list_of_integers_when_checking_it_then_it_is_refused(self):
        """Refused with a reason Claude can correct, before anything runs."""
        for arguments in ({}, {"pids": []}, {"pids": "1"}, {"pids": [1, "2"]}):
            with self.assertRaisesRegex(ValueError, "pids must be a non-empty list of integers"):
                ToolArguments.integers(arguments, "pids")

    def test_given_anything_but_a_non_empty_list_of_strings_when_checking_it_then_it_is_refused(self):
        for arguments in ({}, {"paths": []}, {"paths": [1]}):
            with self.assertRaisesRegex(ValueError, "paths must be a non-empty list of strings"):
                ToolArguments.strings(arguments, "paths")

    def test_given_a_list_argument_when_describing_it_then_claude_reads_one_required_non_empty_array(self):
        self.assertEqual(
            ToolArguments.list_of("ids", "integer"),
            {
                "type": "object",
                "properties": {"ids": {"type": "array", "items": {"type": "integer"}, "minItems": 1}},
                "required": ["ids"],
                "additionalProperties": False,
            },
        )

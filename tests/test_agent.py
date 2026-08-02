import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from briefbot import main

ROOT = Path(__file__).resolve().parents[1]
CALL = {"function": {"name": "get_blocked_tasks", "arguments": {}}}


class AgentTests(unittest.TestCase):
    def run_ask(self, message, workbook=None):
        output, errors = StringIO(), StringIO()
        workbook = workbook or ROOT / "data" / "project_tasks.xlsx"
        argv = ["briefbot.py", "ask", str(workbook), "What's holding up the project?"]
        with (
            patch("sys.argv", argv),
            patch("agent.chat", return_value=message) as model,
            redirect_stdout(output),
            redirect_stderr(errors),
        ):
            try:
                main()
            except SystemExit as exc:
                return exc.code, output.getvalue(), errors.getvalue()
        payload = model.call_args.args[0]
        self.assertEqual(payload["tools"][0]["function"]["name"], "get_blocked_tasks")
        self.assertEqual(payload["messages"][-1]["content"], argv[-1])
        self.assertNotIn(str(workbook), str(payload))
        return 0, output.getvalue(), errors.getvalue()

    def test_valid_tool_call_prints_workbook_results(self):
        code, output, errors = self.run_ask({"tool_calls": [CALL]})
        self.assertEqual(code, 0, errors)
        self.assertEqual(output, "WD-001 | Review homepage copy | Maya | 2026-11-30\n")

    def test_no_tool_call_does_not_read_workbook_or_print_model_claims(self):
        with patch("briefbot.load_workbook") as load:
            code, output, errors = self.run_ask({"content": "Invented task"})
        load.assert_not_called()
        self.assertEqual(code, 0, errors)
        self.assertIn("I can list blocked tasks", output)
        self.assertNotIn("Invented task", output)

    def test_unapproved_calls_are_rejected_before_reading_workbook(self):
        for calls in (
            None,
            {"function": CALL["function"]},
            [{"function": {"name": "get_blocked_tasks", "arguments": "{}"}}],
            [{"function": {"name": "delete_workbook", "arguments": {}}}],
            [{"function": {"name": "get_blocked_tasks", "arguments": {"path": "other.xlsx"}}}],
            [CALL, CALL],
        ):
            with self.subTest(calls=calls), patch("briefbot.load_workbook") as load:
                code, output, errors = self.run_ask({"tool_calls": calls})
                load.assert_not_called()
                self.assertEqual(code, 1)
                self.assertEqual(output, "")
                self.assertIn("unsupported tool call", errors)

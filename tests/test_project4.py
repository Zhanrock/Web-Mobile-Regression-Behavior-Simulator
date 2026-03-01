"""
test_project4.py - Unit tests for Web/Mobile Regression & Behavior Simulator
"""

import os
import sys
import json
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from script_generator import (
    parse_instructions, TestScript, TestAction, Framework,
    generate_selenium_script, generate_playwright_script,
    _pascal, _snake,
)
from test_runner import TestRunner, SimulatorEngine, Defect, StepResult


class TestInstructionParser(unittest.TestCase):

    def test_parse_navigate(self):
        actions = parse_instructions("Navigate to https://example.com")
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0].action_type, "navigate")
        self.assertIn("example.com", actions[0].target)

    def test_parse_click(self):
        actions = parse_instructions("Click on the #submit-btn")
        self.assertEqual(actions[0].action_type, "click")

    def test_parse_fill(self):
        actions = parse_instructions("Type 'hello@example.com' into '#email'")
        self.assertEqual(actions[0].action_type, "fill")
        self.assertEqual(actions[0].value, "hello@example.com")

    def test_parse_assert_visible(self):
        actions = parse_instructions("Assert that '.modal' is visible")
        self.assertEqual(actions[0].action_type, "assert_visible")

    def test_parse_wait(self):
        actions = parse_instructions("Wait 3 seconds")
        self.assertEqual(actions[0].action_type, "wait")
        self.assertEqual(actions[0].value, "3")

    def test_parse_screenshot(self):
        actions = parse_instructions("Take a screenshot")
        self.assertEqual(actions[0].action_type, "screenshot")

    def test_multi_line_instructions(self):
        instructions = """
Navigate to https://example.com
Fill '#email' with 'user@test.com'
Click '#login-btn'
Assert that '#dashboard' is visible
Take a screenshot
"""
        actions = parse_instructions(instructions)
        types = [a.action_type for a in actions]
        self.assertIn("navigate", types)
        self.assertIn("fill", types)
        self.assertIn("click", types)
        self.assertIn("assert_visible", types)
        self.assertIn("screenshot", types)

    def test_unknown_line_becomes_comment(self):
        actions = parse_instructions("Do something unusual with the widget")
        self.assertEqual(actions[0].action_type, "comment")

    def test_empty_input(self):
        actions = parse_instructions("")
        self.assertEqual(len(actions), 0)


class TestScriptGenerator(unittest.TestCase):

    def _make_script(self, framework=Framework.SELENIUM) -> TestScript:
        actions = parse_instructions(
            "Navigate to https://example.com\n"
            "Fill '#username' with 'admin'\n"
            "Click '#login-btn'\n"
            "Assert that '#dashboard' is visible\n"
            "Take a screenshot"
        )
        return TestScript(
            name="Login Test",
            description="Basic login flow",
            url="https://example.com",
            framework=framework,
            actions=actions,
        )

    def test_selenium_script_generated(self):
        script = self._make_script(Framework.SELENIUM)
        code = generate_selenium_script(script)
        self.assertIn("from selenium import webdriver", code)
        self.assertIn("def test_user_journey", code)
        self.assertIn("driver.get", code)

    def test_playwright_script_generated(self):
        script = self._make_script(Framework.PLAYWRIGHT)
        code = generate_playwright_script(script)
        self.assertIn("playwright", code)
        self.assertIn("async def test_", code)
        self.assertIn("page.goto", code)

    def test_pascal_helper(self):
        self.assertEqual(_pascal("login test"), "LoginTest")
        self.assertEqual(_pascal("my-feature"), "MyFeature")

    def test_snake_helper(self):
        self.assertEqual(_snake("Login Test"), "login_test")
        self.assertEqual(_snake("My Feature"), "my_feature")


class TestRunnerAndDefects(unittest.TestCase):

    def _make_valid_script(self) -> TestScript:
        actions = parse_instructions(
            "Navigate to https://example.com\n"
            "Fill '#email' with 'user@test.com'\n"
            "Click '#submit'\n"
            "Assert that '.result' is visible"
        )
        return TestScript(
            name="Valid Script",
            description="All valid actions",
            url="https://example.com",
            framework=Framework.SELENIUM,
            actions=actions,
        )

    def _make_invalid_script(self) -> TestScript:
        # Actions that will fail validation
        script = TestScript(
            name="Invalid Script",
            description="Contains invalid actions",
            url="https://example.com",
            framework=Framework.SELENIUM,
            actions=[
                TestAction(action_type="navigate", target="",
                           description="navigate without url"),
                TestAction(action_type="fill", target="#email",
                           value=None, description="fill without value"),
            ],
        )
        return script

    def test_valid_script_passes(self):
        with tempfile.TemporaryDirectory() as d:
            runner = TestRunner(engine=SimulatorEngine(), output_dir=d)
            result = runner.run(self._make_valid_script())
        self.assertTrue(result.passed)
        self.assertEqual(result.failed_steps, 0)

    def test_invalid_script_fails(self):
        with tempfile.TemporaryDirectory() as d:
            runner = TestRunner(engine=SimulatorEngine(), output_dir=d)
            result = runner.run(self._make_invalid_script())
        self.assertFalse(result.passed)
        self.assertGreater(result.failed_steps, 0)

    def test_defects_written_to_json(self):
        with tempfile.TemporaryDirectory() as d:
            runner = TestRunner(engine=SimulatorEngine(), output_dir=d)
            runner.run(self._make_invalid_script())
            files = os.listdir(d)
        self.assertTrue(any(f.endswith(".json") for f in files))

    def test_defect_jira_payload(self):
        defect = Defect(
            defect_id="DEF-0001",
            test_name="Login Test",
            step_description="Click login button",
            error_message="Element not found",
            severity="High",
        )
        payload = defect.to_jira_dict()
        self.assertIn("fields", payload)
        self.assertIn("summary", payload["fields"])
        self.assertIn("Bug", payload["fields"]["issuetype"]["name"])

    def test_step_result_tracking(self):
        with tempfile.TemporaryDirectory() as d:
            runner = TestRunner(engine=SimulatorEngine(), output_dir=d)
            result = runner.run(self._make_valid_script())
        self.assertEqual(len(result.step_results), result.total_steps)
        self.assertEqual(result.passed_steps + result.failed_steps, result.total_steps)

    def test_baseline_criteria_engine(self):
        """Engine with baseline criteria should still run without errors."""
        criteria = ["User can navigate", "Form accepts email"]
        engine = SimulatorEngine(baseline_criteria=criteria)
        actions = parse_instructions(
            "Navigate to https://example.com\nFill '#email' with 'test@test.com'"
        )
        script = TestScript("Test", "Test", "https://example.com",
                            Framework.SELENIUM, actions)
        with tempfile.TemporaryDirectory() as d:
            runner = TestRunner(engine=engine, output_dir=d)
            result = runner.run(script)
        self.assertTrue(result.passed)


if __name__ == "__main__":
    unittest.main(verbosity=2)

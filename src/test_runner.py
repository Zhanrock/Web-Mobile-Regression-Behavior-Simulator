"""
test_runner.py - Execute generated test scripts against a target URL,
                 validate results vs baseline PRD criteria, and log
                 defects in JSON format ready for Jira/Zephyr ingestion.
"""

import json
import os
import time
import traceback
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict, Any, Optional, Callable

from script_generator import TestScript, TestAction, Framework


# ---------------------------------------------------------------------------
# Defect model (Jira-ready)
# ---------------------------------------------------------------------------

@dataclass
class Defect:
    defect_id: str
    test_name: str
    step_description: str
    error_message: str
    severity: str        # Critical | High | Medium | Low
    status: str = "Open"
    environment: str = "test"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    screenshot_path: Optional[str] = None
    stack_trace: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    def to_jira_dict(self) -> Dict[str, Any]:
        """Format as a Jira issue creation payload."""
        return {
            "fields": {
                "project":     {"key": "QA"},
                "summary":     f"[AUTO] {self.test_name}: {self.step_description[:80]}",
                "description": (
                    f"*Error:* {self.error_message}\n\n"
                    f"*Test:* {self.test_name}\n"
                    f"*Step:* {self.step_description}\n"
                    f"*Created:* {self.created_at}\n"
                    f"*Stack Trace:*\n{{code}}{self.stack_trace or 'N/A'}{{code}}"
                ),
                "issuetype":   {"name": "Bug"},
                "priority":    {"name": self.severity},
                "labels":      self.tags,
            }
        }


# ---------------------------------------------------------------------------
# Step result
# ---------------------------------------------------------------------------

@dataclass
class StepResult:
    step_index: int
    action_type: str
    description: str
    passed: bool
    error: Optional[str] = None
    duration_ms: float = 0.0


@dataclass
class TestResult:
    test_name: str
    framework: str
    start_time: str = field(default_factory=lambda: datetime.now().isoformat())
    end_time: Optional[str] = None
    passed: bool = True
    step_results: List[StepResult] = field(default_factory=list)
    defects: List[Defect] = field(default_factory=list)
    total_steps: int = 0
    passed_steps: int = 0
    failed_steps: int = 0


# ---------------------------------------------------------------------------
# Simulator (dry-run engine - executes logic without a real browser)
# ---------------------------------------------------------------------------

class SimulatorEngine:
    """
    Dry-run simulator that validates test actions against baseline criteria
    WITHOUT requiring Selenium/Playwright installation.

    In a real deployment, swap this with SeleniumEngine or PlaywrightEngine.
    """

    def __init__(self, baseline_criteria: Optional[List[str]] = None):
        self.baseline_criteria = baseline_criteria or []
        self._step_results: List[StepResult] = []

    def execute_action(self, index: int, action: TestAction) -> StepResult:
        start = time.monotonic()
        passed = True
        error  = None

        # Simulate execution with basic validation rules
        try:
            if action.action_type == "navigate":
                if not action.target:
                    raise ValueError("Navigate action requires a URL target")
                # Validate URL format
                if not (action.target.startswith("http") or action.target.startswith("/")):
                    raise ValueError(f"Invalid URL: {action.target}")

            elif action.action_type == "fill":
                if not action.target:
                    raise ValueError("Fill action requires a selector target")
                if action.value is None:
                    raise ValueError("Fill action requires a value")

            elif action.action_type in ("assert_visible", "wait_for"):
                if not action.target:
                    raise ValueError(f"{action.action_type} requires a target selector")

            elif action.action_type == "wait":
                val = action.value or "1"
                if not val.isdigit():
                    raise ValueError(f"Wait duration must be numeric, got: {val}")

            # Baseline criteria cross-check
            if self.baseline_criteria:
                self._validate_against_baseline(action)

        except Exception as exc:
            passed = False
            error  = str(exc)

        duration = (time.monotonic() - start) * 1000

        result = StepResult(
            step_index=index,
            action_type=action.action_type,
            description=action.description or action.action_type,
            passed=passed,
            error=error,
            duration_ms=round(duration, 2),
        )
        self._step_results.append(result)
        return result

    def _validate_against_baseline(self, action: TestAction) -> None:
        """Check that the action aligns with at least one baseline criterion."""
        # Simple keyword matching: if any criterion keywords appear in the action
        action_text = f"{action.action_type} {action.target} {action.value or ''}".lower()
        for criterion in self.baseline_criteria:
            keywords = [w.lower() for w in criterion.split() if len(w) > 3]
            if any(kw in action_text for kw in keywords[:3]):
                return  # Matched
        # Not matched is a warning, not a failure in simulation


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------

class TestRunner:
    def __init__(
        self,
        engine: Optional[SimulatorEngine] = None,
        output_dir: str = "outputs/defects",
    ):
        self.engine = engine or SimulatorEngine()
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self._defect_counter = 0

    def run(self, script: TestScript) -> TestResult:
        result = TestResult(
            test_name=script.name,
            framework=script.framework.value,
        )
        result.total_steps = len(script.actions)

        print(f"\n[Runner] Executing: {script.name} ({script.framework.value})")
        print(f"[Runner] Steps: {result.total_steps}")
        print("-" * 50)

        for i, action in enumerate(script.actions):
            step = self.engine.execute_action(i, action)
            result.step_results.append(step)

            status = "PASS" if step.passed else "FAIL"
            print(f"  [{status}] Step {i+1}: {step.description[:60]} ({step.duration_ms:.1f}ms)")

            if step.passed:
                result.passed_steps += 1
            else:
                result.failed_steps += 1
                result.passed = False
                defect = self._create_defect(script, step)
                result.defects.append(defect)
                print(f"         Error: {step.error}")

        result.end_time = datetime.now().isoformat()

        # Write defects to JSON
        if result.defects:
            self._write_defects(script.name, result.defects)

        # Summary
        pct = round(result.passed_steps / result.total_steps * 100, 1) if result.total_steps else 0
        print(f"\n[Runner] Result: {'PASS' if result.passed else 'FAIL'}")
        print(f"[Runner] {result.passed_steps}/{result.total_steps} steps passed ({pct}%)")

        return result

    def _create_defect(self, script: TestScript, step: StepResult) -> Defect:
        self._defect_counter += 1
        severity = "High" if step.action_type in ("navigate", "assert_visible", "assert_url") \
                   else "Medium"
        return Defect(
            defect_id=f"DEF-{self._defect_counter:04d}",
            test_name=script.name,
            step_description=step.description,
            error_message=step.error or "Unknown error",
            severity=severity,
            tags=["auto-generated", script.framework.value] + script.tags,
        )

    def _write_defects(self, test_name: str, defects: List[Defect]) -> str:
        safe = test_name.lower().replace(" ", "_")
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(self.output_dir, f"defects_{safe}_{ts}.json")
        data = {
            "test_name":  test_name,
            "exported_at": datetime.now().isoformat(),
            "defects":     [asdict(d) for d in defects],
            "jira_payloads": [d.to_jira_dict() for d in defects],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"[Runner] Defects logged: {path}")
        return path

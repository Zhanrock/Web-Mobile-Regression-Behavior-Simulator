# 🌐 Web/Mobile Regression & Behavior Simulator

An automated end-to-end user journey testing framework that interprets natural language instructions to generate and execute Selenium and Playwright test scripts, validates results against baseline PRDs, and logs defects in Jira-ready JSON format.

## Overview

This tool allows QA engineers to define test scenarios in plain English. It parses those instructions, generates production-ready Python test scripts for Selenium or Playwright, executes them through a validation engine, and exports any failures as structured defects compatible with Jira and Zephyr Scale.

### Key Features

- **Natural language instruction parsing** → Selenium/Playwright Python scripts
- **Dual framework support**: Selenium (sync) and Playwright (async)
- **Baseline PRD validation** engine to cross-check actions against requirements
- **Defect lifecycle management**: failures logged as JSON with Jira API payloads
- **Simulator mode**: dry-run validation without requiring a real browser
- **Git-ready**: generated scripts follow best practices and are reviewable in PRs

## Tech Stack

| Component        | Technology                      |
|------------------|---------------------------------|
| Script Generation | Python, Regex templates        |
| Web Automation   | Selenium / Playwright           |
| Defect Management | JSON → Jira/Zephyr integration |
| Version Control  | Git-compatible output           |
| Testing          | unittest                        |

## Project Structure

```
project4/
├── src/
│   ├── script_generator.py  # NL parser + Selenium/Playwright code generator
│   ├── test_runner.py       # SimulatorEngine, defect management, Jira export
│   └── main.py              # CLI entry point
├── outputs/
│   ├── defects/             # Jira-ready defect JSON files
│   └── *.py                 # Generated test scripts
├── tests/
│   └── test_project4.py
└── requirements.txt
```

## Installation

```bash
cd project4
pip install -r requirements.txt

# For real browser execution (optional):
pip install selenium playwright
playwright install chromium
```

## Usage

```bash
# List available demo scenarios:
cd src
python main.py list

# Run a demo scenario (generates script + simulates execution):
python main.py run --demo login
python main.py run --demo checkout
python main.py run --demo mobile_responsive

# Generate a test script from inline instructions:
python main.py generate \
  --instructions "Navigate to https://myapp.com. Click '#login'. Fill '#email' with 'user@test.com'. Assert that '#dashboard' is visible." \
  --framework playwright \
  --name "Login Smoke Test"

# Run from a scenario JSON file:
python main.py run --scenario my_scenario.json
```

## Natural Language Instructions

The parser understands a wide range of natural language patterns:

| Instruction Pattern                              | Action Generated       |
|--------------------------------------------------|------------------------|
| `Navigate to https://example.com`                | `driver.get(url)`      |
| `Click '#submit-btn'`                            | `element.click()`      |
| `Fill '#email' with 'user@test.com'`             | `field.send_keys(val)` |
| `Type 'hello' into '#search'`                    | `field.send_keys(val)` |
| `Assert that '.modal' is visible`                | Visibility assertion   |
| `Assert that the URL contains '/dashboard'`      | URL assertion          |
| `Wait 3 seconds`                                 | `time.sleep(3)`        |
| `Wait for '.results' to appear`                  | Wait for element       |
| `Take a screenshot`                              | Screenshot             |
| `Select 'Option A' from '#dropdown'`             | Select by text         |
| `Submit the form`                                | Form submit            |

## Generated Script Example (Playwright)

```python
"""Auto-generated Playwright test: User Login Flow"""

import pytest
import asyncio
from playwright.async_api import async_playwright, expect

@pytest.mark.asyncio
async def test_user_login_flow():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        # Navigate to login page
        await page.goto("https://example-app.com/login")
        
        # Fill credentials
        await page.fill("#email", "testuser@example.com")
        await page.fill("#password", "SecurePass123!")
        
        # Submit and verify
        await page.click("#login-submit-btn")
        await expect(page.locator("#dashboard-welcome")).to_be_visible()
        await page.screenshot(path="screenshot_step.png")
        
        await browser.close()
```

## Defect JSON Format (Jira-Ready)

When a test step fails, the defect is logged as:
```json
{
  "defects": [{
    "defect_id": "DEF-0001",
    "test_name": "Login Flow",
    "step_description": "Assert that '#dashboard' is visible",
    "error_message": "Element not found",
    "severity": "High",
    "status": "Open",
    "created_at": "2024-01-15T10:30:00"
  }],
  "jira_payloads": [{
    "fields": {
      "project": {"key": "QA"},
      "summary": "[AUTO] Login Flow: Assert that '#dashboard' is visible",
      "issuetype": {"name": "Bug"},
      "priority": {"name": "High"}
    }
  }]
}
```

## Scenario JSON File Format

```json
{
  "name": "My Test",
  "description": "Test description",
  "url": "https://myapp.com",
  "framework": "playwright",
  "tags": ["smoke", "regression"],
  "instructions": "Navigate to https://myapp.com\nClick '#start'\nAssert that '.result' is visible",
  "baseline_criteria": [
    "User can navigate to the page",
    "Start button is clickable"
  ]
}
```

## Running Tests

```bash
python tests/test_project4.py
```

Expected: **19 tests, 0 failures**

## Real Browser Execution

After generating a script, run it with a real browser:
```bash
# Selenium
pytest outputs/user_login_flow_selenium_test.py -v

# Playwright
pytest outputs/user_login_flow_playwright_test.py -v
```

## Impact

- Ensures UI consistency across iOS and Android browsers
- Reduces manual test script writing to zero for standard flows
- Streamlines defect resolution with Jira-native export format
- Accelerates regression testing in CI/CD pipelines

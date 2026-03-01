"""
script_generator.py - Generate Selenium and Playwright test scripts from
                       natural language instructions using template-based
                       code generation. Supports both frameworks.
"""

import re
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum


class Framework(str, Enum):
    SELENIUM   = "selenium"
    PLAYWRIGHT = "playwright"


# ---------------------------------------------------------------------------
# Action model
# ---------------------------------------------------------------------------

@dataclass
class TestAction:
    """Parsed from natural language."""
    action_type: str     # navigate | click | fill | assert | wait | screenshot
    target: str          # CSS selector, URL, or text
    value: Optional[str] = None   # for fill actions
    description: str = ""


@dataclass
class TestScript:
    name: str
    description: str
    url: str
    framework: Framework
    actions: List[TestAction] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Natural language instruction parser
# ---------------------------------------------------------------------------

ACTION_PATTERNS = [
    (re.compile(r"navigate to (?P<url>https?://\S+|[^\s]+)", re.I), "navigate"),
    (re.compile(r"go to (?P<url>https?://\S+|[^\s]+)", re.I),        "navigate"),
    (re.compile(r"open (?P<url>https?://\S+)", re.I),                 "navigate"),
    (re.compile(r"click (?:on )?(?:the )?[\"']?(?P<target>[^\"']+)[\"']?", re.I), "click"),
    (re.compile(r"type [\"'](?P<value>[^\"']+)[\"'] (?:in|into) (?:the )?[\"']?(?P<target>[^\"']+)[\"']?", re.I), "fill"),
    (re.compile(r"enter [\"'](?P<value>[^\"']+)[\"'] (?:in|into) (?:the )?[\"']?(?P<target>[^\"']+)[\"']?", re.I), "fill"),
    (re.compile(r"fill [\"']?(?P<target>[^\"']+)[\"']? with [\"'](?P<value>[^\"']+)[\"']", re.I), "fill"),
    (re.compile(r"assert (?:that )?(?:the )?[\"']?(?P<target>[^\"']+)[\"']? (?:is |contains )?(?:visible|present|displayed)", re.I), "assert_visible"),
    (re.compile(r"verify (?:that )?(?:the )?[\"']?(?P<target>[^\"']+)[\"']? (?:is |contains )?(?:visible|present|displayed)", re.I), "assert_visible"),
    (re.compile(r"assert (?:that )?(?:the )?(?:url|page) (?:contains|includes) [\"']?(?P<target>[^\"']+)[\"']?", re.I), "assert_url"),
    (re.compile(r"wait (?:for )?(?P<value>\d+) seconds?", re.I), "wait"),
    (re.compile(r"wait (?:for )?(?:the )?[\"']?(?P<target>[^\"']+)[\"']? to (?:appear|load|be visible)", re.I), "wait_for"),
    (re.compile(r"take (?:a )?screenshot", re.I), "screenshot"),
    (re.compile(r"submit (?:the )?(?:form|[\"']?(?P<target>[^\"']+)[\"']?)", re.I), "submit"),
    (re.compile(r"select [\"']?(?P<value>[^\"']+)[\"']? (?:from|in) (?:the )?[\"']?(?P<target>[^\"']+)[\"']?", re.I), "select"),
]


def parse_instructions(instructions: str) -> List[TestAction]:
    """
    Parse multi-line natural language test instructions into TestAction objects.
    Each non-empty line is treated as one instruction.
    """
    actions = []
    for line in instructions.strip().splitlines():
        line = line.strip().lstrip("-•*").strip()
        if not line:
            continue
        action = _parse_single(line)
        if action:
            actions.append(action)
        else:
            # Fallback: treat unrecognised lines as comments/custom steps
            actions.append(TestAction(
                action_type="comment",
                target=line,
                description=line,
            ))
    return actions


def _parse_single(instruction: str) -> Optional[TestAction]:
    for pattern, action_type in ACTION_PATTERNS:
        m = pattern.search(instruction)
        if m:
            groups = m.groupdict()
            target = groups.get("target", groups.get("url", "")).strip()
            value  = groups.get("value", "").strip() if groups.get("value") else None
            return TestAction(
                action_type=action_type,
                target=target,
                value=value,
                description=instruction,
            )
    return None


# ---------------------------------------------------------------------------
# Code generators
# ---------------------------------------------------------------------------

def generate_selenium_script(script: TestScript) -> str:
    """Generate a Python Selenium test script."""
    lines = [
        '"""',
        f'Auto-generated Selenium test: {script.name}',
        f'Description: {script.description}',
        '"""',
        "",
        "import time",
        "import pytest",
        "from selenium import webdriver",
        "from selenium.webdriver.common.by import By",
        "from selenium.webdriver.support.ui import WebDriverWait, Select",
        "from selenium.webdriver.support import expected_conditions as EC",
        "from selenium.common.exceptions import TimeoutException, NoSuchElementException",
        "",
        "",
        f"class Test{_pascal(script.name)}:",
        f'    """Regression test: {script.description}"""',
        "",
        "    @pytest.fixture(autouse=True)",
        "    def setup(self):",
        "        options = webdriver.ChromeOptions()",
        "        options.add_argument('--headless')",
        "        options.add_argument('--no-sandbox')",
        "        options.add_argument('--disable-dev-shm-usage')",
        "        self.driver = webdriver.Chrome(options=options)",
        "        self.driver.implicitly_wait(10)",
        "        self.wait = WebDriverWait(self.driver, 15)",
        "        yield",
        "        self.driver.quit()",
        "",
        "    def test_user_journey(self):",
        f'        """Execute full user journey for {script.name}"""',
    ]

    for action in script.actions:
        lines.extend(_selenium_action(action))

    lines += ["", "", 'if __name__ == "__main__":', '    pytest.main([__file__, "-v"])']
    return "\n".join(lines)


def _selenium_action(action: TestAction) -> List[str]:
    t = action.target
    v = action.value or ""
    lines = [f"        # {action.description or action.action_type}"]

    if action.action_type == "navigate":
        lines.append(f'        self.driver.get("{t}")')
    elif action.action_type == "click":
        lines += [
            f'        elem = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "{t}")))',
            f'        elem.click()',
        ]
    elif action.action_type == "fill":
        lines += [
            f'        field = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "{t}")))',
            f'        field.clear()',
            f'        field.send_keys("{v}")',
        ]
    elif action.action_type == "assert_visible":
        lines += [
            f'        self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "{t}")))',
        ]
    elif action.action_type == "assert_url":
        lines.append(f'        assert "{t}" in self.driver.current_url')
    elif action.action_type == "wait":
        lines.append(f'        time.sleep({v or 1})')
    elif action.action_type == "wait_for":
        lines.append(
            f'        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "{t}")))'
        )
    elif action.action_type == "screenshot":
        lines.append(f'        self.driver.save_screenshot("screenshot_{t or "step"}.png")')
    elif action.action_type == "submit":
        sel = t if t else "form"
        lines.append(f'        self.driver.find_element(By.CSS_SELECTOR, "{sel}").submit()')
    elif action.action_type == "select":
        lines += [
            f'        sel = Select(self.driver.find_element(By.CSS_SELECTOR, "{t}"))',
            f'        sel.select_by_visible_text("{v}")',
        ]
    elif action.action_type == "comment":
        lines.append(f"        pass  # {t}")
    else:
        lines.append(f"        pass  # unhandled: {action.action_type}")

    return lines


def generate_playwright_script(script: TestScript) -> str:
    """Generate a Python Playwright (async) test script."""
    lines = [
        '"""',
        f'Auto-generated Playwright test: {script.name}',
        f'Description: {script.description}',
        '"""',
        "",
        "import pytest",
        "import asyncio",
        "from playwright.async_api import async_playwright, expect",
        "",
        "",
        "@pytest.mark.asyncio",
        f"async def test_{_snake(script.name)}():",
        f'    """Regression test: {script.description}"""',
        "    async with async_playwright() as p:",
        "        browser = await p.chromium.launch(headless=True)",
        "        context = await browser.new_context(",
        "            viewport={'width': 1280, 'height': 720}",
        "        )",
        "        page = await context.new_page()",
        "",
    ]

    for action in script.actions:
        lines.extend(_playwright_action(action))

    lines += [
        "",
        "        await browser.close()",
        "",
        "",
        'if __name__ == "__main__":',
        '    asyncio.run(test_{}())'.format(_snake(script.name)),
    ]
    return "\n".join(lines)


def _playwright_action(action: TestAction) -> List[str]:
    t = action.target
    v = action.value or ""
    lines = [f"        # {action.description or action.action_type}"]

    if action.action_type == "navigate":
        lines.append(f'        await page.goto("{t}")')
    elif action.action_type == "click":
        lines.append(f'        await page.click("{t}")')
    elif action.action_type == "fill":
        lines += [
            f'        await page.fill("{t}", "{v}")',
        ]
    elif action.action_type == "assert_visible":
        lines.append(f'        await expect(page.locator("{t}")).to_be_visible()')
    elif action.action_type == "assert_url":
        lines.append(f'        expect(page.url).to_contain("{t}")')
    elif action.action_type == "wait":
        ms = int(v) * 1000 if v else 1000
        lines.append(f'        await page.wait_for_timeout({ms})')
    elif action.action_type == "wait_for":
        lines.append(f'        await page.wait_for_selector("{t}")')
    elif action.action_type == "screenshot":
        lines.append(f'        await page.screenshot(path="screenshot_{t or "step"}.png")')
    elif action.action_type == "submit":
        sel = t if t else "form"
        lines.append(f'        await page.locator("{sel}").evaluate("form => form.submit()")')
    elif action.action_type == "select":
        lines.append(f'        await page.select_option("{t}", label="{v}")')
    elif action.action_type == "comment":
        lines.append(f"        pass  # {t}")
    else:
        lines.append(f"        pass  # unhandled: {action.action_type}")

    return lines


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _pascal(name: str) -> str:
    return "".join(w.capitalize() for w in re.split(r"[\s_\-]+", name))


def _snake(name: str) -> str:
    return re.sub(r"[\s\-]+", "_", name).lower()

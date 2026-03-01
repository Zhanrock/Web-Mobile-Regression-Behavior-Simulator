"""
Auto-generated Playwright test: User Login Flow
Description: End-to-end login regression test
"""

import pytest
import asyncio
from playwright.async_api import async_playwright, expect


@pytest.mark.asyncio
async def test_user_login_flow():
    """Regression test: End-to-end login regression test"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={'width': 1280, 'height': 720}
        )
        page = await context.new_page()

        # Navigate to https://example-app.com/login
        await page.goto("https://example-app.com/login")
        # Assert that '#login-form' is visible
        await expect(page.locator("#login-form")).to_be_visible()
        # Fill '#email' with 'testuser@example.com'
        await page.fill("#email", "testuser@example.com")
        # Fill '#password' with 'SecurePass123!'
        await page.fill("#password", "SecurePass123!")
        # Click '#login-submit-btn'
        await page.click("#login-submit-btn")
        # Wait for '#dashboard-welcome' to appear
        await page.wait_for_selector("#dashboard-welcome")
        # Assert that '#dashboard-welcome' is visible
        await expect(page.locator("#dashboard-welcome")).to_be_visible()
        # Take a screenshot
        await page.screenshot(path="screenshot_step.png")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(test_user_login_flow())
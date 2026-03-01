"""
Auto-generated Selenium test: Shopping Cart Checkout
Description: Regression test for checkout user journey
"""

import time
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException


class TestShoppingCartCheckout:
    """Regression test: Regression test for checkout user journey"""

    @pytest.fixture(autouse=True)
    def setup(self):
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(10)
        self.wait = WebDriverWait(self.driver, 15)
        yield
        self.driver.quit()

    def test_user_journey(self):
        """Execute full user journey for Shopping Cart Checkout"""
        # Navigate to https://example-shop.com/products
        self.driver.get("https://example-shop.com/products")
        # Click '.product-card:first-child .add-to-cart'
        elem = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".product-card:first-child .add-to-cart")))
        elem.click()
        # Assert that '.cart-count' is visible
        self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".cart-count")))
        # Navigate to https://example-shop.com/cart
        self.driver.get("https://example-shop.com/cart")
        # Assert that '.cart-items' is visible
        self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".cart-items")))
        # Click '#proceed-to-checkout'
        elem = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#proceed-to-checkout")))
        elem.click()
        # Fill '#card-number' with '4111111111111111'
        field = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#card-number")))
        field.clear()
        field.send_keys("4111111111111111")
        # Fill '#expiry' with '12/26'
        field = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#expiry")))
        field.clear()
        field.send_keys("12/26")
        # Fill '#cvv' with '123'
        field = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#cvv")))
        field.clear()
        field.send_keys("123")
        # Click '#place-order-btn'
        elem = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#place-order-btn")))
        elem.click()
        # Assert that '.order-confirmation' is visible
        self.wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".order-confirmation")))
        # Take a screenshot
        self.driver.save_screenshot("screenshot_step.png")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
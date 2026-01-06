"""
Selenium-based scraper utilities for handling JavaScript-heavy websites
"""
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import time
from typing import Optional

class SeleniumScraper:
    """Helper class for Selenium-based scraping"""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver: Optional[webdriver.Chrome] = None

    def init_driver(self):
        """Initialize Chrome driver with appropriate options"""
        if self.driver:
            return self.driver

        chrome_options = Options()

        if self.headless:
            chrome_options.add_argument('--headless=new')

        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            # Hide webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            return self.driver
        except Exception as e:
            print(f"Failed to initialize Chrome driver: {e}")
            print("Note: Selenium requires Chrome/Chromium to be installed.")
            return None

    def get_page(self, url: str, wait_seconds: int = 5) -> Optional[str]:
        """Load a page and return its HTML"""
        if not self.driver:
            if not self.init_driver():
                return None

        try:
            self.driver.get(url)
            time.sleep(wait_seconds)  # Wait for JavaScript to load
            return self.driver.page_source
        except Exception as e:
            print(f"Error loading page {url}: {e}")
            return None

    def wait_for_element(self, by: By, value: str, timeout: int = 10):
        """Wait for an element to be present"""
        if not self.driver:
            return None

        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return element
        except Exception:
            return None

    def scroll_to_bottom(self, pause_time: float = 2.0):
        """Scroll to bottom of page to load dynamic content"""
        if not self.driver:
            return

        last_height = self.driver.execute_script("return document.body.scrollHeight")

        while True:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(pause_time)
            new_height = self.driver.execute_script("return document.body.scrollHeight")

            if new_height == last_height:
                break
            last_height = new_height

    def close(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def __enter__(self):
        """Context manager entry"""
        self.init_driver()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()

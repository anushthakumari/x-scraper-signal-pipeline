# built-in packages
import os

# installed packages
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

# self written packages
from logger import get_logger


logger = get_logger(__name__)


class SeleniumChromeSession:
    def __init__(
        self,
        user_data_dir: str,
        user_profile: str,
        chrome_driver_path: str,
        extra_args: list = None,
    ):
        self.user_data_dir = user_data_dir
        self.user_profile = user_profile
        self.chrome_driver_path = chrome_driver_path
        self.extra_args = extra_args or []

        self.driver = None
        self.service = None

        logger.info("Initializing SeleniumChromeSession")

        self._validate_parameters()

    def _validate_parameters(self):
        """validator to validate"""
        if not os.path.exists(self.user_data_dir):
            logger.error("Invalid user_data_dir: %s", self.user_data_dir)
            raise ValueError(f"User data directory does not exist: {self.user_data_dir}")

        if not isinstance(self.user_profile, str) or not self.user_profile.strip():
            logger.error("Invalid user_profile: must be a non-empty string")
            raise ValueError("Profile directory name must be a non-empty string")

        if not os.path.exists(self.chrome_driver_path):
            logger.error("Invalid ChromeDriver path: %s", self.chrome_driver_path)
            raise ValueError(f"ChromeDriver not found at: {self.chrome_driver_path}")

        if not isinstance(self.extra_args, list):
            logger.error("extra_args must be a list, got: %s", type(self.extra_args))
            raise TypeError("extra_args must be a list of strings")

        logger.info("Parameter validation successful")

    def initialize(self):
        """Initialize Chrome session"""
        logger.info("Starting Chrome session...")

        chrome_options = Options()
        chrome_options.add_argument(f"--user-data-dir={self.user_data_dir}")
        chrome_options.add_argument(f"--profile-directory={self.user_profile}")

        for arg in self.extra_args:
            chrome_options.add_argument(arg)

        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        try:
            self.service = Service(self.chrome_driver_path)
            self.driver = webdriver.Chrome(service=self.service, options=chrome_options)
            logger.info("Chrome session started successfully")
            return self.driver
        except Exception:
            logger.exception("Failed to initialize Chrome session")
            raise

    def quit(self):
        """close session"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Chrome session closed successfully")
            except Exception as e:
                logger.warning("Error quitting driver: %s", e)
            finally:
                self.driver = None
                self.service = None

    def __del__(self):
        """handle cleanup"""
        if self.driver:
            logger.warning("Driver was not closed explicitly. Cleaning up now...")
            self.quit()

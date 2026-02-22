import time
import random
import re
import os
import json
from typing import List
from datetime import datetime, timedelta, timezone
import pandas as pd

from concurrent.futures import ThreadPoolExecutor
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import NoSuchElementException, WebDriverException

from logger import get_logger
from libs.selenium_chrome_session import SeleniumChromeSession
from libs.models import Tweet

logger = get_logger(__name__)

class TwitterScraper:
    def __init__(self, session: SeleniumChromeSession):
        if not isinstance(session, SeleniumChromeSession):
            logger.error("TwitterScraper requires a SeleniumChromeSession instance")
            raise TypeError("session must be an instance of SeleniumChromeSession")

        if not session.driver:
            logger.error("SeleniumChromeSession is not initialized")
            raise ValueError("SeleniumChromeSession driver is not initialized. Call initialize().")

        self.session = session
        self.driver = session.driver
        logger.info("TwitterScraper initialized with a valid SeleniumChromeSession")

    def _extract_metric(self, tweet, testid: str) -> int:
        try:
            el = tweet.find_element(By.XPATH, f'.//*[@data-testid="{testid}"]')
            text = el.text.strip()
            
            #check in aria-label
            if not text:
                aria_label = el.get_attribute("aria-label") or ""
                match = re.search(r'(\d+[\d,]*)', aria_label)
                text = match.group(1) if match else "0"
            
            return int(text.replace(",", "")) if text else 0
        
        except NoSuchElementException:
            return 0

    def _extract_views(self, tweet) -> int:
        try:
            el = tweet.find_element(By.XPATH, './/a[contains(@aria-label, "views")]')
            aria_label = el.get_attribute("aria-label")
            match = re.search(r'(\d+[\d,]*)\s+views', aria_label)
            return int(match.group(1).replace(",", "")) if match else 0
        except NoSuchElementException:
            return 0
        
    def _extract_username(self, tweet) -> str|None:
        user = None
        try:
            user_container = tweet.find_element(By.XPATH, './/div[@data-testid="User-Name"]')
            # Username handle
            user = user_container.find_element(By.XPATH, './/span[contains(text(), "@")]').text

        except Exception as e:
            user = None
        
        return user
    

    def _extract_tweet(self, tweet) -> str | None:
            text = None
            try:
                text = tweet.find_element(By.XPATH, './/div[@data-testid="tweetText"]').text
            except NoSuchElementException:
                text = ""

            return text

    def _extract_hashtags(self, tweet) -> list:
        hashtags = []
        try:
            tweet_text_el = tweet.find_element(By.XPATH, './/div[@data-testid="tweetText"]')
            hashtag_elements = tweet_text_el.find_elements(By.XPATH, ".//a[contains(@href,'/hashtag/')]")
            hashtags = [h.text.strip() for h in hashtag_elements]
        except NoSuchElementException:
            pass
        return hashtags


    def _extract_mentions(self, tweet) -> list:
        mentions = []
        try:
            tweet_text_el = tweet.find_element(By.XPATH, './/div[@data-testid="tweetText"]')
            mention_elements = tweet_text_el.find_elements(By.XPATH, ".//a[starts-with(text(), '@')]")
            mentions = [m.text.strip() for m in mention_elements]
        except NoSuchElementException:
            pass
        return mentions

    def _extract_tweet_timestamp(self, tweet) -> str | None:
        timestamp = None
        try:
            time_element = tweet.find_element(By.TAG_NAME, 'time')
            if time_element and time_element.get_attribute('datetime'):
                timestamp = time_element.get_attribute('datetime')
        except NoSuchElementException:
            timestamp = None

        return timestamp
    
    def _extract_tweet_id(self, tweet) -> str | None:
        try:
            time_element = tweet.find_element(By.XPATH, './/time')
            parent_anchor = time_element.find_element(By.XPATH, './ancestor::a[@href]')
            href = parent_anchor.get_attribute('href')
            match = re.search(r'/status/(\d+)', href)
            if match:
                return match.group(1)
        except NoSuchElementException:
            return None

    def _scrape_single_hashtag(self, hashtag: str, limit: int = 20):
        """Scrape a single hashtag (last 24 hours, up to limit)"""
        url = f"https://x.com/hashtag/{hashtag}?f=live"
        try:
            self.driver.get(url)
        except WebDriverException as e:
            logger.error("Failed to load URL for #%s: %s", hashtag, e)
            return []

        time.sleep(random.uniform(3, 6))  # randomized initial wait

        tweets_data = []
        last_height = self.driver.execute_script("return document.body.scrollHeight")

        # Make cutoff_time timezone-aware in UTC
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)

        while len(tweets_data) < limit:
            tweet_elements = self.driver.find_elements(By.XPATH, '//article[@data-testid="tweet"]')

            for tweet in tweet_elements:
                tweet_id = self._extract_tweet_id(tweet)
                text = self._extract_tweet(tweet)
                user = self._extract_username(tweet)
                mentions = self._extract_mentions(tweet)
                hashtags_list = self._extract_hashtags(tweet)
                tweet_timestamp = self._extract_tweet_timestamp(tweet)

                # Convert timestamp to datetime (UTC-aware)
                tweet_dt = pd.to_datetime(tweet_timestamp, utc=True, errors="coerce")
                if pd.isna(tweet_dt):
                    continue

                # Stop if tweet is older than 24 hours
                if tweet_dt < cutoff_time:
                    logger.info("Tweet older than 24 hours, skipping.")
                    continue

                replies = self._extract_metric(tweet, "reply")
                retweets = self._extract_metric(tweet, "retweet")
                likes = self._extract_metric(tweet, "like")
                views = self._extract_views(tweet)

                try:
                    tweet_model = Tweet(
                        id=tweet_id, hashtag=hashtag,
                        user=user, text=text, timestamp=tweet_timestamp,
                        replies=replies, retweets=retweets, likes=likes, views=views,
                        mentions=mentions, hashtags=hashtags_list
                    )
                except Exception as e:
                    logger.warning("Failed to validate tweet: %s", e)
                    continue

                if tweet_model not in tweets_data:
                    tweets_data.append(tweet_model)

                if len(tweets_data) >= limit:
                    break

            # Scroll
            body = self.driver.find_element(By.TAG_NAME, "body")
            for _ in range(random.randint(1, 3)):
                body.send_keys(Keys.END)
                time.sleep(random.uniform(0.5, 1.5))

            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                logger.info("No more tweets loaded for #%s, stopping early at %d tweets", hashtag, len(tweets_data))
                break
            last_height = new_height

        logger.info("Scraped %d tweets for #%s (last 24 hours)", len(tweets_data), hashtag)
        return tweets_data

    def scrape_hashtags(self, hashtags: list, limit_per_hashtag: int = 20) -> list:
        if not isinstance(hashtags, list) or not all(isinstance(tag, str) for tag in hashtags):
            logger.error("hashtags must be a list of strings")
            raise TypeError("hashtags must be a list of strings")

        all_tweets = []

        for hashtag in hashtags:
            try:
                tweets = self._scrape_single_hashtag(hashtag, limit_per_hashtag)
                # Random sleep to mimic human browsing
                time.sleep(random.uniform(5, 10))
                all_tweets.extend(tweets)
                logger.info("Completed scraping #%s (%d tweets)", hashtag, len(tweets))
            except Exception as e:
                logger.error("Error scraping #%s: %s", hashtag, e)

        return all_tweets

    def save_raw_json(self, tweets: List[Tweet], data_dir_path="data"):

        os.makedirs(data_dir_path, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        newfilepath = f"raw_scraped_tweets_{timestamp}_.json"

        tweets_data = [tweet.dict() for tweet in tweets] 

        with open(os.path.join(data_dir_path, newfilepath), 'w', encoding='utf-8') as f:
            json.dump(tweets_data, f, ensure_ascii=False, indent=2)

        logger.info(f"Saved {len(tweets)} tweets to {newfilepath}")

        

        

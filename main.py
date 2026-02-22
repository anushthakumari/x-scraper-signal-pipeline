from datetime import datetime

from libs.selenium_chrome_session import SeleniumChromeSession
from libs.twitter_scraper import TwitterScraper
from libs.twitter_parquet import TwitterParquet
from libs.twitter_signal_processor import TwitterSignalProcessor
from config import Config

config = Config()

def main():

    selenium_chrome = SeleniumChromeSession(
        config.user_data_dir,
        config.user_profile,
        config.chrome_driver_path,
        config.chrome_arguments
    )

    selenium_chrome.initialize()

    twitter_scraper = TwitterScraper(selenium_chrome)
    twitter_parquet = TwitterParquet(config.parquest_data_dir_path)

    tweets_arr = twitter_scraper.scrape_hashtags(hashtags=config.hashtags, limit_per_hashtag=config.tweet_limit_per_hashtag)

    #close selenium after use
    selenium_chrome.quit()

    twitter_scraper.save_raw_json(tweets_arr, config.json_data_folder_path)
    twitter_parquet.add_tweets(tweets_arr)

    processor = TwitterSignalProcessor(config.feature_data_dir_path)
    feature_df = processor.extract_features(tweets_arr)
    signals_df = processor.generate_signals(feature_df)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    processor.save_features(signals_df, timestamp)

    processor.visualize_signals(signals_df)



if __name__ == "__main__":
    main()




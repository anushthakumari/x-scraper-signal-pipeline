import pandas as pd
from pathlib import Path
from typing import List

from libs.models import Tweet
from logger import get_logger


logger = get_logger(__name__)


class TwitterParquet:
    def __init__(self, parquet_dir: str, partition_by: str = "hashtag"):
        """
        parquet_dir : directory where Parquet files are stored
        partition_by : 'hashtag' or 'date' for partitioning
        """
        self.parquet_dir = Path(parquet_dir)
        self.parquet_dir.mkdir(parents=True, exist_ok=True)
        self.partition_by = partition_by

        logger.info(f"TwitterParquet initialized with {self.parquet_dir} and partioned by {self.partition_by}")

    def _get_parquet_path(self, tweet: Tweet) -> Path:
        """Returns Parquet file path based on partition"""
        partition_value = getattr(tweet, self.partition_by)
        return self.parquet_dir / f"{partition_value}.parquet"

    def add_tweet(self, tweet: Tweet):
        """Add a single tweet, avoiding duplicates"""
        path = self._get_parquet_path(tweet)

        new_df = pd.DataFrame([tweet.dict()])

        if path.exists():
            df = pd.read_parquet(path)
            df = pd.concat([df, new_df], ignore_index=True)
            df.drop_duplicates(subset=['id'], inplace=True)
        else:
            df = new_df

        df.to_parquet(path, index=False)

    def add_tweets(self, tweets: List[Tweet]):
        """Add multiple tweets"""
        # Group tweets by partition to reduce file reads/writes

        logger.info("adding tweets to parquet.")

        partition_map = {}
        for tweet in tweets:
            partition_value = getattr(tweet, self.partition_by)
            partition_map.setdefault(partition_value, []).append(tweet)

        for partition_value, tweet_list in partition_map.items():
            path = self.parquet_dir / f"{partition_value}.parquet"
            new_df = pd.DataFrame([t.dict() for t in tweet_list])

            if path.exists():
                df = pd.read_parquet(path)
                df = pd.concat([df, new_df], ignore_index=True)
                df.drop_duplicates(subset=['id'], inplace=True)
            else:
                df = new_df

            df.to_parquet(path, index=False)
        
        logger.info("tweets saved to parquet.")

    def read_partition(self, partition_value: str) -> pd.DataFrame:
        path = self.parquet_dir / f"{partition_value}.parquet"
        if path.exists():
            return pd.read_parquet(path)
        return pd.DataFrame()

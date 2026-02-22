import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from textblob import TextBlob
from typing import List
import datashader as ds
import datashader.transfer_functions as tf
import pandas as pd
import matplotlib.pyplot as plt

from logger import get_logger
from libs.models import Tweet

logger = get_logger(__name__)


class TwitterSignalProcessor:

    def __init__(self, feature_data_dir: str):
        self.feature_data_dir = feature_data_dir
        self.vectorizer = TfidfVectorizer(max_features=5000)

    def _sentiment_score(self, text: str) -> float:
        if not text:
            return 0.0
        analysis = TextBlob(text)
        return analysis.sentiment.polarity

    def extract_features(self, tweets: List[Tweet]) -> pd.DataFrame:
        """
        Convert raw tweets into structured features.
        """
        if not tweets:
            logger.warning("No tweets provided for feature extraction.")
            return pd.DataFrame()

        df = pd.DataFrame([t.dict() for t in tweets])

        # Sentiment score
        df["sentiment"] = df["text"].apply(self._sentiment_score)

        # Engagement metrics normalization
        df["engagement"] = (
            df["likes"] * 0.5 + df["retweets"] * 0.3 + df["replies"] * 0.2
        )

        # TF-IDF representation
        try:
            tfidf_matrix = self.vectorizer.fit_transform(df["text"])
            tfidf_df = pd.DataFrame(
                tfidf_matrix.toarray(),
                columns=self.vectorizer.get_feature_names_out()
            )
            df = pd.concat([df, tfidf_df], axis=1)
        except Exception as e:
            logger.error(f"TF-IDF failed: {e}")

        return df

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df

        # sentiment * engagement
        df["signal_strength"] = df["sentiment"] * np.log1p(df["engagement"])
        df["signal_confidence"] = df["signal_strength"].rolling(window=10, min_periods=1).std()

        return df

    def visualize_signals(self, df, plot_width=800, plot_height=400, rolling_window=5):
        
        if df.empty or "signal_strength" not in df.columns:
            raise ValueError("Run generate_signals() first before visualization")

        # Convert timestamps to datetime (UTC)
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
        df = df.dropna(subset=["timestamp"])
        if df.empty:
            print("No valid timestamps to plot.")
            return

        # Sort by time
        df = df.sort_values("timestamp")

        # Smooth signal
        df["signal_smooth"] = df["signal_strength"].rolling(rolling_window, min_periods=1).mean()

        # Convert timestamps to numeric (ns) for datashader
        df["timestamp_ns"] = df["timestamp"].view("int64")

        # Handle single-timestamp case
        min_ts = df["timestamp_ns"].min()
        max_ts = df["timestamp_ns"].max()
        if min_ts == max_ts:
            min_ts -= 1_000_000_000
            max_ts += 1_000_000_000

        # Handle case where all signal_strengths are the same
        min_signal = df["signal_smooth"].min()
        max_signal = df["signal_smooth"].max()
        if min_signal == max_signal:
            min_signal -= 1e-3
            max_signal += 1e-3

        # Create datashader canvas
        cvs = ds.Canvas(
            plot_width=plot_width,
            plot_height=plot_height,
            x_range=(min_ts, max_ts),
            y_range=(min_signal, max_signal)
        )

        # Aggregate and shade
        agg = cvs.line(df, x="timestamp_ns", y="signal_smooth", agg=ds.mean("signal_smooth"))
        img = tf.shade(agg, cmap=["red", "green"], how="linear")

        # Display using matplotlib
        plt.figure(figsize=(12, 6))
        plt.imshow(img.to_pil(), aspect="auto")

        # Axis labels and title
        plt.xlabel("Time (UTC)")
        plt.ylabel("Signal Strength")
        plt.title("Twitter Signal Strength Over Last 24 Hours (Smoothed)")

        # Format x-axis to readable time
        plt.xticks(
            [0, plot_width//2, plot_width-1],
            [
                df["timestamp"].min().strftime("%H:%M"),
                df["timestamp"].median().strftime("%H:%M"),
                df["timestamp"].max().strftime("%H:%M")
            ]
        )

        # Format y-axis
        plt.yticks(
            [0, plot_height//2, plot_height-1],
            [round(min_signal, 3), round(df["signal_smooth"].median(), 3), round(max_signal, 3)]
        )

        plt.axis("on")
        plt.grid(True, linestyle="--", alpha=0.3)
        plt.show()


    def save_features(self, df: pd.DataFrame, timestamp: str):
        if df.empty:
            logger.warning("No features to save.")
            return

        filepath = f"{self.feature_data_dir}/features_{timestamp}.parquet"
        df.to_parquet(filepath, index=False)
        logger.info(f"Features saved to {filepath}")

# Twitter Hashtag Scraper & Analyzer

## Project Overview

This project provides a scalable pipeline to scrape tweets based on given hashtags, process and analyze them, and store the results efficiently for further exploration. The system is designed with modularity and scalability in mind, making it suitable for research, trading insights, and large-scale social media analysis.

The workflow is as follows:

1. Scrape tweets for specified hashtags using a session-based browser (with logged-in Twitter credentials).
2. Store raw scraped tweets as JSON files.
3. Convert and partition the data into Parquet format for efficient querying and analysis.
4. Process tweets using the **TwitterSignalProcessor**, which applies text analysis techniques to extract signals.
5. Analyze and visualize the data, leveraging libraries like Datashader to handle large datasets.

## Setup Instructions

### 1. Prerequisites

- Python 3.9+
- Google Chrome installed
- ChromeDriver installed and its path specified in `config.json`

### 2. Environment Setup

This project uses [uv](https://github.com/astral-sh/uv) for managing the environment and dependencies.

```bash
uv sync # install dependencies
```

### 3. Configuration

Update the `config.json` file with your local settings:

```json
{
	"user_data_dir": "C:\\Users\\<your-username>\\AppData\\Local\\Google\\Chrome\\User Data",
	"user_profile": "Default",
	"chrome_driver_path": "C:\\chromedriver-win64\\chromedriver.exe",
	"chrome_arguments": ["--start-maximized", "--no-sandbox"],
	"hashtags": ["sensex", "nifty50", "intraday", "banknifty"],
	"tweet_limit_per_hashtag": 10,
	"data_dir_path": "data",
	"json_data_dir_name": "jsons",
	"parquest_data_dir_name": "parquets",
	"feature_data_dir_name": "features"
}
```

**Important:**

- A **session-based browser** is required. Ensure you are logged into Twitter in the specified Chrome profile (`user_data_dir` and `user_profile`). This avoids repeated login prompts and ensures tweets are accessible.

### 4. Running the Scraper

```bash
uv run main.py
```

Processed outputs will be available in the `features` directory.

## Sample Output Data

- **Raw JSONs:** Individual tweet data stored per hashtag.
- **Parquet files:** Partitioned by hashtag and date for efficient querying.
- **Features:** Extracted metrics such as sentiment, keyword frequency, and engagement indicators.

## Technical Documentation

### TwitterSignalProcessor

The `TwitterSignalProcessor` is responsible for transforming raw tweet data into meaningful signals. It includes:

- **Text Cleaning & Normalization:** Removing URLs, mentions, and non-alphanumeric characters.
- **Sentiment Analysis:** Applying machine learning or lexicon-based models to determine polarity.
- **Keyword & Topic Extraction:** Identifying frequently used financial terms and patterns.
- **Feature Engineering:** Building numerical signals such as sentiment scores, retweet/like ratios, and hashtag frequencies.

This design enables easy extension for domain-specific financial analysis.

### Avoiding Data Duplication

To prevent duplicate tweets from being stored or processed:

- Each tweet is uniquely identified using its **tweet ID** provided by Twitter.
- Before saving, the system checks for existing tweet IDs in both the JSON and Parquet storage layers.
- When converting to Parquet, **deduplication operations** are applied to ensure each tweet only exists once across partitions.
- Partitioning by hashtag and date ensures that overlapping scrapes do not reprocess or duplicate existing records.

This approach ensures consistent, clean data without redundant storage, even if the scraper is run multiple times.

### Scalability with Parquet Partitioning

Tweets are stored in Parquet format with partitioning by both hashtag and date. This enables:

- Efficient querying for specific time ranges or hashtags.
- Faster read times compared to raw JSON.
- Compatibility with big data frameworks such as Spark or Dask.
- Natural deduplication boundaries, since new data only needs to be compared within relevant partitions.

### Handling Large Datasets

We use **Datashader** to visualize and analyze millions of points without performance bottlenecks. Instead of rendering all data points directly, Datashader aggregates them into meaningful visual representations.

This combination of **Parquet partitioning**, **deduplication strategies**, and **Datashader visualization** ensures the pipeline can scale to millions of tweets without degradation in performance.

## Analysis & Visualization Results

Sample results may include:

- Sentiment trend over time for specific hashtags.
- Volume analysis showing tweet frequency by hour/day.
- Keyword heatmaps visualized with Datashader.

These outputs provide insights into financial market discussions on Twitter and can serve as signals for further modeling or trading strategies.

![Tweet Analysis Graph](images/graph.png)

---

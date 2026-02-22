from pydantic import BaseModel, Field
from typing import Optional, List


class Tweet(BaseModel):
    id: int = Field(..., description="Unique tweet id")
    hashtag: str = Field(..., description="Twitter hashtag scraped for.")
    user: str = Field(..., description="Twitter user handle")
    text: str = Field(..., description="Tweet text content")
    timestamp: str = Field(..., description="ISO timestamp of the tweet")
    replies: int = Field(0, description="Number of replies")
    retweets: int = Field(0, description="Number of retweets")
    likes: int = Field(0, description="Number of likes")
    views: int = Field(0, description="Number of views")
    mentions: List[str] = Field([], description="Array of strings containing mentions of tweet")
    hashtags: List[str] = Field([], description="Array of strings containing hashtags of tweet")

import json
import os
from typing import List

class Config:

    user_data_dir: str
    user_profile: str
    chrome_driver_path: str
    chrome_arguments: List[str]
    hashtags = List[str]
    tweet_limit_per_hashtag: int
    default_tweet_limit = 1

    data_folder_path: str
    json_data_folder_path: str
    parquest_data_dir_path: str
    feature_data_dir_path:str

    json_data_dir_name: str
    parquest_data_dir_name: str
    feature_data_dir_name: str

    def __init__(self):
        
        with open("./config.json") as f:
            d = json.loads(f.read())

            # prepare configurations
            self.user_data_dir = d.get("user_data_dir")
            self.user_profile = d.get("user_profile")
            self.chrome_driver_path = d.get("chrome_driver_path")
            self.chrome_arguments = d.get("chrome_arguments", [])            
            self.hashtags = d.get("hashtags", [])   

            if not d.get("tweet_limit_per_hashtag"):
                print("tweet_limit_per_hashtag is not defined. falling to default "+ self.default_tweet_limit)

            self.tweet_limit_per_hashtag = d.get("tweet_limit_per_hashtag", self.default_tweet_limit)         

            # validate confiurations
            if not self.user_data_dir:
                raise Exception("Chrome User data directoy path is required.")
            
            if not self.user_profile:
                raise Exception("Chrome Profile name is required.")
            
            assert os.path.exists(self.chrome_driver_path), "Could not find given chromedriver"
            assert os.path.exists(self.user_data_dir), "Could not find given user data directory"

            assert isinstance(self.chrome_arguments, list) and all(isinstance(arg, str) for arg in self.chrome_arguments), \
    "chrome_arguments must be a list of strings containing chrome driver arguments"
            
            assert isinstance(self.hashtags, list) and all(isinstance(tag, str) for tag in self.hashtags), \
    "hashtags must be a list of strings containing x hashtags"
            
            # handle folders
            self.data_folder_path = os.path.join(d.get("data_dir_path", "data"))
            os.makedirs(self.data_folder_path, exist_ok=True)

            self.json_data_dir_name =  d.get("json_data_dir_name", "jsons")
            self.parquest_data_dir_name = d.get("parquest_data_dir_name", "parquets")
            self.feature_data_dir_name = d.get("feature_data_dir_name", "features")

            self.json_data_folder_path = os.path.join(self.data_folder_path, self.json_data_dir_name)
            os.makedirs(self.json_data_folder_path, exist_ok=True)

            self.parquest_data_dir_path = os.path.join(self.data_folder_path, self.parquest_data_dir_name)
            os.makedirs(self.parquest_data_dir_path, exist_ok=True)

            self.feature_data_dir_path = os.path.join(self.data_folder_path, self.feature_data_dir_name)
            os.makedirs(self.feature_data_dir_path, exist_ok=True)
                



    


# config.py
from datetime import timedelta, UTC

class BaseConfig:
    """基础配置"""
    CLIENT_ID = "TcFtFspaVVXs9NHgfnonnw"
    CLIENT_SECRET = "_6bZ4p6G4rRWkB_n7VssmYRQdN6KyQ"
    TIME_WINDOW = timedelta(days=90)
    SEARCH_QUERY = "COVID19 OR Coronavirus OR Pandemic OR Vaccination OR Quarantine"

class ProdConfig(BaseConfig):
    """生产环境配置"""
    USER_AGENT = "macos:python:covid_post_crawler:v1.0 (by /u/XXXuan_)"
    SAFE_INTERVAL = 2.5
    MAX_RETRIES = 5
    SUBREDDITS = ['sydney', 'melbourne', 'brisbane', 'perth', 'adelaide', 'canberra']
    LIMIT = 100
    BACKUP_INTERVAL = 500

class TestConfig(BaseConfig):
    """测试环境配置"""
    USER_AGENT = "macos:python:covid_crawler_TEST:v1.0 (by /u/XXXuan_)"
    SAFE_INTERVAL = 5
    MAX_RETRIES = 2
    SUBREDDITS = ['melbourne', 'sydney']
    LIMIT = 5
    MAX_ITEMS = 50
    TIME_WINDOW = timedelta(days=14)
    SEARCH_QUERY = "COVID19 OR Coronavirus"
    DEBUG = True
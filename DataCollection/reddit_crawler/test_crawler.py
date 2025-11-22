# test_crawler.py
from datetime import timedelta, UTC, datetime
from config import TestConfig
from reddit_crawler import RedditCrawler
import json

class TestCrawler(RedditCrawler):
    def __init__(self):
        config = TestConfig()
        config.TIME_WINDOW = timedelta(days=14)
        super().__init__(config, self.debug_log)
    
    def debug_log(self, message):
        """测试环境专用日志"""
        if TestConfig.DEBUG:
            timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
            print(f"[TEST][{timestamp}] {message}")

    def run(self):
        posts_data = super().run()
        
        print("\n===== 测试结果摘要 =====")
        self.validate_data(posts_data)
        
        if posts_data:
            print("\n示例数据:")
            print(json.dumps(posts_data[:2], indent=2, ensure_ascii=False))
        else:
            print("未采集到有效数据")

if __name__ == "__main__":
    crawler = TestCrawler()
    crawler.run()
    print("测试运行完成")
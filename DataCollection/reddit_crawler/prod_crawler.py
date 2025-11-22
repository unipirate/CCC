# prod_crawler.py
from config import ProdConfig
from reddit_crawler import RedditCrawler

class ProdCrawler(RedditCrawler):
    def __init__(self):
        super().__init__(ProdConfig())

    def debug_log(self, message):
        """生产环境日志简化"""
        print(f"[PROD] {message}")

if __name__ == "__main__":
    crawler = ProdCrawler()
    crawler.run()
    print("生产采集完成")
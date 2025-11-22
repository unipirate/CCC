# prod_crawler.py
import logging,os,json,subprocess
from datetime import datetime, UTC
from config import ProdConfig
from reddit_crawler import RedditCrawler

class ProdCrawler(RedditCrawler):
    def __init__(self):
        # 使用生产环境配置初始化父类
        super().__init__(ProdConfig())
        # 初始化生产环境日志
        logging.basicConfig(
            level=logging.INFO,
            format="[%(asctime)s] [PROD] %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%SZ"
        )

    def debug_log(self, message):
        """生产环境日志增强版"""
        logging.info(message)

def main(context=None):
    """Fission函数入口点"""
    try:
        crawler = ProdCrawler()
        result = crawler.run()
        return {
            "status": "success",
            "data_count": len(result),
            "timestamp": datetime.now(UTC).isoformat()
        }
    except Exception as e:
        logging.error(f"执行失败: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat()
        }

if __name__ == "__main__":
    # 本地执行模式
    print("启动生产环境爬虫...")
    result = main()
    print(f"执行完成，状态: {result['status']}")
    print(f"采集数据量: {result.get('data_count', 0)}")
    router = os.environ.get("FISSION_ROUTER_URL", "http://router.fission.svc.cluster.local:80")
    payload = {
        "job": "crawler-done",
        "timestamp": datetime.utcnow().isoformat()
    }
    subprocess.run([
        "curl", "-X", "POST",
        f"{router}/reddit-sent",
        "-H", "Content-Type: application/json",
        "-d", json.dumps(payload)
    ], check=True)
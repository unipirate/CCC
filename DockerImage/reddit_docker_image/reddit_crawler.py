# reddit_crawler.py
import json
import time
from datetime import datetime, UTC
import praw
import logging
from utils import safe_request, generate_time_windows, default_debug_log
from elasticsearch import Elasticsearch
from elasticsearch.exceptions import BadRequestError
from elasticsearch import helpers


class RedditCrawler:
    def __init__(self, config, debug_log=None):
        self.config = config
        self.debug_log = debug_log or default_debug_log
        self.reddit = praw.Reddit(
            client_id=config.CLIENT_ID,
            client_secret=config.CLIENT_SECRET,
            user_agent=config.USER_AGENT
        )

        # 初始化 Elasticsearch 连接
        self.es = Elasticsearch(
            "https://elasticsearch-master.group13.svc.cluster.local:9200",
            basic_auth=("elastic", "findthepassword"),
            verify_certs=False,
            headers={
                "Accept": "application/vnd.elasticsearch+json; compatible-with=8",
                "Content-Type": "application/vnd.elasticsearch+json; compatible-with=8"
            }
        )

        # 创建 Reddit 索引
        self.INDEX_NAME = "reddit_covid_posts_check"
        self._create_es_index()

        # 装饰器配置
        self.fetch_posts = safe_request(
            safe_interval=config.SAFE_INTERVAL,
            max_retries=config.MAX_RETRIES,
            debug_log=self.debug_log if getattr(config, 'DEBUG', False) else None
        )(self._fetch_posts)

    def _create_es_index(self):
        """创建 ES 索引（如果不存在）"""
        try:
            if not self.es.indices.exists(index=self.INDEX_NAME):
                self.es.indices.create(
                    index=self.INDEX_NAME,
                    body={
                        "mappings": {
                            "properties": {
                                "content": {"type": "text"},
                                "time": {"type": "date"}
                            }
                        }
                    }
                )
                self.debug_log(f"Created ES index: {self.INDEX_NAME}")
        except BadRequestError as e:
            logging.error(f"ES index creation failed: {e.info}")
            raise

    def _fetch_posts(self, subreddit, params):
        """实际获取帖子的方法"""
        if getattr(self.config, 'DEBUG', False):
            self.debug_log(f"发送请求: {params}")
        return list(subreddit.search(**params))

    def is_post_removed(self, post):
        """帖子删除检测"""
        if hasattr(post, 'selftext') and post.selftext in ('[removed]', '[deleted]'):
            return True
        if post.author is None or getattr(post.author, 'name', '') == '[deleted]':
            return True
        if getattr(post, 'removed', False) or getattr(post, 'deleted', False):
            return True
        return False

    def post_to_json(self, post):
        """帖子转JSON"""
        if self.is_post_removed(post):
            return None

        content = post.title
        if post.is_self:
            content += "\n" + post.selftext

        # 测试环境截断内容
        if getattr(self.config, 'MAX_ITEMS', None):
            content = content.strip()[:200]
        else:
            content = content.strip()

        return {
            "time": datetime.fromtimestamp(post.created_utc, tz=UTC).isoformat(),
            "content": content
        }

    def run(self, start_year=2020, end_year=2025):
        """主运行方法"""
        posts_data = []
        should_terminate = False

        for subreddit_name in self.config.SUBREDDITS:
            if should_terminate:
                break

            self.debug_log(f"开始采集 r/{subreddit_name}")
            time_windows = generate_time_windows(
                start_year,
                end_year,
                self.config.TIME_WINDOW
            )

            for start, end in time_windows:
                if should_terminate:
                    break

                self.debug_log(f"处理时间段: {start.date()} 至 {end.date()}")

                params = {
                    'query': self.config.SEARCH_QUERY,
                    'sort': 'old',
                    'syntax': 'cloudsearch',
                    'limit': self.config.LIMIT,
                    'params': {
                        'after': int(start.timestamp()),
                        'before': int(end.timestamp())
                    }
                }

                after = None
                page = 1
                while True:
                    try:
                        if after:
                            params['params']['after'] = after

                        batch = self.fetch_posts(
                            self.reddit.subreddit(subreddit_name),
                            params
                        )

                        if not batch:
                            break

                        processed = 0
                        for post in batch:
                            if getattr(self.config, 'MAX_ITEMS', None) and \
                                    len(posts_data) >= self.config.MAX_ITEMS:
                                break

                            json_data = self.post_to_json(post)
                            if json_data:
                                posts_data.append(json_data)
                                processed += 1

                        if getattr(self.config, 'DEBUG', False):
                            self.debug_log(f"本页有效数据: {processed} 条")

                        if getattr(self.config, 'MAX_ITEMS', None) and len(posts_data) >= self.config.MAX_ITEMS:
                            self.debug_log(f"达到最大采集限制 {self.config.MAX_ITEMS} 条")
                            should_terminate = True
                            break

                            # 更新分页标记
                        after = "t3_" + batch[-1].id if batch else None
                        page += 1

                        # 生产环境备份
                        if hasattr(self.config, 'BACKUP_INTERVAL'):
                            if len(posts_data) % self.config.BACKUP_INTERVAL == 0:
                                self._save_backup(posts_data)

                        time.sleep(self.config.SAFE_INTERVAL * 1.5)

                    except Exception as e:
                        self.debug_log(f"采集中断: {str(e)}")
                        time.sleep(60)
                        break

                    if should_terminate:
                        break

        self._save_results(posts_data)
        return posts_data

    def _save_backup(self, data):
        """临时备份"""
        with open("backup.json", "w") as f:
            json.dump(data, f)
        self.debug_log(f"已保存 {len(data)} 条临时数据")

    def _save_results(self, data):
        """覆盖保存方法，写入ElasticSearch"""
        if not data:
            self.debug_log("无有效数据需要保存")
            return

        try:
            actions = [
                {
                    "_index": self.INDEX_NAME,
                    "_source": {
                        "content": item["content"],
                        "time": item["time"]
                    }
                }
                for item in data
            ]

            success, _ = helpers.bulk(self.es, actions)
            self.debug_log(f"成功写入 {success} 条数据到ElasticSearch")
        except Exception as e:
            self.debug_log(f"ElasticSearch写入异常: {str(e)}")
            raise

    def validate_data(self, data):
        """数据验证（测试环境专用）"""
        valid = 0
        invalid = 0
        for item in data:
            if not item['content']:
                invalid += 1
            else:
                valid += 1
        self.debug_log(f"数据验证: 有效 {valid} 条 / 无效 {invalid} 条")
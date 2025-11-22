from elasticsearch import Elasticsearch, helpers
from elasticsearch.helpers import BulkIndexError
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from types import SimpleNamespace
import json

# ========= Elasticsearch 配置 =========
es = Elasticsearch(
    "https://elasticsearch-master.group13.svc.cluster.local:9200",
    basic_auth=("elastic", "findthepassword"),
    verify_certs=False,
    headers={
        "Accept": "application/vnd.elasticsearch+json; compatible-with=8",
        "Content-Type": "application/vnd.elasticsearch+json; compatible-with=8"
    }
)

SOURCE_INDEX = "mastodon_posts"
TARGET_INDEX = "mastodon_sentiment"

analyzer = SentimentIntensityAnalyzer()

def analyze_sentiment(text):
    score = analyzer.polarity_scores(text)
    compound = score['compound']
    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return compound, label

def handler(context):
    try:
        print("Sentiment analyzer for Mastodon started")

        request = context.request
        if request and request.method == "POST":
            body = request.json if request.is_json else {}
            print("Request body received:", body)

        # 创建索引（如果不存在）
        if not es.indices.exists(index=TARGET_INDEX):
            es.indices.create(
                index=TARGET_INDEX,
                body={
                    "mappings": {
                        "properties": {
                            "content": {"type": "text"},
                            "time": {"type": "date"},
                            "id": {"type": "keyword"},
                            "sentiment_score": {"type": "float"},
                            "sentiment_label": {"type": "keyword"}
                        }
                    }
                }
            )
            print(f"Created index: {TARGET_INDEX}")

        query = {"query": {"match_all": {}}}
        results = helpers.scan(
            client=es,
            index=SOURCE_INDEX,
            query=query,
            scroll='2m'
        )

        actions = []
        doc_count = 0

        for doc in results:
            source = doc["_source"]
            content = source.get("content", "")
            time = source.get("time", "")
            id = source.get("id", "")

            score, label = analyze_sentiment(content)

            enriched = {
                "content": content,
                "time": time,
                "id": id,
                "sentiment_score": score,
                "sentiment_label": label
            }

            actions.append({
                "_index": TARGET_INDEX,
                "_source": enriched
            })

            doc_count += 1
            try:
                # 直接执行 bulk，出现错误时抛出 BulkIndexError
                helpers.bulk(es, actions)
                print(f"Bulk indexed {len(actions)} documents successfully.")
            except BulkIndexError as bulk_e:
                # 打印具体错误列表
                print("BulkIndexError details:", json.dumps(bulk_e.errors, ensure_ascii=False, indent=2))
            finally:
                actions.clear()

        if actions:
            try:
                helpers.bulk(es, actions)
                print(f"Final bulk indexed {len(actions)} documents.")
            except BulkIndexError as bulk_e:
                print("Final BulkIndexError details:", json.dumps(bulk_e.errors, ensure_ascii=False, indent=2))

        return json.dumps({
            "status": "success",
            "message": f"分析完成，共处理 {doc_count} 条数据，写入索引 {TARGET_INDEX}"
        })

    except Exception as e:
        print(f"ERROR: {str(e)}")
        return json.dumps({
            "status": "error",
            "message": str(e)
        })

if __name__ == "__main__":
    # 启动入口日志
    print("启动 mastodon 情感分析程序...")
    print("开始读取 Elasticsearch 中的 mastodon 数据")
    print("开始执行情感分析并写入目标索引")

    # 构造一个空的 context 对象，避免 handler 中对 context.request 的访问出错
    context = SimpleNamespace(request=None, is_json=False, es=es)

    # 调用 handler 执行分析
    handler(context)
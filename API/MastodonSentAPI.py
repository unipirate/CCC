# app.py
from flask import Flask, request, jsonify
from elasticsearch import Elasticsearch

app = Flask(__name__)

# 1. 连接到你的 ES 集群
es = Elasticsearch(
    ["https://elasticsearch-master.group13.svc.cluster.local:9200"],
    basic_auth=("elastic", "findthepassword"),
    verify_certs=False,
    headers={"Content-Type": "application/json"}
)

@app.route("/mastodon/sent", methods=["GET"])
def get_posts():
    q = request.args.get("q", "*")
    size = int(request.args.get("size", 100))
    body = {
        "query": {
            "query_string": {
                "query": q
            }
        },
        "size": size,
        "sort": [{"time": {"order": "desc"}}]
    }
    resp = es.search(index="mastodon_sentiment", body=body)
    hits = [h["_source"] for h in resp["hits"]["hits"]]
    return jsonify(hits)

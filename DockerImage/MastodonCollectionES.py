from mastodon import Mastodon
from datetime import datetime
from tqdm import tqdm
import time,re,threading, json, os, subprocess
from elasticsearch import Elasticsearch, helpers, BadRequestError

# 假设你的 ES 在本地 9200 端口
es = Elasticsearch(
    "https://elasticsearch-master.group13.svc.cluster.local:9200",
    basic_auth=("elastic", "findthepassword"),
    verify_certs=False,
    headers={
        "Accept": "application/vnd.elasticsearch+json; compatible-with=8",
        "Content-Type": "application/vnd.elasticsearch+json; compatible-with=8"
    }
)

INDEX_NAME = "mastodon_p_posts"
# （可选）提前创建索引并设定 mapping
try:
    print("🔍 获取所有现有索引列表...")
    indices_info = es.cat.indices(format="json")
    existing_indices = [idx["index"] for idx in indices_info]

    if INDEX_NAME not in existing_indices:
        print(f"📌 索引 {INDEX_NAME} 不存在，准备创建...")
        es.indices.create(
            index=INDEX_NAME,
            body={
                "mappings": {
                    "properties": {
                        "content": {"type": "text"},
                        "time": {"type": "date"},
                        "id": {"type": "keyword"},
                    }
                }
            }
        )
    else:
        print(f"✅ 索引 {INDEX_NAME} 已存在。")
except BadRequestError as e:
    print("❌ Elasticsearch 请求失败:", e.info)
    raise


INSTANCES = [
    {
        "name": "aus.social",
        "api_base_url": "https://aus.social",
        "access_token": "_1XpCADAiFmvmNsxbUTnDMQcgOLl3mZd4guM-_ZFxd0"
    },
    {
        "name": "mastodon.au",
        "api_base_url": "https://mastodon.au",
        "access_token": "QnR2TuxYZ_niMBXUze-ilkDrl_deXhhvB0PBHIwf-Ag"
    }

]

# search keywords
KEYWORDS = ["covid", "coronavirus", "pandemic", "vaccination", "quarantine"]
SEARCH_QUERY = ["covid~", "coronavirus~","pandemic~","vaccination~","quarantine~"]
SAVE_FILE = "../covid_posts.jsonl"
SAFE_TIME = 1.1
BATCH_SIZE = 500
FILE_LOCK = threading.Lock()
START_DATE = datetime(2019, 12, 1)
END_DATE = datetime(2023, 1, 1)


def sanitize_content(text):
    """Clean HTML"""
    # remove href
    text = re.sub(r'<a\b[^>]*>(.*?)</a>', r'\1', text, flags=re.IGNORECASE|re.DOTALL)
    # remove HTML tag
    clean = re.compile('<.*?>')
    text = re.sub(clean, '', text)
    # remove special
    text = re.sub(r'[^\w\s#@]', '', text, flags=re.UNICODE)
    return text.lower().strip()

def contains_keywords(text, keywords):
    """Check if text contains keywords"""
    return any(re.search(r'\b{}\b'.format(re.escape(kw.lower())), text) for kw in keywords)

def convert_time(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()  # transfrom to "YYYY-MM-DDTHH:MM:SS"
    elif isinstance(obj, dict):
        return {orginal: convert_time(each) for orginal, each in obj.items()}
    elif isinstance(obj, list):
        return [convert_time(item) for item in obj]
    else:
        return obj

def process_instance(instance):
    mastodon = Mastodon(
        access_token=instance["access_token"],
        api_base_url=instance["api_base_url"],
    )

    local_results = []
    hasId = set()


    try:
        for query in SEARCH_QUERY:
            max_id = None
            current_date = END_DATE
            with tqdm(desc=f"{instance['name']} = {query}", unit="page") as pbar:
                while True:
                    if instance['name'] == "aus.social":
                        search = mastodon.search_v2(
                            q=query,
                            resolve=True,
                            max_id=max_id,
                            result_type="statuses", # status only
                        )

                        if not search['statuses']:
                            break

                        # store content, time only and de weight
                        for post in search['statuses']:
                            if post['id'] not in hasId:
                                local_results.append({
                                    "content": sanitize_content(post["content"]),
                                    "time": post["created_at"],
                                })
                                hasId.add(post['id'])


                        #save file
                        if len(local_results) >= BATCH_SIZE:
                            with FILE_LOCK:
                                flush_to_es(local_results[:BATCH_SIZE])
                                local_results = local_results[BATCH_SIZE:]

                            local_results = local_results[BATCH_SIZE:]

                        max_id = search['statuses'][-1]['id']
                        pbar.update(1)
                        time.sleep(SAFE_TIME)
                    else:
                        search = mastodon.timeline_public(
                            limit=40,
                            max_id=current_date,
                            since_id=START_DATE,
                            only_media=False
                        )

                        if not isinstance(search, list):
                            print(f"Error responding: {type(search)} content: {search}")
                            time.sleep(5)
                            continue

                        if len(search) == 0:
                            break

                        for post in search:
                            if post['id'] in hasId:
                                continue

                            content = sanitize_content(post.get("content", ""))
                            if contains_keywords(content, KEYWORDS):
                                local_results.append({
                                    "content": content,
                                    "time": post["created_at"],
                                    "id": post["id"]
                                })
                                hasId.add(post['id'])

                            # save file
                            if len(local_results) >= BATCH_SIZE:
                                with FILE_LOCK:
                                    flush_to_es(local_results[:BATCH_SIZE])
                                    local_results = local_results[BATCH_SIZE:]


                        current_date = search[-1]['id']
                        pbar.update(1)
                        time.sleep(SAFE_TIME)

    except Exception as e:
        print(f"{instance['name']} Error: {str(e)}")

    if local_results:
        with FILE_LOCK:
            flush_to_es(local_results)

def flush_to_es(docs):
    """批量写入 ES"""
    actions = [
        {"_index": INDEX_NAME, "_source": doc}
        for doc in docs
    ]
    helpers.bulk(es, actions)

def search_toots():
    threads = []
    for instance in INSTANCES:
        thread = threading.Thread(target=process_instance, args=(instance,))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

if __name__ == "__main__":
    search_toots()
    router = os.environ.get("FISSION_ROUTER_URL", "sssshttp://router.fission.svc.cluster.local:80")
    payload = {
        "job": "crawler-done",
        "timestamp": datetime.utcnow().isoformat()
    }
    subprocess.run([
        "curl", "-X", "POST",
        f"{router}/mastodon-sent",
        "-H", "Content-Type: application/json",
        "-d", json.dumps(payload)
    ], check=True)

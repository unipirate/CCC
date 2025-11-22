# RedditCrawler.py（或者 job_creator.py）
import time

from kubernetes import client, config

class RedditCrawler:
    def __init__(self):
        config.load_incluster_config()
        self.batch = client.BatchV1Api()
        self.core = client.CoreV1Api()

    def create_job(self, suffix = None):
        job_name = f"crawler-reddit-{suffix}".rstrip("-")
        # … 构造 V1Job 对象，比如：
        job = client.V1Job(
            metadata=client.V1ObjectMeta(name=job_name),
            spec=client.V1JobSpec(
                ttl_seconds_after_finished=60,
                backoff_limit=0,
                template=client.V1PodTemplateSpec(
                    spec=client.V1PodSpec(
                        restart_policy="Never",
                        containers=[
                            client.V1Container(
                                name="crawler",
                                image="unipirate/reddit_crawler:latest"
                            )
                        ]
                    )
                )
            )
        )

        self._cleanup_existing_job(job_name)

        self.batch.create_namespaced_job(namespace="default", body=job)
        return job_name

    def _cleanup_existing_job(self, job_name):
        try:
            # 删除旧Job（会级联删除关联的Pod）
            self.batch.delete_namespaced_job(
                name=job_name,
                namespace="default",
                propagation_policy="Background"
            )
        except client.exceptions.ApiException as e:
            if e.status != 404:  # 忽略NotFound错误
                raise

# —— 这个是真正给 Fission 调用的入口 ——
def handler():
    jc = RedditCrawler()
    suffix = str(int(time.time()))
    job_name = jc.create_job(suffix)
    return {"status":"success", "job": job_name}

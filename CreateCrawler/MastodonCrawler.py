from flask import request
from kubernetes import client, config


def handler():
    # 如果 Function 是 in-cluster 模式，直接用 load_incluster_config
    config.load_incluster_config()
    batch_v1 = client.BatchV1Api()  # 使用 Batch API 而不是 Apps API

    # 从请求里取参数
    body = request.json or {}
    name = body.get("name", "mastodoncrawler")
    image = body.get("image", "unipirate/crawler:latest")

    # 构造 Job 对象
    job = client.V1Job(
        metadata=client.V1ObjectMeta(
            name=name,
            labels={"app":"mastodon-crawler"}),
        spec=client.V1JobSpec(
            ttl_seconds_after_finished=60,
            template=client.V1PodTemplateSpec(
                metadata=client.V1ObjectMeta(labels={"app": "mastodon-crawler", "job":name}),
                spec=client.V1PodSpec(
                    containers=[
                        client.V1Container(
                            name="main",
                            image=image,
                            ports=[client.V1ContainerPort(container_port=80)]
                        )
                    ],
                    restart_policy="Never"  # 这是关键，任务完成后不会重启
                )
            ),
            backoff_limit=0  # 失败后不重试
        )
    )

    # 尝试 create 或 patch
    try:
        existing = batch_v1.read_namespaced_job(name, "default")
        # 如果已存在，先删除再创建
        batch_v1.delete_namespaced_job(name, "default")
        batch_v1.create_namespaced_job("default", job)
        action = "recreated"
    except client.exceptions.ApiException as e:
        if e.status == 404:
            batch_v1.create_namespaced_job("default", job)
            action = "created"
        else:
            raise

    return {"status": "success", "action": action, "job": name}
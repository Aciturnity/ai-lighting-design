from celery import Celery



# celery -A backend.app.core.celery_app.celery_app worker -l info -P solo

# REDIS_URL = "redis://:MyAI%40Platform2025%23Strong%21@127.0.0.1:6379/0"

# REDIS_URL: str = "redis://:MyAI%40Platform2025%23Strong%21@127.0.0.1:6379/0"
REDIS_URL: str = "redis://localhost:6379/0"

celery_app = Celery(
    "worker",
    broker=REDIS_URL,
    backend=REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    result_expires=3600,
    # 建议添加以下配置
    task_track_started=True,  # 跟踪任务开始状态
    worker_prefetch_multiplier=1,  # 避免任务堆积
)

celery_app.autodiscover_tasks(['backend.app.tasks'])

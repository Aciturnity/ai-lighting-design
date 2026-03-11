"""
应用配置设置
"""

from typing import List
from pydantic_settings import BaseSettings

# nohup env PYTHONPATH="$(pwd)/backend/app:$(pwd)" uvicorn main:app --host 127.0.0.1 --port 8000 --log-level info > ai-backend.log 2>&1 &
# nohup env PYTHONPATH="$(pwd)/backend/app:$(pwd)" celery -A backend.app.core.celery_app:celery_app worker  --concurrency=3 -l info > ai-celery.log 2>&1 &

class Settings(BaseSettings):
    """应用配置类"""
    # 应用基础配置
    APP_NAME: str = "AI Content Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "dev-secret"
    ENVIRONMENT: str = "development"

    # 数据库配置
    DATABASE_URL: str = "mysql+pymysql://root:fe63266da1@47.112.108.141:3306/ai_note?charset=utf8mb4"

    # Redis配置 #TODO 上线切换
    # REDIS_URL: str = "redis://:MyAI@Platform2025#Strong!@localhost:6379/0"

    # REDIS_URL: str = "redis://:MyAI%40Platform2025%23Strong%21@127.0.0.1:6379/0"
    # REDIS_URL: str = "redis://localhost:6379/0"

    AD_MATERIAL_URL_DEV: str = "http://localhost:8101/expose/bidding/api/open/ad_material_note/save" #api_data上传广告素材接口测试环境
    AD_MATERIAL_URL_PROD: str = "http://jgapi.37wxwl.com/expose/bidding/api/open/ad_material_note/save" #api_data上传广告素材接口线上环境
    AD_MATERIAL_GET_NOTE_ID_URL_DEV: str = "http://localhost:8101/expose/bidding/api/open/ad_material_note/getNoteIdByTempId" #根据临时ID获取笔记ID测试环境
    AD_MATERIAL_GET_NOTE_ID_URL_PROD: str = "http://jgapi.37wxwl.com/expose/bidding/api/open/ad_material_note/getNoteIdByTempId" #根据临时ID获取笔记ID线上环境


    # 菠萝平台配置
    BOLUO_API_URL: str = "https://api2.boluo-ai.com/app-api/boluo/zc-work-open-platform/getZcWorkByOtherPlatformId"
    BOLUO_PAGE_API_URL: str = "https://api2.boluo-ai.com/app-api/boluo/zc-work-open-platform/page"
    BOLUO_APPID: str = "sanqi"
    BOLUO_SIGN: str = "1f19b022e30b5408cb903703a51c9326"
    BOLUO_TENANT_ID: str = "1"

    # JWT配置
    JWT_SECRET_KEY: str = "your-jwt-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440 * 7  # 24小时

    # OSS配置
    OSS_ACCESS_KEY_ID: str = "LTAI5t8UiAGjNQd9wdMAPQch"
    OSS_ACCESS_KEY_SECRET: str = "IFpkw2ftvK6OgbyXacbu42iH4CPoqA"
    OSS_ENDPOINT: str = "http://oss-cn-shenzhen.aliyuncs.com"
    OSS_BUCKET_NAME: str = "37oss001"
    OSS_BASE_URL: str = "https://37oss001.oss-cn-shenzhen.aliyuncs.com"

    # OSS目录配置
    OSS_MATERIALS_DIR: str = "materials/"
    OSS_THUMBNAILS_DIR: str = "thumbnails/"
    OSS_AVATARS_DIR: str = "avatars/"

    # 文件上传配置
    MAX_FILE_SIZE: int = 40 * 1024 * 1024  # 20MB
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png", "image/gif", "image/webp"]

    # CORS配置
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://192.168.10.101:*"
    ]

    # 分页配置
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    # 大模型API密钥
    TAVILY_KEY: str = ""
    DEEPSEEK_API_KEY: str = ""
    BAI_LIAN_API_KEY: str = ""  # 氧气科技 百炼
    HUO_SHAN_FANG_ZHOU_API_KEY: str = ""  # 火山方舟 37
    BO_CHA_WEB_SEARCH_KEY: str = ""
    KIMI_API_KEY: str = ""  # KIMI zzb
    ZHIPU_API_KEY: str = ""  # 智谱 zzb
    TENCENT_API_KEY: str = ""  # 氧气科技 腾讯混元

    class Config:
        env_file = "backend/set.env"
        case_sensitive = True

# 创建配置实例
settings = Settings()

# 日志配置
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        },
    },
    "handlers": {
        "default": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        },
    },
    "root": {
        "level": "INFO",
        "handlers": ["default"],
    },
}

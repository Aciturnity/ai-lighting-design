"""
FastAPI应用入口
"""
import sys
import os
from pathlib import Path

_backend_dir = str(Path(__file__).parent.parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import time
import logging

from sqlmodel import SQLModel
from dotenv import load_dotenv

# 修复表重复定义问题 - 创建独立的 metadata
from sqlalchemy import MetaData
_metadata = MetaData()

# 替换 SQLModel 的 metadata
from sqlmodel import main as sqlmodel_main
sqlmodel_main.SQLModel.metadata = _metadata

try:
    from backend.app.config.settings import settings
    from backend.app.config.database import engine
    from backend.app.api.v1 import auth, users, materials, categories, fission, generate, tasks, publish_note, stores, lighting, audit, trade, collect, lighting_intelligent, dashboard
except ModuleNotFoundError:
    from app.config.settings import settings
    from app.config.database import engine
    from app.api.v1 import auth, users, materials, categories, fission, generate, tasks, publish_note, stores, lighting, audit, trade, collect, lighting_intelligent, dashboard

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

load_dotenv()
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("AI Content Platform Backend starting up...")
    # 暂时禁用自动创建表，避免表重复定义错误
    # 如果需要重新创建表，请手动运行数据库迁移
    # create_tables()
    logger.info("Database tables creation skipped")

    yield  # 应用运行期间

    # 关闭时执行
    logger.info("AI Content Platform Backend shutting down...")

# 创建数据库表
def create_tables():
    """创建数据库表"""
    # SQLModel.metadata.create_all(engine)
    SQLModel.metadata.create_all(engine)

# 创建FastAPI应用实例
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI内容生成平台API",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan  # 使用lifespan替代on_event
)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    # allow_origins=settings.ALLOWED_ORIGINS,
    # allow_origins=["https://yourdomain.com", "https://www.yourdomain.com"],
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求处理时间中间件
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}", exc_info=True)

    error_msg = f"程序发生异常:\n{traceback.format_exc()}"
    logger.error(f"处理失败: {error_msg}")

    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误", "detail": f"{exc}: {error_msg}"}
    )

# 注册路由
app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])
app.include_router(users.router, prefix="/api/v1/users", tags=["用户"])
app.include_router(materials.router, prefix="/api/v1/materials", tags=["素材"])
app.include_router(categories.router, prefix="/api/v1/categories", tags=["分类"])
app.include_router(fission.router, prefix="/api/v1/fission", tags=["裂变"])
app.include_router(generate.router, prefix="/api/v1/generate", tags=["智能生成"])
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["任务"])
app.include_router(publish_note.router, prefix="/api/v1/publish-note", tags=["发布管理"])
app.include_router(stores.router, prefix="/api/v1/stores", tags=["店铺管理"])
app.include_router(lighting.router, prefix="/api/v1/lighting", tags=["灯具推荐"])
app.include_router(lighting_intelligent.router, prefix="/api/v1/lighting-intelligent", tags=["灯具智能推荐"])
app.include_router(audit.router, prefix="/api/v1/audit", tags=["方案审核"])
app.include_router(trade.router, prefix="/api/v1/trade", tags=["采购销售管理"])
app.include_router(collect.router, prefix="/api/v1/collect", tags=["数据采集"])
app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["数据大屏"])

luminaire_images_dir = Path(__file__).parent.parent.parent / "灯具图片和配光曲线图"
if luminaire_images_dir.exists():
    app.mount("/luminaire-images", StaticFiles(directory=str(luminaire_images_dir)), name="luminaire-images")
    logger.info(f"Luminaire images mounted at /luminaire-images from {luminaire_images_dir}")
else:
    logger.warning(f"Luminaire images directory not found: {luminaire_images_dir}")


# 根路径
@app.get("/")
async def root():
    """根路径健康检查"""
    return {
        "code": 200,
        "message": "AI内容生成平台API服务运行正常",
        "version": settings.APP_VERSION,
        "timestamp": int(time.time())
    }

# 应用启动事件

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )

"""
后端启动器
解决表重复定义问题
"""
import sys
import os

# 设置工作目录
project_root = r"c:\Users\lml\Desktop\项目汇总\AI内容生成平台\ai_note_generate-master (1)\ai_note_generate-master"
sys.path.insert(0, project_root)
os.chdir(project_root)

# 设置环境变量
os.environ["PYTHONPATH"] = os.path.join(project_root, "backend", "app")

# 禁用表自动创建
os.environ["DISABLE_AUTO_TABLE_CREATE"] = "1"

# 在导入任何模块之前，先设置 SQLAlchemy 配置
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from sqlmodel import SQLModel

# 创建自定义 metadata
from sqlalchemy import MetaData
_custom_metadata = MetaData()

# 替换 SQLModel 的默认 metadata
SQLModel.metadata = _custom_metadata

# 现在导入并启动应用
if __name__ == "__main__":
    import uvicorn
    from backend.app.config.settings import settings
    
    # 创建 engine 但不自动创建表
    engine = create_engine(
        settings.DATABASE_URL,
        poolclass=QueuePool,
        echo=settings.DEBUG,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=3600,
        connect_args={
            "charset": "utf8mb4",
            "use_unicode": True,
        } if "mysql" in settings.DATABASE_URL.lower() else {}
    )
    
    # 替换全局 engine
    import backend.app.config.database as db_module
    db_module.engine = engine
    
    print(f"Starting server at http://127.0.0.1:8000")
    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )

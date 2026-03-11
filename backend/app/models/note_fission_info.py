from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, String, Integer, DateTime, Text, Index

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time

class NoteFissionInfo(SQLModel, table=True):
    __tablename__ = "note_fission_info"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    
    # 关联源头：这篇裂变笔记是基于哪篇原始采集笔记生成的
    source_note_id: str = Field(sa_column=Column(String(30), nullable=False))
    source_note_title: Optional[str] = Field(sa_column=Column(String(255)))
    
    # 核心内容
    title: Optional[str] = Field(sa_column=Column(String(255), comment='AI生成的新标题'))
    content: Optional[str] = Field(sa_column=Column(Text, comment='AI生成的新正文'))
    
    # 图片组合信息
    # 存储最终确定的图片列表，按顺序排列
    images_json: Optional[str] = Field(sa_column=Column(Text, comment='排好序的图片列表JSON'))
    
    # 生成策略记录
    keywords: Optional[str] = Field(sa_column=Column(String(255), comment='生成时使用的关键词'))
    
    # 任务关联
    task_id: Optional[str] = Field(sa_column=Column(String(64), nullable=True, comment='Celery任务ID'))
    
    # 状态管理
    status: Optional[int] = Field(default=0, sa_column=Column(Integer, comment='0-草稿/待发布, 1-已发布'))

    # 客户审核状态
    approve_status: Optional[int] = Field(default=0, sa_column=Column(Integer, comment='客户审核状态 0未审核 1同意  2不同意'))

    # 审核内容
    approve_suggest: Optional[str] = Field(sa_column=Column(Text, comment='审核内容'))

    created_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))
    updated_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))

    __table_args__ = (
        Index("idx_fission_user_source", "user_id", "source_note_id"),
        Index("idx_fission_user_task", "user_id", "task_id"),
    )

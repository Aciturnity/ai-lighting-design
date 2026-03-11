from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field
from sqlalchemy import Column, String, Integer, DateTime

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time

class NotePublishRecord(SQLModel, table=True):
    __tablename__ = "note_publish_record"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(sa_column=Column(Integer, nullable=False, comment='用户ID'))
    fission_id: int = Field(sa_column=Column(Integer, nullable=False, comment='关联裂变笔记ID'))
    task_id: Optional[str] = Field(default=None, sa_column=Column(String(255), nullable=True, comment='关联的任务ID'))
    temporary_id: Optional[str] = Field(default=None, sa_column=Column(String(255), nullable=True, comment='上传素材返回的临时ID'))
    publish_note_id: Optional[str] = Field(default=None, sa_column=Column(String(255), nullable=True, comment='正式发布的笔记ID'))
    advertiser_id: Optional[str] = Field(default=None, sa_column=Column(String(255), nullable=True, comment='广告主ID'))
    status: Optional[int] = Field(default=0, sa_column=Column(Integer, comment='状态 0-默认 1-成功 2-失败 (广告素材)'))
    
    # 菠萝平台相关字段
    boluo_status: Optional[int] = Field(default=0, sa_column=Column(Integer, default=0, comment='菠萝发布状态 0-默认 1-成功 2-失败'))
    boluo_store_id: Optional[str] = Field(default=None, sa_column=Column(String(255), nullable=True, comment='菠萝门店ID'))
    boluo_publish_time: Optional[datetime] = Field(default=None, sa_column=Column(DateTime(timezone=True), nullable=True, comment='菠萝发布时间'))

    created_at: datetime = Field(
        default_factory=get_china_time,
        sa_column=Column(DateTime(timezone=True), nullable=False),
        description="创建时间"
    )
    updated_at: datetime = Field(
        default_factory=get_china_time,
        sa_column=Column(DateTime(timezone=True), nullable=False),
        description="更新时间"
    )

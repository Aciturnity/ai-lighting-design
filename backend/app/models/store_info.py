from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, String, Integer, DateTime, Text, Index

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time

class StoreInfo(SQLModel, table=True):
    __tablename__ = "note_store_info"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id", description="关联用户ID")
    
    store_id: str = Field(sa_column=Column(String(255), nullable=False, comment='菠萝平台Store ID'))
    store_name: str = Field(sa_column=Column(String(255), nullable=False, comment='商户名称'))
    
    qrcode_url: Optional[str] = Field(sa_column=Column(String(500), comment='二维码图片链接'))
    service_type: Optional[str] = Field(sa_column=Column(String(255), comment='产品服务类型'))
    
    created_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))
    updated_at: datetime = Field(default_factory=get_china_time, sa_column=Column(DateTime(timezone=True), nullable=False))

    __table_args__ = (
        Index("idx_store_user_id", "user_id"),
    )

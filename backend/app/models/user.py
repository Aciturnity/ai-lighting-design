"""
用户数据模型
"""

from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, String, DateTime, Index

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time

class User(SQLModel, table=True):
    """用户表模型"""

    __tablename__ = "users"
    __table_args__ = (
        Index('idx_user_phone_active', 'phone', 'is_active'),
        Index('idx_user_created_at', 'created_at'),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    phone: str = Field(String(11), unique=True, index=True)
    password_hash: str = Field(String(255), nullable=False)
    nickname: Optional[str] = Field(default=None, max_length=50)
    avatar_url: Optional[str] = Field(default=None, max_length=500)
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)
    created_at: datetime = Field(default_factory=get_china_time)
    updated_at: datetime = Field(default_factory=get_china_time)

    materials: List["Material"] = Relationship(back_populates="user")
    categories: List["Category"] = Relationship(back_populates="user")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, phone={self.phone}, nickname={self.nickname})>"
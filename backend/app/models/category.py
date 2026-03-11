"""
分类数据模型
"""

from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, String, Integer, DateTime, Index, UniqueConstraint

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time


class CategoryBase(SQLModel):
    """分类基础模型"""

    user_id: int = Field(
        foreign_key="users.id",
        nullable=False,
        description="用户ID"
    )
    name: str = Field(
        sa_column=Column(String(100), nullable=False),
        description="分类名称",
        max_length=100
    )
    parent_id: Optional[int] = Field(
        default=None,
        foreign_key="categories.id",
        description="父分类ID"
    )
    description: Optional[str] = Field(
        default=None,
        sa_column=Column(String(500)),
        description="描述",
        max_length=500
    )
    sort_order: int = Field(
        default=0,
        sa_column=Column(Integer, nullable=False),
        description="排序值（越大越靠后）"
    )


class Category(CategoryBase, table=True):
    """分类表模型"""

    __tablename__ = "categories"

    id: Optional[int] = Field(default=None, primary_key=True, description="分类ID")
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

    # 关联关系
    user: "User" = Relationship(back_populates="categories")
    parent: Optional["Category"] = Relationship(
        sa_relationship_kwargs={"remote_side": "Category.id"},
        back_populates="children"
    )
    children: List["Category"] = Relationship(
        sa_relationship_kwargs={"remote_side": "Category.parent_id"},
        back_populates="parent"
    )
    materials: List["Material"] = Relationship(back_populates="category")

    # 索引与唯一约束
    __table_args__ = (
        UniqueConstraint('user_id', 'parent_id', 'name', name='uq_category_user_parent_name'),
        Index('idx_category_user_id', 'user_id'),
        Index('idx_category_parent_id', 'parent_id'),
        Index('idx_category_user_parent', 'user_id', 'parent_id'),
        Index('idx_category_created_at', 'created_at'),
    )

    def __repr__(self) -> str:
        return f"<Category(id={self.id}, user_id={self.user_id}, name={self.name})>"
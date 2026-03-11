"""
素材数据模型
"""

from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, String, Integer, DateTime, JSON, Index, Text

try:
    from backend.app.core.utils import get_china_time
except ModuleNotFoundError:
    from app.core.utils import get_china_time

class MaterialBase(SQLModel):
    """素材基础模型"""

    user_id: int = Field(
        foreign_key="users.id",
        nullable=False,
        description="用户ID"
    )
    category_id: Optional[int] = Field(
        default=None,
        foreign_key="categories.id",
        description="分类ID"
    )
    original_filename: str = Field(
        sa_column=Column(String(255), nullable=False),
        description="原始文件名",
        max_length=255
    )
    filename: str = Field(
        sa_column=Column(String(255), nullable=False, unique=True),
        description="存储文件名",
        max_length=255
    )
    file_path: str = Field(
        sa_column=Column(String(500), nullable=False),
        description="文件存储路径",
        max_length=500
    )
    file_size: int = Field(
        sa_column=Column(Integer, nullable=False),
        description="文件大小(字节)"
    )
    file_type: str = Field(
        sa_column=Column(String(50), nullable=False),
        description="文件类型",
        max_length=50
    )
    width: Optional[int] = Field(
        default=None,
        description="图片宽度"
    )
    height: Optional[int] = Field(
        default=None,
        description="图片高度"
    )
    thumbnail_path: Optional[str] = Field(
        default=None,
        sa_column=Column(String(500)),
        description="缩略图路径",
        max_length=500
    )
    tags: Optional[List[str]] = Field(
        default=[],
        sa_column=Column(JSON),
        description="标签列表"
    )
    is_ai_generated: bool = Field(
        default=False,
        description="是否AI生成"
    )
    source_material_id: Optional[int] = Field(
        default=None,
        foreign_key="materials.id",
        description="源素材ID（AI生成时使用）"
    )
    ai_prompt: Optional[str] = Field(
        default=None,
        sa_column=Column(Text),
        description="AI生成提示词"
    )

class Material(MaterialBase, table=True):
    """素材表模型"""

    __tablename__ = "materials"

    id: Optional[int] = Field(default=None, primary_key=True, description="素材ID")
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
    user: "User" = Relationship(back_populates="materials")
    category: Optional["Category"] = Relationship(back_populates="materials")
    source_material: Optional["Material"] = Relationship(
        sa_relationship_kwargs={"remote_side": "Material.id"},
        back_populates="generated_materials"
    )
    generated_materials: List["Material"] = Relationship(
        sa_relationship_kwargs={"remote_side": "Material.source_material_id"},
        back_populates="source_material"
    )

    # 索引
    __table_args__ = (
        Index('idx_material_user_id', 'user_id'),
        Index('idx_material_category_id', 'category_id'),
        Index('idx_material_user_category', 'user_id', 'category_id'),
        Index('idx_material_created_at', 'created_at'),
        Index('idx_material_ai_generated', 'is_ai_generated'),
        Index('idx_material_source_id', 'source_material_id'),
    )

    def __repr__(self) -> str:
        return f"<Material(id={self.id}, user_id={self.user_id}, filename={self.filename})>"
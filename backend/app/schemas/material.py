"""
素材相关Pydantic模式
"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field


class MaterialUpload(BaseModel):
    """素材上传请求模式"""

    category_id: Optional[int] = Field(None, description="分类ID")
    tags: Optional[List[str]] = Field([], description="标签列表")


class MaterialInfo(BaseModel):
    """素材信息响应模式"""

    id: int
    original_filename: str
    file_path: str
    thumbnail_path: Optional[str] = None
    file_size: int
    file_type: str
    width: Optional[int] = None
    height: Optional[int] = None
    tags: Optional[List[str]] = None
    is_ai_generated: bool
    source_material_id: Optional[int] = None
    ai_prompt: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class MaterialList(BaseModel):
    """素材列表响应模式"""

    items: List[MaterialInfo]
    total: int
    page: int
    size: int
    pages: int


class MaterialUpdate(BaseModel):
    """素材更新请求模式"""

    category_id: Optional[int] = Field(None, description="分类ID")
    tags: Optional[List[str]] = Field(None, description="标签列表")


class MaterialCreate(BaseModel):
    """素材创建响应模式"""

    id: int
    original_filename: str
    file_path: str
    thumbnail_path: Optional[str] = None
    file_size: int
    file_type: str
    width: Optional[int] = None
    height: Optional[int] = None
    tags: Optional[List[str]] = None
    created_at: datetime
    class Config:
        from_attributes = True  # 允许从 ORM 对象创建
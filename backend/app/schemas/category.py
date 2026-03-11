"""
分类相关Pydantic模式
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(..., description="分类名称", min_length=1, max_length=100)
    parent_id: Optional[int] = Field(None, description="父分类ID")
    description: Optional[str] = Field(None, description="描述", max_length=500)
    sort_order: Optional[int] = Field(0, description="排序值")


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, description="分类名称", min_length=1, max_length=100)
    parent_id: Optional[int] = Field(None, description="父分类ID")
    description: Optional[str] = Field(None, description="描述", max_length=500)
    sort_order: Optional[int] = Field(None, description="排序值")


class CategoryInfo(BaseModel):
    id: int
    user_id: int
    name: str
    parent_id: Optional[int] = None
    description: Optional[str] = None
    sort_order: int
    created_at: datetime
    updated_at: datetime
    children: Optional[List["CategoryInfo"]] = None

    class Config:
        from_attributes = True


class CategoryList(BaseModel):
    items: List[CategoryInfo]
    total: int
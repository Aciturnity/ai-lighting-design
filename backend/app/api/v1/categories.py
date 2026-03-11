"""
分类相关API接口
"""

from typing import Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

try:
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
    from backend.app.schemas.category import CategoryCreate, CategoryUpdate, CategoryInfo, CategoryList
    from backend.app.services.category_service import (
        create_category as svc_create_category,
        list_categories as svc_list_categories,
        get_category_by_id as svc_get_category_by_id,
        update_category as svc_update_category,
        delete_category as svc_delete_category,
    )
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.models.user import User
    from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryInfo, CategoryList
    from app.services.category_service import (
        create_category as svc_create_category,
        list_categories as svc_list_categories,
        get_category_by_id as svc_get_category_by_id,
        update_category as svc_update_category,
        delete_category as svc_delete_category,
    )

router = APIRouter()


@router.post("/", response_model=CategoryInfo, summary="创建分类")
async def create_category(
    payload: CategoryCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    try:
        category = svc_create_category(
            db,
            user_id=current_user.id,
            name=payload.name,
            parent_id=payload.parent_id,
            description=payload.description,
            sort_order=payload.sort_order or 0,
        )
        return CategoryInfo(
            id=category.id,
            user_id=category.user_id,
            name=category.name,
            parent_id=category.parent_id,
            description=category.description,
            sort_order=category.sort_order,
            created_at=category.created_at,
            updated_at=category.updated_at,
            children=None,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/", response_model=CategoryList, summary="获取分类列表")
async def get_categories(
    parent_id: Optional[int] = Query(None, description="父分类ID（为空返回全部）"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    categories = svc_list_categories(db, user_id=current_user.id, parent_id=parent_id)
    items = [
        CategoryInfo(
            id=c.id,
            user_id=c.user_id,
            name=c.name,
            parent_id=c.parent_id,
            description=c.description,
            sort_order=c.sort_order,
            created_at=c.created_at,
            updated_at=c.updated_at,
            children=None,
        )
        for c in categories
    ]
    return CategoryList(items=items, total=len(items))


@router.get("/{category_id}", response_model=CategoryInfo, summary="获取分类详情")
async def get_category(
    category_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    category = svc_get_category_by_id(db, user_id=current_user.id, category_id=category_id)
    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="分类不存在")
    return CategoryInfo(
        id=category.id,
        user_id=category.user_id,
        name=category.name,
        parent_id=category.parent_id,
        description=category.description,
        sort_order=category.sort_order,
        created_at=category.created_at,
        updated_at=category.updated_at,
        children=None,
    )


@router.put("/{category_id}", response_model=CategoryInfo, summary="更新分类")
async def update_category(
    category_id: int,
    payload: CategoryUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    try:
        category = svc_update_category(
            db,
            user_id=current_user.id,
            category_id=category_id,
            update_data=payload.model_dump(exclude_unset=True),
        )
        if not category:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="分类不存在")
        return CategoryInfo(
            id=category.id,
            user_id=category.user_id,
            name=category.name,
            parent_id=category.parent_id,
            description=category.description,
            sort_order=category.sort_order,
            created_at=category.created_at,
            updated_at=category.updated_at,
            children=None,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{category_id}", summary="删除分类")
async def delete_category(
    category_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    try:
        deleted = svc_delete_category(db, user_id=current_user.id, category_id=category_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="分类不存在")
        return {"code": 200, "message": "删除成功"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

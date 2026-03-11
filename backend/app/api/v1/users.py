"""
用户相关API接口
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

try:
    from backend.app.config.database import get_db
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
    from backend.app.schemas.user import UserInfo, UserUpdate
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.core.auth import get_current_active_user
    from app.models.user import User
    from app.schemas.user import UserInfo, UserUpdate

router = APIRouter()


@router.get("/me", response_model=UserInfo, summary="获取当前用户信息")
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    获取当前登录用户的详细信息
    """
    return UserInfo.model_validate(current_user)


@router.put("/me", response_model=UserInfo, summary="更新当前用户信息")
async def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    更新当前登录用户的信息

    - **nickname**: 用户昵称（可选）
    - **avatar_url**: 头像URL（可选）
    """
    update_data = user_update.model_dump(exclude_unset=True)

    # 更新用户信息
    for field, value in update_data.items():
        setattr(current_user, field, value)

    db.add(current_user)
    db.commit()
    db.refresh(current_user)

    return UserInfo.model_validate(current_user)


@router.get("/check-auth", response_model=dict, summary="检查认证状态")
async def check_auth_status(
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    检查用户认证状态
    """
    return {
        "authenticated": True,
        "user_id": current_user.id,
        "phone": current_user.phone,
        "nickname": current_user.nickname
    }
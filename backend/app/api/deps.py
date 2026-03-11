"""
API依赖注入
"""

from fastapi import Depends, HTTPException, status, Query

try:
    from backend.app.config.settings import settings
    from backend.app.core.auth import get_current_active_user
    from backend.app.models.user import User
except ModuleNotFoundError:
    from app.config.settings import settings
    from app.core.auth import get_current_active_user
    from app.models.user import User


class PaginationParams:
    """分页参数"""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="页码"),
        size: int = Query(
            settings.DEFAULT_PAGE_SIZE,
            ge=1,
            le=settings.MAX_PAGE_SIZE,
            description="每页数量"
        )
    ):
        self.page = page
        self.size = size
        self.offset = (page - 1) * size


def get_current_user_with_permission(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """
    获取当前用户（带权限检查）

    Args:
        current_user: 当前活跃用户

    Returns:
        User: 当前用户
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户账号已被禁用"
        )
    return current_user


def get_pagination_params(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description="每页数量"
    )
) -> PaginationParams:
    """
    获取分页参数

    Args:
        page: 页码
        size: 每页数量

    Returns:
        PaginationParams: 分页参数对象
    """
    return PaginationParams(page=page, size=size)
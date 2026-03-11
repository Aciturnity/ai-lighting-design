"""
认证相关API接口
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status, Form
from sqlalchemy.orm import Session

try:
    from backend.app.config.database import get_db
    from backend.app.config.settings import settings
    from backend.app.core.security import (
        authenticate_user,
        create_access_token,
        get_password_hash
    )
    from backend.app.models.user import User
    from backend.app.schemas.user import UserRegister, LoginResponse, Token, UserInfo
except ModuleNotFoundError:
    from app.config.database import get_db
    from app.config.settings import settings
    from app.core.security import (
        authenticate_user,
        create_access_token,
        get_password_hash
    )
    from app.models.user import User
    from app.schemas.user import UserRegister, LoginResponse, Token, UserInfo

router = APIRouter()


@router.post("/register", response_model=LoginResponse, summary="用户注册")
async def register(
    user_data: UserRegister,
    db: Session = Depends(get_db)
) -> Any:
    """
    用户注册接口

    - **phone**: 手机号，必须是11位数字
    - **password**: 密码，至少6位
    - **nickname**: 用户昵称（可选）
    """
    # 检查手机号是否已存在
    existing_user = db.query(User).filter(User.phone == user_data.phone).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="手机号已注册"
        )

    # 创建新用户
    user = User(
        phone=user_data.phone,
        password_hash=get_password_hash(user_data.password),
        nickname=user_data.nickname or f"用户{user_data.phone[-4:]}"
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    # 生成访问令牌
    access_token_expires = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user.id,
        expires_delta=access_token_expires
    )

    token_info = Token(
        access_token=access_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

    user_info = UserInfo.model_validate(user)

    return LoginResponse(
        user=user_info,
        token=token_info
    )


@router.post("/login", response_model=LoginResponse, summary="用户登录")
async def login(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
) -> Any:
    """
    用户登录接口

    - **username**: 手机号
    - **password**: 密码
    """
    # 验证用户身份
    user = authenticate_user(db, username, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="手机号或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户账号已被禁用"
        )

    # 生成访问令牌
    access_token_expires = timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user.id,
        expires_delta=access_token_expires
    )

    token_info = Token(
        access_token=access_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

    user_info = UserInfo.model_validate(user)

    return LoginResponse(
        user=user_info,
        token=token_info
    )
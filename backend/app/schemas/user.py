"""
用户相关Pydantic模式
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    """用户注册请求模式"""

    phone: str = Field(..., description="手机号", min_length=11, max_length=11, pattern=r'^1[3-9]\d{9}$')
    password: str = Field(..., description="密码", min_length=6, max_length=128)
    nickname: Optional[str] = Field(None, description="用户昵称", max_length=50)


class UserLogin(BaseModel):
    """用户登录请求模式"""

    phone: str = Field(..., description="手机号")
    password: str = Field(..., description="密码")


class UserInfo(BaseModel):
    """用户信息响应模式"""

    id: int
    phone: str
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    """令牌响应模式"""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LoginResponse(BaseModel):
    """登录响应模式"""

    user: UserInfo
    token: Token


class UserUpdate(BaseModel):
    """用户更新请求模式"""

    nickname: Optional[str] = Field(None, description="用户昵称", max_length=50)
    avatar_url: Optional[str] = Field(None, description="头像URL", max_length=500)
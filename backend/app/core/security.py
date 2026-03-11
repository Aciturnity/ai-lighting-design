"""
安全相关功能
"""

from datetime import datetime, timedelta
from typing import Any, Union, Optional

from passlib.context import CryptContext
from sqlalchemy.orm import Session
from jose import jwt, JWTError

try:
    from backend.app.config.settings import settings
    from backend.app.models.user import User
except ModuleNotFoundError:
    from app.config.settings import settings
    from app.models.user import User

# 密码加密上下文
pwd_context = CryptContext(schemes=["argon2", "bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码

    Args:
        plain_password: 明文密码
        hashed_password: 哈希密码

    Returns:
        bool: 密码是否正确
    """
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """
    生成密码哈希

    Args:
        password: 明文密码

    Returns:
        str: 哈希密码
    """
    return pwd_context.hash(password)

def create_access_token(
    subject: Union[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    创建访问令牌

    Args:
        subject: 主题（通常是用户ID）
        expires_delta: 过期时间增量

    Returns:
        str: JWT令牌
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt

def verify_token(token: str) -> Optional[str]:
    """
    验证令牌

    Args:
        token: JWT令牌

    Returns:
        Optional[str]: 用户ID，验证失败返回None
    """
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
        return user_id
    except JWTError:
        return None

def authenticate_user(db: Session, phone: str, password: str) -> Optional[User]:
    """
    验证用户身份

    Args:
        db: 数据库会话
        phone: 手机号
        password: 密码

    Returns:
        Optional[User]: 用户对象，验证失败返回None
    """
    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
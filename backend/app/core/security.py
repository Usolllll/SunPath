import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import get_db
from app.core.roles import ROLE_ADMIN, ROLE_CODES
from app.models.entities import User

bearer = HTTPBearer(auto_error=False)

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 600_000).hex()
    return f'pbkdf2_sha256$600000${salt}${digest}'

def verify_password(password: str, encoded: str) -> bool:
    try:
        _, iterations, salt, expected = encoded.split('$')
        digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), int(iterations)).hex()
        return hmac.compare_digest(digest, expected)
    except (ValueError, TypeError):
        return False

def create_token(user: User):
    settings = get_settings()
    now = datetime.now(timezone.utc)
    return jwt.encode({'sub': str(user.id), 'ver': user.token_version, 'iat': now, 'exp': now + timedelta(minutes=settings.jwt_expire_minutes)}, settings.jwt_secret, algorithm='HS256')

def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    error = HTTPException(status_code=401, detail='登录已过期，请重新登录')
    if not credentials:
        raise error
    try:
        claims = jwt.decode(credentials.credentials, get_settings().jwt_secret, algorithms=['HS256'], options={'require': ['sub', 'exp', 'iat', 'ver']})
        user = db.get(User, int(claims['sub']))
        if not user or user.token_version != claims['ver']:
            raise error
        return user
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise error


def has_role(user: User, *codes: str) -> bool:
    """当前用户是否具备任一角色；admin 视为拥有全部权限。"""
    if not codes:
        return True
    owned = set(user.roles or [])
    return ROLE_ADMIN in owned or bool(owned & set(codes))


def _legacy_admin(user: User) -> bool:
    """历史 ADMIN_EMAILS 白名单兜底，避免已有部署和测试失效。"""
    return (user.email or '').lower() in set(get_settings().admin_emails)


def require_roles(*codes: str):
    """生成角色依赖：满足任一角色即通过；历史管理员白名单在含 admin 时兜底。"""
    invalid = set(codes) - set(ROLE_CODES)
    if invalid:
        raise ValueError(f'未知角色: {sorted(invalid)}')

    def checker(user: User = Depends(current_user)) -> User:
        if has_role(user, *codes):
            return user
        if ROLE_ADMIN in codes and _legacy_admin(user):
            return user
        detail = '仅管理员可访问该资源' if set(codes) == {ROLE_ADMIN} else '仅运营或管理员可访问该资源'
        raise HTTPException(status_code=403, detail=detail)

    return checker


# 兼容旧调用：require_admin 仍是“管理员”依赖
require_admin = require_roles(ROLE_ADMIN)


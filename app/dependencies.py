from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import get_async_session, User, WorkSpace
from app.database.requests import get_user_id
from app.auth.utils import decode_jwt

http_bearer = HTTPBearer()


def get_current_token_payload(
        credentials: HTTPAuthorizationCredentials = Depends(http_bearer)
) -> dict:
    token = credentials.credentials
    try:
        payload = decode_jwt(token=token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="token invalid")
    return payload


async def get_current_auth_user(
        session: AsyncSession = Depends(get_async_session),
        payload: dict = Depends(get_current_token_payload)
) -> User:
    user_id: int | None = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="token invalid"
        )
    user = await get_user_id(session, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="user not found"
        )
    return user


async def get_current_active_auth_user(
        user: User = Depends(get_current_auth_user)
) -> User:
    if user.is_active:
        return user
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="user inactive"
    )


async def get_current_workspace(
    current_user: User = Depends(get_current_active_auth_user),
    session: AsyncSession = Depends(get_async_session),
) -> WorkSpace | None:
    if current_user.workspace_id is None:
        return None
    workspace = await session.get(WorkSpace, current_user.workspace_id)
    return workspace


async def require_workspace(
    current_user: User = Depends(get_current_active_auth_user),
    session: AsyncSession = Depends(get_async_session),
) -> WorkSpace:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user has no workspace yet"
        )
    workspace = await session.get(WorkSpace, current_user.workspace_id)
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="workspace not found"
        )
    return workspace


async def require_admin(
    current_user: User = Depends(get_current_active_auth_user),
) -> User:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="admin permissions required"
        )
    return current_user

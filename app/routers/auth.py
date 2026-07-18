from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import get_async_session
from app.database.requests import (create_admin, user_auth,
                                    get_user_by_email, get_invitation_by_token,
                                    activate_user_by_token)
from app.dependencies import get_current_active_auth_user, get_current_token_payload
from app.py_models import CreateAdmin, UserLogin, ActivateAccount
from app.auth import utils as auth_utils
from app.auth.utils import validate_password
from app.database.models import User

router = APIRouter()


def _build_token_response(user: User) -> dict:
    jwt_payload = {
        "sub": str(user.id),
        "email": user.email,
    }
    token = auth_utils.encode_jwt(jwt_payload)
    return {
        "access_token": token,
        "token_type": "Bearer"
    }


@router.post("/register")
async def admin_register(admin: CreateAdmin, db: AsyncSession = Depends(get_async_session)):
    """Сценарий 1: регистрация администратора. Email должен быть свободен."""
    existing = await get_user_by_email(db, admin.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже зарегистрирован"
        )

    result = await create_admin(db, admin.email, admin.hashed_password,
                                  admin.surname, admin.name, admin.patronymic)

    token_data = _build_token_response(result)
    return {
        "id": result.id,
        "email": result.email,
        "name": result.name,
        "surname": result.surname,
        "patronymic": result.patronymic,
        "is_admin": result.is_admin,
        **token_data,
    }


@router.post("/login")
async def auth_user(user_data: UserLogin,
                    db: AsyncSession = Depends(get_async_session)):
    user = await user_auth(db, user_data.email)
    if not user or not user.hashed_password or not validate_password(
            password=user_data.password,
            hashed_password=user.hashed_password):
        raise HTTPException(status_code=401, detail="invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="user inactive")
    return _build_token_response(user)


@router.post("/activate")
async def activate_account(data: ActivateAccount,
                            db: AsyncSession = Depends(get_async_session)):
    """Сценарий 3: активация учётной записи сотрудника по пригласительной ссылке."""
    invitation = await get_invitation_by_token(db, data.token)
    if not invitation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="invitation not found or already used"
        )
    user = await activate_user_by_token(db, invitation, data.password)
    return _build_token_response(user)


@router.get("/users/me")
async def auth_user_check_self_info(
        payload=Depends(get_current_token_payload),
        user: User = Depends(get_current_active_auth_user)
):
    return {
        "id": user.id,
        "email": user.email,
        "surname": user.surname,
        "name": user.name,
        "patronymic": user.patronymic,
        "is_admin": user.is_admin,
        "workspace_id": user.workspace_id,
        "role_id": user.role_id,
        "logged_in_at": payload.get("iat"),
    }


@router.post("/logout")
async def logout(user: User = Depends(get_current_active_auth_user)):
    """Завершение сеанса работы пользователя.

    Аутентификация построена на JWT без хранения состояния на сервере,
    поэтому фактическое завершение сеанса выполняется на клиенте удалением
    токена. Эндпоинт подтверждает, что сеанс пользователя корректен и завершён.
    """
    return {"detail": "logged out"}

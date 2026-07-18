from fastapi import HTTPException, APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import get_async_session, User
from app.dependencies import require_admin
from app.py_models import InviteUser
from app.database.requests import (create_user, get_user_by_email,
                                    delete_user_by_id, get_users_by_workspace,
                                    create_invitation, get_all_roles)

router = APIRouter()


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "surname": user.surname,
        "name": user.name,
        "patronymic": user.patronymic,
        "role_id": user.role_id,
        "is_active": user.is_active,
        "is_admin": user.is_admin,
    }


@router.get("/user/view")  # просмотр сотрудников рабочего пространства
async def view_users(session: AsyncSession = Depends(get_async_session),
                     current_user: User = Depends(require_admin)):
    users = await get_users_by_workspace(session, current_user.workspace_id)
    return [_serialize_user(u) for u in users]


@router.get("/roles")  # справочник ролей сотрудников
async def list_roles(session: AsyncSession = Depends(get_async_session)):
    roles = await get_all_roles(session)
    return [{"role_id": r.role_id, "name": r.name} for r in roles]


@router.post("/user/create", status_code=status.HTTP_201_CREATED)
async def create_user_for_space(data: InviteUser,
                                session: AsyncSession = Depends(get_async_session),
                                current_user: User = Depends(require_admin)):
    """Сценарий 2: создание учётной записи сотрудника и генерация пригласительной ссылки."""
    existing = await get_user_by_email(session, data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Сотрудник с таким email уже добавлен")

    user = await create_user(
        session=session,
        surname=data.surname,
        name=data.name,
        email=data.email,
        workspace_id=current_user.workspace_id,
        role_id=data.role_id,
        patronymic=data.patronymic,
    )

    invitation = await create_invitation(session, user.id)

    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "surname": user.surname,
        "role_id": user.role_id,
        "invite_token": invitation.token_,
        "invite_link": f"/activate/{invitation.token_}",
    }


@router.delete("/user/del/{user_id}")
async def del_user_in_space(user_id: int,
                    session: AsyncSession = Depends(get_async_session),
                    current_user: User = Depends(require_admin)):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You can't delete yourself")

    user_to_delete = await session.get(User, user_id)
    if not user_to_delete or user_to_delete.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")

    await delete_user_by_id(session, user_id)
    return {
        "detail": f"User {user_to_delete.email} deleted"
    }

from fastapi import HTTPException, APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import get_async_session, User, WorkSpace
from app.dependencies import get_current_active_auth_user, require_admin, require_workspace
from app.py_models import CreateSpace, UpdateSpace
from app.database.requests import (create_space,
                                   assign_user_to_workspace,
                                   update_workspace_name_in_db)

router = APIRouter()


@router.post("/space/create")  # сценарий 1: создание рабочего пространства
async def create_work_space(space: CreateSpace,
                            session: AsyncSession = Depends(get_async_session),
                            current_user: User = Depends(get_current_active_auth_user)):
    if current_user.workspace_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="workspace already created for this user"
        )
    result = await create_space(session, space.name, space.description)
    await assign_user_to_workspace(session, current_user, result.workspace_id)
    return {
        "space_id": result.workspace_id,
        "name": result.name,
        "description": result.description,
        "date_make": result.date_make
    }


@router.get("/space/me")  # просмотр текущего рабочего пространства
async def get_my_space(workspace: WorkSpace = Depends(require_workspace)):
    return {
        "space_id": workspace.workspace_id,
        "name": workspace.name,
        "description": workspace.description,
        "date_make": workspace.date_make,
    }


@router.patch("/space/alter/{workspace_id}")  # управление параметрами рабочего пространства
async def alter_workspace_endpoint(data: UpdateSpace,
                           workspace_id: int,
                           session: AsyncSession = Depends(get_async_session),
                           current_user: User = Depends(require_admin)):
    if current_user.workspace_id != workspace_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="access is denied")

    space = await session.get(WorkSpace, workspace_id)
    if not space:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Space not found'
        )
    updated = await update_workspace_name_in_db(session, workspace_id, data.name)
    return {
        "workspace_id": updated.workspace_id,
        "new_name": updated.name
    }

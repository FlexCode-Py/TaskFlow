from fastapi import HTTPException, status, APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import get_async_session, User
from app.dependencies import require_admin
from app.py_models import AlterColumn, CreateColumn, DeleteColumn
from app.database.requests import (create_column, get_board_by_id,
                                   delete_columns, alter_name_column,
                                   get_column_by_id)

router = APIRouter()


@router.post("/boards/{board_id}/columns")  # управление колонками/создание
async def create_column_in_space(board_id: int,
                                 column: CreateColumn,
                                 session: AsyncSession = Depends(get_async_session),
                                 current_user: User = Depends(require_admin)):
    board = await get_board_by_id(session, board_id)
    if not board or board.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=403, detail="access is denied")
    result = await create_column(session=session,
                                 name=column.name,
                                 board_id=board_id)
    return {
        "column_id": result.column_id,
        "name": result.name,
        "board_id": result.boards_id
    }


@router.delete("/columns/del")  # управление колонками/удаление
async def del_column_in_space(column: DeleteColumn,
                              session: AsyncSession = Depends(get_async_session),
                              current_user: User = Depends(require_admin)):
    existing = await get_column_by_id(session, column.column_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Column not found')

    board = await get_board_by_id(session, existing.boards_id)
    if not board or board.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=403, detail="access is denied")

    await delete_columns(session=session, column_id=column.column_id)
    return {"detail": "column deleted"}


@router.patch("/alter_title/{column_id}")  # управление колонками/ред названия
async def alter_name(data: AlterColumn,
                            column_id: int,
                            session: AsyncSession = Depends(get_async_session),
                            current_user: User = Depends(require_admin),
                            ):
    column = await get_column_by_id(session, column_id)
    if not column:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Column not found'
        )

    board = await get_board_by_id(session, column.boards_id)
    if not board or board.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=403, detail="access is denied")

    updated = await alter_name_column(session, column_id, data.name)
    return {
        "column_id": updated.column_id,
        "name": updated.name,
        "board_id": updated.boards_id
    }

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import require_admin, require_workspace, get_current_active_auth_user
from app.py_models import CreateBoard
from app.database.models import get_async_session, User, WorkSpace
from app.database.requests import (create_board, create_default_columns,
                                    get_board_by_id, get_boards_by_workspace,
                                    get_board_full)

router = APIRouter()


@router.post("/create_board")  # создание доски (администратор)
async def board_create(board: CreateBoard,
                       session: AsyncSession = Depends(get_async_session),
                       workspace: WorkSpace = Depends(require_workspace),
                       current_user: User = Depends(require_admin)):
    result = await create_board(session=session,
                                  name=board.name,
                                  workspace_id=workspace.workspace_id,
                                  description=board.description)
    # Сценарий 1: для новой доски автоматически создаются колонки
    # «К выполнению», «В работе», «Готово»
    columns = await create_default_columns(session, result.board_id)
    return {
        "board_id": result.board_id,
        "name": result.name,
        "description": result.description,
        "workspace_id": result.workspace_id,
        "columns": [
            {"column_id": c.column_id, "name": c.name} for c in columns
        ],
    }


@router.get("/boards")  # список досок рабочего пространства
async def list_boards(session: AsyncSession = Depends(get_async_session),
                      workspace: WorkSpace = Depends(require_workspace)):
    boards = await get_boards_by_workspace(session, workspace.workspace_id)
    return [
        {
            "board_id": b.board_id,
            "name": b.name,
            "description": b.description,
        }
        for b in boards
    ]


@router.get("/boards/{board_id}")  # канбан-доска целиком: колонки + задачи
async def get_board(board_id: int,
                    session: AsyncSession = Depends(get_async_session),
                    current_user: User = Depends(get_current_active_auth_user)):
    board = await get_board_by_id(session, board_id)
    if not board or board.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="access is denied")

    data = await get_board_full(session, board_id)

    columns = []
    for column in data["columns"]:
        tasks = []
        for task in column["tasks"]:
            tasks.append({
                "task_id": task.task_id,
                "name": task.name,
                "description": task.description,
                "status": task.status,
                "priority_id": task.priority_id,
                "user_id": task.id,
                "date_start": task.date_start,
                "date_end": task.date_end,
            })
        columns.append({
            "column_id": column["column_id"],
            "name": column["name"],
            "tasks": tasks,
        })

    return {
        "board_id": data["board_id"],
        "name": data["name"],
        "description": data["description"],
        "workspace_id": data["workspace_id"],
        "columns": columns,
    }

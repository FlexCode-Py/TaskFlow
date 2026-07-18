from fastapi import HTTPException, APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.requests import (get_board_by_id, get_column_by_id,
                                    get_column_by_name_in_board,
                                    create_task_for_column, delete_task_by_id,
                                    get_task_by_id, get_tasks_by_user,
                                    move_task, create_comment, get_comments_by_task,
                                    get_all_priorities,
                                    DEFAULT_COLUMN_NAMES)
from app.dependencies import get_current_active_auth_user, require_admin
from app.py_models import (CreateTask, DeleteTask, CompleteTask,
                            RejectTask, MoveTask, CommentCreate)
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import get_async_session, User, Task

router = APIRouter()


def _serialize_task(task: Task) -> dict:
    return {
        "task_id": task.task_id,
        "name": task.name,
        "description": task.description,
        "status": task.status,
        "priority_id": task.priority_id,
        "user_id": task.id,
        "column_id": task.column_id,
        "date_start": task.date_start,
        "date_end": task.date_end,
        "date_make": task.date_make,
    }


async def _get_task_in_workspace(session: AsyncSession,
                                  task_id: int,
                                  workspace_id: int) -> Task:
    task = await get_task_by_id(session, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="task not found")

    column = await get_column_by_id(session, task.column_id)
    board = await get_board_by_id(session, column.boards_id) if column else None
    if not board or board.workspace_id != workspace_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="access is denied")

    return task


@router.get("/priorities")  # справочник приоритетов задач
async def list_priorities(session: AsyncSession = Depends(get_async_session)):
    priorities = await get_all_priorities(session)
    return [{"priority_id": p.priority_id, "name": p.name, "color": p.color} for p in priorities]


@router.post("/task/create", status_code=status.HTTP_201_CREATED)
async def create_task(task: CreateTask,
                      session: AsyncSession = Depends(get_async_session),
                      current_user: User = Depends(require_admin)):
    """Сценарий 4: создание задачи и назначение сотрудника (администратор)."""
    board = await get_board_by_id(session, task.board_id)
    if not board or board.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="access is denied")

    column_id = task.column_id
    if column_id is None:
        backlog_column = await get_column_by_name_in_board(
            session, task.board_id, DEFAULT_COLUMN_NAMES[0]
        )
        if not backlog_column:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="board has no default column, specify column_id explicitly"
            )
        column_id = backlog_column.column_id
    else:
        column = await get_column_by_id(session, column_id)
        if not column or column.boards_id != task.board_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid column_id")

    result = await create_task_for_column(
        session=session, name=task.name, description=task.description,
        date_start=task.date_start, date_end=task.date_end,
        priority_id=task.priority_id, user_id=task.user_id,
        column_id=column_id,
    )
    return _serialize_task(result)


@router.delete("/task/del")  # удаление задачи (администратор)
async def delete_task(task: DeleteTask,
                      session: AsyncSession = Depends(get_async_session),
                      current_user: User = Depends(require_admin)):
    await _get_task_in_workspace(session, task.task_id, current_user.workspace_id)
    await delete_task_by_id(session=session, task_id=task.task_id)
    return {"detail": "task deleted"}


@router.get("/task/my")  # просмотр назначенных задач (сотрудник)
async def get_my_tasks(session: AsyncSession = Depends(get_async_session),
                       current_user: User = Depends(get_current_active_auth_user)):
    tasks = await get_tasks_by_user(session, current_user.id)
    return [_serialize_task(t) for t in tasks]


@router.get("/task/{task_id}")  # карточка задачи с комментариями
async def get_task_detail(task_id: int,
                          session: AsyncSession = Depends(get_async_session),
                          current_user: User = Depends(get_current_active_auth_user)):
    task = await _get_task_in_workspace(session, task_id, current_user.workspace_id)
    comments = await get_comments_by_task(session, task_id)
    data = _serialize_task(task)
    data["comments"] = [
        {
            "comment_id": c.comment_id,
            "text": c.text,
            "date_make": c.date_make,
            "user_id": c.id,
        }
        for c in comments
    ]
    return data


@router.post("/task/{task_id}/comments")  # оставление комментария к задаче
async def add_comment(task_id: int,
                      data: CommentCreate,
                      session: AsyncSession = Depends(get_async_session),
                      current_user: User = Depends(get_current_active_auth_user)):
    await _get_task_in_workspace(session, task_id, current_user.workspace_id)
    comment = await create_comment(session, task_id, current_user.id, data.text)
    return {
        "comment_id": comment.comment_id,
        "text": comment.text,
        "date_make": comment.date_make,
        "user_id": comment.id,
    }


@router.patch("/task/{task_id}/take")  # сценарий 5: сотрудник берёт задачу в работу
async def take_task(task_id: int,
                    session: AsyncSession = Depends(get_async_session),
                    current_user: User = Depends(get_current_active_auth_user)):
    task = await _get_task_in_workspace(session, task_id, current_user.workspace_id)

    if task.id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="you are not assigned to this task")
    if task.status != "Создана":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="task cannot be taken from its current status")

    column = await get_column_by_id(session, task.column_id)
    board = await get_board_by_id(session, column.boards_id)
    target_column = await get_column_by_name_in_board(session, board.board_id, DEFAULT_COLUMN_NAMES[1])

    updated = await move_task(session, task,
                              column_id=target_column.column_id if target_column else None,
                              status="В работе")
    return _serialize_task(updated)


@router.patch("/task/{task_id}/complete")  # сценарий 5: сотрудник отмечает задачу выполненной
async def complete_task(task_id: int,
                        data: CompleteTask,
                        session: AsyncSession = Depends(get_async_session),
                        current_user: User = Depends(get_current_active_auth_user)):
    task = await _get_task_in_workspace(session, task_id, current_user.workspace_id)

    if task.id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="you are not assigned to this task")
    if task.status != "В работе":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="task cannot be completed from its current status")

    column = await get_column_by_id(session, task.column_id)
    board = await get_board_by_id(session, column.boards_id)
    target_column = await get_column_by_name_in_board(session, board.board_id, DEFAULT_COLUMN_NAMES[2])

    updated = await move_task(session, task,
                              column_id=target_column.column_id if target_column else None,
                              status="Выполнена")

    if data.comment and data.comment.strip():
        await create_comment(session, task_id, current_user.id, data.comment.strip())

    return _serialize_task(updated)


@router.patch("/task/{task_id}/accept")  # сценарий 6: приёмка задачи администратором
async def accept_task(task_id: int,
                      session: AsyncSession = Depends(get_async_session),
                      current_user: User = Depends(require_admin)):
    task = await _get_task_in_workspace(session, task_id, current_user.workspace_id)

    if task.status != "Выполнена":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="only completed tasks can be accepted")

    updated = await move_task(session, task, status="Принята")
    return _serialize_task(updated)


@router.patch("/task/{task_id}/reject")  # сценарий 6: отправка задачи на доработку
async def reject_task(task_id: int,
                      data: RejectTask,
                      session: AsyncSession = Depends(get_async_session),
                      current_user: User = Depends(require_admin)):
    task = await _get_task_in_workspace(session, task_id, current_user.workspace_id)

    if task.status != "Выполнена":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                            detail="only completed tasks can be sent back for revision")

    column = await get_column_by_id(session, task.column_id)
    board = await get_board_by_id(session, column.boards_id)
    target_column = await get_column_by_name_in_board(session, board.board_id, DEFAULT_COLUMN_NAMES[1])

    updated = await move_task(session, task,
                              column_id=target_column.column_id if target_column else None,
                              status="В работе")
    await create_comment(session, task_id, current_user.id, data.comment.strip())
    return _serialize_task(updated)


@router.patch("/task/{task_id}/move")  # перемещение задачи между колонками (drag&drop, администратор)
async def move_task_endpoint(task_id: int,
                             data: MoveTask,
                             session: AsyncSession = Depends(get_async_session),
                             current_user: User = Depends(require_admin)):
    task = await _get_task_in_workspace(session, task_id, current_user.workspace_id)

    target_column = await get_column_by_id(session, data.column_id)
    if not target_column:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="column not found")

    board = await get_board_by_id(session, target_column.boards_id)
    if not board or board.workspace_id != current_user.workspace_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="access is denied")

    updated = await move_task(session, task, column_id=data.column_id)
    return _serialize_task(updated)

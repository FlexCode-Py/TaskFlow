import secrets
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (User, Task, ColumnBoard,
                                 WorkSpace, Priority, KanbanBoard,
                                 Role, Comment, Invitation,
                                 async_session_maker)

from app.auth import utils as auth_utils

DEFAULT_COLUMN_NAMES = ["К выполнению", "В работе", "Готово"]


# ===================== Пользователи / аутентификация =====================

async def create_admin(session: AsyncSession,
                       email: str,
                       hashed_password: str,
                       surname: str,
                       name: str,
                       patronymic: str | None) -> User:
    admin = User(
        surname=surname,
        name=name,
        email=email,
        hashed_password=auth_utils.hash_password(hashed_password),
        patronymic=patronymic,
        is_active=True,
        is_admin=True,
    )
    session.add(admin)
    await session.commit()
    await session.refresh(admin)
    return admin


async def user_auth(session: AsyncSession,
                    email: str) -> User | None:
    result = await session.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_user_id(session: AsyncSession, user_id) -> User | None:
    return await session.get(User, user_id)


async def create_user(session: AsyncSession,
                      surname: str,
                      name: str,
                      email: str,
                      workspace_id: int,
                      role_id: int | None = None,
                      password: str | None = None,
                      patronymic: str | None = None
                      ) -> User:
    user = User(
        surname=surname,
        name=name,
        email=email,
        hashed_password=auth_utils.hash_password(password) if password else None,
        patronymic=patronymic,
        workspace_id=workspace_id,
        role_id=role_id,
        is_active=bool(password),
        is_admin=False,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def delete_user_by_id(db: AsyncSession,
                            user_id: int
                            ) -> bool:
    user = await db.get(User, user_id)
    if not user:
        return False
    await db.delete(user)
    await db.commit()
    return True


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def get_users_by_workspace(session: AsyncSession,
                                 workspace_id: int) -> list[User]:
    result = await session.execute(
        select(User).where(User.workspace_id == workspace_id)
    )
    return list(result.scalars().all())


# ===================== Приглашения / активация =====================

async def create_invitation(session: AsyncSession, user_id: int) -> Invitation:
    token = secrets.token_urlsafe(32)
    invitation = Invitation(token_=token, id=user_id)
    session.add(invitation)
    await session.commit()
    await session.refresh(invitation)
    return invitation


async def get_invitation_by_token(session: AsyncSession, token: str) -> Invitation | None:
    result = await session.execute(
        select(Invitation).where(Invitation.token_ == token)
    )
    return result.scalar_one_or_none()


async def activate_user_by_token(session: AsyncSession,
                                 invitation: Invitation,
                                 password: str) -> User:
    user = await session.get(User, invitation.id)
    user.hashed_password = auth_utils.hash_password(password)
    user.is_active = True
    await session.delete(invitation)
    await session.commit()
    await session.refresh(user)
    return user


# ===================== Рабочее пространство =====================

async def create_space(session: AsyncSession,
                       name: str,
                       description: str | None = None) -> WorkSpace:
    workspace = WorkSpace(
        name=name,
        description=description
    )
    session.add(workspace)
    await session.commit()
    await session.refresh(workspace)
    return workspace


async def assign_user_to_workspace(
    db: AsyncSession,
    user: User,
    workspace_id: int,
) -> None:
    user.workspace_id = workspace_id
    await db.commit()


async def update_workspace_name_in_db(session: AsyncSession,
                             workspace_id: int,
                             name: str) -> WorkSpace | None:
    space = await session.get(WorkSpace, workspace_id)
    if not space:
        return None
    space.name = name
    await session.commit()
    await session.refresh(space)
    return space


# ===================== Канбан-доска / колонки =====================

async def create_board(session: AsyncSession,
                       name: str,
                       workspace_id: int,
                       description: str | None = None) -> KanbanBoard:
    board = KanbanBoard(
        name=name,
        description=description,
        workspace_id=workspace_id
    )
    session.add(board)
    await session.commit()
    await session.refresh(board)
    return board


async def get_board_by_id(session: AsyncSession,
                          board_id: int
        ) -> KanbanBoard | None:
    return await session.get(KanbanBoard, board_id)


async def get_boards_by_workspace(session: AsyncSession,
                                  workspace_id: int) -> list[KanbanBoard]:
    result = await session.execute(
        select(KanbanBoard).where(KanbanBoard.workspace_id == workspace_id)
    )
    return list(result.scalars().all())


async def create_column(session: AsyncSession,
                        name: str,
                        board_id: int
                        ) -> ColumnBoard:
    column = ColumnBoard(
        name=name,
        boards_id=board_id
    )
    session.add(column)
    await session.commit()
    await session.refresh(column)
    return column


async def create_default_columns(session: AsyncSession,
                                 board_id: int) -> list[ColumnBoard]:
    """Создаёт стандартные колонки канбан-доски: К выполнению / В работе / Готово."""
    columns = []
    for col_name in DEFAULT_COLUMN_NAMES:
        column = ColumnBoard(name=col_name, boards_id=board_id)
        session.add(column)
        columns.append(column)
    await session.commit()
    for column in columns:
        await session.refresh(column)
    return columns


async def get_column_by_id(session: AsyncSession, column_id: int) -> ColumnBoard | None:
    return await session.get(ColumnBoard, column_id)


async def get_columns_by_board(session: AsyncSession, board_id: int) -> list[ColumnBoard]:
    result = await session.execute(
        select(ColumnBoard).where(ColumnBoard.boards_id == board_id)
    )
    return list(result.scalars().all())


async def get_column_by_name_in_board(session: AsyncSession,
                                      board_id: int,
                                      name: str) -> ColumnBoard | None:
    result = await session.execute(
        select(ColumnBoard).where(
            ColumnBoard.boards_id == board_id,
            ColumnBoard.name == name
        )
    )
    return result.scalar_one_or_none()


async def delete_columns(session: AsyncSession,
                         column_id: int) -> bool:
    column = await session.get(ColumnBoard, column_id)
    if not column:
        return False
    await session.delete(column)
    await session.commit()
    return True


async def alter_name_column(session: AsyncSession,
                            column_id: int,
                            name: str) -> ColumnBoard | None:
    column = await session.get(ColumnBoard, column_id)
    if not column:
        return None
    column.name = name
    await session.commit()
    await session.refresh(column)
    return column


# ===================== Задачи =====================

def _parse_datetime(value: str | None) -> datetime | None:
    if not value or not value.strip():
        return None
    return datetime.strptime(value, "%d/%m/%Y %H:%M:%S")


async def create_task_for_column(session: AsyncSession,
                                 name: str,
                                 description: str | None,
                                 date_start: str | None,
                                 priority_id: int,
                                 user_id: int,
                                 column_id: int,
                                 date_end: str | None = None
                                 ) -> Task:
    task = Task(
        name=name,
        description=description,
        date_start=_parse_datetime(date_start),
        date_end=_parse_datetime(date_end),
        priority_id=priority_id,
        id=user_id,
        column_id=column_id,
        status="Создана"
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


async def get_task_by_id(session: AsyncSession, task_id: int) -> Task | None:
    return await session.get(Task, task_id)


async def get_tasks_by_column(session: AsyncSession, column_id: int) -> list[Task]:
    result = await session.execute(
        select(Task).where(Task.column_id == column_id)
    )
    return list(result.scalars().all())


async def get_tasks_by_user(session: AsyncSession, user_id: int) -> list[Task]:
    result = await session.execute(
        select(Task).where(Task.id == user_id)
    )
    return list(result.scalars().all())


async def move_task(session: AsyncSession,
                    task: Task,
                    column_id: int | None = None,
                    status: str | None = None) -> Task:
    if column_id is not None:
        task.column_id = column_id
    if status is not None:
        task.status = status
    await session.commit()
    await session.refresh(task)
    return task


async def delete_task_by_id(session: AsyncSession,
                         task_id: int) -> bool:
    task = await session.get(Task, task_id)
    if not task:
        return False
    await session.delete(task)
    await session.commit()
    return True


async def get_board_full(session: AsyncSession, board_id: int) -> dict | None:
    """Возвращает доску со всеми колонками и задачами для отрисовки канбана."""
    board = await session.get(KanbanBoard, board_id)
    if not board:
        return None
    columns = await get_columns_by_board(session, board_id)
    columns_data = []
    for column in columns:
        tasks = await get_tasks_by_column(session, column.column_id)
        columns_data.append({
            "column_id": column.column_id,
            "name": column.name,
            "tasks": tasks,
        })
    return {
        "board_id": board.board_id,
        "name": board.name,
        "description": board.description,
        "workspace_id": board.workspace_id,
        "columns": columns_data,
    }


# ===================== Комментарии =====================

async def create_comment(session: AsyncSession,
                         task_id: int,
                         user_id: int,
                         text: str) -> Comment:
    comment = Comment(text=text, task_id=task_id, id=user_id)
    session.add(comment)
    await session.commit()
    await session.refresh(comment)
    return comment


async def get_comments_by_task(session: AsyncSession, task_id: int) -> list[Comment]:
    result = await session.execute(
        select(Comment).where(Comment.task_id == task_id).order_by(Comment.date_make)
    )
    return list(result.scalars().all())


# ===================== Приоритеты / роли =====================

async def get_all_priorities(session: AsyncSession) -> list[Priority]:
    result = await session.execute(select(Priority))
    return list(result.scalars().all())


async def get_all_roles(session: AsyncSession) -> list[Role]:
    result = await session.execute(select(Role))
    return list(result.scalars().all())

from collections.abc import AsyncGenerator
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine, AsyncSession
from sqlalchemy import (Column, String, Text, DateTime,
                        Boolean, ForeignKey)
from sqlalchemy.sql import func
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATABASE_URL = f"sqlite+aiosqlite:///{os.path.join(BASE_DIR, 'db.sqlite3')}"

class Base(AsyncAttrs, DeclarativeBase):
    pass

class Priority(Base):
    __tablename__ = 'priority'

    priority_id: Mapped[int] = mapped_column(primary_key=True)
    name = Column(String(100))
    color = Column(String(30), nullable=True)

class WorkSpace(Base):
    __tablename__ = 'workspace'

    workspace_id: Mapped[int] = mapped_column(primary_key=True)
    name = Column(String(100))
    description = Column(Text, nullable=True)
    date_make = Column(DateTime, server_default=func.now())

class KanbanBoard(Base):
    __tablename__ = 'kanbanboard'

    board_id: Mapped[int] = mapped_column(primary_key=True)
    name = Column(String(150))
    description = Column(Text, nullable=True)
    date_make = Column(DateTime, server_default=func.now())
    workspace_id: Mapped[int] = mapped_column(ForeignKey('workspace.workspace_id'))

class ColumnBoard(Base):
    __tablename__ = 'columnboard'

    column_id: Mapped[int] = mapped_column(primary_key=True)
    name = Column(String(100))
    boards_id: Mapped[int] = mapped_column(ForeignKey('kanbanboard.board_id'), nullable=True)
    date_make = Column(DateTime, server_default=func.now())

class Role(Base):
    __tablename__ = 'role'

    role_id: Mapped[int] = mapped_column(primary_key=True)
    name = Column(String(100))

class User(Base):
    __tablename__ = 'user'

    id: Mapped[int] = mapped_column(primary_key=True)
    surname = Column(String(100))
    name = Column(String(100))
    patronymic = Column(String(100), nullable=True)
    email: Mapped[str] = mapped_column(String(length=320), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(length=1024), nullable=True)
    date_register = Column(DateTime, server_default=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, server_default="0")
    workspace_id: Mapped[int] = mapped_column(ForeignKey('workspace.workspace_id'), nullable=True)
    role_id: Mapped[int] = mapped_column(ForeignKey('role.role_id'), nullable=True)

class Task(Base):
    __tablename__ = 'task'

    task_id: Mapped[int] = mapped_column(primary_key=True)
    name = Column(String(200))
    description = Column(Text, nullable=True)
    date_make = Column(DateTime, server_default=func.now())
    date_start = Column(DateTime, nullable=True)
    date_end = Column(DateTime, nullable=True)
    status = Column(String(100), default='created')
    priority_id: Mapped[int] = mapped_column(ForeignKey('priority.priority_id'), default=2)
    id: Mapped[int] = mapped_column(ForeignKey('user.id'), nullable=True)
    column_id: Mapped[int] = mapped_column(ForeignKey('columnboard.column_id'))

class Comment(Base):
    __tablename__ = 'comment'

    comment_id: Mapped[int] = mapped_column(primary_key=True)
    text = Column(Text)
    date_make = Column(DateTime, server_default=func.now())
    task_id: Mapped[int] = mapped_column(ForeignKey('task.task_id'))
    id: Mapped[int] = mapped_column(ForeignKey('user.id'))

class Invitation(Base):
    __tablename__ = 'invitation'

    invitation_id: Mapped[int] = mapped_column(primary_key=True)
    token_ = Column(String(255))
    date_make = Column(DateTime, server_default=func.now())
    id: Mapped[int] = mapped_column(ForeignKey('user.id'))

engine = create_async_engine(DATABASE_URL)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session

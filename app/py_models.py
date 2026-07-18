from pydantic import BaseModel, field_validator, Field, EmailStr
from pydantic import ConfigDict


class CreateAdmin(BaseModel):
    surname: str
    name: str
    patronymic: str | None = None
    email: EmailStr
    hashed_password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    model_config = ConfigDict(strict=True)
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    surname: str
    name: str
    patronymic: str | None = None
    role_id: int | None = None


class UserRead(BaseModel):
    surname: str
    name: str
    patronymic: str | None = None
    email: EmailStr
    role_id: int | None = None
    is_active: bool | None = True


class CreateSpace(BaseModel):
    name: str = Field(..., max_length=100)
    description: str | None = None

    @field_validator("name")
    @classmethod
    def name_space(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('work space name cannot be empty')
        if len(v) <= 1:
            raise ValueError('The name must be longer than one character')
        return v


class UpdateSpace(BaseModel):
    name: str = Field(..., max_length=100)

    @field_validator("name")
    @classmethod
    def name_space(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('work space name cannot be empty')
        return v


class CreateBoard(BaseModel):
    name: str = Field(..., max_length=150)
    description: str | None = None

    @field_validator("name")
    @classmethod
    def name_space(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('work space name cannot be empty')
        return v


class CreateColumn(BaseModel):
    name: str = Field(..., max_length=150)

    @field_validator("name")
    @classmethod
    def name_column(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('column name cannot be empty')
        return v


class AlterColumn(BaseModel):
    name: str = Field(..., max_length=150)


class DeleteColumn(BaseModel):
    column_id: int


class CreateTask(BaseModel):
    name: str = Field(..., max_length=200)
    description: str | None = None
    date_start: str | None = None
    date_end: str | None = None
    priority_id: int = 2
    user_id: int
    board_id: int
    column_id: int | None = None

    @field_validator("name")
    @classmethod
    def name_task(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('task name cannot be empty')
        return v


class DeleteTask(BaseModel):
    task_id: int


# ===== Приглашения / активация =====

class InviteUser(BaseModel):
    email: EmailStr
    surname: str
    name: str
    patronymic: str | None = None
    role_id: int | None = None


class ActivateAccount(BaseModel):
    token: str
    password: str = Field(..., min_length=6)

    @field_validator("password")
    @classmethod
    def password_latin(cls, v: str) -> str:
        if not v.isascii():
            raise ValueError('password must contain only latin characters')
        return v


# ===== Комментарии =====

class CommentCreate(BaseModel):
    text: str = Field(..., min_length=1)


# ===== Жизненный цикл задачи =====

class CompleteTask(BaseModel):
    comment: str | None = None


class RejectTask(BaseModel):
    comment: str = Field(..., min_length=1)


class MoveTask(BaseModel):
    column_id: int

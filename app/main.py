from fastapi import FastAPI
from app.routers.auth import router as auth_router
from app.routers.boards import router as boards_router
from app.routers.columns import router as columns_router
from app.routers.space import router as space_router
from app.routers.tasks import router as tasks_router
from app.routers.users import router as users_router
from app.routers.pages import router as pages_router
from fastapi.staticfiles import StaticFiles

app = FastAPI()

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)

app.include_router(auth_router, prefix='/auth', tags=['auth'])
app.include_router(boards_router, prefix='/routers/board', tags=['board'])
app.include_router(columns_router, prefix='/routers/column', tags=['column'])
app.include_router(space_router, prefix='/routers/space', tags=['space'])
app.include_router(tasks_router, prefix='/routers/task', tags=['task'])
app.include_router(users_router, prefix='/routers/user', tags=['user'])
app.include_router(pages_router)








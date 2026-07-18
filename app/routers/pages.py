from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.core.templates import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def start_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="start.html"
    )


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html"
    )


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register.html"
    )


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html"
    )


@router.get("/activate/{token}", response_class=HTMLResponse)
async def activate_page(request: Request, token: str):
    return templates.TemplateResponse(
        request=request,
        name="activate.html"
    )

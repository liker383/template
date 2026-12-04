import os
import re
import traceback

from fastapi import APIRouter, Depends, FastAPI, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from hypercorn.middleware import ProxyFixMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.admin import setup_admin
from app.admin.auth import MyAuthProvider
from app.core import cfg, get_alert_logger, get_token_data
from app.crud import AlchemyEvents  # НЕ УДАЛЯТЬ!
from app.routes import router
from app.utils.redis import Redis

logger = get_alert_logger(
    os.path.splitext(os.path.basename(__file__))[0], os.path.dirname(__file__)
)

Redis.save_secret_key(cfg.fastcore.secretkey)


app = FastAPI(
    title=f"{cfg.db.project.name} API",
    description="API проекта",
    version="1.0.0",
    root_path=cfg.fastcore.root_path,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Полный traceback — только в лог (и в Telegram-алерт). Клиенту отдаём
    # общее сообщение, чтобы не лечить внутренние детали.
    logger.error("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "display_message": "Внутренняя ошибка сервера",
        },
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1",
        "http://localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# SESSION (cookie для CORS)
# =========================
app.add_middleware(
    SessionMiddleware,
    secret_key=cfg.fastcore.secretkey,
    max_age=60 * 60 * 4,
    same_site="none",  # обязательно для кросс-домена
    https_only=True,  # это Secure=True
)


app.mount("/static", StaticFiles(directory=cfg.fastcore.static_path), name="static")
templates = Jinja2Templates(directory=cfg.fastcore.templates_path)
setup_admin(app)
app.include_router(router)


@app.get("/", response_class=RedirectResponse, status_code=302)
async def read_root():
    return f"{cfg.fastcore.root_path}/admin"


@app.get("/auth")
async def nginx_auth(request: Request, data=Depends(get_token_data)):

    uri = request.headers.get("x-original-uri")
    if not uri:
        raise HTTPException(status_code=403)
    m = re.search(r"/(?:webrtc|playback)/(\d+)(?:/|$)", uri)
    if not m:
        raise HTTPException(status_code=403)


@app.get("/docs", include_in_schema=False)
async def custom_swagger(
    request: Request, user=Depends(MyAuthProvider.authenticate)
) -> HTMLResponse:
    if isinstance(user, RedirectResponse):
        return user
    if not user.is_admin:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "No access to docs",
                "display_message": "Доступ к документации запрещен",
            },
        )
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Docs",
    )


@app.get("/openapi.json", include_in_schema=False)
async def openapi(request: Request):
    return JSONResponse(
        get_openapi(
            title=app.title,
            version=app.version,
            routes=app.routes,
        )
    )


@app.middleware("http")
async def force_https_scheme(request: Request, call_next):
    if request.headers.get("x-forwarded-proto") == "https":
        request.scope["scheme"] = "https"
    return await call_next(request)

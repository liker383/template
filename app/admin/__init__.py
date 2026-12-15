from fastapi import FastAPI
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from starlette_admin import DropDown, I18nConfig, TimezoneConfig
from starlette_admin.contrib.sqla import Admin
from starlette_admin.theme import ClassMap, DefaultTheme, TablerSettings

from app.core import cfg
from app.db import async_engine
from app.models import Account, ApiKeys, User

from .account import AccountAdminView
from .api_keys import ApiKeysAdminView
from .auth import MyAuthProvider
from .user import UserAdminView


class MyClasses(ClassMap):
    classes = {
        "list.table": "table table-vcenter card-table table-sm",
        "detail.table": "table table-bordered table-vcenter table-mobile-md table-sm",
    }


class MyTheme(DefaultTheme):
    def get_class_map(self) -> ClassMap:
        return MyClasses()


def setup_admin(app: FastAPI):

    def static(name: str):
        return lambda request: str(request.url_for("admin:static", path=name))

    admin = Admin(
        session_provider=async_engine,
        base_url="/admin",
        title=f"{cfg.db.project.name}",
        route_name="admin",
        debug=False,
        auth_provider=MyAuthProvider(),
        secret_key=cfg.fastcore.secretkey,
        i18n_config=I18nConfig(default_locale="ru"),
        middlewares=[Middleware(SessionMiddleware, secret_key=cfg.fastcore.secretkey)],
        templates_dir=str(cfg.fastcore.templates_path) + "/starlette_admin",
        static_dir=str(cfg.fastcore.static_path) + "/starlette_admin",
        theme=MyTheme(
            settings=TablerSettings(
                base="slate", primary="blue", radius=1, mode="light"
            )
        ),
        logo_url=static("css/logo.png"),
        favicon_url=static("css/favicon.png"),
    )

    admin_org = DropDown(
        "Организации",
        icon="fa-solid fa-building",
        always_open=False,
        views=[
            AccountAdminView(Account),
            UserAdminView(User),
            ApiKeysAdminView(ApiKeys),
        ],
    )

    admin.add_view(admin_org)
    admin.mount_to(app)

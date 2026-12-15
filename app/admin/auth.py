from fastapi import Header, HTTPException, Request
from starlette_admin.auth import AdminUser, AuthProvider
from starlette_admin.exceptions import FormValidationError, LoginFailed

from app.core.security import verify_password
from app.crud import UserWorkASync


class MyAuthProvider(AuthProvider):
    async def login(self, username, password, remember_me, request):
        if len(username) < 3:
            raise FormValidationError({"username": "Минимум 3 символа"})

        user = await UserWorkASync.get_admin_user_by_username(username=username)
        if user and verify_password(password, user.hashed_password) and user.is_active:
            request.session.update(
                {
                    "user": username,
                }
            )
            return None
        raise LoginFailed("Неверное имя пользователя или пароль")

    async def authenticate(self, request) -> AdminUser | None:
        username = request.session.get("user")
        if not username:
            return None

        user = await UserWorkASync.get_admin_user_by_username(username=username)
        if not user or not user.is_active or not user.is_admin:
            request.session.clear()
            return None

        return AdminUser(username=username)

    async def logout(self, request):
        request.session.clear()

    @staticmethod
    async def verify_external_token(request: Request, x_external_token: str = Header()):
        xff = request.headers.get("x-forwarded-for")
        real_ip = request.headers.get("x-real-ip", "").strip()
        if real_ip:
            client_ip = real_ip
        else:
            client_ip = request.client.host
        # logger.error(f"client_ip: {client_ip}")
        # client_ip = "10.10.10.10"
        key = await UserWorkASync.verify_api_key(ip=client_ip, token=x_external_token)
        if not key:
            raise HTTPException(
                status_code=403,
                detail={"error": "IP not allowed", "display_message": "IP не разрешен"},
            )
        return True

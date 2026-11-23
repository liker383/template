from starlette.requests import Request


def is_create_request(request: Request) -> bool:
    """
    Проверяет, тип запроса create или edit
    """
    path = request.url.path

    return path.endswith("/create")

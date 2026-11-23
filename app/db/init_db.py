import psycopg2
from psycopg2.errors import DuplicateDatabase, DuplicateObject
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from app.core import cfg

settings = cfg.db.project
# Суперпользователь PostgreSQL и новый пароль для него
SUPERUSER = "postgres"
OLD_PASSWORD = "temp123"
NEW_SUPER_PASSWORD = settings.password

# Новый пользователь и база для проекта
PROJECT_USER = settings.user
PROJECT_PASSWORD = settings.password
PROJECT_DB = settings.name
PROJECT_SCHEMA = settings.schema_project

# Подключаемся к postgres как суперпользователь
conn = psycopg2.connect(dbname="postgres", user=SUPERUSER, password=OLD_PASSWORD)
conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cur = conn.cursor()

# Смена пароля суперпользователя
cur.execute(f"ALTER USER {SUPERUSER} WITH PASSWORD '{NEW_SUPER_PASSWORD}';")
print(f"Пароль суперпользователя '{SUPERUSER}' изменён.")

# Создание нового пользователя проекта
try:
    cur.execute(f"CREATE USER {PROJECT_USER} WITH PASSWORD '{PROJECT_PASSWORD}';")
    print(f"Пользователь проекта '{PROJECT_USER}' создан.")
except DuplicateObject:
    print(f"Пользователь проекта '{PROJECT_USER}' был создан ранее.")

# Создание базы проекта и назначение владельцем
try:
    cur.execute(f"CREATE DATABASE {PROJECT_DB} OWNER {PROJECT_USER};")
    print(f"База данных '{PROJECT_DB}' создана с владельцем '{PROJECT_USER}'.")
except DuplicateDatabase:
    print(f"База данных '{PROJECT_DB}' создана ранее с владельцем '{PROJECT_USER}'.")

cur.close()
conn.close()

conn = psycopg2.connect(dbname=PROJECT_DB, user=SUPERUSER, password=NEW_SUPER_PASSWORD)
conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cur = conn.cursor()

# Создаем расширение PostGIS (необходимо для GeoAlchemy)
try:
    cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
    print("Расширение PostGIS установлено.")
except Exception as e:
    print(f"Ошибка при установке PostGIS: {e}")
    print("Убедитесь, что пакет postgis установлен в PostgreSQL.")

# Создаем схему проекта
cur.execute(
    f"CREATE SCHEMA IF NOT EXISTS {PROJECT_SCHEMA} AUTHORIZATION {PROJECT_USER};"
)
print(f"Схема '{PROJECT_SCHEMA}' создана или уже существует.")

# Даем права на использование схемы пользователю проекта
cur.execute(f"GRANT ALL ON SCHEMA {PROJECT_SCHEMA} TO {PROJECT_USER};")
print(f"Права на схему '{PROJECT_SCHEMA}' предоставлены пользователю '{PROJECT_USER}'.")

# Устанавливаем схему по умолчанию для пользователя (опционально)
cur.execute(f"ALTER USER {PROJECT_USER} SET search_path TO {PROJECT_SCHEMA}, public;")
print(f"Поисковый путь для пользователя '{PROJECT_USER}' установлен.")

cur.close()
conn.close()

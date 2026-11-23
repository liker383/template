#!/bin/bash
set -euo pipefail
echo "На сервер должно быть зарегистрировано доменное имя, на которое автоматически установится https сертификат"
# Функция для проверки формата домена
validate_domain() {
    if [[ $1 =~ ^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$ ]]; then
        return 0
    else
        return 1
    fi
}

# Проверка порта
validate_port() {
    [[ $1 =~ ^[0-9]+$ ]] && [ "$1" -ge 1 ] && [ "$1" -le 65535 ]
}

# Проверка имени проекта: латиница в нижнем регистре, цифры и _, начинается с буквы.
# Это имя используется как префикс в .env (db__<name>__...), имя systemd-сервиса,
# имя nginx-сайта и префикс маршрутов приложения — должно совпадать с полем
# db.<name> в app/core/config/config_db.py и root_path приложения.
validate_name() {
    [[ $1 =~ ^[a-z][a-z0-9_]*$ ]]
}

# Замена или добавление переменной в .env
set_env() {
    local key="$1" val="$2"
    if grep -qE "^${key}[[:space:]]*=" .env; then
        sed -i "s|^${key}[[:space:]]*=[[:space:]]*.*|${key}='${val}'|" .env
    else
        echo "${key}='${val}'" >> .env
    fi
}

# Запрос ввода с проверкой
while true; do
    read -p "Введите имя проекта (латиница в нижнем регистре, напр. hotspot): " PROJECT_NAME
    if [ -z "$PROJECT_NAME" ]; then
        echo "Ошибка: имя проекта не может быть пустым"
    elif ! validate_name "$PROJECT_NAME"; then
        echo "Ошибка: только латиница в нижнем регистре, цифры и _, начиная с буквы"
    else
        break
    fi
done
echo

while true; do
    read -p "Введите доменное имя сервера (например, example.com): " PROJECT_URL

    if [ -z "$PROJECT_URL" ]; then
        echo "Ошибка: доменное имя не может быть пустым"
    elif ! validate_domain "$PROJECT_URL"; then
        echo "Ошибка: неверный формат доменного имени"
    else
        break
    fi
done
echo

read -p "Введите нового пользователя для базы данных: " DB_USERNAME
echo

read -p "Введите пароль для базы данных: " REDIS_PASSWORD
echo

while true; do
    read -p "Порт PostgreSQL [5432]: " DB_PORT
    DB_PORT="${DB_PORT:-5432}"
    validate_port "$DB_PORT" && break
    echo "Ошибка: неверный порт"
done
echo

while true; do
    read -p "Порт PgBouncer, через который работает приложение [6432]: " PGB_PORT
    PGB_PORT="${PGB_PORT:-6432}"
    if ! validate_port "$PGB_PORT"; then
        echo "Ошибка: неверный порт"
    elif [ "$PGB_PORT" = "$DB_PORT" ]; then
        echo "Ошибка: порт PgBouncer должен отличаться от порта PostgreSQL"
    else
        break
    fi
done
echo

FASTCORE_SECRETKEY=$(openssl rand -base64 32)
cp .env.template .env
# Ключи логина — фиксированный подключ pydantic (db.project / fastcore).
sed -i "s|^db__project__USER[[:space:]]*=[[:space:]]*.*|db__project__USER='$DB_USERNAME'|" .env
sed -i "s|^db__project__PASSWORD[[:space:]]*=[[:space:]]*.*|db__project__PASSWORD='$REDIS_PASSWORD'|" .env
sed -i "s|^fastcore__URL[[:space:]]*=[[:space:]]*.*|fastcore__URL='https://$PROJECT_URL'|" .env
sed -i "s|^fastcore__secretkey[[:space:]]*=[[:space:]]*.*|fastcore__secretkey='$FASTCORE_SECRETKEY'|" .env
sed -i "s|^redis__PASSWORD[[:space:]]*=[[:space:]]*.*|redis__PASSWORD='$REDIS_PASSWORD'|" .env
# Имя деплоя — имя БД, схемы и root_path приложения.
set_env db__project__NAME "$PROJECT_NAME"
set_env db__project__SCHEMA_PROJECT "$PROJECT_NAME"
set_env fastcore__ROOT_PATH "/$PROJECT_NAME"
# На время инициализации и миграций — прямое подключение к PostgreSQL.
# После настройки pgbouncer порт переключается на PgBouncer.
set_env db__project__PORT "$DB_PORT"

echo ".env файл успешно создан и заполнен."
echo
echo "Установка для домена: $PROJECT_URL"

# === Системные пакеты (PostgreSQL + PostGIS, Redis, pgbouncer) ===
sudo apt update
sudo apt install -y postgresql postgis postgresql-contrib wget \
curl xz-utils docker.io docker-compose redis-server python3-certbot-nginx rsync \
pkg-config build-essential pgbouncer
printf 'net.core.rmem_max=33554432\nnet.core.rmem_default=4194304\n' | sudo tee /etc/sysctl.d/90-udp-buf.conf >/dev/null
sudo /usr/sbin/sysctl -p /etc/sysctl.d/90-udp-buf.conf


# === Определяем версию PostgreSQL ===
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD 'temp123';"
PG_VERSION=$(ls /etc/postgresql | sort -V | tail -n1)
PG_HBA="/etc/postgresql/$PG_VERSION/main/pg_hba.conf"
PG_CONF="/etc/postgresql/$PG_VERSION/main/postgresql.conf"

# Порт PostgreSQL из диалога
if grep -qE "^[#[:space:]]*port[[:space:]]*=" "$PG_CONF"; then
    sudo sed -i -E "s|^[#[:space:]]*port[[:space:]]*=.*|port = ${DB_PORT}|" "$PG_CONF"
else
    echo "port = ${DB_PORT}" | sudo tee -a "$PG_CONF" > /dev/null
fi

# === Устанавливаем uv и создаём виртуальное окружение ===
wget -qO- https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
uv venv .venv --python 3.12 --clear
source .venv/bin/activate
uv pip install -r requirements.txt --no-deps

# === Временно меняем peer -> md5 для postgres ===

echo "Настройка redis"
sudo awk -v pass="$REDIS_PASSWORD" '
    /^#?[[:space:]]*requirepass / { next }
    { print }
    END { print "requirepass " pass }
' /etc/redis/redis.conf | sudo tee /etc/redis/redis.conf.new > /dev/null
sudo mv /etc/redis/redis.conf.new /etc/redis/redis.conf
sudo systemctl restart redis

sudo sed -i "s/^\(local\s*all\s*postgres\s*\)peer/\1md5/" $PG_HBA

# === Перезапускаем PostgreSQL ===
sudo systemctl restart postgresql

# === Запускаем python-инициализацию базы (прямое подключение, порт PostgreSQL) ===
export PGPORT="$DB_PORT"
python3 -m app.db.init_db

# === Запускаем миграции alembic ===
# rm -rf app/alembic/migrations/versions/*
# ALEMBIC_RUNNING=1 PYTHONPATH=. alembic -c app/alembic/alembic.ini revision --autogenerate -m "main"
ALEMBIC_RUNNING=1 PYTHONPATH=. alembic -c app/alembic/alembic.ini upgrade head

python3 -m app.db.seed
# === Возвращаем md5 -> peer ===
sudo sed -i "s/^\(local\s*all\s*postgres\s*\)md5/\1peer/" $PG_HBA

# === Перезапускаем PostgreSQL снова ===
sudo systemctl restart postgresql

echo "✅ Установка завершена: PostgreSQL настроен, проектные пользователи/БД/схемы созданы, миграции применены."

# === PgBouncer ===
echo "Настройка pgbouncer"

# Предохранитель: Postgres сам убивает транзакции, зависшие в idle in transaction.
# Без него утечка сессии в приложении держит серверное соединение pgbouncer сутками.
sudo -u postgres psql -p "$DB_PORT" -X -v ON_ERROR_STOP=1 -v dbuser="$DB_USERNAME" <<'SQL'
ALTER ROLE :"dbuser" SET idle_in_transaction_session_timeout = '60s';
SQL

# userlist.txt берём прямо из pg_authid (SCRAM-хеш), пароль в открытом виде не нужен
USERLIST_LINE=$(sudo -u postgres psql -p "$DB_PORT" -Atqc \
  "SELECT '\"' || rolname || '\" \"' || rolpassword || '\"' FROM pg_authid WHERE rolname = '${DB_USERNAME}' AND rolpassword IS NOT NULL;")
if [ -z "$USERLIST_LINE" ]; then
    echo "❌ Не найден пароль пользователя ${DB_USERNAME} в pg_authid, pgbouncer не настроен."
    exit 1
fi
echo "$USERLIST_LINE" | sudo tee /etc/pgbouncer/userlist.txt > /dev/null
sudo chown postgres:postgres /etc/pgbouncer/userlist.txt
sudo chmod 640 /etc/pgbouncer/userlist.txt

sudo tee /etc/pgbouncer/pgbouncer.ini > /dev/null <<EOF
[databases]
* = host=127.0.0.1 port=${DB_PORT}

[pgbouncer]
listen_addr = 127.0.0.1
listen_port = ${PGB_PORT}
unix_socket_dir = /var/run/postgresql
auth_type = scram-sha-256
auth_file = /etc/pgbouncer/userlist.txt
admin_users = ${DB_USERNAME}

pool_mode = transaction
max_client_conn = 5000
default_pool_size = 60
reserve_pool_size = 10
reserve_pool_timeout = 3
max_db_connections = 80
server_idle_timeout = 600
server_lifetime = 3600
max_prepared_statements = 200
idle_transaction_timeout = 60
query_wait_timeout = 15

logfile = /var/log/postgresql/pgbouncer.log
pidfile = /var/run/postgresql/pgbouncer.pid
EOF

sudo systemctl enable pgbouncer
sudo systemctl restart pgbouncer

if PGPASSWORD="$REDIS_PASSWORD" psql -h 127.0.0.1 -p "$PGB_PORT" -U "$DB_USERNAME" -d pgbouncer -Atqc "SHOW POOLS;" >/dev/null 2>&1; then
    echo "✅ PgBouncer работает на порту ${PGB_PORT}."
else
    echo "⚠️  PgBouncer не отвечает, смотрите: sudo journalctl -u pgbouncer -n 50"
fi

# Теперь приложение работает через PgBouncer
set_env db__project__PORT "$PGB_PORT"
unset PGPORT
echo "✅ В .env прописан порт PgBouncer: ${PGB_PORT}."

# === Создание systemd-сервисов ===
PROJECT_DIR="$(pwd)"
SERVICE_NAME="$PROJECT_NAME"
APP_SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
TELEGRAM_REDIS_FILE="/etc/systemd/system/${SERVICE_NAME}_telegram_rq.service"
USER_NAME="$(whoami)"
GROUP_NAME="$(id -gn $USER_NAME)"
VENV_PATH="$PROJECT_DIR/.venv/bin"

# === Создание systemd-сервиса main ===
# Основной сервис приложения (ASGI через hypercorn). Порт задаётся в
# hypercorn_config.py (по умолчанию :8000), наружу проксирует nginx.
sudo tee $APP_SERVICE_FILE > /dev/null <<EOF
[Unit]
Description=${SERVICE_NAME}_main
After=network.target redis-server.service redis.service
Requires=redis-server.service


[Service]
User=${USER_NAME}
Group=${GROUP_NAME}
WorkingDirectory=${PROJECT_DIR}
ExecStart=${VENV_PATH}/hypercorn -c ${PROJECT_DIR}/hypercorn_config.py app.main:app
Restart=always
KillMode=process
TimeoutStopSec=120

[Install]
WantedBy=multi-user.target
EOF

sudo tee $TELEGRAM_REDIS_FILE > /dev/null <<EOF
[Unit]
Description=${SERVICE_NAME} telegram RQ worker
After=network.target redis-server.service redis.service
Requires=redis-server.service

[Service]
User=${USER_NAME}
Group=${GROUP_NAME}
WorkingDirectory=${PROJECT_DIR}
Environment=REDIS_URL=redis://:${REDIS_PASSWORD}@127.0.0.1:6379/1
# ВАЖНО: SimpleWorker (без fork) + РОВНО ОДИН воркер.
# Обычный 'rq worker'/'worker-pool' форкает процесс на каждое сообщение —
# каждый раз с нуля поднимается TLS-соединение к api.telegram.org (долгий
# хендшейк через VPN). SimpleWorker держит один процесс и тёплое keep-alive
# соединение → каждое сообщение уходит за миллисекунды. Рейт-лимит 1 msg/sec и
# обработка 429 — в app/core/logger.py.
ExecStart=${VENV_PATH}/rq worker --worker-class rq.SimpleWorker --name telegram-worker telegram
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now ${SERVICE_NAME}.service
sudo systemctl enable --now ${SERVICE_NAME}_telegram_rq.service
echo "✅ Systemd-сервисы ${SERVICE_NAME} и ${SERVICE_NAME}_telegram_rq созданы"

echo "Настройка nginx"
sudo tee /etc/nginx/sites-available/$SERVICE_NAME > /dev/null <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name ${PROJECT_URL};

    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    location / {
        return 200 'ok';
        add_header Content-Type text/plain;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/$SERVICE_NAME /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d "$PROJECT_URL" --non-interactive --agree-tos --email polyachok@yandex.ru || \
sudo certbot --nginx -d "$PROJECT_URL"
sudo tee /etc/nginx/sites-available/$SERVICE_NAME > /dev/null <<EOF
server {
    listen 80;
    server_name ${PROJECT_URL};

    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    location / {
        return 301 https://\$host\$request_uri;
    }
}

server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
    server_name ${PROJECT_URL};
    ssl_certificate /etc/letsencrypt/live/${PROJECT_URL}/fullchain.pem; # managed by Certbot
    ssl_certificate_key /etc/letsencrypt/live/${PROJECT_URL}/privkey.pem; # managed by Certbot
    include /etc/letsencrypt/options-ssl-nginx.conf; # managed by Certbot
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem; # managed by Certbot

    location = /__auth {
        internal;

        proxy_pass http://127.0.0.1:8000/${PROJECT_NAME}/auth;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";

        proxy_set_header X-Original-URI \$request_uri;
        proxy_set_header Authorization \$http_authorization;
        proxy_set_header X-Real-IP \$remote_addr;
    }

    location @deny {
        return 403;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Forwarded-Host \$host;
        proxy_set_header X-Forwarded-Port 443;
        proxy_set_header Connection "";
        proxy_buffering off;
        proxy_request_buffering off;
    }


}
EOF
sudo ln -sf /etc/nginx/sites-available/$SERVICE_NAME /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

echo "Установка завершена"

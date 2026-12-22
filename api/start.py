"""Entrypoint Docker-контейнера API: подготовка секретов, миграции и запуск сервера.

В `development` при `GENERATE_LOCAL_SECRETS=1` создаёт/читает ключ подписи JWT
в `/data/private/signing-key` и подставляет пароль БД из `/run/catalog/db-password`.
Затем применяет `alembic upgrade head`, запускает `services.bootstrap` и `uvicorn main:app`
(а при иной команде, например `alembic check`, передаёт ей управление через `os.execvp`).
"""

import os
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

local = os.getenv("ENV") == "development" and os.getenv("GENERATE_LOCAL_SECRETS") == "1"
if "SECRET_KEY" not in os.environ:
    raise SystemExit("SECRET_KEY отсутствует. Проверьте .env и настройки окружения.")
if not os.getenv("SECRET_KEY") and local:
    key_file = Path("/data/private/signing-key")
    if not key_file.exists():
        key_file.write_text(secrets.token_urlsafe(48))
        key_file.chmod(0o600)
    os.environ["SECRET_KEY"] = key_file.read_text()
if len(os.environ["SECRET_KEY"].strip()) < 32:
    raise SystemExit("Задайте SECRET_KEY длиной минимум 32 символа")
if not os.getenv("DATABASE_URL"):
    credential = Path("/run/catalog/db-password")
    if not credential.is_file():
        raise SystemExit("Задайте DATABASE_URL или подключите том credentials")
    password = credential.read_text().rstrip("\n")
    os.environ["DATABASE_URL"] = (
        "postgresql+psycopg://catalog:" + quote(password, safe="") + "@db/catalog"
    )

if len(sys.argv) > 1 and sys.argv[1] != "serve":
    os.execvp(sys.argv[1], sys.argv[1:])

subprocess.run(["alembic", "upgrade", "head"], check=True)
subprocess.run([sys.executable, "-m", "services.bootstrap"], check=True)
# Uvicorn не журналирует адрес рукопожатия с одноразовым билетом.
os.execlp(
    "uvicorn",
    "uvicorn",
    "main:app",
    "--host",
    "0.0.0.0",
    "--port",
    "8000",
    "--no-access-log",
    "--log-level",
    "warning",
)

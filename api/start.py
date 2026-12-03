"""Передаём секреты процессам через окружение. В образ они не попадают."""

import os
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

local = os.getenv("ENV") == "development" and os.getenv("GENERATE_LOCAL_SECRETS") == "1"
if not os.getenv("SECRET_KEY") and local:
    key_file = Path("/data/private/signing-key")
    if not key_file.exists():
        key_file.write_text(secrets.token_urlsafe(48))
        key_file.chmod(0o600)
    os.environ["SECRET_KEY"] = key_file.read_text()
if not os.getenv("DATABASE_URL"):
    password = Path("/run/catalog/db-password").read_text().strip()
    os.environ["DATABASE_URL"] = (
        "postgresql+psycopg://catalog:" + quote(password, safe="") + "@db/catalog"
    )

if len(sys.argv) > 1 and sys.argv[1] != "serve":
    os.execvp(sys.argv[1], sys.argv[1:])

subprocess.run(["alembic", "upgrade", "head"], check=True)
subprocess.run([sys.executable, "bootstrap.py"], check=True)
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

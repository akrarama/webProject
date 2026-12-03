"""В контейнере Alembic нужны те же вычисленные настройки подключения, что у API."""

import os
from pathlib import Path
from urllib.parse import quote

if not os.getenv("DATABASE_URL"):
    password = Path("/run/catalog/db-password").read_text().strip()
    os.environ["DATABASE_URL"] = (
        "postgresql+psycopg://catalog:" + quote(password, safe="") + "@db/catalog"
    )
if not os.getenv("SECRET_KEY") and os.getenv("ENV") == "development":
    os.environ["SECRET_KEY"] = Path("/data/private/signing-key").read_text()
os.execlp("alembic", "alembic", "check")

"""SEC-11: в production демо-пользователей нет; администратор создаётся при первом старте из
ADMIN_EMAIL и ADMIN_PASSWORD (идемпотентно: существующий не трогается, пароль не перезаписывается).

В entrypoint API:   if settings.is_production: ensure_admin(db, settings)
                    else:                       запустить seed_users.py (демо-данные)
Допущение: users.student_id допускает NULL (у администратора нет профиля студента).
"""
import logging

from sqlalchemy import select

from models import User
from passwords import hash_password
from security_core import is_valid_email, normalize_email, validate_password

log = logging.getLogger("security")


def ensure_admin(db, settings) -> bool:
    email = normalize_email(settings.admin_email or "")
    problems = ([] if is_valid_email(email) else ["ADMIN_EMAIL некорректен"]) + validate_password(settings.admin_password or "")
    if problems:
        raise SystemExit("[bootstrap_admin] " + "; ".join(problems))
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        return False
    db.add(User(email=email, password_hash=hash_password(settings.admin_password), role="admin", student_id=None))
    db.commit()
    log.info("event=admin_created")  # ни e-mail, ни пароль не пишем
    return True

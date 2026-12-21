#!/usr/bin/env python3
"""Статические проверки «код» для SEC-04, SEC-05, SEC-10. Запуск из корня репозитория:
    python scripts/static_security_check.py
Код возврата 0 - всё чисто. История git сканируется отдельно: gitleaks detect --source . --log-opts="--all"
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
problems: list[str] = []


def files(pattern: str):
    # Проверяем рабочие файлы проекта, пропуская зависимости и локальные секреты из .gitignore.
    if (ROOT / ".git").exists():
        output = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=ROOT,
        )
        names = (ROOT / n for n in output.decode().split("\0") if n)
    else:
        # ZIP без .git. Не заходим в установленные зависимости и локальные сборки.
        names = archive_files()
    for path in names:
        if path.is_file() and not path.is_symlink() and path.match(pattern):
            yield path


def archive_files():
    skip = {".git", ".next", "node_modules", ".venv", "venv", "__pycache__", ".ruff_cache"}
    for directory, folders, names in os.walk(ROOT):
        folders[:] = [d for d in folders if d not in skip]
        for name in names:
            if not name.startswith(".env") or name == ".env.example":
                yield Path(directory) / name


def _dynamic(node: ast.AST) -> bool:
    """Строка собрана на лету: f-строка, %, +, .format()."""
    if isinstance(node, ast.JoinedStr):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mod, ast.Add)):
        return not (isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant))
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format")


def check_sql_injection() -> None:  # SEC-04
    for path in files("*.py"):
        if "migrations" in path.parts or path.name.startswith("test_"):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            problems.append(f"{path}:{exc.lineno}: {exc.msg}")
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            fn = node.func
            name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
            if name in {"text", "execute", "exec_driver_sql"} and _dynamic(node.args[0]):
                problems.append(f"SEC-04: {path}:{node.lineno}: SQL собирается из строки на лету ({name})")


def check_xss() -> None:  # SEC-05
    for path in list(files("*.tsx")) + list(files("*.jsx")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "dangerouslySetInnerHTML" in line and "sanitize" not in line.lower():
                problems.append(f"SEC-05: {path}:{n}: dangerouslySetInnerHTML - проверьте, что данные не пользовательские")


SECRET_PATTERNS = [
    (re.compile(r"sk-[A-Za-z0-9_\-]{20,}"), "ключ в стиле OpenAI"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "приватный ключ"),
    # В коде только строковые литералы. Ссылка на переменную admin_password не содержит пароля.
    (re.compile(r"""(?i)\b(secret_key|openai_api_key|admin_password)["']?[ \t]*[:=][ \t]*["']([A-Za-z0-9_/+\-]{12,})["']"""), "значение секрета"),

]


def check_secrets() -> None:  # SEC-10
    gi = ROOT / ".gitignore"
    if not gi.exists() or not re.search(r"(?m)^\.env\s*$", gi.read_text(encoding="utf-8")):
        problems.append("SEC-10: в .gitignore нет строки .env")
    for service in ("api", "web"):
        di = ROOT / service / ".dockerignore"
        if not di.exists() or ".env" not in di.read_text(encoding="utf-8"):
            problems.append(f"DEP-03: в {di} нет .env")
    try:
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        tracked = None
    if tracked is not None and any(Path(name).name == ".env" for name in tracked):
        problems.append("SEC-10: файл .env добавлен в git (удалите и ОТОЗОВИТЕ ключи)")
    for path in files("*"):
        if not path.is_file() or path.suffix in {".png", ".jpg", ".mp4", ".webm", ".lock", ".json"} and path.name != ".env.example":
            continue
        if path.name in {".env", "static_security_check.py"} or path.name.startswith("test_"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern, what in SECRET_PATTERNS:
            if pattern.search(text):
                problems.append(f"SEC-10: {path}: похоже на {what}")
    example = ROOT / ".env.example"
    if example.exists():
        for n, line in enumerate(example.read_text(encoding="utf-8").splitlines(), 1):
            key, _, value = line.partition("=")
            if key.strip() in {"SECRET_KEY", "POSTGRES_PASSWORD", "ADMIN_PASSWORD", "OPENAI_API_KEY"} and value.strip():
                problems.append(f"SEC-10: .env.example:{n}: заполнено секретное поле")
            if re.match(r"NEXT_PUBLIC_\w*(KEY|SECRET|TOKEN|PASSWORD)", line, re.I):
                problems.append(f"SEC-10: .env.example:{n}: секрет в NEXT_PUBLIC_*")
    for path in files("*.ts*"):
        if re.search(r"NEXT_PUBLIC_\w*(KEY|SECRET|TOKEN|PASSWORD)", path.read_text(encoding="utf-8"), re.I):
            problems.append(f"SEC-10: {path}: секрет в NEXT_PUBLIC_*")


if __name__ == "__main__":
    if not (ROOT / ".git").exists():
        print("ZIP без .git — проверяются файлы проекта, история Git недоступна.")
    check_sql_injection()
    check_xss()
    check_secrets()
    for p in problems:
        print("FAIL", p)
    print(f"static security check: {'нашлось ' + str(len(problems)) if problems else 'замечаний нет'}")
    sys.exit(1 if problems else 0)

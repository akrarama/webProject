# Каталог видеокурсов

[![Catalog CI](https://github.com/akrarama/webProject/actions/workflows/ci.yml/badge.svg?branch=final%2Fcatalog)](https://github.com/akrarama/webProject/actions/workflows/ci.yml)

Студент выбирает курсы, смотрит уроки и отмечает пройденное. Администратор ведёт каталог и загружает видео. Счётчики обновляются по WebSocket, а помощник подбирает материалы по интересам.

## Запуск

Нужны Git и Docker Compose v2. Ветка сдачи — `final/catalog`. Из терминала выполните три команды.

```sh
git clone -b final/catalog https://github.com/akrarama/webProject.git course-catalog-team && cd course-catalog-team
cp .env.example .env
docker compose up --build --wait
```

Откройте [каталог](http://localhost:3000/courses) или [Swagger API](http://localhost:8000/docs). Миграции и учебные данные применяются автоматически. При первом локальном старте генерируются собственные пароль БД и ключ JWT. По умолчанию AI работает в mock без ключа и сетевых вызовов.

| Учебная роль | Почта | Пароль только для локального входа |
|---|---|---|
| Администратор | admin@example.com | admin-demo-password |
| Студент с начатым курсом | aigerim@example.com | aigerim-demo-pass |
| Студент с записью | daniyar@example.com | daniyar-demo-pass |
| Студент без записей | asel@example.com | asel-demo-password |

## Проверка

Из корня проекта в отдельном окружении Python выполните команды ниже. Скрипт работает с development-стеком в режиме mock. Если поменяли адреса или лимит файла, передайте те же `API_URL`, `WEB_URL`, `MAX_VIDEO_MB` скрипту. Он создаёт служебные учётные записи с уникальной почтой, удаляет свои курсы, уроки и записи. Регистрация остаётся в базе, как при обычном использовании.

```sh
python -m pip install httpx websockets
python check_all.py
docker compose exec api python start.py alembic check
```

`docker compose down` останавливает приложение. Следующий `docker compose up -d --wait` поднимает его с прежней базой и роликами. Пересчитать индекс после смены модели можно командой `docker compose run --rm api python reindex.py`.

## Публичный адрес

Площадка пока не выделена. Для размещения нужны HTTPS, постоянные тома PostgreSQL и видео, переменные production и пересборка web с публичными адресами. Подробности приведены в [архитектуре](docs/ARCHITECTURE.md#развёртывание).

## Разбор проекта

Начните с одного сценария. Нажатие «Записаться» отправляет запрос из [ActionButton](web/src/components/ActionButton.tsx) через [серверный маршрут Next.js](web/src/app/api/%5B...parts%5D/route.ts). [REST API](api/main.py) сверяет владельца, [сервис](api/services.py) сохраняет запись в PostgreSQL, затем [WebSocket](api/realtime.py) передаёт новый счётчик открытым страницам.

[План](docs/PROPOSAL.md) · [Схема и права](docs/ARCHITECTURE.md) · [Демонстрация на 7 минут](docs/DEMO.md) · [Команда](docs/TEAM.md) · [Использование AI](docs/AI_USE.md)


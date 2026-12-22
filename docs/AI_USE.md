# Использование AI

## Работа команды

Участники объединили материалы лабораторных работ, выбрали три дополнительные функции и развивали проект в отдельных ветках. Роли и ссылки на принятые изменения собраны в [TEAM.md](TEAM.md).

По описанию команды, AI-ассистенты помогали сверять реализацию с ТЗ, готовить черновики кода и сценарии `check_all.py`, разбирать вывод Docker и оформлять документацию.

При проверке версии после PR #12 Codex сопоставил архив с историей проекта и адаптировал предыдущие исправления к новым формам и миграциям. Подготовлены ревизия `0008`, изменения обработки запросов и ошибок, пагинации, видео, поиска и тестов, настройки CI и документация. Исходный сценарий Дияра сохранён в истории. Новые изменения проверялись локально с PostgreSQL, FastAPI, Next.js и Chromium. Результаты и ограничения приведены в [AUDIT.md](AUDIT.md).

Перед слиянием команда проверяет изменения, запускает CI, воспроизводит сценарии и разбирает код каждого слоя. На защите каждый участник должен уметь объяснить предлагаемые решения и изменить свой участок.

## Функция приложения

Встроенный помощник работает в mock без внешней сети и ключей. Поиск использует хешированный мешок слов и нормализацию терминов. Для live предусмотрен официальный Python SDK OpenAI. Сервер контролирует лимиты, передаёт публичные поля курсов и проверяет структуру ответа. Для проверки обработки ошибок использованы тестовые ответы и запуск без ключа. Успешные платные запросы в рамках этой проверки не выполнялись.

## AI use

The team used AI assistance to compare the implementation with the specification, draft code and tests, interpret Docker output and refine documentation. Following PR #12, Codex adapted the changes to the current forms and migration history, including revision 0008, API and web fixes, CI checks and documentation. The original demo commit remains in the history. The update was exercised locally with PostgreSQL, FastAPI, Next.js and Chromium. The team reviews the changes and remains responsible for understanding and explaining the submitted code.

The built-in assistant uses deterministic mock embeddings by default. The optional live mode uses the OpenAI Python SDK. Provider responses were simulated in tests and unavailable-provider behavior was checked without a key. No paid model calls were made during this verification.

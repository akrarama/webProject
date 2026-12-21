# Команда каталога видеокурсов

В таблице указаны зоны ответственности для разработки и защиты. Историю слияний можно проверить по [списку PR](https://github.com/akrarama/webProject/pulls?q=is%3Apr+is%3Amerged). Несколько участников работали над одними и теми же модулями.

| Участник | Требования для защиты | Подтверждённые изменения в main |
|---|---|---|
| Илья, `Ilyushya` | Backend и интеграция. FR-03–07, VID-02–05, API-01/04/05, SEC-01–04/09/14, RT-01–03, AI-01–07 | PR #1, #3, #4, #5, #6. Общая сборка каталога, интеграция авторизации, учебных сценариев и событий, проверки Compose и согласование счётчиков с пагинацией |
| Акрам, `akrarama` | Данные и безопасность. FR-08, VID-01, API-03/05/06, SEC-02–04/07, AI-05 | PR #2 и #10. Попытки входа в PostgreSQL, модель урока, согласование схемы и ORM, миграции 0006 и 0007 |
| Дияр, `37488-Dio` | Frontend. FR-01/02/04/05/07, UI-01–05, VID-06/07, SEC-05–07, RT-04, FX-01/02. Также API-03/06, QA-05 | PR #9, #11 и #12. Ошибки в формах, доступность, форма урока, страница отказа, сохранение страницы при повторе, счётчики без WebSocket, работа над индексом и устранение дубликата миграции |
| Дамир, `killercraftcryt` | Docker, CI и QA. DEP-01–05, QA-01–05, SEC-10/11/13, DOC-01/05 | PR #7 и #8. Правила LF для скриптов, исключения при сборке Docker, русские описания операций OpenAPI. В PR #9 есть его одобрение |

## Как связаны последние изменения

Акрам добавил индекс в модель Enrollment и согласовал ревизии. В параллельной работе по PR #9 появился ещё один файл с номером 0006. В [PR #12](https://github.com/akrarama/webProject/pull/12) Дияр убрал дубликат. В итоге `0006` отвечает за черновики, `0007` создаёт индекс по курсу. Отдельная `0008` в текущей ветке проверяет векторы и согласует имена индексов попыток входа. Историю принятых миграций менять не нужно.

По состоянию на 22 декабря 2026 года в опубликованной базе `abe78f4` слиты PR #1–12. [Catalog CI #33](https://github.com/akrarama/webProject/actions/runs/50890180417) относится к этой базе. PR #13 закрыт без слияния. Ветка подготовки включает оригинальный коммит Дияра `909af81` со сценарием показа и последующие исправления. Их статус приведён в [отчёте](AUDIT.md). Использование помощников описано в [AI_USE.md](AI_USE.md).

## Team responsibilities

| Member | Review and defense scope | Merged work |
|---|---|---|
| Ilya, `Ilyushya` | Backend and integration. REST, GraphQL, permissions, protected video, WebSocket and the AI assistant | #1, #3–6. Integrated the catalog and reconciled counters, events and pagination |
| Akram, `akrarama` | Data and security. PostgreSQL, migrations, integrity checks, indexes and login limits | #2 and #10. Shared login counter, lesson constraint and schema alignment |
| Diyar, `37488-Dio` | Frontend. Next.js forms, accessibility, player, progress, live counters and discovery | #9, #11 and #12. Updated the UI, worked on the enrollment index and removed a duplicate migration |
| Damir, `killercraftcryt` | Docker, CI, acceptance testing, production settings and API documentation | #7 and #8. Shell line endings, Docker build exclusions and OpenAPI descriptions. Approved #9 |

The requirement IDs above describe shared ownership. The original demo script is preserved in commit `909af81`. The integration changes still need their own CI result and review.

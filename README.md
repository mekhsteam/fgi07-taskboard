# TaskBoard — трекер задач

Трекер задач с канбан-доской и ролями. Проекты, исполнители, сроки и обсуждения. Демо-версия MVP: руководитель, менеджер и исполнитель — у каждого свои права.

Учебный MVP по реальному заказу с FL.ru (заказчик анонимизирован, данные демонстрационные).

## Демо-доступы

| Роль | E-mail | Пароль |
|---|---|---|
| Руководитель | admin@taskboard.demo | demo1234 |
| Менеджер проектов | manager@taskboard.demo | demo1234 |
| Исполнитель | executor@taskboard.demo | demo1234 |

## Запуск

```
python server.py            # http://127.0.0.1:8000
PORT=8080 python server.py  # другой порт
```

Зависимости: только стандартная библиотека Python 3.9+ и SQLite. База создаётся автоматически в `data/app.db` и заполняется демо-данными из `config.json`.

## Структура

- `server.py` — HTTP-сервер (stdlib `ThreadingHTTPServer`), REST API, SQLite, проверка ролей и прав на сервере.
- `config.json` — бренд, роли и права, статусы, разделы и стартовые данные.
- `static/` — SPA без сборки: `index.html`, `styles.css`, `app.js`, `logo.svg`.
- `Procfile`, `railway.json`, `requirements.txt` — конфигурация деплоя на Railway.

## Роли

- **Руководитель** — права: полный доступ
- **Менеджер проектов** — права: view.all, item.create, item.move, item.edit, item.edit.any, item.delete, comment, export
- **Исполнитель** — права: view.all, item.create, item.move, item.edit, comment, export

## Скриншоты

![Первый запуск](screenshots/first_run.png)

![Финальная версия](screenshots/final.png)

## Тесты

```
python tests/api_smoke.py   # автономная проверка API: сервер, вход, права, экспорт
```

## Что проверено

- Вход под каждой ролью, разные наборы разделов и прав.
- Сценарные проверки по ТЗ и ограничения прав на API (см. тетрадь FGIp07).
- Адаптивная вёрстка (1440 px и 390 px).

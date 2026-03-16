# novogor-app

Python-версия сервиса Novogor: Telegram-бот, чтение почты по IMAP, парсинг Excel-вложений с вибродиагностикой, хранение данных в PostgreSQL и фоновый keep-alive вызов.

## Что перенесено

- авторизация пользователей Telegram по паролю и сохранение `chat_id` в `id_members`
- команды `аварийные`, `тревожные`, `хорошие`, `все {станция}`, `станции`
- обновление и создание насосов по данным из Excel-вложений по расписанию
- HTTP `GET /` на порту `8080` для health-check и keep-alive сценариев

## Переменные окружения

Можно передать переменные напрямую в окружение процесса или положить их в `.env` рядом с проектом.

- `DATABASE_URL`
- `BOT_TOKEN`
- `BOT_USERNAME`
- `BOT_PASSWORD`
- `MAIL_HOST`
- `MAIL_LOGIN`
- `MAIL_PASSWORD`
- `URL_APP` — опционально, адрес для периодического GET `/`

## Локальный запуск

```bash
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
python -m app
```

## Проверка

```bash
python -m compileall app tests
python -m unittest discover -s tests
```

## Docker

```bash
docker compose up --build
```

Java-архив перенесён в [legacy-java](/C:/projects/novogor-app/legacy-java), а точка входа проекта теперь Python: [app/main.py](/C:/projects/novogor-app/app/main.py).


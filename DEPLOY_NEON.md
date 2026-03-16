# Deploy With Neon

This project already supports an external PostgreSQL database through the
`DATABASE_URL` environment variable. On startup the app initializes the schema
automatically, so for an existing Neon database you only need to provide the
connection string and the rest of the required env vars.

## Recommended layout

- `docker-compose.yml` for local development with a local Postgres container
- `docker-compose.prod.yml` for hosting with Neon

## Connection string

Use the direct Neon connection string with the SQLAlchemy psycopg dialect:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/neondb?sslmode=require&channel_binding=require
```

## Local smoke test with production compose

Create or update `.env` next to the project and then run:

```bash
docker compose -f docker-compose.prod.yml up --build
```

The app should start on port `8080` by default, and `GET /` should return:

```json
{"status":"ok"}
```

## Required environment variables

- `DATABASE_URL`
- `BOT_TOKEN`
- `BOT_USERNAME`
- `BOT_PASSWORD`
- `MAIL_HOST`
- `MAIL_LOGIN`
- `MAIL_PASSWORD`

## Notes

- `URL_APP` is optional.
- `APP_HOST` defaults to `0.0.0.0`.
- `APP_PORT` defaults to `8080`.
- Keep the local `docker-compose.yml` if you still want a self-hosted Postgres
  for development.

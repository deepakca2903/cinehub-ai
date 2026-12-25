# Phase 6: Production readiness and deployment

This phase packages CineHub AI for a production-like deployment. Docker Compose runs MySQL, FastAPI, and the built React site. Nginx serves the frontend, forwards `/api` and health checks to FastAPI, and provides client-side route fallback. MySQL is available to local tools on `127.0.0.1:3307`; it is not exposed to the LAN or internet. The API is private behind Nginx.

## Requirements

- Docker Desktop with Docker Compose v2
- Python 3 for the included Windows backup helper
- A real domain and HTTPS reverse proxy before making the site public

## 1. Create production environment values

From the project root in PowerShell:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Edit the root `.env`. Replace the database password placeholders with different random hex values and paste the generated 64-character value into `JWT_SECRET_KEY`. Hex values avoid special-character parsing problems in the database URL.

The Groq, SMTP, and TMDB values are optional for starting the stack. Their features need valid credentials to work. Keep all credentials in the root `.env` for Compose; do not put backend secrets in `frontend/.env`.

## 2. Build and start the stack

```powershell
docker compose up --build -d
docker compose ps
```

Open `http://localhost:8080`. Compose waits for MySQL and FastAPI health checks before starting the frontend. FastAPI creates the SQLAlchemy tables at startup, as it does in local development.

Check the database-backed readiness endpoint:

```powershell
Invoke-RestMethod http://localhost:8080/health/db
```

Follow logs or stop the services with:

```powershell
docker compose logs -f backend
docker compose down
```

`docker compose down` keeps the named MySQL volume. Do not use `docker compose down -v` unless you intend to delete the database volume.

## 3. Back up MySQL

With the stack running, from the project root run:

```powershell
python scripts/backup-database.py
```

The script writes a timestamped SQL dump under `backups/`. Keep backups outside the project machine as well. They may contain personal account and review data, so protect them like production data.

## 4. Updates

After changing code, rebuild and restart the services:

```powershell
docker compose up --build -d
```

Check `docker compose ps` and `/health/db` again. The browser frontend uses a same-origin API path, so there is no production `localhost:8000` URL in the built JavaScript.

## 5. Put the app online safely

The Compose default binds the site to `127.0.0.1:8080`, which is suitable when a host reverse proxy terminates HTTPS. Set `APP_PUBLIC_ORIGIN` to the exact public origin, such as `https://cinehub.example`, so FastAPI CORS matches the site. Point the HTTPS proxy to `http://127.0.0.1:8080`.

For a cloud host without a host-level proxy, set `WEB_BIND_ADDRESS=0.0.0.0` and `WEB_PORT` as needed, then place a TLS reverse proxy or managed HTTPS load balancer in front of it. Do not expose the app over plain HTTP on the public internet. The API container and MySQL have no host port mappings; keep them on the private Compose network.

Use a managed MySQL service for a multi-instance production deployment. Store a fresh database password, JWT secret, Groq key, SMTP credentials, and TMDB key in the host’s secret manager instead of committing them to files. Configure backups and restore drills for that managed database.

## 6. Share a temporary free link

For a temporary demo from a local computer, start the optional Cloudflare Quick Tunnel:

```powershell
docker compose --profile share up -d public-tunnel
docker compose logs -f public-tunnel
```

Open the `https://*.trycloudflare.com` URL printed by the tunnel and share it with visitors. Press `Ctrl+C` to stop following logs; this does not stop the tunnel container. Stop the tunnel with `docker compose --profile share stop public-tunnel`.

This is a temporary demo link, not a hosted production deployment. The link changes when the tunnel is recreated, has no uptime guarantee, and only works while this PC, Docker Desktop, and the app containers stay running. Anyone with the link can reach the app. Keep the database private and never publish `.env` values.

## Current limits

- HTTPS certificates, DNS, cloud hosting, and a managed MySQL instance must be supplied by the deployment provider; this repository cannot create those accounts or resources.
- The app currently creates tables with SQLAlchemy `create_all` at startup. The SQL files in `backend/migrations` are project migration scripts, not an Alembic-managed migration history. Review and apply schema changes deliberately before an upgrade to a live database.
- Nginx adds baseline browser security headers. The HTTPS reverse proxy should add HSTS after HTTPS is confirmed.

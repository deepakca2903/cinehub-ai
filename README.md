# CineHub AI

CineHub AI is a cinema discovery app built with React, FastAPI, and MySQL. It includes account authentication, movie discovery, director profiles, AI chat and recommendations, ticket booking, and AI-analyzed movie reviews.

## Run locally on Windows

### 1. Prepare MySQL

Create a database in MySQL Workbench or the MySQL client:

```sql
CREATE DATABASE IF NOT EXISTS cinehub_ai_db;
```

### 2. Configure and run FastAPI

In PowerShell from the project root:

```powershell
Copy-Item backend/.env.example backend/.env
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Edit `backend/.env` and set `DATABASE_URL`, `JWT_SECRET_KEY`, and any optional Groq, SMTP, or TMDB keys you use. Then start the API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Run React + Vite

Open another PowerShell terminal from the project root:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. The API is at `http://127.0.0.1:8000`; Swagger is at `http://127.0.0.1:8000/docs`.

## Production deployment

Phase 6 adds a Docker Compose deployment with MySQL persistence, container health checks, an Nginx same-origin API proxy, production React assets, and a database backup command. Follow [the Phase 6 deployment guide](docs/phase-6-production.md).

To host CineHub while your PC is off, follow [the cloud deployment guide](docs/cloud-deployment.md). It includes a Railway Free setup and its usage and email limitations.

## Key service checks

| URL | Purpose |
| --- | --- |
| `/health` | FastAPI liveness check |
| `/health/db` | MySQL readiness check |
| `/docs` | Interactive API documentation (local development) |

For the Compose deployment, the site is available at `http://localhost:8080` by default, and `/health/db` checks API-to-MySQL connectivity.

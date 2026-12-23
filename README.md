# Kumbh Suraksha AI

A final-year project on crowd safety for the Nashik Kumbh. It will join crowd data from several
sources, predict which area will become crowded, explain why, and suggest the safest action.
A person always decides.

**Status: Phase 0, setup.** The home page and the health check work. The features are being built one
phase at a time. The large Kumbh crowd will be simulated and always labelled as simulated.

## What you need
Git, Python 3.12 or newer, Node.js 22.12 or newer, and Docker Desktop (for MongoDB).

## First-time setup (Windows PowerShell)

```powershell
git clone https://github.com/Satwaj/Kumbh-Ai.git
cd Kumbh-Ai
copy env.example .env
```

Open `.env` and fill in `JWT_SECRET` and `SIGNING_SECRET`. Each needs its own random value of 32 or
more characters. This prints one; run it twice:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Then install:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
cd ..\frontend
npm ci
cd ..
```

## Run

```powershell
docker compose up -d
```

Terminal 1:

```powershell
cd backend
.venv\Scripts\python -m uvicorn app.main:create_app --factory --reload
```

Terminal 2:

```powershell
cd frontend
npm run dev
```

Open http://localhost:5173. "System status" should say OK for the API and the database.

## Checks

```powershell
cd backend
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
cd ..\frontend
npm run build
```

## Where things are

| Folder | What is in it |
| --- | --- |
| `backend/app` | API: `routers` call `services`, which call `repositories` |
| `backend/ml` | Training scripts and their measured results |
| `frontend/src` | React app. Colours in `styles/tokens.css`, texts in `i18n/` |
| `design/DESIGN.md` | Design rules |

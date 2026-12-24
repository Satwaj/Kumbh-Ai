# Kumbh Suraksha AI

A final-year project on crowd safety for the Nashik Kumbh. It will join crowd data from several
sources, predict which area will become crowded, explain why, and suggest the safest action.
A person always decides.

**Status:** every planned feature is built. What is left is the demo set-up: one-click start and a link for phones.

| Area | Address | Who |
| --- | --- | --- |
| Public app, in English, Hindi and Marathi | http://localhost:5180 | Everyone, no sign-in |
| Control room dashboard | http://localhost:5180/control | Admin account |
| Field team phone screen | http://localhost:5180/field | Field team accounts |

## What the backend can do

| Area | Features |
| --- | --- |
| Crowd | Simulator with 5 scenarios, phone check-in by QR or GPS, volunteer counts, camera people counting, Crowd Fusion with confidence |
| Risk | Score from 0 to 100 with reasons, forecast for 15, 30 and 60 minutes, live updates |
| Pilgrims | SOS, complaints in English, Hindi, Marathi and Hinglish, nearby places, safest route, lost and found, QR band, Family Guard |
| Control room | Alerts, team dispatch, AI Plan Finder, hotspots, staff needed, incident replay, optional email |

Start the backend and open http://localhost:8000/docs to see and try every path.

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

Start the database, then load the zones, teams and demo accounts, and download the two face models:

```powershell
docker compose up -d
cd backend
.venv\Scripts\python -m scripts.seed
.venv\Scripts\python -m scripts.fetch_models
cd ..
```

The demo accounts are `admin@demo.local`, `medical@demo.local` and `police@demo.local`. Their passwords are
your own `DEMO_ADMIN_PASSWORD` and `DEMO_FIELD_PASSWORD`.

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

Open http://localhost:5180. The crowd section should list eight places.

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

## Honest limits
- The forecast is trained and tested on simulated days only. See `backend/ml/artifacts/forecast_metrics.json`.
- The complaint AI has no measured accuracy yet. It needs at least 100 sentences written by the team in
  `backend/ml/data/complaints_test.csv` (columns `text,type,urgency`), then `python -m ml.train_complaints`.
- Zone capacities, risk weights and simulated crowds are our assumptions, in `backend/app/core/assumptions.py`.

- The camera count is an estimate. The small model misses people who are hidden in a dense crowd.
- Phones count only the people who joined, so they can raise the Demo Zone's number but never lower it.

## Licences
`backend/model_files/people.onnx` is YOLO26 from Ultralytics under AGPL-3.0, so this project's code has to stay
open while it uses that file. See `backend/model_files/README.md`.

Map data © OpenStreetMap contributors, ODbL.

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
| Pilgrims | SOS, complaints in English, Hindi, Marathi and Hinglish (written or spoken), nearby places, safest route, lost and found, QR band, Family Guard |
| Control room | Alerts, team dispatch, AI Plan Finder, hotspots, staff needed, incident replay, alerts raised again when nobody answers, loudspeaker texts in 3 languages, shift report as PDF, optional email |

Start the backend and open http://localhost:8000/docs to see and try every path.

## What you need
Git, Python 3.12 or newer, Node.js 22.12 or newer, and MongoDB Community Server. On Windows:

```powershell
winget install --id MongoDB.Server -e
```

MongoDB then starts by itself with the computer, on `mongodb://localhost:27017`. If you would rather use
Docker, leave it out and run `docker compose up -d` before every start. Use one or the other, because both
want the same port.

**No database on this computer?** Use the free online one from step 1 of "Put it on the internet" below, and put
its address in `MONGODB_URL` in `.env`. Give `MONGODB_DB` its own name, such as `kumbh_local`, so that test data
never reaches the live site.

## First-time setup (Windows PowerShell)

```powershell
git clone https://github.com/Satwaj/Kumbh-Ai.git
cd Kumbh-Ai
python backend\scripts\make_env.py
notepad .env
```

The first command makes `.env` with two random secrets already in it. In Notepad fill in `MONGODB_URL`,
`DEMO_ADMIN_PASSWORD` and `DEMO_FIELD_PASSWORD`. Git ignores this file; never send it to anyone.

Then install:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
cd ..\frontend
npm ci
cd ..
```

Check the database, load the zones, teams and demo accounts, and download the two face models:

```powershell
cd backend
.venv\Scripts\python -m scripts.check_database
.venv\Scripts\python -m scripts.seed
.venv\Scripts\python -m scripts.fetch_models
cd ..
```

The demo accounts are `admin@demo.local`, `medical@demo.local` and `police@demo.local`. Their passwords are
your own `DEMO_ADMIN_PASSWORD` and `DEMO_FIELD_PASSWORD`.

## Run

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

## Put it on the internet, free

The full guide with checks and repairs is in [DEPLOY.md](DEPLOY.md) (in Hinglish). In short:

The website and the API run together as one service on Render, with the database on MongoDB Atlas. Vercel does
not fit: its free functions stop after 5 minutes, and our live crowd never stops.

1. **Atlas** (cloud.mongodb.com): make a free cluster in Singapore, and a database user only for this project.
   Under Network Access allow `0.0.0.0/0`, because Render's free addresses change. The password is then the only
   lock, so let Atlas make a long one.
2. **Render** (render.com): sign in with GitHub, then New > Blueprint > this repo. It reads `render.yaml` and asks
   for three values: `MONGODB_URL` (the Atlas address), `DEMO_ADMIN_PASSWORD` and `DEMO_FIELD_PASSWORD`.
3. Wait for the first build and open the address that Render shows. The database fills itself.

Good to know: the free service sleeps after 15 minutes without visitors and needs about a minute to wake up, so
open it a few minutes before a demo. While it sleeps the simulator starts again from the morning.
To publish newer code, press Manual Deploy on Render.
Render's free plan blocks the ports for email, so email alerts work only from your own computer.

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
- Speaking a complaint uses the browser's own speech service, which works best in Chrome and may be online.
- The camera count is an estimate. The small model misses people who are hidden in a dense crowd.
- Phones count only the people who joined, so they can raise the Demo Zone's number but never lower it.

## Licences
`backend/model_files/people.onnx` is YOLO26 from Ultralytics under AGPL-3.0, so this project's code has to stay
open while it uses that file. See `backend/model_files/README.md`.

Map data © OpenStreetMap contributors, ODbL.

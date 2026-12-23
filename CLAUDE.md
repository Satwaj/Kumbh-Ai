# Kumbh Suraksha AI: rules

Read PROJECT_SPEC.md before any work. It is the source of truth.

## Never do
- Never open, read, print, search, copy, edit or delete .env or any .env.* file.
- Never read secrets by another way: scripts, printenv, logs, debug output or docker config.
- Never ask the user to paste a password, key or token in the chat.
- Never write a real secret in code, tests, docs or commits.
- Never force push, reset --hard, delete branches or deploy. Push to origin main only when the user asks.
- Never delete files or data outside this project. Ask before deleting anything inside it.
- Never invent test results, accuracy numbers, coordinates or library functions.
- Never skip, weaken or delete a test to make it pass.
- Never add Node backend, PyTorch, TensorFlow, Ultralytics, Redis, Kubernetes or a paid service.

## Always do
- Need a new setting? Add its NAME to env.example with an empty or sample value,
  then tell the user to add the real value to .env.
- Ask before adding a library that is not in the spec.
- Build one phase only. Then stop and wait for approval.
- Before a phase: give a short plan and the files you will change.
- After a phase: run tests, ruff, TypeScript check and build. Show the real output.
- Say clearly what is tested, what is not tested and what failed.
- Keep changes small. Do not rewrite working code without a reason.
- If the spec is unclear or wrong, ask. Do not guess.

## Code
- router -> service -> repository. AI code takes and returns plain data.
- Type hints in Python, strict TypeScript, no `any` without a comment.
- Validate input and check roles on the server.
- Settings only through app/core/config.py. Tests use fake settings, never .env.
- Colours and spacing only from styles/tokens.css. Read design/DESIGN.md before any screen.
- GeoJSON is [lng, lat]; Leaflet is [lat, lng]; use the one helper.
- Mark simulated data. Never mix real and simulated data.
- AI suggests; a person confirms.
- Simple names, short functions. Comments explain why, not what.
- User-facing text is in simple British English, with Hindi and Marathi files.

## Commits
- Suggest a commit message after each phase. Commit only when the user says yes.
- Check `git status` first. No .env, uploads, videos of people or .venv.

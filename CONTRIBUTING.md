# Contributing (GPL-3.0-or-later)
Backend: `cd face__recognition-main/face_recognition_flask && pip install -r requirements-dev.txt && ruff check . && python -m pytest tests -q && python benchmarks/bench.py`
UI: `cd face__recognition-main/UI && npm ci && npm run typecheck && npm test && npm run build`
Never commit `.env`, venvs, or new face photos. TDD first; BDD scenarios in `tests/features/` (backend) — enrollment photos need subject consent.

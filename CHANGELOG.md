# Changelog
## 1.0.0 — production-grade upgrade
- Backend refactored: testable `attendance_core` (CSV store, cosine centroid matcher, id validation), lean `app.py` (no dead code, no pickle, admin-gated enrollment, upload/rate limits, security headers, /health).
- Removed tracked `venv/` (860 files) and `UI/.env` (Clerk secret — rotate it); added `.env.example`, `.gitignore`, requirements/lockfiles.
- UI: TS/ESLint build gates restored (tsc clean), security headers, lazy/validated mail util, Vitest tests.
- 24 tests total (21 backend TDD/BDD + 3 UI), benchmark 62.7%→91.3% overall decisions, CI for both, Docker + Render (backend) / Vercel (UI), GPL-3.0-or-later.

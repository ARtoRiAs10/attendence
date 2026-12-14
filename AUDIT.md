# AUDIT — attendence (SKILL.md Phase 0/1)
Detected: **Web app full-stack** — Next.js 14 UI (`face__recognition-main/UI`, Clerk auth, Tailwind) + Flask/OpenCV/scikit-learn face-recognition backend (`face_recognition_flask`, Haar cascade + KNN on pixels, CSV attendance). Primary: backend API.
## Baseline
app.py: ~200 lines commented dead code above live code; `debug=True`; bare excepts; pandas CSV with string-format writes; `joblib.load` of committed pickle; open enrollment; CORS single origin; 860 venv files + `UI/.env` (Clerk secret) tracked; no requirements/lockfile-CI/tests/license file; Next config ignored TS+ESLint errors; mail transport created at import.
## Findings (closed unless noted)
- P0 committed Clerk secret → untracked + `.gitignore` + example; **rotation required by human** (history still contains it).
- P0 committed venv (860 files) → untracked. P0 identifiable face photos in repo → flagged in SECURITY.md, needs human consent/storage decision (not deleted).
- P0 pickle deserialization → JSON centroids, matcher extracted to `attendance_core`.
- P1 traversal via username → validated ids; P1 open `/add` → admin token fail-closed; P1 upload DoS → size cap + rate limit; P1 debug/CORS/headers.
- P1 UI build ignoring type errors → removed, tsc clean, headers added. Mail util lazy transport + validation.
- P2: dead commented code removed; requirements split; Docker/Render for backend, Vercel for UI.
Gates: backend ruff clean | pytest 21 passed | bench 62.7%→91.3% overall | UI vitest 3 passed + tsc clean | backend Docker build attempted locally but sandbox→PyPI timed out (CI will build it).
Needs human: rotate Clerk secret; decide face-photo storage/consent; set ADMIN_TOKEN + CORS_ORIGINS in Render; liveness is out of scope (photo spoofing possible).

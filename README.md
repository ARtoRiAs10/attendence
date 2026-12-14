# Attendence — face-recognition attendance (Flask + Next.js)

Mark attendance by uploading a face image: the Flask backend detects faces (OpenCV Haar), matches them against enrolled photos, and writes a once-per-day CSV register. The Next.js UI (Clerk auth) is the front end. **Privacy note:** face photos are biometric data — see [SECURITY.md](SECURITY.md) before enrolling anyone.

## Layout
| Part | Path | Deploy |
|---|---|---|
| Backend API (Flask) | `face__recognition-main/face_recognition_flask/` | Docker / Render (`render.yaml` at root) |
| UI (Next.js 14) | `face__recognition-main/UI/` | Vercel |

## Quick start
```bash
# Backend
cd face__recognition-main/face_recognition_flask
pip install -r requirements.txt
ADMIN_TOKEN=dev-token PORT=8080 python app.py     # /health, /, POST /start, POST /add (X-Admin-Token)
# UI
cd ../UI && npm ci && npm run dev
```

## Tests & benchmarks
```bash
cd face__recognition-main/face_recognition_flask && ruff check . && python -m pytest tests -q && python benchmarks/bench.py
cd ../UI && npm run typecheck && npm test && npm run build
```

## Benchmark results (before → after)
Synthetic-embedding benchmark (200 enrolled + 100 impostor; baseline = raw-Euclidean forced-choice). Full method: [BENCHMARKS.md](BENCHMARKS.md).

| Metric | Before | After | Improvement |
|---|---|---|---|
| Overall correct decisions | 62.7% | **91.3%** | **+28.7 pp** |
| Closed-set accuracy | 94.0% | **97.5%** | +3.5 pp |
| Impostor rejection | 0% (never rejects) | **79.0%** | new capability |
| Tests | 0 | **24 passing** (21 backend + 3 UI) | backend core 97% coverage |
| Tracked junk/secrets | 860 venv files + `.env` secret | **removed from tracking** | — |

## What improved — X improved Y by doing Z
| X (before) | Improved Y (after) | By doing Z |
|---|---|---|
| Raw-pixel KNN, forced choice (62.7% overall) | **91.3% overall (+28.7 pp)** | Cosine-to-centroid matcher with rejection threshold (`attendance_core.FaceMatcher`) — unknowns no longer force-matched |
| Pickle model `joblib.load` (code-exec on load) | JSON centroids only | Training writes `centroids.json`; loading parses data, never executes |
| Open enrollment + path traversal via username | Admin-gated, validated enrollment | `ADMIN_TOKEN` fail-closed gate, regex name/roll validation, traversal tests |
| Committed venv + Clerk `.env` | Clean tree, documented rotation | `git rm --cached`, `.gitignore`, `.env.example` (secret still in history — rotate it) |
| `debug=True`, ignored TS errors in build | Hardened config, gates restored | Env-gated debug, CORS allowlist + security headers, `ignoreBuildErrors` removed (tsc clean), CI both stacks |

## Deployment
UI: **Vercel** (already the CORS origin `attendence-lilac.vercel.app`). Backend: **Render** via root `render.yaml` (Docker, `/health`), or `docker compose` with the backend `Dockerfile`. Set `ADMIN_TOKEN`, `CORS_ORIGINS`, and rotate the Clerk secret in each platform's secret store. No platform account was available in the sandbox; local Docker build was attempted but the sandbox network timed out reaching PyPI (retried) — CI builds the image on GitHub.

## Docs & license
[AUDIT.md](AUDIT.md) · [BENCHMARKS.md](BENCHMARKS.md) · [SECURITY.md](SECURITY.md) (OWASP) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md)
License: **GPL-3.0-or-later** (see [LICENSE](LICENSE)).

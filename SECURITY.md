# Security & OWASP checklist
Report via GitHub Security Advisories.

| OWASP 2021 | Finding here | Control |
|---|---|---|
| A01 Broken Access Control | Enrollment (`/add`) was unauthenticated — anyone could enroll a face | Admin token (`X-Admin-Token`/`ADMIN_TOKEN`), fail-closed 503 when unset in prod; traversal-safe person ids |
| A02 Crypto Failures | `CLERK_SECRET_KEY` in committed `UI/.env` | **Untracked; must be rotated** (still in git history — SKILL.md: don't rewrite without approval). `.env.example` placeholders only |
| A03 Injection | Username/roll → filesystem paths, CSV injection | Regex-validated name/roll, `csv` module writes, pandas removed |
| A04 Insecure Design | Face spoofing (photo upload, no liveness), pickle model load | Documented limitation: this is attendance assistance, not proof of presence. Pickle/`joblib.load` removed → JSON centroids (no code-exec on load) |
| A05 Misconfiguration | `debug=True`, wildcard-ish CORS, TS/ESLint build errors ignored | Debug env-gated, CORS allowlist (Vercel origin), security headers (Flask + Next), `ignoreBuildErrors` removed (tsc clean) |
| A06 Vulnerable Components | No lockfiles/pins, 860-file committed venv | `requirements.txt`, `package-lock.json`, Dependabot, CI audits; venv untracked |
| A07 Auth Failures | Clerk secret committed (above) | Prefer per-deployment env secrets; middleware unchanged |
| A08 Integrity Failures | Committed `.pkl` sklearn model | Model file no longer loaded; centroids regenerated from enrolled images as JSON |
| A09 Logging/Monitoring | Bare `except:` swallowing errors | Explicit errors, `/health`, JSON error envelope |
| A10 SSRF / Upload | Unbounded uploads, any file type | `MAX_CONTENT_LENGTH` (default 5MB → 413), image decode validation, rate limit on `/start` |

Privacy (P0 for humans): `static/faces/**` contains identifiable photos of named people committed to a public repo. Confirm consent / move enrollment photos to private storage before real use; new enrollment images should not be committed. Face data is biometric data — handle retention/deletion per local law.

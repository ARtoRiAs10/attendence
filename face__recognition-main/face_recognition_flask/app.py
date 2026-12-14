"""VeriFind/Attendence Flask API (production).

Endpoints (back-compatible with the Next.js UI):
  GET  /health          liveness
  GET  /                today's attendance
  POST /start           upload attendance_image -> mark recognized faces
  POST /add             enroll user_image + newusername/newuserid (ADMIN token)

Security: pickle model loading removed (RCE risk) — centroids are plain JSON.
Uploads size-capped, enrollment admin-gated + path-traversal-safe, debug off
unless FLASK_DEBUG=1, security headers on every response.
Face detection/matching sit behind injectable seams for tests (no camera needed).
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

from attendance_core import AttendanceStore, FaceMatcher, ValidationError, parse_person_id, person_dir_name

BASE = Path(__file__).resolve().parent
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "5")) * 1024 * 1024


def _load_cv2():
    import cv2  # local import: tests/unit imports stay light
    return cv2


class FaceService:
    """Production face pipeline (OpenCV Haar + pixel-embedding centroids)."""

    def __init__(self, base: Path):
        self.base = base
        self.faces_dir = base / "static" / "faces"
        self.centroids_path = base / "static" / "centroids.json"
        self._cv2 = None
        self._detector = None
        self.matcher: FaceMatcher = FaceMatcher()
        self._loaded = False

    def _ensure(self):
        if self._loaded:
            return
        self._loaded = True
        if self.centroids_path.is_file():
            try:
                self.matcher = FaceMatcher(json.loads(self.centroids_path.read_text()))
                return
            except (ValueError, TypeError):
                pass
        self.train()

    def detect_boxes(self, frame):
        cv2 = self._cv2 or _load_cv2()
        if self._detector is None:
            self._detector = cv2.CascadeClassifier(str(self.base / "haarcascade_frontalface_default.xml"))
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in self._detector.detectMultiScale(gray, 1.2, 5, minSize=(20, 20))]

    def detect_and_embed(self, frame) -> list[list[float]]:
        cv2 = self._cv2 or _load_cv2()
        out = []
        for (x, y, w, h) in self.detect_boxes(frame):
            face = cv2.resize(frame[y:y + h, x:x + w], (50, 50))
            out.append([float(v) for v in face.ravel()])
        return out

    def largest_face_crop(self, frame):
        boxes = self.detect_boxes(frame)
        if not boxes:
            return None
        x, y, w, h = max(boxes, key=lambda b: b[2] * b[3])
        return frame[y:y + h, x:x + w]

    def decode(self, data: bytes):
        cv2 = self._cv2 or _load_cv2()
        import numpy as np
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValidationError("Invalid image file")
        return img

    def identify(self, embeddings) -> list[str]:
        self._ensure()
        ids = []
        for emb in embeddings:
            hit = self.matcher.identify(emb)
            if hit:
                ids.append(hit[0])
        return ids

    def train(self):
        cv2 = self._cv2 or _load_cv2()
        from attendance_core import FaceMatcher as FM
        samples: dict[str, list[list[float]]] = {}
        if self.faces_dir.is_dir():
            for person in sorted(p.name for p in self.faces_dir.iterdir() if p.is_dir()):
                try:
                    parse_person_id(person)
                except ValidationError:
                    continue
                vecs = []
                for img in sorted((self.faces_dir / person).glob("*.jpg")):
                    frame = cv2.imread(str(img))
                    if frame is None:
                        continue
                    vecs.append([float(v) for v in cv2.resize(frame, (50, 50)).ravel()])
                if vecs:
                    samples[person] = vecs
        self.matcher = FM.from_samples(samples)
        self.centroids_path.parent.mkdir(parents=True, exist_ok=True)
        self.centroids_path.write_text(json.dumps(self.matcher.centroids))


def create_app(face_service=None, store=None, admin_token: str | None = None,
               cors_origins: str | None = None, allow_unauthenticated: bool | None = None) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES
    origins = cors_origins if cors_origins is not None else os.environ.get("CORS_ORIGINS", "https://attendence-lilac.vercel.app")
    CORS(app, resources={r"/*": {"origins": [o.strip() for o in origins.split(",") if o.strip()]}})
    token = admin_token if admin_token is not None else os.environ.get("ADMIN_TOKEN", "")
    unauth = (os.environ.get("ALLOW_UNAUTHENTIATED_ENROLLMENT") == "1") if allow_unauthenticated is None else allow_unauthenticated
    svc = face_service or FaceService(BASE)
    att = store or AttendanceStore(BASE / "Attendance")
    hits: dict[str, list[float]] = {}
    lock = threading.Lock()

    @app.after_request
    def headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("Content-Security-Policy", "default-src 'none'")
        return resp

    @app.errorhandler(413)
    def too_large(_e):
        return jsonify({"success": False, "message": "Upload too large"}), 413

    @app.errorhandler(ValidationError)
    def bad_input(e):
        return jsonify({"success": False, "message": str(e)}), 400

    def rate_ok(key: str, limit: int = 60) -> bool:
        now = time.monotonic()
        with lock:
            q = [t for t in hits.get(key, []) if now - t < 60]
            if len(q) >= limit:
                hits[key] = q
                return False
            q.append(now)
            hits[key] = q
            return True

    def admin_gate():
        if token:
            return request.headers.get("X-Admin-Token", "") == token
        return unauth

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "enrolled": len(getattr(svc.matcher, "centroids", {})) if hasattr(svc, "matcher") else 0})

    @app.get("/")
    def home():
        recs = att.records()
        return jsonify({"names": [r.name for r in recs], "rolls": [r.roll for r in recs],
                        "times": [r.time for r in recs], "l": len(recs)})

    @app.post("/start")
    def start():
        if not rate_ok(request.remote_addr or "unknown"):
            return jsonify({"success": False, "message": "rate limited"}), 429
        f = request.files.get("attendance_image")
        if not f:
            return jsonify({"mess": "No file uploaded"}), 400
        frame = svc.decode(f.read())
        embeddings = svc.detect_and_embed(frame)
        if not embeddings:
            return jsonify({"mess": "No face detected in uploaded image"}), 200
        for pid in svc.identify(embeddings):
            att.mark(pid)
        recs = att.records()
        return jsonify({"names": [r.name for r in recs], "rolls": [r.roll for r in recs],
                        "times": [r.time for r in recs], "l": len(recs)})

    @app.post("/add")
    def add():
        if not admin_gate():
            if not token:
                return jsonify({"success": False, "message": "enrollment disabled: set ADMIN_TOKEN"}), 503
            return jsonify({"success": False, "message": "unauthorized"}), 401
        name = request.form.get("newusername", "")
        roll = request.form.get("newuserid", "")
        f = request.files.get("user_image")
        if not name or not roll or not f:
            return jsonify({"success": False, "message": "Missing Name, ID or Image"}), 400
        folder = svc.faces_dir / person_dir_name(name, roll)
        frame = svc.decode(f.read())
        crop = svc.largest_face_crop(frame) if hasattr(svc, "largest_face_crop") else None
        if crop is None:
            return jsonify({"success": False, "message": "No face detected. Please upload a clear photo."}), 400
        folder.mkdir(parents=True, exist_ok=True)
        cv2 = _load_cv2()
        for i in range(5):
            cv2.imwrite(str(folder / f"{name.strip()}_{i}.jpg"), crop)
        svc.train()
        return jsonify({"success": True, "message": "User added and model trained."})

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))

"""API tests with an injected fake face service (no camera / cv2 needed)."""
import io

import pytest

from app import create_app
from attendance_core import AttendanceStore, FaceMatcher


class FakeSvc:
    matcher = FaceMatcher({"Gaurav_12": [1.0, 0.0, 0.0]})
    faces_dir = None
    def decode(self, data): return ("frame", data)
    def detect_and_embed(self, frame): return [[1.0, 0.0, 0.0]]
    def largest_face_crop(self, frame): return ("crop",)
    def identify(self, embs): return ["Gaurav_12"] if embs else []
    def train(self): pass

@pytest.fixture()
def client(tmp_path):
    app = create_app(face_service=FakeSvc(), store=AttendanceStore(tmp_path),
                     admin_token="adm-secret", cors_origins="https://example.com")
    app.config.update(TESTING=True)
    return app.test_client()

def _img():
    return (io.BytesIO(b"fake-jpeg-bytes"), "x.jpg")

def test_health_and_home(client):
    assert client.get("/health").json["status"] == "ok"
    assert client.get("/").json["l"] == 0

def test_security_headers(client):
    r = client.get("/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"

def test_start_marks_attendance_once(client):
    data = {"attendance_image": _img()}
    r = client.post("/start", data=data, content_type="multipart/form-data")
    assert r.status_code == 200 and r.json["l"] == 1 and r.json["names"] == ["Gaurav"]
    r2 = client.post("/start", data={"attendance_image": _img()}, content_type="multipart/form-data")
    assert r2.json["l"] == 1  # idempotent

def test_start_no_file(client):
    assert client.post("/start", data={}).status_code == 400

def test_add_requires_admin_token(client):
    data = {"newusername": "Evil", "newuserid": "1", "user_image": _img()}
    assert client.post("/add", data=data, content_type="multipart/form-data").status_code == 401

def test_add_rejects_traversal_even_with_token(client, tmp_path):
    # person_dir_name raises ValidationError -> 400 via handler
    data = {"newusername": "../evil", "newuserid": "1", "user_image": _img()}
    r = client.post("/add", data=data, headers={"X-Admin-Token": "adm-secret"}, content_type="multipart/form-data")
    assert r.status_code == 400

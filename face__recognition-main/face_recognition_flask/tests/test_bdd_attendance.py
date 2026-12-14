"""BDD scenarios mirroring tests/features/attendance.feature."""
import io

import pytest

from app import create_app
from attendance_core import AttendanceStore
from tests.test_api import FakeSvc


@pytest.fixture()
def client(tmp_path):
    app = create_app(face_service=FakeSvc(), store=AttendanceStore(tmp_path),
                     admin_token="t", cors_origins="https://example.com")
    app.config.update(TESTING=True)
    return app.test_client()

def test_bdd_mark_recognized_face_once(client):
    # Given an enrolled person, When their face is uploaded twice, Then attendance has exactly one row
    for _ in range(2):
        client.post("/start", data={"attendance_image": (io.BytesIO(b"x"), "x.jpg")}, content_type="multipart/form-data")
    assert client.get("/").json["l"] == 1

def test_bdd_enrollment_without_token_is_blocked(client):
    r = client.post("/add", data={"newusername": "A", "newuserid": "1", "user_image": (io.BytesIO(b"x"), "x.jpg")}, content_type="multipart/form-data")
    assert r.status_code == 401

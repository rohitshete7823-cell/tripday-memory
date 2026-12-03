import os, tempfile
_tmp = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=f"sqlite:///{_tmp}/test.db", MEDIA_DIR=f"{_tmp}/media", ENABLE_SCHEDULER="false", SECRET_KEY="test-secret", RATE_LIMITS="off")
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def signup(client, email):
    r = client.post("/auth/register", json={"email": email, "password": "correct-horse-1"})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture()
def auth(client):
    import uuid
    return signup(client, f"{uuid.uuid4().hex[:8]}@example.com")

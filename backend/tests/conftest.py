import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
os.environ["SECRET_KEY"] = "only-for-these-tests-" + "x" * 20
os.environ["GOOGLE_TRANSLATE_API_KEY"] = ""
os.environ["ENABLE_MODELS"] = "false"
# CI sets DATABASE_URL to a real PostgreSQL
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.database import Base, engine


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def signed_in(client):
    account = {"name": "Asha", "email": "asha@example.com", "password": "only-for-this-test"}
    token = client.post("/auth/register", json=account).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

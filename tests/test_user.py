import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

for key in ("DB_ADDR", "DB_NAME", "DB_PASSWORD", "DB_USER"):
    os.environ[key] = "test"

from user_backend.__main__ import app
from user_backend.db import session
from user_backend.models.base import Base

URL = "/api/v1/users"
DATA = {"name": "Ivan Ivanov", "age": 20, "male": True}


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(session, "_session", sessionmaker(bind=engine))
    with TestClient(app) as api:
        yield api
    engine.dispose()


@pytest.fixture
def uid(client):
    response = client.post(URL + "/", json=DATA)
    assert response.status_code == 201
    return response.json()


def test_create(client, uid):
    assert isinstance(uid, int) and uid > 0


def test_get(client, uid):
    response = client.get(f"{URL}/{uid}")
    assert response.status_code == 200
    assert response.json() == dict(DATA, id=uid)


def test_missing(client):
    assert client.get(URL + "/999").status_code == 404


def test_invalid(client):
    assert client.post(URL + "/", json={"name": "Ivan"}).status_code == 422


def test_list(client, uid):
    assert client.get(URL + "/").json() == [dict(DATA, id=uid)]


def test_update(client, uid):
    path = f"{URL}/{uid}"
    assert client.put(path, json={"name": "Petr"}).status_code == 204
    assert client.get(path).json() == dict(DATA, id=uid, name="Petr")


def test_delete(client, uid):
    assert client.delete(URL, params={"user_id": uid}).status_code == 204
    assert client.get(f"{URL}/{uid}").status_code == 404

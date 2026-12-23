"""Tests contre un vrai PostgreSQL, dans la base jetable `magnolia_test`."""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

from magnolia_api.config import Settings, get_settings

_url = make_url(Settings().database_url).set(database="magnolia_test")
os.environ["MAGNOLIA_DATABASE_URL"] = _url.render_as_string(hide_password=False)
os.environ["MAGNOLIA_ALLOW_REGISTRATION"] = "true"
os.environ["MAGNOLIA_COOKIE_SECURE"] = "false"
get_settings.cache_clear()

from magnolia_api.db import get_engine  # noqa: E402
from magnolia_api.main import app  # noqa: E402

PASSWORD = "correct-horse-battery"


@pytest.fixture(scope="session", autouse=True)
def schema():
    with get_engine().begin() as connection:
        connection.execute(text("drop schema public cascade; create schema public"))
    command.upgrade(Config(Path(__file__).parents[1] / "alembic.ini"), "head")


@pytest.fixture(autouse=True)
def empty_tables(schema):
    with get_engine().begin() as connection:
        connection.execute(text("truncate organizations, users, audit_events cascade"))


@pytest.fixture
def client():
    return TestClient(app, headers={"X-Magnolia-Client": "web"})


@pytest.fixture
def register():
    """Crée un compte dans sa propre organisation et renvoie son client connecté."""

    def _register(email: str) -> TestClient:
        account = TestClient(app, headers={"X-Magnolia-Client": "web"})
        response = account.post(
            "/api/auth/register",
            json={"email": email, "password": PASSWORD, "organization": f"Org {email}"},
        )
        assert response.status_code == 201, response.text
        return account

    return _register

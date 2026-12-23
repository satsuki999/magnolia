from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from alembic.config import Config
from conftest import PASSWORD
from sqlalchemy import text

from magnolia_api.db import get_engine


def new_case(client, title="Dossier fictif"):
    return client.post("/api/cases", json={"title": title}).json()["id"]


def new_entity(client, case_id, **values):
    body = {"type": "person", "label": "Personne fictive", **values}
    return client.post(f"/api/cases/{case_id}/entities", json=body)


def set_role(role):
    with get_engine().begin() as connection:
        connection.execute(text("update memberships set role = :role"), {"role": role})


def test_models_match_migrations(schema):
    from pathlib import Path

    command.check(Config(Path(__file__).parents[1] / "alembic.ini"))


def test_login_logout_cycle(client, register):
    register("a@example.test")
    credentials = {"email": "A@example.test", "password": PASSWORD}
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json=credentials).status_code == 200
    assert client.get("/api/auth/me").json()["role"] == "owner"

    token = client.cookies["magnolia_session"]
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.set("magnolia_session", token)
    assert client.get("/api/auth/me").status_code == 401


def test_expired_session_is_refused(register):
    account = register("a@example.test")
    with get_engine().begin() as connection:
        connection.execute(text("update auth_sessions set expires_at = now()"))
    assert account.get("/api/auth/me").status_code == 401


def test_login_blocks_after_repeated_failures(client, register):
    register("a@example.test")
    bad = {"email": "a@example.test", "password": "faux"}
    assert [client.post("/api/auth/login", json=bad).status_code for _ in range(6)] == [
        *[401] * 5,
        429,
    ]
    good = {"email": "a@example.test", "password": PASSWORD}
    assert client.post("/api/auth/login", json=good).status_code == 429


def test_duplicate_email_is_refused(client, register):
    register("a@example.test")
    body = {"email": "a@example.test", "password": PASSWORD, "organization": "Autre"}
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_request_without_client_header_is_refused(register):
    account = register("a@example.test")
    response = account.post("/api/cases", json={"title": "x"}, headers={"X-Magnolia-Client": ""})
    assert response.status_code == 403


def test_other_organization_sees_and_changes_nothing(register):
    alice, bob = register("alice@example.test"), register("bob@example.test")
    case_id = new_case(alice)
    entity = new_entity(alice, case_id).json()
    base = f"/api/cases/{case_id}"

    assert bob.get("/api/cases").json() == {"items": [], "total": 0}
    assert bob.get(base).status_code == 404
    assert bob.get(f"{base}/graph").status_code == 404
    assert new_entity(bob, case_id).status_code == 404
    patch = bob.patch(f"{base}/entities/{entity['id']}", json={"version": 1, "label": "Pris"})
    assert patch.status_code == 404
    assert bob.delete(f"{base}/entities/{entity['id']}").status_code == 404
    assert bob.delete(base).status_code == 404
    assert alice.get(f"{base}/graph").json()["entities"] == [entity]


def test_relation_cannot_reach_another_case(register):
    alice, bob = register("alice@example.test"), register("bob@example.test")
    case_id = new_case(alice)
    mine = new_entity(alice, case_id).json()["id"]
    sibling = new_entity(alice, new_case(alice)).json()["id"]
    foreign = new_entity(bob, new_case(bob)).json()["id"]
    for target in (sibling, foreign):
        response = alice.post(
            f"/api/cases/{case_id}/relations",
            json={"type": "knows", "from_id": mine, "to_id": target},
        )
        assert response.status_code == 422
    assert alice.get(f"/api/cases/{case_id}/graph").json()["relations"] == []


def test_observed_fact_requires_a_source(register):
    account = register("a@example.test")
    case_id = new_case(account)
    assert new_entity(account, case_id, status="observed").status_code == 422
    source = account.post(
        f"/api/cases/{case_id}/sources",
        json={
            "title": "Registre fictif",
            "url": "https://example.test/acte",
            "acquired_at": "2026-12-23T03:00:00Z",
        },
    ).json()
    entity = new_entity(account, case_id, status="observed", source_id=source["id"])
    assert entity.status_code == 201
    removed = account.patch(
        f"/api/cases/{case_id}/entities/{entity.json()['id']}",
        json={"version": 1, "source_id": None},
    )
    assert removed.status_code == 422


def test_source_url_must_be_http(register):
    account = register("a@example.test")
    response = account.post(
        f"/api/cases/{new_case(account)}/sources",
        json={
            "title": "Piège",
            "url": "javascript:alert(1)",
            "acquired_at": "2026-12-23T03:00:00Z",
        },
    )
    assert response.status_code == 422


def test_concurrent_edits_keep_only_one(register):
    account = register("a@example.test")
    case_id = new_case(account)
    url = f"/api/cases/{case_id}/entities/{new_entity(account, case_id).json()['id']}"

    def edit(label):
        return account.patch(url, json={"version": 1, "label": label}).status_code

    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(edit, "abcd")) == [200, 409, 409, 409]
    assert account.get(f"/api/cases/{case_id}/graph").json()["entities"][0]["version"] == 2


def test_deleting_entity_removes_its_relations(register):
    account = register("a@example.test")
    case_id = new_case(account)
    a, b = (new_entity(account, case_id).json()["id"] for _ in range(2))
    relation = {"type": "knows", "from_id": a, "to_id": b}
    assert account.post(f"/api/cases/{case_id}/relations", json=relation).status_code == 201
    assert account.delete(f"/api/cases/{case_id}/entities/{b}").status_code == 204
    graph = account.get(f"/api/cases/{case_id}/graph").json()
    assert [e["id"] for e in graph["entities"]] == [a]
    assert graph["relations"] == []


@pytest.mark.parametrize(
    ("role", "write", "delete_case"), [("viewer", 403, 403), ("analyst", 201, 403)]
)
def test_role_limits(register, role, write, delete_case):
    account = register("a@example.test")
    case_id = new_case(account)
    set_role(role)
    assert account.get(f"/api/cases/{case_id}/graph").status_code == 200
    assert new_entity(account, case_id).status_code == write
    assert account.delete(f"/api/cases/{case_id}").status_code == delete_case

from pathlib import Path

from test_api import new_case, set_role

from magnolia_api.config import get_settings
from magnolia_api.knowledge import parse_markdown, resolve_link, scan_vault, split_frontmatter

VAULT = Path(__file__).parent / "fixtures" / "vault"


def enable_vault(monkeypatch, path: Path = VAULT) -> None:
    monkeypatch.setenv("MAGNOLIA_VAULT_PATH", str(path))
    get_settings.cache_clear()


def test_frontmatter_and_wiki_links():
    raw = "---\npole: home\ntags: [a, b]\n---\n\n# Titre\n\nVoir [[Cible|alias]].\n"
    meta, body = split_frontmatter(raw)
    assert meta["pole"] == "home"
    assert meta["tags"] == ["a", "b"]
    parsed = parse_markdown(
        "00-BRAIN-HOME.md", "---\npole: home\n---\n\n# Titre\n\nVoir [[Cible]].\n"
    )
    assert parsed.title == "Titre"
    assert parsed.links == ["Cible"]
    assert "Titre" in body


def test_resolve_link_by_stem_and_path():
    by_path = {"01-quanty/fiches/F01-demo.md": "01-quanty/fiches/F01-demo.md"}
    by_stem = {"f01-demo": ["01-quanty/fiches/F01-demo.md"]}
    assert resolve_link("F01-demo", by_path, by_stem) == "01-quanty/fiches/F01-demo.md"
    assert (
        resolve_link("01-quanty/fiches/F01-demo", by_path, by_stem)
        == "01-quanty/fiches/F01-demo.md"
    )
    assert resolve_link("absent", by_path, by_stem) is None


def test_generic_post_heading_uses_filename():
    parsed = parse_markdown(
        "articles/16_zettel.md",
        "---\ncategory: Outils\n---\n\n# (post)\n\nTexte.\n",
    )
    assert parsed.title == "16_zettel — Outils"


def test_scan_skips_obsidian_folder(tmp_path):
    vault = tmp_path / "vault"
    (vault / ".obsidian").mkdir(parents=True)
    (vault / ".obsidian" / "app.json").write_text("{}", encoding="utf-8")
    (vault / "note.md").write_text("# Note\n", encoding="utf-8")
    scan = scan_vault(vault)
    assert [item.path for item in scan.files] == ["note.md"]


def test_import_builds_searchable_graph(register, monkeypatch):
    enable_vault(monkeypatch)
    account = register("a@example.test")
    case_id = new_case(account)
    imported = account.post(f"/api/cases/{case_id}/knowledge/import")
    assert imported.status_code == 200, imported.text
    body = imported.json()
    assert body["documents"] == 4
    assert body["created"] == 4
    assert body["unresolved_links"] == 1

    summary = account.get(f"/api/cases/{case_id}/knowledge").json()
    assert summary["notes"] == 3
    assert summary["annexes"] == 1
    assert summary["poles"]["quanty"] == 3

    found = account.get(
        f"/api/cases/{case_id}/knowledge/documents", params={"q": "surapprentissage"}
    ).json()
    assert found["total"] == 1
    assert found["items"][0]["path"] == "01-quanty/fiches/F01-demo.md"

    document = account.get(
        f"/api/cases/{case_id}/knowledge/documents/{found['items'][0]['id']}"
    ).json()
    assert "surapprentissage" in document["body"]
    assert document["incoming"]
    resolved = account.get(
        f"/api/cases/{case_id}/knowledge/resolve", params={"target": "F01-demo"}
    )
    assert resolved.status_code == 200
    assert resolved.json()["id"] == document["id"]

    graph = account.get(f"/api/cases/{case_id}/graph").json()
    types = {entity["type"] for entity in graph["entities"]}
    assert {"pole", "note", "annex"} <= types
    assert any(relation["type"] == "wiki_link" for relation in graph["relations"])
    home = next(
        entity
        for entity in graph["entities"]
        if entity["properties"].get("path") == "00-BRAIN-HOME.md"
    )
    assert home["properties"]["document_id"]


def test_reimport_is_idempotent(register, monkeypatch):
    enable_vault(monkeypatch)
    account = register("a@example.test")
    case_id = new_case(account)
    first = account.post(f"/api/cases/{case_id}/knowledge/import").json()
    second = account.post(f"/api/cases/{case_id}/knowledge/import").json()
    assert second["created"] == 0
    assert second["unchanged"] == first["documents"]
    assert second["relations"] == first["relations"]
    graph = account.get(f"/api/cases/{case_id}/graph").json()
    assert len(graph["entities"]) == first["entities"]


def test_bootstrap_creates_one_brain_case(register, monkeypatch):
    enable_vault(monkeypatch)
    account = register("a@example.test")
    first = account.post("/api/knowledge/bootstrap")
    second = account.post("/api/knowledge/bootstrap")
    assert first.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert account.get("/api/cases").json()["total"] == 1
    status = account.get("/api/knowledge/vault").json()
    assert status == {"configured": True, "available": True, "files": 4}


def test_other_org_cannot_read_imported_notes(register, monkeypatch):
    enable_vault(monkeypatch)
    alice, bob = register("alice@example.test"), register("bob@example.test")
    case_id = new_case(alice)
    alice.post(f"/api/cases/{case_id}/knowledge/import")
    document_id = alice.get(f"/api/cases/{case_id}/knowledge/documents").json()["items"][0]["id"]
    assert bob.get(f"/api/cases/{case_id}/knowledge").status_code == 404
    assert bob.get(f"/api/cases/{case_id}/knowledge/documents").status_code == 404
    assert bob.get(f"/api/cases/{case_id}/knowledge/documents/{document_id}").status_code == 404
    assert bob.post(f"/api/cases/{case_id}/knowledge/import").status_code == 404


def test_viewer_cannot_import(register, monkeypatch):
    enable_vault(monkeypatch)
    account = register("a@example.test")
    case_id = new_case(account)
    set_role("viewer")
    assert account.post(f"/api/cases/{case_id}/knowledge/import").status_code == 403
    assert account.post("/api/knowledge/bootstrap").status_code == 403


def test_missing_vault_is_explicit(register, monkeypatch):
    monkeypatch.setenv("MAGNOLIA_VAULT_PATH", "")
    get_settings.cache_clear()
    account = register("a@example.test")
    assert account.get("/api/knowledge/vault").json()["configured"] is False
    assert account.post(f"/api/cases/{new_case(account)}/knowledge/import").status_code == 503


def test_login_still_required_for_vault(client):
    assert client.get("/api/knowledge/vault").status_code == 401

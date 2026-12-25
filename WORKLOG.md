# WORKLOG

## 2026-12-23, session omp-2026-12-23

- Dépôt initialisé à partir de `AGENTS.md`. Le dossier ne contenait qu'un `.venv` Python 3.14 vide, réutilisé.
- CORE-1 et ROOTS-1 réservées.

## 2026-12-23, session cursor-2026-12-23

- KNOW-1 : import du coffre Obsidian (`MAGNOLIA_VAULT_PATH`) vers documents, graphe wiki et lecture dans l'atelier.
- Vérifié : `ruff check` OK ; `pytest` 25 passed ; `npm run typecheck` OK ; import réel 182 fichiers (153 notes, 29 annexes), 189 entités, 1282 relations. UI : recherche, lecture F10, lien wiki vers `00-BRAIN-HOME`, graphe.

## 2026-12-25, session cursor-2026-12-25

- DOC-1 : README, `docs/INSTALL.md`, `docs/TOOLBOX.md`, `docs/CLI.md`. CLI 1.0 copiée dans `apps/cli/` (chemins personnels retirés du terminal).
- Public docs translated to English: README, install guide, toolbox, CLI, LINEN, `.env.example`.
- Web UI, API error messages, and CLI/terminal translated to English.
- Bind web/API/terminal on all local interfaces. CLI 1.1 adds public `lookup` (DNS, RDAP, certificates, HTTP).

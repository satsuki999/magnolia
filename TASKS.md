# TASKS

Statuts : `todo`, `in-progress`, `blocked`, `done`. Réserver une tâche avant de modifier ses fichiers.

| ID | Tâche | Session | Fichiers | Dépend de | Statut |
|---|---|---|---|---|---|
| CORE-1 | Schéma, migrations, auth, isolation par organisation, audit | omp-2026-12-23 | `apps/api/`, `docker-compose.yml`, `.env.example` | | in-progress |
| ROOTS-1 | API et interface du graphe : entités, relations, sources | omp-2026-12-23 | `apps/api/`, `apps/web/` | CORE-1 | in-progress |
| WEB-1 | Design system, connexion, liste des dossiers | omp-2026-12-23 | `apps/web/` | CORE-1 | todo |
| ROOTS-2 | Plus courts chemins, métriques, import/export, undo/redo | | `apps/web/`, `apps/api/` | ROOTS-1 | todo |
| JOBS-1 | Redis, worker, tâches idempotentes | | `apps/worker/` | CORE-1 | todo |
| BLOOM-1 | DNS, RDAP, certificate transparency | | `modules/bloom/` | JOBS-1 | todo |
| SAP-1 | Lecture seule Solana, Ethereum, Bitcoin | | `modules/sap/` | JOBS-1 | todo |
| LINEN-1 | Validation IBAN/BIC, relevés autorisés (bibliothèque, sans route API) | claude-2026-12-23-linen | `modules/linen/` | | done |
| LINEN-2 | Routes API, import de relevés et propositions vers ROOTS | | `apps/api/`, `apps/web/`, `modules/linen/` | CORE-1, ROOTS-1, LINEN-1 | todo |
| PETAL-1 | Documents, SHA-256, extraction, OCR isolé | | `modules/petal/` | JOBS-1 | todo |
| CANOPY-1 | Registres d'entreprises | | `modules/canopy/` | JOBS-1 | todo |
| POLLEN-1 | Agents, fournisseurs, MCP, limites de coût | | `modules/pollen/` | JOBS-1 | todo |
| ARSENAL-1 | Registre de plugins, SDK, workflows | | `arsenal/`, `packages/sdk/` | JOBS-1 | todo |
| KNOW-1 | Import du coffre Obsidian, recherche et lecture des notes | cursor-2026-12-23 | `apps/api/`, `apps/web/`, `migrations/` | CORE-1, ROOTS-1 | done |
| DOC-1 | README, guide d'installation, liste des outils, CLI dans le dépôt | cursor-2026-12-25 | `README.md`, `docs/`, `apps/cli/` | KNOW-1 | done |

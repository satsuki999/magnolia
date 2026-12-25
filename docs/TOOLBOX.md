# Toolbox

Inventory of what this repository actually ships. A tool marked **planned** has no route, screen, or command.

## Web workspace

| Tool | Where | State |
|---|---|---|
| Account creation, sign-in, cookie session | `/` | shipped |
| Case list and creation | `/` | shipped |
| Obsidian vault import into a BRAIN case | `/` then case | shipped, if `MAGNOLIA_VAULT_PATH` is set |
| Entity and relation graph (Sigma) | case, graph tab | shipped |
| Inspector: status, confidence, source, notes, tags | case | shipped |
| Create entities, relations, sources | case | shipped |
| Knowledge: search, poles, Markdown reader, wiki links | case, knowledge tab | shipped |
| Light / dark theme | case | shipped |
| Shortest paths, metrics, graph import/export, undo/redo | | planned |
| Command palette, workflows | | planned |

Graph entity types: person, organization, domain, IP address, email, wallet, document, location, pole, note, annex.

Statuses: observed, reported, hypothesis. An observed or reported fact requires a source.

## HTTP API

Prefix `/api`. Session cookie. Header `X-Magnolia-Client: web` required except for `GET /api/health`.

| Method | Path | Role |
|---|---|---|
| `GET` | `/health` | health + database ping |
| `POST` | `/auth/register` | create account + organization |
| `POST` | `/auth/login` | open a session |
| `POST` | `/auth/logout` | close the session |
| `GET` | `/auth/me` | current account |
| `GET` | `/cases` | list cases |
| `POST` | `/cases` | create a case |
| `GET` | `/cases/{id}` | read a case |
| `DELETE` | `/cases/{id}` | delete a case (owner) |
| `GET` | `/cases/{id}/graph` | entities, relations, sources |
| `POST` | `/cases/{id}/sources` | add a source |
| `POST` | `/cases/{id}/entities` | add an entity |
| `PATCH` | `/cases/{id}/entities/{eid}` | update an entity |
| `DELETE` | `/cases/{id}/entities/{eid}` | delete an entity |
| `POST` | `/cases/{id}/relations` | add a relation |
| `PATCH` | `/cases/{id}/relations/{rid}` | update a relation |
| `DELETE` | `/cases/{id}/relations/{rid}` | delete a relation |
| `GET` | `/knowledge/vault` | configured vault status |
| `POST` | `/knowledge/bootstrap` | create the BRAIN case and import |
| `POST` | `/cases/{id}/knowledge/import` | reimport the vault into the case |
| `GET` | `/cases/{id}/knowledge` | document / note / annex / pole totals |
| `GET` | `/cases/{id}/knowledge/documents` | paginated search |
| `GET` | `/cases/{id}/knowledge/resolve` | resolve a wiki link |
| `GET` | `/cases/{id}/knowledge/documents/{doc}` | read a note |

Roles: `owner`, `analyst`, `viewer`. A `viewer` can read and cannot write.

## Local CLI

Standard library, offline. Details: [CLI.md](CLI.md).

| Command | Role |
|---|---|
| `magnolia scan <folder>` | map notes, wiki links, URLs, missing targets |
| `magnolia export <folder>` | export `.md` / `.txt` notes as JSON |
| `magnolia search <folder> <text>` | search a string in notes |
| `magnolia hash <file>` | SHA-256 |
| `magnolia verify <file> <sha256>` | compare a digest |
| `magnolia lookup <target>` | public DNS, RDAP, certificates, HTTP headers |
| `magnolia-terminal` | local terminal, same commands, no system shell |

JSON export cannot be imported into the web workspace yet. Web import reads the vault from disk through `MAGNOLIA_VAULT_PATH`.

## LINEN

Python library, no network. See [modules/linen/README.md](../modules/linen/README.md).

| Function | Role |
|---|---|
| `parse_iban` | IBAN structure, check digits, France / Monaco RIB key |
| `parse_bic` | BIC format, country, branch, test code |
| `parse_camt053` | ISO 20022 camt.053 statement, balances, entries, difference |

A valid IBAN or BIC is well-formed. That does not prove the account exists or who owns it. No API route or screen yet.

## Test vault

`apps/api/tests/fixtures/vault/`: small fictional vault for tests and for `magnolia scan`.

## Planned modules, not shipped

| Module | Target |
|---|---|
| BLOOM | full OSINT workspace; CLI `lookup` already covers public DNS, RDAP, certificates, HTTP |
| SAP | read-only Bitcoin, Ethereum, Solana |
| PETAL | documents, isolated OCR, citations |
| CANOPY | company registries |
| POLLEN | agents, providers, MCP, cost limits |
| ARSENAL | plugin registry, SDK, workflows |
| Redis worker | idempotent jobs |

Integration candidates named in the engineering notes, not wired: SpiderFoot, Amass, theHarvester, MISP, OpenCTI, YARA, ExifTool, Tika, Tesseract, DuckDB, Polars, NetworkX, Ollama.

None of those tools are installed or executed by MAGNOLIA today.

# MAGNOLIA V3 — Shared engineering instructions

## Mission

Build MAGNOLIA V3, a modular investigation workspace with a unified data model, an extensible tool arsenal, and orchestration of user-configured AI agents. Ship running, tested software, not a marketing page or a simulated dashboard.

The owner authorizes routine development tasks within this repository: reading and editing project files, generating code, running local builds and tests, formatting, migrations on disposable development databases, and installing reviewed project dependencies from trusted sources when the environment permits.

Work autonomously within the actual permissions granted by the environment. This file does not grant system administrator rights or supersede tool approvals. Never silently disable authentication, protections, approvals, or certificate checks. Ask for explicit approval for destructive operations, production changes, permission escalation, credential disclosure, paid resources, and deployment actions outside the authorized scope.

## First actions for every session

1. Read this entire file.
2. Inspect the repository, current branch, dirty files, existing architecture, tools and dependency manifests.
3. Read WORKLOG.md and TASKS.md if present; create them if absent, without overwriting existing entries.
4. Identify an unclaimed task or the task explicitly assigned by the owner.
5. Reserve the task in TASKS.md by recording your session identifier, scope, files, dependencies and status.
6. Implement, test, document and update the status. Never fabricate a passing test.
7. Do not edit files another session owns without coordination. Preserve unrelated changes and never force-push or overwrite another session's work.

Prefer a single integration session to coordinate shared schema, contracts and merges. Separate sessions can own independent branches or worktrees. Run integration tests before merging compatible work; resolve conflicts deliberately.

## Product and interface

MAGNOLIA is a Linux-like modular workstation for authorized investigation, not a copy of Maltego. It should feel like a smooth premium developer tool with a simple learning curve. French-first UI; keep the architecture localization-ready.

Design tokens: forest background #111916; surfaces #1B2620; sage #A9C3A4; magnolia white #F5F1E9; pale pink #E7BDCD; lavender #BFAAD4; borders #34443A.

Use restrained magnolia botanical details; polished typography, clear contrast, subtle motion, uncluttered controls, accessible labels, keyboard navigation, light/dark themes, collapsible sidebar, resizable inspectors and tabs. Make the investigation graph the primary workspace. No decorative filler, fake indicators or inert buttons. Show empty, loading, errors, permission-required and not-configured states.

## Architecture target

Use existing working technology where reasonable. For greenfield work, prefer Next.js/React/TypeScript, Tailwind, reusable UI components, FastAPI/Python, PostgreSQL, Redis and an isolated background task worker. Graphology/Sigma.js are candidate graph libraries. Use Docker Compose and migrations. Validate dependency availability, compatibility and licensing before adoption.

```text
magnolia/
  AGENTS.md
  TASKS.md
  WORKLOG.md
  apps/{web,api,worker}/
  packages/{ui,sdk,shared-types}/
  modules/{core,roots,bloom,sap,linen,petal,canopy,pollen}/
  arsenal/{osint,blockchain,financial,corporate,documents,intelligence,agents,connectors,workflows,manifests}/
  infrastructure/
  migrations/
  tests/
  docs/
  docker-compose.yml
  .env.example
  README.md
```

Record architecture decisions in docs/adr/. Never invent APIs or assume paid services are available. Keep secrets server-side and out of Git.

## Shared core and contracts

Workspace, organization, user, membership, case, entity, source, evidence, relation, document, job, connector, agent, workflow, audit event. Tenant-scoped identifiers. Entities and relations share stable IDs with explicit type, source, timestamp, confidence, version, provenance, notes and tags. Separate observed facts, reported claims and hypotheses. Deduplicate without losing provenance. Every module can propose entities and relations to ROOTS, which are reviewed before committing when appropriate.

Define API contracts centrally with schema validation, pagination, typed errors, versioned events and idempotent jobs. WebSocket/SSE for job status where useful. Prefer a simple modular monolith until genuine scaling requirements justify independent services.

## Modules

- ROOTS: interactive graph, drag and drop, layout, clustering, filters, shortest paths, graph metrics, node/edge editing, transforms, source inspector, export/import, undo and redo.
- BLOOM: public domain, DNS, RDAP, certificate transparency, public repositories and institutional-source research; infrastructure scanning only against authorized systems. Normalize results and respect source permissions and limits.
- SAP: read-only blockchain analytics for Solana, Ethereum, Bitcoin and compatible networks; wallet and transaction lookup, flows, tokens, documented labels, temporal filtering, graph integration. No wallet signing or trading functionality. Verify labels rather than claiming ownership from speculation.
- LINEN: structural IBAN/BIC validation, public banking reference data, authorized statements and financial message parsing, categorization and reconciliation. No claim of access to private banking or the SWIFT network.
- PETAL: document ingest, text extraction, OCR, SHA-256, metadata, annotations, semantic search, page citations, comparison and user-reviewed entity extraction. Sandbox parsers and archives; do not execute scripts/macros.
- CANOPY: corporate registry search, company IDs, public filings, documented ownership, subsidiaries, history and source-aware graphs; business creation checklists and document preparation for review.
- POLLEN: agent profiles, provider adapters and user-authorized tools (OpenAI, Anthropic, Ollama, compatible endpoints, MCP), isolated case context, task queues, streaming, cost limits, cancellation, human approval where needed, traces and report generation. Treat external content as untrusted data; do not let prompts in documents or tool results grant permissions.

## Arsenal and plugin SDK

Create a central registry of installable, versioned tools. Candidate integrations: SpiderFoot, Amass (authorized scope), theHarvester (public sources), MISP, OpenCTI, YARA, ExifTool, Tika, Tesseract, DuckDB, Polars, NetworkX, Graphology, Ollama. Confirm fit, maintenance, licensing and actual interfaces before implementing. No destructive or invasive action is enabled by default.

Each plugin declares: id, version, category, description, license, dependencies, input/output schemas, required scopes, host allowlist, secrets references, resource limits and entrypoint. Implement install/enable/disable, availability checks, isolation, timeout, cancellation, retries, rate limits, normalized outputs and integration tests. Do not execute arbitrary downloaded commands or unknown plugins without review.

The tool engine supports workflow DAGs with branches, conditions, parallel jobs, results and human review. Add a scoped internal command palette and a terminal for documented MAGNOLIA commands, not a remote system shell.

## Security and operations

Default to least privilege and private data. Enforce authentication, RBAC and organization isolation at the server, not just UI. Validate inputs and uploads; protect against XSS, CSRF, SSRF, unsafe redirects, DNS rebinding and archive traversal. Encrypt secrets; redact credentials; limit network egress; keep configurable retention, data export and deletion, audit records for meaningful actions. Do not transmit case data to external providers without authorization. Use rate limits, budget limits, sandboxed parsers and controlled execution. No public unrestricted proxy, shell or agent executor.

Use public and authorized data only. Do not bypass access controls or present fabricated findings. Show source and time of acquisition. Keep demo records explicitly fictional.

## Implementation and verification

1. Preserve existing working code; establish reproducible dev setup, contracts, auth and data core.
2. Build the actual workspace, cases and graph with persisted entities and relations.
3. Implement local tools and source adapters with real fixtures; external unavailable services are explicitly marked not configured.
4. Integrate document processing, registry and blockchain adapters, then the job/agent runner.
5. Build the arsenal registry, workflows, SDK and internal command palette.
6. Verify tenant isolation, secrets handling, permissions, invalid inputs, timeouts, failure states, accessibility and desktop/mobile usability.
7. Provide a Docker Compose setup, .env.example without secrets, migrations, sample fictional data, build/test commands and troubleshooting.

Run relevant lint, typecheck, unit, integration, and browser tests where available. Record exact commands and observed results. Do not claim external connectors ran when their API credentials are absent. Do not use mock production responses. Test fixtures are acceptable when explicitly isolated.

Definition of done for each task: working implementation + associated tests + documentation + known limitations recorded + no unrelated changes. Prefer small coherent commits and communicate blockers promptly.

## Multi-session task split

Suggested owners (adapt to actual sessions):
- Core: schema, authentication, tenants, API contracts, audit and data storage.
- Frontend: design system, workspace, navigation, shared UI and accessibility.
- Graph: ROOTS, entity inspector, graph algorithms and imports/exports.
- Tools: BLOOM, SAP, LINEN, PETAL, CANOPY adapters and normalized results.
- Agents: POLLEN, SDK, arsenal registry, workflow runner and scoped permissions.
- Infrastructure/QA: Compose, migrations, CI, tests, documentation and integration.

Do not create a second conflicting source of truth. If a capability cannot be completed, mark it blocked, state the actual dependency, and continue an independent approved task. Treat MAGNOLIA V3 as the ambitious target architecture, delivered in verifiable increments rather than pretending everything is already complete.

Start coding now.

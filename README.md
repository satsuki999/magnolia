# MAGNOLIA

> Explore. Connect. Understand.

Investigation and knowledge workspace: cases, entity graph, Obsidian vault, local CLI.

Public repository: [github.com/satsuki999/magnolia](https://github.com/satsuki999/magnolia)

## What ships today

| Surface | Role |
|---|---|
| **Web** (`apps/web`) | Sign-in, cases, ROOTS graph, vault reader |
| **API** (`apps/api`) | Auth, organization isolation, cases, graph, vault import |
| **CLI** (`apps/cli`) | Scan, export, search, SHA-256, public OSINT lookup, local terminal |
| **LINEN** (`modules/linen`) | IBAN, BIC, camt.053 statements — library, no screen |

Blockchain, OCR documents, company registries, agents, and the plugin arsenal are planned. They are not shipped. Public DNS, RDAP, certificate, and HTTP lookups ship in the CLI.

## Quick start

Requirements: Git, Docker, Python 3.12+, Node.js 20+.

```powershell
git clone https://github.com/satsuki999/magnolia.git
cd magnolia
copy .env.example .env
```

Set `MAGNOLIA_DB_PASSWORD` and use the same password in `MAGNOLIA_DATABASE_URL`. Full guide: [docs/INSTALL.md](docs/INSTALL.md).

```powershell
docker compose up -d
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "apps/api[dev]" -e "modules/linen[dev]"
cd apps\api
..\..\.venv\Scripts\python.exe -m alembic upgrade head
..\..\.venv\Scripts\python.exe -m uvicorn magnolia_api.main:app --host 0.0.0.0 --port 8100
```

In a second terminal:

```powershell
cd apps\web
npm install
npm run dev
```

Open [http://127.0.0.1:3100](http://127.0.0.1:3100) or `http://<this-machine-LAN-IP>:3100`.

CLI:

```powershell
.\apps\cli\magnolia.cmd --help
```

## Documentation

- [Install guide](docs/INSTALL.md)
- [Toolbox](docs/TOOLBOX.md)
- [CLI](docs/CLI.md)
- [LINEN](modules/linen/README.md)

## Status

Active development. Demo records in the test vault are fictional.

## Use

MAGNOLIA is for lawful research, education, and authorized investigations. Public or authorized data only. Users remain responsible for complying with applicable law.

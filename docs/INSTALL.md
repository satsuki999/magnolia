# Install guide

MAGNOLIA runs locally: PostgreSQL in Docker, FastAPI backend, Next.js UI, Python CLI.

## Requirements

| Tool | Version | Role |
|---|---|---|
| Git | recent | clone the repository |
| Docker Desktop | Compose v2 | PostgreSQL 16 |
| Python | 3.12+ (CLI only: 3.8+) | API, LINEN, CLI |
| Node.js | 20+ | web UI |
| npm | bundled with Node | web dependencies |

Windows, macOS, and Linux. PowerShell commands below include a `bash` equivalent when the path changes.

## 1. Clone

```powershell
git clone https://github.com/satsuki999/magnolia.git
cd magnolia
```

## 2. Environment file

```powershell
copy .env.example .env
```

```bash
cp .env.example .env
```

Edit `.env`:

```env
MAGNOLIA_DB_PASSWORD=chooseAPassword
MAGNOLIA_DATABASE_URL=postgresql+psycopg://magnolia:chooseAPassword@127.0.0.1:55432/magnolia
MAGNOLIA_ALLOW_REGISTRATION=true
MAGNOLIA_COOKIE_SECURE=false
MAGNOLIA_VAULT_PATH=
```

- Password: letters and digits. It is interpolated into the connection URL.
- `MAGNOLIA_VAULT_PATH`: Obsidian vault folder, or a parent folder that contains `obsidian-vault/`. Leave empty if you are not importing a vault.
- Never commit `.env`.

## 3. PostgreSQL

From the repository root:

```powershell
docker compose up -d
docker compose ps
```

The service listens on `127.0.0.1:55432` only. Volume: `magnolia_db-data`.

## 4. Python environment

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install -e "apps/api[dev]" -e "modules/linen[dev]"
```

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -U pip
.venv/bin/python -m pip install -e "apps/api[dev]" -e "modules/linen[dev]"
```

## 5. Migrations

```powershell
cd apps\api
..\..\.venv\Scripts\python.exe -m alembic upgrade head
```

```bash
cd apps/api
../../.venv/bin/python -m alembic upgrade head
```

Re-run after every new Alembic revision.

## 6. API

Still from `apps/api`, with `.env` at the repository root:

```powershell
..\..\.venv\Scripts\python.exe -m uvicorn magnolia_api.main:app --host 0.0.0.0 --port 8100
```

```bash
../../.venv/bin/python -m uvicorn magnolia_api.main:app --host 0.0.0.0 --port 8100
```

Health: [http://127.0.0.1:8100/api/health](http://127.0.0.1:8100/api/health) should return `{"status":"ok"}`.

## 7. Web UI

Second terminal, from `apps/web`:

```powershell
npm install
npm run dev
```

Open [http://127.0.0.1:3100](http://127.0.0.1:3100), or `http://<LAN-IP>:3100` from another device on the same network. Windows Firewall may need to allow ports 3100, 8100, and 8765.

Create an account (email, password of at least 12 characters, organization name). Then create a case, or **Import all knowledge** if `MAGNOLIA_VAULT_PATH` points at a readable folder.

The UI proxies `/api` to `MAGNOLIA_API_URL` (default `http://127.0.0.1:8100`).

## 8. CLI

The CLI needs Python 3.8+ and the standard library only. No network access.

Windows, from the repository root:

```powershell
.\apps\cli\magnolia.cmd --help
.\apps\cli\magnolia.cmd --version
```

To put it on the user PATH:

```powershell
$cli = (Resolve-Path .\apps\cli).Path
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$cli*") {
  [Environment]::SetEnvironmentVariable("Path", "$userPath;$cli", "User")
}
```

Reopen the terminal, then run `magnolia --help`.

Linux / macOS:

```bash
chmod +x apps/cli/magnolia apps/cli/magnolia-terminal
./apps/cli/magnolia --help
```

Local graphical terminal (Magnolia commands only):

```powershell
.\apps\cli\magnolia-terminal.cmd
```

```bash
./apps/cli/magnolia-terminal
```

It listens on all local interfaces starting at port 8765 and opens the browser. Command details: [CLI.md](CLI.md).

## 9. Verify

API (PostgreSQL running, `.env` filled in):

```powershell
cd apps\api
..\..\.venv\Scripts\python.exe -m ruff check .
..\..\.venv\Scripts\python.exe -m pytest
```

LINEN:

```powershell
cd modules\linen
..\..\.venv\Scripts\python.exe -m ruff check .
..\..\.venv\Scripts\python.exe -m pytest
```

Web:

```powershell
cd apps\web
npm run typecheck
```

CLI:

```powershell
.\apps\cli\magnolia.cmd scan apps\api\tests\fixtures\vault
```

API tests recreate the schema of the disposable `magnolia_test` database on the same server. They do not touch the `magnolia` database.

## Stop

- API and web: `Ctrl+C` in their terminals
- CLI terminal: `Ctrl+C`
- Database: `docker compose stop` (data stays in the volume)

## Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| `MAGNOLIA_DB_PASSWORD` missing on `compose up` | `.env` missing or empty | copy `.env.example`, set the password |
| API: PostgreSQL connection error | container stopped, or password differs between `.env` and the existing volume | `docker compose up -d`; if the password changed after first start, the volume still has the old one |
| `/api/health` fails | migrations not applied | `alembic upgrade head` in `apps/api` |
| Web: “Server unreachable” | API stopped, or port 8100 taken | restart uvicorn; check `MAGNOLIA_API_URL` |
| Vault import unavailable | `MAGNOLIA_VAULT_PATH` empty or folder missing | fix the path, restart the API |
| `magnolia` not found | PATH not reloaded | reopen the terminal, or run `.\apps\cli\magnolia.cmd` |
| Python 3.8+ is required | `py` / `python` not on PATH | install Python, enable “Add to PATH” |
| Port 3100, 8100, or 55432 already taken | another instance | stop the old process |

## Update

```powershell
git pull
.\.venv\Scripts\python.exe -m pip install -e "apps/api[dev]" -e "modules/linen[dev]"
cd apps\api
..\..\.venv\Scripts\python.exe -m alembic upgrade head
cd ..\web
npm install
```

Then restart the API and the web UI.

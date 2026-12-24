# Guide d'installation

MAGNOLIA se lance en local : PostgreSQL dans Docker, API FastAPI, interface Next.js, CLI Python.

## Prérequis

| Outil | Version | Rôle |
|---|---|---|
| Git | récent | cloner le dépôt |
| Docker Desktop | Compose v2 | PostgreSQL 16 |
| Python | 3.12+ (CLI seule : 3.8+) | API, LINEN, CLI |
| Node.js | 20+ | interface web |
| npm | fourni avec Node | dépendances web |

Windows, macOS et Linux. Les commandes PowerShell ci-dessous ont un équivalent `bash` indiqué quand le chemin change.

## 1. Cloner

```powershell
git clone https://github.com/satsuki999/magnolia.git
cd magnolia
```

## 2. Fichier d'environnement

```powershell
copy .env.example .env
```

```bash
cp .env.example .env
```

Éditer `.env` :

```env
MAGNOLIA_DB_PASSWORD=choisirUnMotDePasse
MAGNOLIA_DATABASE_URL=postgresql+psycopg://magnolia:choisirUnMotDePasse@127.0.0.1:55432/magnolia
MAGNOLIA_ALLOW_REGISTRATION=true
MAGNOLIA_COOKIE_SECURE=false
MAGNOLIA_VAULT_PATH=
```

- Mot de passe : lettres et chiffres. Il est inséré dans l'URL de connexion.
- `MAGNOLIA_VAULT_PATH` : dossier du coffre Obsidian, ou dossier parent qui contient `obsidian-vault/`. Laisser vide si vous n'importez pas de coffre.
- Ne jamais committer `.env`.

## 3. Base PostgreSQL

Depuis la racine du dépôt :

```powershell
docker compose up -d
docker compose ps
```

Le service écoute uniquement `127.0.0.1:55432`. Volume : `magnolia_db-data`.

## 4. Environnement Python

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

À relancer après chaque nouvelle révision Alembic.

## 6. API

Toujours depuis `apps/api`, `.env` à la racine du dépôt :

```powershell
..\..\.venv\Scripts\python.exe -m uvicorn magnolia_api.main:app --host 127.0.0.1 --port 8100
```

```bash
../../.venv/bin/python -m uvicorn magnolia_api.main:app --host 127.0.0.1 --port 8100
```

Santé : [http://127.0.0.1:8100/api/health](http://127.0.0.1:8100/api/health) doit renvoyer `{"status":"ok"}`.

## 7. Interface web

Second terminal, depuis `apps/web` :

```powershell
npm install
npm run dev
```

Ouvrir [http://127.0.0.1:3100](http://127.0.0.1:3100).

Créer un compte (e-mail, mot de passe d'au moins 12 caractères, nom d'organisation). Ensuite : créer un dossier, ou **Importer le coffre** si `MAGNOLIA_VAULT_PATH` pointe vers un dossier lisible.

L'interface proxifie `/api` vers `MAGNOLIA_API_URL` (défaut `http://127.0.0.1:8100`).

## 8. CLI

La CLI n'a besoin que de Python 3.8+ et de la bibliothèque standard. Pas d'accès réseau.

Windows, depuis la racine du dépôt :

```powershell
.\apps\cli\magnolia.cmd --help
.\apps\cli\magnolia.cmd --version
```

Pour l'avoir dans le PATH utilisateur :

```powershell
$cli = (Resolve-Path .\apps\cli).Path
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$cli*") {
  [Environment]::SetEnvironmentVariable("Path", "$userPath;$cli", "User")
}
```

Rouvrir le terminal, puis `magnolia --help`.

Linux / macOS :

```bash
chmod +x apps/cli/magnolia apps/cli/magnolia-terminal
./apps/cli/magnolia --help
```

Terminal graphique local (commandes Magnolia uniquement) :

```powershell
.\apps\cli\magnolia-terminal.cmd
```

```bash
./apps/cli/magnolia-terminal
```

Il écoute `127.0.0.1` à partir du port 8765 et ouvre le navigateur. Détail des commandes : [CLI.md](CLI.md).

## 9. Vérifier

API (PostgreSQL démarré, `.env` renseigné) :

```powershell
cd apps\api
..\..\.venv\Scripts\python.exe -m ruff check .
..\..\.venv\Scripts\python.exe -m pytest
```

LINEN :

```powershell
cd modules\linen
..\..\.venv\Scripts\python.exe -m ruff check .
..\..\.venv\Scripts\python.exe -m pytest
```

Web :

```powershell
cd apps\web
npm run typecheck
```

CLI :

```powershell
.\apps\cli\magnolia.cmd scan apps\api\tests\fixtures\vault
```

Les tests API recréent le schéma de la base jetable `magnolia_test` sur le même serveur. Ils ne touchent pas la base `magnolia`.

## Arrêt

- API et web : `Ctrl+C` dans leurs terminaux
- Terminal CLI : `Ctrl+C`
- Base : `docker compose stop` (les données restent dans le volume)

## Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| `MAGNOLIA_DB_PASSWORD` manquant au `compose up` | `.env` absent ou vide | copier `.env.example`, renseigner le mot de passe |
| API : erreur de connexion PostgreSQL | conteneur arrêté, ou mot de passe différent entre `.env` et le volume déjà créé | `docker compose up -d` ; si le mot de passe a changé après le premier démarrage, le volume garde l'ancien |
| `/api/health` échoue | migrations non appliquées | `alembic upgrade head` dans `apps/api` |
| Web : « Serveur injoignable » | API arrêtée, ou port 8100 occupé | relancer uvicorn ; vérifier `MAGNOLIA_API_URL` |
| Import du coffre indisponible | `MAGNOLIA_VAULT_PATH` vide ou dossier introuvable | corriger le chemin, redémarrer l'API |
| `magnolia` introuvable | PATH pas rechargé | rouvrir le terminal, ou lancer `.\apps\cli\magnolia.cmd` |
| Python 3.8+ est requis | `py` / `python` absent du PATH | installer Python, cocher « Add to PATH » |
| Port 3100, 8100 ou 55432 déjà pris | autre instance | arrêter l'ancien processus |

## Mise à jour

```powershell
git pull
.\.venv\Scripts\python.exe -m pip install -e "apps/api[dev]" -e "modules/linen[dev]"
cd apps\api
..\..\.venv\Scripts\python.exe -m alembic upgrade head
cd ..\web
npm install
```

Puis relancer API et web.

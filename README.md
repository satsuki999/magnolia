# MAGNOLIA

> Explore. Connect. Understand.

Atelier d'enquête et de connaissances : dossiers, graphe d'entités, coffre Obsidian, CLI locale.

Dépôt public : [github.com/satsuki999/magnolia](https://github.com/satsuki999/magnolia)

## Ce qui tourne aujourd'hui

| Surface | Rôle |
|---|---|
| **Web** (`apps/web`) | Connexion, dossiers, graphe ROOTS, lecture du coffre |
| **API** (`apps/api`) | Auth, isolation par organisation, cas, graphe, import du coffre |
| **CLI** (`apps/cli`) | Scan, export, recherche, SHA-256, terminal local |
| **LINEN** (`modules/linen`) | IBAN, BIC, relevés camt.053 — bibliothèque, sans écran |

Les modules OSINT, blockchain, documents OCR, registres d'entreprises, agents et arsenal de plugins sont prévus. Ils ne sont pas livrés.

## Démarrage rapide

Prérequis : Git, Docker, Python 3.12+, Node.js 20+.

```powershell
git clone https://github.com/satsuki999/magnolia.git
cd magnolia
copy .env.example .env
```

Renseigner `MAGNOLIA_DB_PASSWORD` et le même mot de passe dans `MAGNOLIA_DATABASE_URL`. Guide complet : [docs/INSTALL.md](docs/INSTALL.md).

```powershell
docker compose up -d
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "apps/api[dev]" -e "modules/linen[dev]"
cd apps\api
..\..\.venv\Scripts\python.exe -m alembic upgrade head
..\..\.venv\Scripts\python.exe -m uvicorn magnolia_api.main:app --host 127.0.0.1 --port 8100
```

Dans un second terminal :

```powershell
cd apps\web
npm install
npm run dev
```

Ouvrir [http://127.0.0.1:3100](http://127.0.0.1:3100).

CLI :

```powershell
.\apps\cli\magnolia.cmd --help
```

## Documentation

- [Guide d'installation](docs/INSTALL.md)
- [Liste des outils](docs/TOOLBOX.md)
- [CLI](docs/CLI.md)
- [LINEN](modules/linen/README.md)

## Statut

Développement actif. L'interface est en français. Les enregistrements de démo du coffre de test sont fictifs.

## Usage

MAGNOLIA sert à la recherche licite, à l'enseignement et aux enquêtes autorisées. Les données publiques ou autorisées uniquement. L'utilisateur reste responsable du respect des lois applicables.

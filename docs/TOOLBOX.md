# Liste des outils

Inventaire de ce qui est réellement disponible dans ce dépôt. Un outil marqué **prévu** n'a ni route, ni écran, ni commande.

## Atelier web

| Outil | Où | État |
|---|---|---|
| Création de compte, connexion, session cookie | `/` | livré |
| Liste et création de dossiers | `/` | livré |
| Import du coffre Obsidian vers un dossier BRAIN | `/` puis dossier | livré, si `MAGNOLIA_VAULT_PATH` est configuré |
| Graphe d'entités et de relations (Sigma) | dossier, onglet graphe | livré |
| Inspecteur : statut, confiance, source, notes, tags | dossier | livré |
| Création d'entités, relations, sources | dossier | livré |
| Connaissances : recherche, pôles, lecture Markdown, liens wiki | dossier, onglet connaissances | livré |
| Thème clair / sombre | dossier | livré |
| Plus courts chemins, métriques, import/export graphe, undo/redo | | prévu |
| Palette de commandes, workflows | | prévu |

Types d'entités du graphe : personne, organisation, domaine, adresse IP, e-mail, portefeuille, document, lieu, pôle, note, annexe.

Statuts : observé, rapporté, hypothèse. Un fait observé ou rapporté exige une source.

## API HTTP

Préfixe `/api`. Cookie de session. En-tête `X-Magnolia-Client: web` exigé hors `GET /api/health`.

| Méthode | Chemin | Rôle |
|---|---|---|
| `GET` | `/health` | santé + ping base |
| `POST` | `/auth/register` | créer compte + organisation |
| `POST` | `/auth/login` | ouvrir une session |
| `POST` | `/auth/logout` | fermer la session |
| `GET` | `/auth/me` | compte courant |
| `GET` | `/cases` | lister les dossiers |
| `POST` | `/cases` | créer un dossier |
| `GET` | `/cases/{id}` | lire un dossier |
| `DELETE` | `/cases/{id}` | supprimer un dossier (propriétaire) |
| `GET` | `/cases/{id}/graph` | entités, relations, sources |
| `POST` | `/cases/{id}/sources` | ajouter une source |
| `POST` | `/cases/{id}/entities` | ajouter une entité |
| `PATCH` | `/cases/{id}/entities/{eid}` | modifier une entité |
| `DELETE` | `/cases/{id}/entities/{eid}` | supprimer une entité |
| `POST` | `/cases/{id}/relations` | ajouter une relation |
| `PATCH` | `/cases/{id}/relations/{rid}` | modifier une relation |
| `DELETE` | `/cases/{id}/relations/{rid}` | supprimer une relation |
| `GET` | `/knowledge/vault` | état du coffre configuré |
| `POST` | `/knowledge/bootstrap` | créer le dossier BRAIN et importer |
| `POST` | `/cases/{id}/knowledge/import` | réimporter le coffre dans le dossier |
| `GET` | `/cases/{id}/knowledge` | totaux documents / notes / annexes / pôles |
| `GET` | `/cases/{id}/knowledge/documents` | recherche paginée |
| `GET` | `/cases/{id}/knowledge/resolve` | résoudre un lien wiki |
| `GET` | `/cases/{id}/knowledge/documents/{doc}` | lire une note |

Rôles : `owner`, `analyst`, `viewer`. Un `viewer` lit, il n'écrit pas.

## CLI locale

Bibliothèque standard, hors ligne. Détail : [CLI.md](CLI.md).

| Commande | Rôle |
|---|---|
| `magnolia scan <dossier>` | cartographier notes, liens wiki, URL, cibles manquantes |
| `magnolia export <dossier>` | exporter les notes `.md` / `.txt` en JSON |
| `magnolia search <dossier> <texte>` | chercher une chaîne dans les notes |
| `magnolia hash <fichier>` | SHA-256 |
| `magnolia verify <fichier> <sha256>` | comparer une empreinte |
| `magnolia-terminal` | terminal local, mêmes commandes, pas de shell système |

L'export JSON n'est pas encore importable dans l'atelier web. L'import web lit le coffre sur le disque via `MAGNOLIA_VAULT_PATH`.

## LINEN

Bibliothèque Python, sans réseau. Voir [modules/linen/README.md](../modules/linen/README.md).

| Fonction | Rôle |
|---|---|
| `parse_iban` | structure IBAN, clé de contrôle, clé RIB France / Monaco |
| `parse_bic` | format BIC, pays, agence, code de test |
| `parse_camt053` | relevé ISO 20022 camt.053, soldes, écritures, écart |

Un IBAN ou un BIC valide est bien formé. Cela ne prouve ni l'existence du compte, ni le titulaire. Pas de route API ni d'écran pour l'instant.

## Coffre de test

`apps/api/tests/fixtures/vault/` : mini-coffre fictif pour les tests et pour `magnolia scan`.

## Modules prévus, non livrés

| Module | Cible |
|---|---|
| BLOOM | DNS, RDAP, certificats, sources publiques |
| SAP | lecture seule Bitcoin, Ethereum, Solana |
| PETAL | documents, OCR isolé, citations |
| CANOPY | registres d'entreprises |
| POLLEN | agents, fournisseurs, MCP, limites de coût |
| ARSENAL | registre de plugins, SDK, workflows |
| Worker Redis | tâches idempotentes |

Candidats d'intégration cités dans les consignes d'ingénierie, non branchés : SpiderFoot, Amass, theHarvester, MISP, OpenCTI, YARA, ExifTool, Tika, Tesseract, DuckDB, Polars, NetworkX, Ollama.

Aucun de ces outils n'est installé ni exécuté par MAGNOLIA aujourd'hui.

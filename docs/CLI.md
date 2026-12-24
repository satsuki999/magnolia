# Magnolia CLI 1.0.0

CLI locale pour coffres Markdown. Pas de télémétrie, pas d'accès réseau. Python 3.8+ et bibliothèque standard uniquement.

Installation et PATH : [INSTALL.md](INSTALL.md).

## Commandes

```text
magnolia --help
magnolia --version
magnolia scan   <dossier> [-o analyse.json]
magnolia export <dossier> [-o coffre.json]
magnolia search <dossier> <texte> [--limit 30]
magnolia hash   <fichier>
magnolia verify <fichier> <sha256>
```

Windows : `magnolia.cmd` ou `magnolia` si le dossier `apps/cli` est dans le PATH.

Exemples, depuis la racine du dépôt :

```powershell
.\apps\cli\magnolia.cmd scan apps\api\tests\fixtures\vault
.\apps\cli\magnolia.cmd search apps\api\tests\fixtures\vault validation
.\apps\cli\magnolia.cmd hash README.md
```

## Terminal local

```powershell
.\apps\cli\magnolia-terminal.cmd
```

Le terminal n'exécute que : `help`, `version`, `vault`, `pwd`, `scan`, `export`, `search`, `hash`, `verify`, `clear`. Les pipes, redirections et le shell système sont refusés. Il écoute `127.0.0.1` uniquement.

`vault` affiche `MAGNOLIA_VAULT_PATH` s'il est défini, sinon le coffre de test du dépôt, sinon un coffre Obsidian sous `Documents`.

## Ce que lisent scan, export et search

- Fichiers `.md` et `.txt` en UTF-8
- Liens symboliques, dossiers cachés et fichiers trop volumineux ignorés
- Limites : 1 Mo par note, 40 Mo au total, 1000 notes
- Un fichier de sortie existant n'est pas écrasé

`scan` produit `magnolia-cli-analysis-v1` : nœuds, arêtes wiki, URL non consultées, cibles manquantes ou ambiguës.

`export` produit `magnolia-cli-v1` : notes, chemins relatifs, SHA-256. Les rapports peuvent contenir du texte privé.

L'analyse est structurelle. Elle ne vérifie pas les affirmations et ne consulte pas le Web. SHA-256 vérifie l'intégrité d'un fichier, pas sa innocuité.

## Lien avec l'atelier web

L'atelier importe le coffre depuis le disque (`MAGNOLIA_VAULT_PATH`), pas depuis `coffre.json`. Utiliser la CLI pour inspecter un coffre hors ligne ; utiliser le web pour le lire dans un dossier.

# Magnolia CLI 1.0.0

Local CLI for Markdown vaults. No telemetry, no network access. Python 3.8+ and the standard library only.

Install and PATH: [INSTALL.md](INSTALL.md).

## Commands

```text
magnolia --help
magnolia --version
magnolia scan   <folder> [-o analysis.json]
magnolia export <folder> [-o vault.json]
magnolia search <folder> <text> [--limit 30]
magnolia hash   <file>
magnolia verify <file> <sha256>
```

Windows: `magnolia.cmd`, or `magnolia` if `apps/cli` is on PATH.

Examples, from the repository root:

```powershell
.\apps\cli\magnolia.cmd scan apps\api\tests\fixtures\vault
.\apps\cli\magnolia.cmd search apps\api\tests\fixtures\vault validation
.\apps\cli\magnolia.cmd hash README.md
```

## Local terminal

```powershell
.\apps\cli\magnolia-terminal.cmd
```

The terminal runs only: `help`, `version`, `vault`, `pwd`, `scan`, `export`, `search`, `hash`, `verify`, `clear`. Pipes, redirects, and the system shell are rejected. It listens on `127.0.0.1` only.

`vault` prints `MAGNOLIA_VAULT_PATH` if set, otherwise the repository test vault, otherwise an Obsidian vault under `Documents`.

## What scan, export, and search read

- UTF-8 `.md` and `.txt` files
- Symlinks, hidden folders, and oversized files are skipped
- Limits: 1 MB per note, 40 MB total, 1000 notes
- An existing output file is not overwritten

`scan` writes `magnolia-cli-analysis-v1`: nodes, wiki edges, URLs that were not fetched, missing or ambiguous targets.

`export` writes `magnolia-cli-v1`: notes, relative paths, SHA-256. Reports can contain private text.

The analysis is structural. It does not check claims and does not query the Web. SHA-256 checks file integrity, not whether a file is safe.

## Link with the web workspace

The workspace imports the vault from disk (`MAGNOLIA_VAULT_PATH`), not from `vault.json`. Use the CLI to inspect a vault offline; use the web UI to read it inside a case.

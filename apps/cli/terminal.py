#!/usr/bin/env python3
"""Magnolia CLI terminal — local UI, scoped commands only, no system shell."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "magnolia.py"
HTML = ROOT / "terminal.html"
HOST = "127.0.0.1"
PORT_START = 8765
ALLOWED = {"scan", "export", "search", "hash", "verify"}
BUILTINS = {"help", "clear", "version", "pwd", "vault"}
MAX_LINE = 4000
MAX_OUTPUT = 200_000
TIMEOUT = 60

HELP = """Magnolia CLI 1.0 — terminal local, commandes documentées uniquement.

  help                         Afficher cette aide
  version                      Version du CLI
  vault                        Chemin du coffre par défaut, s'il existe
  pwd                          Dossier du CLI
  scan <dossier> [-o fichier]  Cartographier les citations
  export <dossier> [-o fichier] Exporter les notes vers Magnolia Web
  search <dossier> <texte>     Rechercher du texte dans les notes
  hash <fichier>               Calculer SHA-256
  verify <fichier> <sha256>    Comparer une empreinte
  clear                        Effacer l'écran

Pas de shell système : dir, powershell, cmd et les pipes sont refusés.
Les fichiers de sortie existants ne sont pas écrasés.
"""


def default_vault() -> str:
    candidates: list[Path] = []
    configured = os.environ.get("MAGNOLIA_VAULT_PATH", "").strip()
    if configured:
        candidates.append(Path(configured).expanduser())
    repo = ROOT.parent.parent
    candidates.extend(
        [
            repo / "apps" / "api" / "tests" / "fixtures" / "vault",
            Path.home() / "Documents" / "Obsidian Vault",
            Path.home() / "Documents" / "Obsidian",
        ]
    )
    for path in candidates:
        if not path.is_dir():
            continue
        nested = path / "obsidian-vault"
        if nested.is_dir():
            return str(nested)
        return str(path)
    return ""


def split_command(line: str) -> list[str]:
    args: list[str] = []
    buf: list[str] = []
    quote = ""
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == quote:
                quote = ""
            else:
                buf.append(ch)
        elif ch in "\"'":
            quote = ch
        elif ch.isspace():
            if buf:
                args.append("".join(buf))
                buf = []
        else:
            buf.append(ch)
        i += 1
    if quote:
        raise ValueError("Guillemet non fermé.")
    if buf:
        args.append("".join(buf))
    return args


def run_line(line: str) -> dict[str, object]:
    raw = line.strip()
    if not raw:
        return {"ok": True, "output": "", "clear": False}
    if len(raw) > MAX_LINE:
        return {"ok": False, "output": "Commande trop longue.", "clear": False}
    if any(token in raw for token in ("|", "&", ";", "`", "$(", ">", "<")):
        return {
            "ok": False,
            "output": "Refusé : ce terminal n'exécute pas de shell système.",
            "clear": False,
        }
    try:
        args = split_command(raw)
    except ValueError as error:
        return {"ok": False, "output": str(error), "clear": False}
    if not args:
        return {"ok": True, "output": "", "clear": False}

    cmd = args[0].lower()
    if cmd in {"magnolia", "magnolia.cmd", ".\\magnolia.cmd", "./magnolia"}:
        args = args[1:]
        if not args:
            return {"ok": True, "output": HELP, "clear": False}
        cmd = args[0].lower()

    if cmd in {"help", "--help", "-h"}:
        return {"ok": True, "output": HELP, "clear": False}
    if cmd == "clear":
        return {"ok": True, "output": "", "clear": True}
    if cmd in {"version", "--version"}:
        return invoke(["--version"])
    if cmd == "pwd":
        return {"ok": True, "output": str(ROOT), "clear": False}
    if cmd == "vault":
        path = default_vault()
        return {
            "ok": bool(path),
            "output": path or "Aucun coffre par défaut trouvé. Indique le dossier dans la commande.",
            "clear": False,
        }
    if cmd not in ALLOWED:
        return {
            "ok": False,
            "output": f"Commande inconnue : {args[0]}\nTape help pour la liste.",
            "clear": False,
        }
    return invoke(args)


def invoke(args: list[str]) -> dict[str, object]:
    if not CLI.is_file():
        return {"ok": False, "output": f"CLI introuvable : {CLI}", "clear": False}
    try:
        completed = subprocess.run(
            [sys.executable, str(CLI), *args],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT,
            shell=False,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "output": "Délai dépassé (60 s).", "clear": False}
    output = (completed.stdout or "") + (completed.stderr or "")
    if len(output) > MAX_OUTPUT:
        output = output[:MAX_OUTPUT] + "\n… sortie tronquée."
    return {"ok": completed.returncode == 0, "output": output.rstrip() or "(aucune sortie)", "clear": False}


class Handler(BaseHTTPRequestHandler):
    server_version = "MagnoliaTerminal/1.0"

    def log_message(self, format: str, *args: object) -> None:
        return

    def _local(self) -> bool:
        host = self.headers.get("Host", "")
        return host.startswith(f"{HOST}:") or host == HOST

    def _send(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if not self._local():
            self._send(403, b"forbidden", "text/plain; charset=utf-8")
            return
        path = urlparse(self.path).path
        if path in {"/", "/terminal.html"}:
            self._send(200, HTML.read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/api/meta":
            payload = {
                "version": "1.0.0",
                "cwd": str(ROOT),
                "vault": default_vault(),
            }
            self._send(200, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")
            return
        self._send(404, b"not found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        if not self._local():
            self._send(403, b"forbidden", "text/plain; charset=utf-8")
            return
        if urlparse(self.path).path != "/api/run":
            self._send(404, b"not found", "text/plain; charset=utf-8")
            return
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0 or length > 8000:
            self._send(400, b'{"ok":false,"output":"requete invalide"}', "application/json")
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            line = str(data.get("line", ""))
        except (json.JSONDecodeError, UnicodeError):
            self._send(400, b'{"ok":false,"output":"json invalide"}', "application/json")
            return
        result = run_line(line)
        self._send(200, json.dumps(result, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")


def pick_port() -> int:
    for port in range(PORT_START, PORT_START + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((HOST, port))
            except OSError:
                continue
            return port
    raise SystemExit("Aucun port local libre entre 8765 et 8784.")


def main() -> None:
    if not HTML.is_file() or not CLI.is_file():
        raise SystemExit("terminal.html ou magnolia.py manquant dans le dossier CLI.")
    port = pick_port()
    httpd = ThreadingHTTPServer((HOST, port), Handler)
    url = f"http://{HOST}:{port}/"
    print(f"Magnolia terminal : {url}", flush=True)
    threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nTerminal arrêté.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    os.chdir(ROOT)
    main()

#!/usr/bin/env python3
"""Magnolia CLI 1.0 — local, read-only research vault utilities."""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

VERSION = "1.1.0"
MAX_FILE = 1024 * 1024
MAX_NOTES = 1000
MAX_TOTAL = 40 * MAX_FILE
WIKI = re.compile(r"\[\[([^\[\]]+)\]\]")
URL = re.compile(r"https?://[^\s<>\x22\x27\x60\[\]]+", re.I)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def key(value):
    return re.sub(r"\.(md|txt)$", "", str(value).strip().replace("\\", "/"), flags=re.I).casefold()


def read_vault(root):
    root = Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("The path must be a folder.")
    notes, skipped, total = [], [], 0
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not (Path(directory) / d).is_symlink())
        for name in sorted(files):
            path = Path(directory) / name
            if path.suffix.lower() not in (".md", ".txt") or path.is_symlink() or not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            try:
                size = path.stat().st_size
                if size > MAX_FILE or total + size > MAX_TOTAL or len(notes) >= MAX_NOTES:
                    skipped.append(relative)
                    continue
                with path.open("rb") as stream:
                    raw = stream.read(MAX_FILE + 1)
                if len(raw) > MAX_FILE or total + len(raw) > MAX_TOTAL:
                    skipped.append(relative)
                    continue
                content = raw.decode("utf-8-sig")
            except (OSError, UnicodeError):
                skipped.append(relative)
                continue
            total += len(raw)
            note_path = relative.rsplit(".", 1)[0]
            notes.append({"id": "cli-" + hashlib.sha256(relative.encode()).hexdigest()[:20],
                          "title": Path(note_path).name, "path": note_path, "body": content,
                          "tags": "obsidian, cli", "sha256": hashlib.sha256(raw).hexdigest()})
    return notes, skipped


def references(text):
    for number, line in enumerate(text.splitlines(), 1):
        for match in WIKI.finditer(line):
            ref = match.group(1).split("|")[0].split("#")[0].strip()
            if ref:
                yield "wiki", ref, number
        for match in URL.finditer(WIKI.sub("", line)):
            url = match.group().rstrip("),.;!?")
            try:
                parsed = urlsplit(url)
                if parsed.hostname and not parsed.username and not parsed.password:
                    yield "url", url, number
            except ValueError:
                continue


def analyze(notes):
    by_path, by_name, nodes, links = {}, {}, {}, {}
    for note in notes:
        by_path.setdefault(key(note["path"]), []).append(note)
        by_name.setdefault(key(note["title"]), []).append(note)
        nodes[note["id"]] = {"id": note["id"], "title": note["title"], "path": note["path"],
                             "kind": "note", "status": "available",
                             "words": len(note["body"].split()), "sha256": note["sha256"]}
    for note in notes:
        for kind, raw, line in references(note["body"]):
            if kind == "url":
                target = "url:" + raw
                nodes.setdefault(target, {"id": target, "title": raw, "kind": "url", "status": "not_fetched"})
            else:
                k = key(raw)
                candidates = by_path.get(k, [])
                if not candidates and "/" not in k:
                    relative = key(str(Path(note["path"]).parent / raw))
                    candidates = by_path.get(relative, []) or by_name.get(k, [])
                if len(candidates) == 1:
                    target = candidates[0]["id"]
                else:
                    target = "missing:" + k
                    nodes.setdefault(target, {"id": target, "title": raw, "kind": "missing",
                                              "status": "ambiguous" if candidates else "missing"})
            e = links.setdefault((note["id"], target), {"from": note["id"], "to": target, "mentions": 0, "locations": []})
            e["mentions"] += 1
            e["locations"].append({"line": line, "reference": raw})
    return {"nodes": list(nodes.values()), "edges": list(links.values()),
            "notes": len(notes), "missing": sum(n["kind"] == "missing" for n in nodes.values()),
            "urls": sum(n["kind"] == "url" for n in nodes.values())}


def write_json(data, output):
    content = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if output:
        with Path(output).expanduser().open("x", encoding="utf-8") as file:
            file.write(content)
        print(f"Report written: {output}", file=sys.stderr)
    else:
        print(content)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="magnolia", description="Magnolia CLI — vault tools and public OSINT lookups.")
    parser.add_argument("--version", action="version", version=VERSION)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "export"):
        sub = commands.add_parser(name, help="Map citations" if name == "scan" else "Export notes for Magnolia Web")
        sub.add_argument("folder")
        sub.add_argument("-o", "--output", help="New JSON file (no overwrite)")
    search = commands.add_parser("search", help="Search text in notes")
    search.add_argument("folder")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=30)
    hashing = commands.add_parser("hash", help="Compute SHA-256")
    hashing.add_argument("file")
    verify = commands.add_parser("verify", help="Compare SHA-256 to a known digest")
    verify.add_argument("file")
    verify.add_argument("sha256")
    lookup_cmd = commands.add_parser("lookup", help="Public OSINT lookup: DNS, RDAP, certificates, HTTP")
    lookup_cmd.add_argument("target")
    lookup_cmd.add_argument("--mode", choices=("auto", "dns", "rdap", "cert", "http"), default="auto")
    args = parser.parse_args(argv)
    try:
        if args.command == "lookup":
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from lookup import lookup

            print(json.dumps(lookup(args.target, args.mode), ensure_ascii=False, indent=2))
            return 0
        if args.command == "hash":
            print(digest(args.file))
        elif args.command == "verify":
            if not re.fullmatch(r"[a-fA-F0-9]{64}", args.sha256):
                raise ValueError("Invalid SHA-256 digest.")
            equal = digest(args.file) == args.sha256.lower()
            print("Digest matches" if equal else "Digest differs")
            return 0 if equal else 1
        else:
            notes, skipped = read_vault(args.folder)
            if args.command == "scan":
                write_json({"format": "magnolia-cli-analysis-v1", **analyze(notes), "skipped": skipped}, args.output)
            elif args.command == "export":
                write_json({"format": "magnolia-cli-v1", "version": VERSION,
                            "name": Path(args.folder).resolve().name, "notes": notes, "skipped": skipped}, args.output)
            else:
                if not args.query.strip() or not 1 <= args.limit <= 1000:
                    raise ValueError("A non-empty query and a limit from 1 to 1000 are required.")
                matches = []
                for note in notes:
                    for number, line in enumerate(note["body"].splitlines(), 1):
                        if args.query.casefold() in line.casefold():
                            matches.append({"path": note["path"], "line": number, "text": line[:500]})
                            if len(matches) >= args.limit:
                                break
                    if len(matches) >= args.limit:
                        break
                write_json({"matches": matches, "skipped": skipped}, None)
        return 0
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

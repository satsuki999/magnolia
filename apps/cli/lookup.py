"""Public OSINT lookups: DNS, RDAP, certificate transparency, HTTP headers."""
from __future__ import annotations

import ipaddress
import json
import re
import socket
import ssl
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen

UA = "MagnoliaCLI/1.1 (public lookup)"
TIMEOUT = 12
MAX_BODY = 200_000
HOST = re.compile(
    r"^(?=.{1,253}$)(?!-)[a-z0-9-]{1,63}(?<!-)(?:\.(?!-)[a-z0-9-]{1,63}(?<!-))*$",
    re.I,
)
DOH = "https://cloudflare-dns.com/dns-query"


class TitleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_title = False
        self.title = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title and not self.title:
            self.title = " ".join(data.split())[:200]


def ssl_context() -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    loaded = False
    if hasattr(ssl, "enum_certificates"):
        for store in ("CA", "ROOT"):
            for cert, encoding, _trust in ssl.enum_certificates(store):
                if encoding != "x509_asn":
                    continue
                try:
                    context.load_verify_locations(cadata=ssl.DER_cert_to_PEM_cert(cert))
                    loaded = True
                except ssl.SSLError:
                    continue
    if not loaded:
        context.load_default_certs()
    return context


def fetch(url: str, accept: str = "application/json") -> tuple[int, dict[str, str], bytes]:
    request = Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urlopen(request, timeout=TIMEOUT, context=ssl_context()) as response:
            body = response.read(MAX_BODY + 1)
            headers = {key.lower(): value for key, value in response.headers.items()}
            return response.status, headers, body[:MAX_BODY]
    except HTTPError as error:
        body = error.read(MAX_BODY) if error.fp else b""
        headers = {key.lower(): value for key, value in error.headers.items()} if error.headers else {}
        return error.code, headers, body
    except URLError as error:
        raise ValueError(f"Lookup failed: {error.reason}") from error


def parse_target(raw: str) -> dict[str, str]:
    value = raw.strip()
    if not value:
        raise ValueError("A domain, IP, or URL is required.")
    if "://" in value:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Only http and https URLs can be looked up.")
        return {"kind": "url", "value": value, "host": parsed.hostname, "url": value}
    try:
        ip = ipaddress.ip_address(value)
        return {"kind": "ip", "value": str(ip), "host": str(ip)}
    except ValueError:
        pass
    host = value.rstrip(".").lower()
    if host.startswith("www."):
        host = host[4:]
    if not HOST.fullmatch(host):
        raise ValueError("Target must be a domain, IP address, or http(s) URL.")
    return {"kind": "domain", "value": host, "host": host}


def is_public_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def resolve_host(host: str) -> list[str]:
    found: list[str] = []
    try:
        for family, _, _, _, sockaddr in socket.getaddrinfo(host, None):
            address = sockaddr[0]
            if address not in found:
                found.append(address)
    except socket.gaierror:
        return []
    return found


def doh(name: str, rtype: str) -> list[str]:
    status, _, body = fetch(f"{DOH}?name={quote(name)}&type={rtype}", "application/dns-json")
    if status != 200:
        return []
    payload = json.loads(body.decode("utf-8", "replace") or "{}")
    answers = []
    for item in payload.get("Answer") or []:
        data = str(item.get("data", "")).strip()
        if data:
            answers.append(data.rstrip("."))
    return answers


def dns_lookup(host: str) -> dict[str, object]:
    records = {
        "a": doh(host, "A") or [ip for ip in resolve_host(host) if ":" not in ip],
        "aaaa": doh(host, "AAAA") or [ip for ip in resolve_host(host) if ":" in ip],
        "mx": [
            item
            for item in doh(host, "MX")
            if item.split(None, 1)[-1] not in {"", "0", "."}
        ],
        "ns": doh(host, "NS"),
        "txt": doh(host, "TXT"),
        "cname": doh(host, "CNAME"),
    }
    reverse = []
    for address in records["a"] + records["aaaa"]:
        try:
            name = socket.getfqdn(address)
            if name and name != address:
                reverse.append({"ip": address, "ptr": name})
        except OSError:
            continue
    return {"host": host, "records": records, "reverse": reverse}


def rdap_lookup(target: str) -> dict[str, object]:
    kind = "ip" if _is_ip(target) else "domain"
    status, _, body = fetch(f"https://rdap.org/{kind}/{quote(target)}")
    if status == 404:
        return {"query": target, "found": False}
    if status >= 400:
        raise ValueError(f"RDAP returned HTTP {status}.")
    data = json.loads(body.decode("utf-8", "replace") or "{}")
    events = {
        item.get("eventAction"): item.get("eventDate")
        for item in data.get("events") or []
        if item.get("eventAction")
    }
    nameservers = [
        item.get("ldhName")
        for item in data.get("nameservers") or []
        if item.get("ldhName")
    ]
    entities = []
    for item in data.get("entities") or []:
        roles = item.get("roles") or []
        handle = item.get("handle")
        vcard = item.get("vcardArray")
        name = None
        if isinstance(vcard, list) and len(vcard) > 1:
            for field in vcard[1]:
                if field and field[0] == "fn":
                    name = field[3]
                    break
        entities.append({"roles": roles, "handle": handle, "name": name})
    return {
        "query": target,
        "found": True,
        "handle": data.get("handle"),
        "ldhName": data.get("ldhName") or data.get("unicodeName"),
        "status": data.get("status") or [],
        "events": events,
        "nameservers": nameservers,
        "entities": entities[:12],
        "port43": data.get("port43"),
        "startAddress": data.get("startAddress"),
        "endAddress": data.get("endAddress"),
        "name": data.get("name"),
        "country": data.get("country"),
    }


def cert_lookup(host: str) -> dict[str, object]:
    names: list[str] = []
    samples: list[dict[str, object]] = []
    source = "crt.sh"
    status, body = 0, b""
    for _attempt in range(2):
        status, _, body = fetch(f"https://crt.sh/?q={quote(host)}&output=json")
        if status == 200:
            break
    if status == 200:
        try:
            rows = json.loads(body.decode("utf-8", "replace") or "[]")
        except json.JSONDecodeError as error:
            raise ValueError("Certificate transparency returned invalid JSON.") from error
        for row in rows:
            for name in str(row.get("name_value", "")).splitlines():
                cleaned = name.strip().lower()
                if cleaned and cleaned not in names:
                    names.append(cleaned)
            if len(samples) < 15:
                samples.append(
                    {
                        "id": row.get("id"),
                        "issuer": row.get("issuer_name"),
                        "not_before": row.get("not_before"),
                        "not_after": row.get("not_after"),
                        "name": row.get("common_name") or row.get("name_value"),
                    }
                )
        return {
            "host": host,
            "source": source,
            "certificates": len(rows),
            "names": names[:80],
            "samples": samples,
        }

    source = "certspotter"
    spot_status, _, spot_body = fetch(
        "https://api.certspotter.com/v1/issuances"
        f"?domain={quote(host)}&include_subdomains=true&expand=dns_names"
    )
    if spot_status != 200:
        raise ValueError(
            f"Certificate transparency returned HTTP {status} from crt.sh and HTTP {spot_status} from Cert Spotter."
        )
    try:
        rows = json.loads(spot_body.decode("utf-8", "replace") or "[]")
    except json.JSONDecodeError as error:
        raise ValueError("Cert Spotter returned invalid JSON.") from error
    for row in rows:
        for name in row.get("dns_names") or []:
            cleaned = str(name).strip().lower()
            if cleaned and cleaned not in names:
                names.append(cleaned)
        if len(samples) < 15:
            samples.append(
                {
                    "id": row.get("id"),
                    "issuer": None,
                    "not_before": row.get("not_before"),
                    "not_after": row.get("not_after"),
                    "name": (row.get("dns_names") or [None])[0],
                }
            )
    return {
        "host": host,
        "source": source,
        "certificates": len(rows),
        "names": names[:80],
        "samples": samples,
    }


def http_lookup(url: str) -> dict[str, object]:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    addresses = resolve_host(host)
    if not addresses:
        raise ValueError(f"Could not resolve {host}.")
    if any(not is_public_ip(address) for address in addresses if _is_ip(address)):
        raise ValueError("HTTP lookup refuses private, loopback, or link-local addresses.")
    status, headers, body = fetch(url, "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8")
    title = ""
    content_type = headers.get("content-type", "")
    if "html" in content_type or body.lstrip()[:15].lower().startswith((b"<!doctype html", b"<html")):
        parser = TitleParser()
        parser.feed(body.decode("utf-8", "replace"))
        title = parser.title
    interesting = [
        "content-type",
        "server",
        "location",
        "strict-transport-security",
        "content-security-policy",
        "x-frame-options",
        "x-content-type-options",
        "referrer-policy",
        "permissions-policy",
    ]
    return {
        "url": url,
        "status": status,
        "addresses": addresses,
        "title": title,
        "headers": {key: headers[key] for key in interesting if key in headers},
    }


def lookup(raw: str, mode: str = "auto") -> dict[str, object]:
    target = parse_target(raw)
    host = target["host"]
    result: dict[str, object] = {
        "format": "magnolia-cli-lookup-v1",
        "target": target["value"],
        "kind": target["kind"],
        "mode": mode,
    }
    if mode in {"auto", "dns"}:
        result["dns"] = dns_lookup(host)
    if mode in {"auto", "rdap"}:
        query = host if target["kind"] != "ip" else target["value"]
        try:
            result["rdap"] = rdap_lookup(query)
        except ValueError as error:
            result["rdap"] = {"query": query, "error": str(error)}
    if mode in {"auto", "cert"} and target["kind"] != "ip":
        try:
            result["certificates"] = cert_lookup(host)
        except ValueError as error:
            result["certificates"] = {"host": host, "error": str(error)}
    if mode in {"auto", "http"}:
        url = target.get("url") or f"https://{host}/"
        try:
            result["http"] = http_lookup(url)
        except ValueError as error:
            result["http"] = {"url": url, "error": str(error)}
    if mode not in {"auto", "dns", "rdap", "cert", "http"}:
        raise ValueError("Mode must be auto, dns, rdap, cert, or http.")
    return result


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False

"""ISO 20022 camt.053 bank statements, all 001.xx versions. Input is untrusted."""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from xml.etree import ElementTree as ET

from .errors import LinenError

MAX_BYTES = 10 * 1024 * 1024
_ROOT = re.compile(r"\{urn:iso:std:iso:20022:tech:xsd:camt\.053\.001\.[0-9]{2}\}Document")
_AMOUNT = re.compile(r"[0-9]{1,18}(\.[0-9]{1,5})?")


@dataclass(frozen=True, slots=True)
class Entry:
    # Signed: negative for a debit.
    amount: Decimal
    currency: str
    # BOOK, PDNG, INFO or FUTR. Only BOOK entries move the booked balance.
    status: str
    is_reversal: bool
    booking_date: date | None
    value_date: date | None
    reference: str | None
    description: str
    # Known only when the entry holds exactly one transaction.
    counterparty: str | None
    counterparty_iban: str | None
    transaction_count: int


@dataclass(frozen=True, slots=True)
class Statement:
    id: str
    # IBAN as written by the bank, or its own identifier when the account has none.
    account: str
    currency: str | None
    opening: Decimal | None
    closing: Decimal | None
    entries: tuple[Entry, ...]

    @property
    def difference(self) -> Decimal | None:
        """Closing minus (opening + booked entries). Not zero: entries are missing or altered.

        None when it cannot be computed: missing balance or entries in another currency.
        """
        booked = [entry for entry in self.entries if entry.status == "BOOK"]
        if self.opening is None or self.closing is None:
            return None
        if any(entry.currency != self.currency for entry in booked):
            return None
        return self.closing - self.opening - sum((entry.amount for entry in booked), Decimal(0))


class _NoDoctype(ET.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise LinenError("camt053.doctype", "Relevé refusé : il contient une déclaration DOCTYPE")


def _path(path: str) -> str:
    return "/".join(f"{{*}}{name}" for name in path.split("/"))


def _text(node: ET.Element, *paths: str) -> str | None:
    """Text of the first path present: tag nesting changed between camt.053 versions."""
    for path in paths:
        if text := (node.findtext(_path(path)) or "").strip():
            return text
    return None


def _required(node: ET.Element, *paths: str) -> str:
    text = _text(node, *paths)
    if text is None:
        raise LinenError("camt053.missing", f"Relevé incomplet : champ {paths[0]} absent")
    return text


def _signed_amount(node: ET.Element) -> tuple[Decimal, str]:
    raw = _required(node, "Amt")
    currency = node.find(_path("Amt")).get("Ccy")
    direction = _required(node, "CdtDbtInd")
    if not _AMOUNT.fullmatch(raw) or not currency or direction not in ("CRDT", "DBIT"):
        raise LinenError("camt053.amount", "Relevé invalide : montant, devise ou sens incorrect")
    amount = Decimal(raw)
    return (amount if direction == "CRDT" else -amount), currency


def _date(node: ET.Element, name: str) -> date | None:
    text = _text(node, f"{name}/Dt", f"{name}/DtTm")
    if text is None:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        raise LinenError("camt053.date", f"Relevé invalide : date {name} incorrecte") from None


def _entry(node: ET.Element) -> Entry:
    amount, currency = _signed_amount(node)
    is_reversal = _text(node, "RvslInd") in ("true", "1")
    transactions = node.findall(_path("NtryDtls/TxDtls"))
    description = counterparty = counterparty_iban = None
    if len(transactions) == 1:
        details = transactions[0]
        # A reversal keeps the parties of the original transaction, which went the other way.
        party = "Cdtr" if (amount < 0) != is_reversal else "Dbtr"
        counterparty = _text(details, f"RltdPties/{party}/Nm", f"RltdPties/{party}/Pty/Nm")
        counterparty_iban = _text(details, f"RltdPties/{party}Acct/Id/IBAN")
        lines = (line.text or "" for line in details.findall(_path("RmtInf/Ustrd")))
        description = " ".join(" ".join(lines).split())
    return Entry(
        amount=amount,
        currency=currency,
        status=_required(node, "Sts/Cd", "Sts"),
        is_reversal=is_reversal,
        booking_date=_date(node, "BookgDt"),
        value_date=_date(node, "ValDt"),
        reference=_text(node, "AcctSvcrRef", "NtryRef"),
        description=description or _text(node, "AddtlNtryInf") or "",
        counterparty=counterparty,
        counterparty_iban=counterparty_iban,
        transaction_count=len(transactions),
    )


def _statement(node: ET.Element) -> Statement:
    balances: dict[str, tuple[Decimal, str]] = {}
    for balance in node.findall(_path("Bal")):
        code = _text(balance, "Tp/CdOrPrtry/Cd")
        if code in ("OPBD", "PRCD", "CLBD"):
            balances.setdefault(code, _signed_amount(balance))
    # PRCD is the previous closing balance: some banks send it instead of OPBD.
    opening = balances.get("OPBD") or balances.get("PRCD")
    closing = balances.get("CLBD")
    currency = _text(node, "Acct/Ccy") or (closing or opening or (None, None))[1]
    if any(balance[1] != currency for balance in (opening, closing) if balance):
        raise LinenError("camt053.currency", "Relevé invalide : soldes dans plusieurs devises")
    return Statement(
        id=_required(node, "Id"),
        account=_required(node, "Acct/Id/IBAN", "Acct/Id/Othr/Id"),
        currency=currency,
        opening=opening[0] if opening else None,
        closing=closing[0] if closing else None,
        entries=tuple(_entry(entry) for entry in node.findall(_path("Ntry"))),
    )


def parse_camt053(data: bytes) -> list[Statement]:
    if len(data) > MAX_BYTES:
        raise LinenError("camt053.size", f"Relevé trop lourd : {MAX_BYTES // 1024**2} Mo maximum")
    try:
        root = ET.fromstring(data, ET.XMLParser(target=_NoDoctype()))
    except (ET.ParseError, LookupError, ValueError) as error:
        if isinstance(error, LinenError):
            raise
        raise LinenError("camt053.xml", "Fichier illisible : ce n'est pas du XML valide") from None
    if not _ROOT.fullmatch(root.tag):
        raise LinenError("camt053.type", "Ce fichier n'est pas un relevé camt.053")
    statements = [_statement(node) for node in root.findall(_path("BkToCstmrStmt/Stmt"))]
    if not statements:
        raise LinenError("camt053.missing", "Relevé incomplet : aucun relevé dans le fichier")
    return statements

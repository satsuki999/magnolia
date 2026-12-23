from datetime import date
from decimal import Decimal

import pytest

from magnolia_linen import LinenError, camt053, parse_camt053

# Fictional statement: names, references and amounts are made up.
OPENING = """<Bal><Tp><CdOrPrtry><Cd>OPBD</Cd></CdOrPrtry></Tp>
  <Amt Ccy="EUR">100.00</Amt><CdtDbtInd>CRDT</CdtDbtInd><Dt><Dt>2026-12-01</Dt></Dt></Bal>"""
CLOSING = """<Bal><Tp><CdOrPrtry><Cd>CLBD</Cd></CdOrPrtry></Tp>
  <Amt Ccy="EUR">20.10</Amt><CdtDbtInd>DBIT</CdtDbtInd><Dt><Dt>2026-12-02</Dt></Dt></Bal>"""
PARTIES = """<RltdPties>
  <Dbtr>{open}<Nm>Atelier Fictif</Nm>{close}</Dbtr>
  <DbtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></DbtrAcct>
  <Cdtr>{open}<Nm>Fournisseur Fictif</Nm>{close}</Cdtr>
  <CdtrAcct><Id><IBAN>BE68539007547034</IBAN></Id></CdtrAcct>
</RltdPties>"""


def entry(amount, direction, status="<Sts>BOOK</Sts>", extra="", currency="EUR", nested=False):
    parties = PARTIES.format(open="<Pty>" * nested, close="</Pty>" * nested)
    return f"""<Ntry><Amt Ccy="{currency}">{amount}</Amt><CdtDbtInd>{direction}</CdtDbtInd>{extra}
      {status}<BookgDt><DtTm>2026-12-02T10:00:00+01:00</DtTm></BookgDt>
      <ValDt><Dt>2026-12-03</Dt></ValDt><AcctSvcrRef>REF-1</AcctSvcrRef>
      <NtryDtls><TxDtls>{parties}<RmtInf><Ustrd>Facture</Ustrd><Ustrd>  F-42 </Ustrd></RmtInf>
      </TxDtls></NtryDtls></Ntry>"""


def document(*parts, version="02", prolog=""):
    return f"""<?xml version="1.0" encoding="UTF-8"?>{prolog}
    <Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.{version}"><BkToCstmrStmt>
    <Stmt><Id>STMT-1</Id><Acct><Id><IBAN>FR1420041010050500013M02606</IBAN></Id></Acct>
    {"".join(parts)}</Stmt></BkToCstmrStmt></Document>""".encode()


def code_of(data):
    with pytest.raises(LinenError) as error:
        parse_camt053(data)
    return error.value.code


@pytest.mark.parametrize(
    ("version", "status", "nested"),
    [("02", "<Sts>BOOK</Sts>", False), ("08", "<Sts><Cd>BOOK</Cd></Sts>", True)],
)
def test_reads_old_and_new_versions(version, status, nested):
    [statement] = parse_camt053(
        document(
            OPENING,
            CLOSING,
            entry("150.10", "DBIT", status, nested=nested),
            entry("30.00", "CRDT", status, nested=nested),
            version=version,
        )
    )
    assert statement.account == "FR1420041010050500013M02606"
    assert (statement.opening, statement.closing) == (Decimal("100.00"), Decimal("-20.10"))
    assert statement.difference == 0

    debit, credit = statement.entries
    assert debit.amount == Decimal("-150.10")
    assert (debit.booking_date, debit.value_date) == (date(2026, 12, 2), date(2026, 12, 3))
    assert debit.description == "Facture F-42"
    assert (debit.counterparty, debit.counterparty_iban) == (
        "Fournisseur Fictif",
        "BE68539007547034",
    )
    assert credit.counterparty == "Atelier Fictif"


def test_difference_reveals_a_missing_entry():
    [statement] = parse_camt053(document(OPENING, CLOSING, entry("150.10", "DBIT")))
    assert statement.difference == Decimal("30.00")


def test_pending_entries_do_not_move_the_booked_balance():
    pending = entry("999.00", "DBIT", "<Sts>PDNG</Sts>")
    [statement] = parse_camt053(document(OPENING, CLOSING, entry("120.10", "DBIT"), pending))
    assert len(statement.entries) == 2
    assert statement.difference == 0


def test_difference_is_unknown_without_balance_or_with_another_currency():
    [no_balance] = parse_camt053(document(OPENING, entry("1.00", "DBIT")))
    [mixed] = parse_camt053(document(OPENING, CLOSING, entry("1.00", "DBIT", currency="USD")))
    assert no_balance.difference is None
    assert mixed.difference is None


def test_reversal_keeps_the_original_counterparty():
    refund = entry("12.00", "CRDT", extra="<RvslInd>true</RvslInd>")
    [statement] = parse_camt053(document(OPENING, CLOSING, refund))
    assert statement.entries[0].amount == Decimal("12.00")
    assert statement.entries[0].counterparty == "Fournisseur Fictif"


def test_batch_entry_has_no_single_counterparty():
    batch = entry("12.00", "DBIT").replace("</NtryDtls>", "<TxDtls/></NtryDtls>")
    [statement] = parse_camt053(document(OPENING, CLOSING, batch))
    assert statement.entries[0].transaction_count == 2
    assert statement.entries[0].counterparty is None


@pytest.mark.parametrize("amount", ["-5.00", "NaN", "1e5", "1,50", "\u0661"])
def test_rejects_malformed_amounts(amount):
    assert code_of(document(OPENING, entry(amount, "DBIT"))) == "camt053.amount"


def test_rejects_doctype_and_entity_expansion():
    bomb = '<!DOCTYPE x [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;">]>'
    external = '<!DOCTYPE x SYSTEM "file:///C:/Windows/win.ini">'
    assert code_of(document(OPENING, prolog=bomb)) == "camt053.doctype"
    assert code_of(document(OPENING, prolog=external)) == "camt053.doctype"


def test_rejects_unusable_files(monkeypatch):
    assert code_of(b"") == "camt053.xml"
    assert code_of(b"<Document") == "camt053.xml"
    assert code_of(b'<?xml version="1.0" encoding="nope"?><a/>') == "camt053.xml"
    assert code_of(b"<Document/>") == "camt053.type"
    assert code_of(document(OPENING).replace(b"camt.053", b"pain.001")) == "camt053.type"
    assert code_of(document(OPENING).replace(b"<Id>STMT-1</Id>", b"")) == "camt053.missing"
    bad_date = entry("1.00", "DBIT").replace("2026-12-03", "2026-13-03")
    assert code_of(document(OPENING, bad_date)) == "camt053.date"
    monkeypatch.setattr(camt053, "MAX_BYTES", 10)
    assert code_of(document(OPENING)) == "camt053.size"

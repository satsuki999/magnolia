# LINEN

Bank-detail checks and statement reading. Dependency-free Python library, no network, no database access.

| Function | Role |
|---|---|
| `parse_iban(text)` | Country, length, structure, and check digits. RIB key checked for France and Monaco. |
| `parse_bic(text)` | Format, country, branch, test code. |
| `parse_camt053(bytes)` | ISO 20022 camt.053 statements: balances, entries, counterparty, gap between balances and entries. |

A rejected input raises `LinenError`, with a stable `code` (`iban.checksum`, `camt053.doctype`, …) and a French message that does not contain an account number. For logs, use `Iban.masked`.

## Limits

- A valid IBAN or BIC is **well-formed**. Nothing proves the account exists, or who owns it.
- National keys outside France and Monaco are not checked (`national_key_checked` is `False`).
- `Statement.difference` detects a missing or altered entry, not a consistently forged statement.
- Only camt.053 is read, up to 10 MB. MT940, CSV, OFX, and PDF are not supported.
- No API route, screen, or ROOTS proposal yet.

## Verify

From `modules/linen/`:

```powershell
..\..\.venv\Scripts\python.exe -m pytest
..\..\.venv\Scripts\python.exe -m ruff check .
```

"""Structural IBAN validation (ISO 13616). It never proves that an account exists."""

import re
from dataclasses import dataclass

from .errors import LinenError

# BBAN structure per country: n = digits, a = capital letters, c = digits or capital letters.
_BBAN = {
    "AD": "8n12c",
    "AE": "19n",
    "AL": "8n16c",
    "AT": "16n",
    "AZ": "4a20c",
    "BA": "16n",
    "BE": "12n",
    "BG": "4a6n8c",
    "BH": "4a14c",
    "BI": "23n",
    "BR": "23n1a1c",
    "BY": "4c4n16c",
    "CH": "5n12c",
    "CR": "18n",
    "CY": "8n16c",
    "CZ": "20n",
    "DE": "18n",
    "DJ": "23n",
    "DK": "14n",
    "DO": "4c20n",
    "EE": "16n",
    "EG": "25n",
    "ES": "20n",
    "FI": "14n",
    "FK": "2a12n",
    "FO": "14n",
    "FR": "10n11c2n",
    "GB": "4a14n",
    "GE": "2a16n",
    "GI": "4a15c",
    "GL": "14n",
    "GR": "7n16c",
    "GT": "24c",
    "HN": "4a20n",
    "HR": "17n",
    "HU": "24n",
    "IE": "4a14n",
    "IL": "19n",
    "IQ": "4a15n",
    "IS": "22n",
    "IT": "1a10n12c",
    "JO": "4a4n18c",
    "KW": "4a22c",
    "KZ": "3n13c",
    "LB": "4n20c",
    "LC": "4a24c",
    "LI": "5n12c",
    "LT": "16n",
    "LU": "3n13c",
    "LV": "4a13c",
    "LY": "21n",
    "MC": "10n11c2n",
    "MD": "20c",
    "ME": "18n",
    "MK": "3n10c2n",
    "MN": "16n",
    "MR": "23n",
    "MT": "4a5n18c",
    "MU": "4a19n3a",
    "NI": "4a20n",
    "NL": "4a10n",
    "NO": "11n",
    "OM": "3n16c",
    "PK": "4a16c",
    "PL": "24n",
    "PS": "4a21c",
    "PT": "21n",
    "QA": "4a21c",
    "RO": "4a16c",
    "RS": "18n",
    "RU": "14n15c",
    "SA": "2n18c",
    "SC": "4a20n3a",
    "SD": "14n",
    "SE": "20n",
    "SI": "15n",
    "SK": "20n",
    "SM": "1a10n12c",
    "SO": "19n",
    "ST": "21n",
    "SV": "4a20n",
    "TL": "19n",
    "TN": "20n",
    "TR": "6n16c",
    "UA": "6n19c",
    "VA": "18n",
    "VG": "4a16n",
    "XK": "16n",
    "YE": "4a4n18c",
}
_CLASSES = {"n": "[0-9]", "a": "[A-Z]", "c": "[A-Z0-9]"}
_PARTS = {
    country: [(int(size), kind) for size, kind in re.findall(r"(\d+)([nac])", structure)]
    for country, structure in _BBAN.items()
}
_LENGTHS = {country: 4 + sum(size for size, _ in parts) for country, parts in _PARTS.items()}
_PATTERNS = {
    country: re.compile("".join(f"{_CLASSES[kind]}{{{size}}}" for size, kind in parts))
    for country, parts in _PARTS.items()
}
_SHAPE = re.compile(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{1,30}")

# Letter values of the French RIB key: A-I = 1-9, J-R = 1-9, S-Z = 2-9.
_RIB = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "12345678912345678923456789")


@dataclass(frozen=True, slots=True)
class Iban:
    value: str
    country: str
    bban: str
    # True: the national key was verified too (FR, MC). False: this module does not check it.
    national_key_checked: bool

    @property
    def formatted(self) -> str:
        return " ".join(self.value[i : i + 4] for i in range(0, len(self.value), 4))

    @property
    def masked(self) -> str:
        """Safe for logs and audit events."""
        return f"{self.value[:4]}…{self.value[-4:]}"


def _mod97(value: str) -> int:
    return int("".join(str(int(char, 36)) for char in value)) % 97


def _rib_key_is_valid(bban: str) -> bool:
    digits = bban.translate(_RIB)
    bank, branch, account, key = digits[:5], digits[5:10], digits[10:21], digits[21:]
    return (89 * int(bank) + 15 * int(branch) + 3 * int(account) + int(key)) % 97 == 0


def parse_iban(raw: str) -> Iban:
    value = re.sub(r"\s+", "", raw)
    # Checked before upper(): some non-ASCII characters become ASCII letters once uppercased.
    if not value.isascii() or not _SHAPE.fullmatch(value := value.upper()):
        raise LinenError("iban.format", "Ce n'est pas un IBAN : format attendu FR76 suivi du RIB")
    country, bban = value[:2], value[4:]
    if country not in _PATTERNS:
        raise LinenError("iban.country", f"Le pays {country} n'utilise pas d'IBAN connu")
    if len(value) != _LENGTHS[country]:
        raise LinenError(
            "iban.length",
            f"Un IBAN {country} compte {_LENGTHS[country]} caractères, pas {len(value)}",
        )
    if not _PATTERNS[country].fullmatch(bban):
        raise LinenError("iban.structure", f"Structure invalide pour un IBAN {country}")
    # Keys 00, 01 and 99 can satisfy the modulo but are never issued.
    if not "02" <= value[2:4] <= "98" or _mod97(bban + value[:4]) != 1:
        raise LinenError("iban.checksum", "Clé de contrôle incorrecte : vérifiez la saisie")
    has_rib_key = country in ("FR", "MC")
    if has_rib_key and not _rib_key_is_valid(bban):
        raise LinenError("iban.national_key", "Clé RIB incorrecte : vérifiez la saisie")
    return Iban(value, country, bban, has_rib_key)

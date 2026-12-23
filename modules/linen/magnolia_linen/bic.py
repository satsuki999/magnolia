"""Structural BIC validation (ISO 9362). It never proves that the code is assigned to a bank."""

import re
from dataclasses import dataclass

from .errors import LinenError

_SHAPE = re.compile(r"([A-Z0-9]{4})([A-Z]{2})([A-Z0-9]{2})([A-Z0-9]{3})?")

# ISO 3166-1 alpha-2, plus XK (Kosovo), which SWIFT uses.
_COUNTRIES = frozenset(
    """
    AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS
    BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE
    EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM
    HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC
    LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA
    NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW
    SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO
    TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS XK YE YT ZA ZM ZW
    """.split()
)


@dataclass(frozen=True, slots=True)
class Bic:
    value: str
    institution: str
    country: str
    # None: 8-character code, which designates the head office.
    branch: str | None
    is_test: bool


def parse_bic(raw: str) -> Bic:
    value = re.sub(r"\s+", "", raw)
    if not value.isascii() or not (match := _SHAPE.fullmatch(value := value.upper())):
        raise LinenError("bic.format", "Un BIC compte 8 ou 11 caractères, par exemple BNPAFRPP")
    institution, country, location, branch = match.groups()
    if country not in _COUNTRIES:
        raise LinenError("bic.country", f"Code pays inconnu dans le BIC : {country}")
    return Bic(value, institution, country, branch, is_test=location[1] == "0")

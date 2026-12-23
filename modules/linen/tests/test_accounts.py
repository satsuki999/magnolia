import pytest

from magnolia_linen import LinenError, parse_bic, parse_iban

# Published example IBANs, not real accounts.
EXAMPLES = [
    "FR1420041010050500013M02606",
    "MC5811222000010123456789030",
    "DE89370400440532013000",
    "GB29NWBK60161331926819",
    "BE68539007547034",
    "NO9386011117947",
    "CH9300762011623852957",
    "IT60X0542811101000000123456",
    "ES9121000418450200051332",
    "MT84MALT011000012345MTLCAST001S",
    "SC18SSCB11010000000000001497USD",
]


def with_valid_key(country: str, bban: str) -> str:
    digits = "".join(str(int(char, 36)) for char in f"{bban}{country}00")
    return f"{country}{98 - int(digits) % 97:02}{bban}"


@pytest.mark.parametrize("value", EXAMPLES)
def test_accepts_published_examples(value):
    iban = parse_iban(value)
    assert iban.value == value
    assert iban.national_key_checked == (value[:2] in ("FR", "MC"))


def test_normalizes_spaces_and_case():
    iban = parse_iban(" fr14 2004\u00a01010 0505 0001 3m02 606\n")
    assert iban.formatted == "FR14 2004 1010 0505 0001 3M02 606"
    assert iban.masked == "FR14…2606"


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("", "iban.format"),
        ("FR", "iban.format"),
        ("FR14-2004-1010-0505-0001-3M02-606", "iban.format"),
        ("DE8937040044053201300\u0660", "iban.format"),
        ("GB29NWBK6016133192681\u00df", "iban.format"),
        ("US64SVBKUS6S3300958879", "iban.country"),
        ("DE8937040044053201300", "iban.length"),
        ("DE8937040044053201300X", "iban.structure"),
        ("DE88370400440532013000", "iban.checksum"),
        ("DE98370400440532013000", "iban.checksum"),
        (with_valid_key("FR", "20041010050500013M02607"), "iban.national_key"),
    ],
)
def test_rejects_invalid_iban(value, code):
    with pytest.raises(LinenError) as error:
        parse_iban(value)
    assert error.value.code == code


@pytest.mark.parametrize(("issued", "alias"), [("97", "00"), ("98", "01"), ("02", "99")])
def test_rejects_keys_that_are_never_issued(issued, alias):
    bban = next(f"{n:018}" for n in range(1000) if with_valid_key("DE", f"{n:018}")[2:4] == issued)
    assert parse_iban(f"DE{issued}{bban}")
    with pytest.raises(LinenError) as error:
        parse_iban(f"DE{alias}{bban}")
    assert error.value.code == "iban.checksum"


def test_error_message_does_not_leak_the_account():
    with pytest.raises(LinenError) as error:
        parse_iban("DE88370400440532013000")
    assert "0532013000" not in str(error.value)


def test_bic_parts():
    head_office = parse_bic("bnpafrpp")
    assert (head_office.country, head_office.branch, head_office.is_test) == ("FR", None, False)
    assert parse_bic("DEUTDEFF500").branch == "500"
    assert parse_bic("BNPAFRP0").is_test


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("", "bic.format"),
        ("BNPAFRP", "bic.format"),
        ("BNPAFRPPX", "bic.format"),
        ("BNPA1RPP", "bic.format"),
        ("BNPAZZPP", "bic.country"),
    ],
)
def test_rejects_invalid_bic(value, code):
    with pytest.raises(LinenError) as error:
        parse_bic(value)
    assert error.value.code == code

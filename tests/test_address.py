"""Unit tests for address parsing."""
import pytest

from getem.address import ParsedAddress, parse_address


def test_basic_address():
    result = parse_address("4403 Walnut Street")
    assert result.house_number == 4403
    assert result.street_name == "WALNUT"
    assert result.street_designation == "ST"
    assert result.direction is None


def test_abbreviated_street_type():
    result = parse_address("4403 Walnut St")
    assert result.street_designation == "ST"


def test_prefix_direction():
    result = parse_address("100 N Broad Street")
    assert result.house_number == 100
    assert result.street_name == "BROAD"
    assert result.direction == "N"


def test_prefix_direction_full_word():
    result = parse_address("100 North Broad Street")
    assert result.direction == "N"


def test_suffix_direction():
    result = parse_address("100 Market Street W")
    assert result.street_name == "MARKET"
    assert result.direction == "W"


def test_avenue():
    result = parse_address("1500 JFK Avenue")
    assert result.street_designation == "AVE"
    assert result.street_name == "JFK"


def test_multi_word_street():
    result = parse_address("100 West Chester Pike")
    # WEST is a direction prefix; CHESTER PIKE remains
    # But PIKE is not a known type, so it stays in the name
    assert result.house_number == 100
    assert result.direction == "W"


def test_uppercase_input():
    result = parse_address("4403 WALNUT ST")
    assert result.street_name == "WALNUT"
    assert result.street_designation == "ST"


def test_missing_house_number():
    with pytest.raises(ValueError, match="must start with a house number"):
        parse_address("Walnut Street")


def test_too_short():
    with pytest.raises(ValueError):
        parse_address("4403")


def test_returns_dataclass():
    result = parse_address("4403 Walnut St")
    assert isinstance(result, ParsedAddress)

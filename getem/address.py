"""Address parsing and normalization for Philly addresses."""
import re
from dataclasses import dataclass


STREET_TYPES: dict[str, str] = {
    "STREET": "ST", "AVENUE": "AVE", "BOULEVARD": "BLVD",
    "DRIVE": "DR", "COURT": "CT", "PLACE": "PL",
    "LANE": "LN", "ROAD": "RD", "WAY": "WAY",
    "TERRACE": "TER", "CIRCLE": "CIR", "HIGHWAY": "HWY",
    "PARKWAY": "PKWY", "PARK": "PARK",
    # Already abbreviated
    "ST": "ST", "AVE": "AVE", "BLVD": "BLVD",
    "DR": "DR", "CT": "CT", "PL": "PL",
    "LN": "LN", "RD": "RD", "TER": "TER",
    "CIR": "CIR", "HWY": "HWY", "PKWY": "PKWY",
}

DIRECTION_FULL: dict[str, str] = {
    "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
    "NORTHEAST": "NE", "NORTHWEST": "NW",
    "SOUTHEAST": "SE", "SOUTHWEST": "SW",
}

DIRECTIONS: set[str] = set(DIRECTION_FULL.keys()) | {"N", "S", "E", "W", "NE", "NW", "SE", "SW"}


@dataclass
class ParsedAddress:
    house_number: int
    street_name: str        # uppercase, no type/direction
    street_designation: str # uppercase abbreviation (ST, AVE, etc.)
    direction: str | None = None


def parse_address(address: str) -> ParsedAddress:
    """Parse a street address string into components.

    Examples:
        "4403 Walnut Street" -> ParsedAddress(4403, "WALNUT", "ST", None)
        "100 N Broad St"     -> ParsedAddress(100, "BROAD", "ST", "N")
    """
    parts = address.upper().split()

    if len(parts) < 2:
        raise ValueError(f"Address too short: {address!r}")

    if not re.match(r"^\d+$", parts[0]):
        raise ValueError(f"Address must start with a house number: {address!r}")

    house_number = int(parts[0])
    parts = parts[1:]

    # Check for prefix direction
    direction: str | None = None
    if parts and parts[0] in DIRECTIONS:
        direction = DIRECTION_FULL.get(parts[0], parts[0])
        parts = parts[1:]

    # Check for suffix direction (only if enough tokens remain)
    if len(parts) >= 2 and parts[-1] in DIRECTIONS and direction is None:
        direction = DIRECTION_FULL.get(parts[-1], parts[-1])
        parts = parts[:-1]

    if not parts:
        raise ValueError(f"Cannot extract street name from: {address!r}")

    # Find the rightmost street type token
    street_designation = ""
    street_name_parts: list[str] = list(parts)

    for i in range(len(parts) - 1, -1, -1):
        if parts[i] in STREET_TYPES:
            street_designation = STREET_TYPES[parts[i]]
            street_name_parts = list(parts[:i])
            break

    street_name = " ".join(street_name_parts)

    if not street_name:
        raise ValueError(f"Cannot extract street name from: {address!r}")

    return ParsedAddress(
        house_number=house_number,
        street_name=street_name,
        street_designation=street_designation,
        direction=direction,
    )

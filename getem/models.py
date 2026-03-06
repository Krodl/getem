"""Data model dataclasses for getem."""
from dataclasses import dataclass, field


@dataclass
class Property:
    parcel_number: str
    location: str
    owner_1: str
    owner_2: str | None
    house_number: int
    street_name: str
    market_value: float | None
    year_built: int | None
    zoning: str | None
    livable_area: float | None
    mailing_address: str | None = None
    mailing_city_state: str | None = None


@dataclass
class OwnerPortfolio:
    owner_name: str
    property_count: int
    total_value: float
    properties: list[Property] = field(default_factory=list)


@dataclass
class License:
    licenseno: str
    legalname: str
    licensetype: str
    status: str
    expirationdate: str | None
    address: str
    opa_account_num: str | None
    units: int | None


@dataclass
class Violation:
    casenumber: str
    violationdesc: str
    violationdate: str | None
    status: str
    resolutiondate: str | None
    address: str
    ownername: str | None


@dataclass
class Permit:
    permitnumber: str
    permittype: str
    permitdescription: str | None
    permitissuedate: str | None
    status: str
    address: str


@dataclass
class BusinessEntity:
    name: str
    registered_agent: str | None = None
    officers: list[str] = field(default_factory=list)
    filing_date: str | None = None
    registered_address: str | None = None
    source: str = "Unknown"
    error: str | None = None


BUSINESS_ENTITY_PATTERN = (
    r"\b(LLC|L\.L\.C\.|INC|INCORPORATED|CORP|CORPORATION|LP|L\.P\.|LLP|"
    r"ASSOCIATES|ASSOC|TRUST|FOUNDATION|PARTNERS|PARTNERSHIP|CO\.|COMPANY)\b"
)


def is_business_entity(owner_name: str) -> bool:
    """Return True if owner_name looks like a business entity."""
    import re
    return bool(re.search(BUSINESS_ENTITY_PATTERN, owner_name.upper()))

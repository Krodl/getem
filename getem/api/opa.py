"""OPA property queries via Carto SQL."""
import httpx

from ..address import ParsedAddress
from ..models import OwnerPortfolio, Property
from .carto import query

RANGE = 15


def _esc(s: str) -> str:
    """Escape single quotes for SQL string literals."""
    return s.replace("'", "''")


def _row_to_property(r: dict) -> Property:
    def _float(v: object) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    def _int(v: object) -> int | None:
        try:
            return int(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    return Property(
        parcel_number=r.get("parcel_number") or "",
        location=r.get("location") or "",
        owner_1=r.get("owner_1") or "",
        owner_2=r.get("owner_2"),
        house_number=_int(r.get("house_number")) or 0,
        street_name=r.get("street_name") or "",
        market_value=_float(r.get("market_value")),
        year_built=_int(r.get("year_built")),
        zoning=r.get("zoning"),
        livable_area=_float(r.get("livable_area")),
        mailing_address=r.get("mailing_street"),
        mailing_city_state=r.get("mailing_city_state"),
    )


async def find_properties_near(
    addr: ParsedAddress, client: httpx.AsyncClient | None = None
) -> list[Property]:
    """Search OPA for properties near the given parsed address (±15 on house number)."""
    low = addr.house_number - RANGE
    high = addr.house_number + RANGE
    street = _esc(addr.street_name.upper())

    sql = f"""
        SELECT
            parcel_number, location, owner_1, owner_2,
            house_number, street_name, market_value, year_built,
            zoning, total_livable_area AS livable_area,
            mailing_street, mailing_city_state
        FROM opa_properties_public
        WHERE UPPER(street_name) = '{street}'
          AND house_number::integer BETWEEN {low} AND {high}
        ORDER BY house_number::integer
    """
    rows = await query(sql, client)
    return [_row_to_property(r) for r in rows]


async def get_owner_portfolio(
    owner_name: str, client: httpx.AsyncClient | None = None
) -> OwnerPortfolio:
    """Fetch all properties owned by owner_name and compute totals."""
    owner = _esc(owner_name.upper())

    sql = f"""
        SELECT
            parcel_number, location, owner_1, owner_2,
            house_number, street_name, market_value, year_built,
            zoning, total_livable_area AS livable_area,
            mailing_street, mailing_city_state
        FROM opa_properties_public
        WHERE UPPER(owner_1) = '{owner}'
        ORDER BY market_value DESC NULLS LAST
    """
    rows = await query(sql, client)
    properties = [_row_to_property(r) for r in rows]
    total = sum(p.market_value for p in properties if p.market_value is not None)

    return OwnerPortfolio(
        owner_name=owner_name,
        property_count=len(properties),
        total_value=total,
        properties=properties,
    )

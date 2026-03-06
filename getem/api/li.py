"""L&I violations, permits, and rental license queries via Carto SQL."""
import asyncio
import re

import httpx

from ..models import License, Permit, Violation
from .carto import query


def _esc(s: str) -> str:
    return s.replace("'", "''")


def _street_pattern(location: str) -> str:
    """Build a LIKE pattern that matches L&I addresses for a given OPA location.

    OPA stores range addresses like "4401-11 WALNUT ST"; L&I stores individual
    addresses like "4401 WALNUT ST".  Extract the low house number and street
    name for a broader match.
    """
    loc = location.upper().strip()
    # Extract low house number (before any dash) and the rest
    m = re.match(r"^(\d+)[-\d]*\s+(.*)", loc)
    if m:
        num = m.group(1)
        rest = _esc(m.group(2).strip())
        return f"{num} {rest}"
    return _esc(loc)


async def get_licenses(
    location: str,
    opa_account_num: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> list[License]:
    """Fetch rental licenses for a property by OPA account number or address pattern."""
    if opa_account_num:
        acct = _esc(opa_account_num)
        where = f"opa_account_num = '{acct}'"
    else:
        pat = _esc(_street_pattern(location))
        where = f"UPPER(address) LIKE '%{pat}%'"

    sql = f"""
        SELECT
            licensenum, legalname, licensetype, licensestatus,
            expirationdate, address, opa_account_num, numberofunits,
            ownercontact1name
        FROM business_licenses
        WHERE {where}
        ORDER BY expirationdate DESC NULLS LAST
    """
    rows = await query(sql, client)
    return [_row_to_license(r) for r in rows]


async def get_violations(
    location: str,
    opa_account_num: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> list[Violation]:
    """Fetch L&I violations for a property by OPA account number or address pattern."""
    if opa_account_num:
        acct = _esc(opa_account_num)
        where = f"opa_account_num = '{acct}'"
    else:
        pat = _street_pattern(location)
        where = f"UPPER(address) LIKE '%{_esc(pat)}%'"

    sql = f"""
        SELECT
            casenumber, violationdescription, violationdate,
            status, caseresolutiondate, address, ownername
        FROM li_violations
        WHERE {where}
        ORDER BY violationdate DESC NULLS LAST
        LIMIT 50
    """
    rows = await query(sql, client)
    return [_row_to_violation(r) for r in rows]


async def get_permits(
    location: str,
    opa_account_num: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> list[Permit]:
    """Fetch L&I permits for a property by OPA account number or address pattern."""
    if opa_account_num:
        acct = _esc(opa_account_num)
        where = f"opa_account_num = '{acct}'"
    else:
        pat = _street_pattern(location)
        where = f"UPPER(address) LIKE '%{_esc(pat)}%'"

    sql = f"""
        SELECT
            permitnumber, permittype, permitdescription,
            permitissuedate, status, address
        FROM li_permits
        WHERE {where}
        ORDER BY permitissuedate DESC NULLS LAST
        LIMIT 50
    """
    rows = await query(sql, client)
    return [_row_to_permit(r) for r in rows]


async def fetch_all(
    location: str,
    opa_account_num: str | None = None,
    client: httpx.AsyncClient | None = None,
) -> tuple[list[License], list[Violation], list[Permit]]:
    """Fetch licenses, violations, and permits in parallel."""
    licenses, violations, permits = await asyncio.gather(
        get_licenses(location, opa_account_num, client),
        get_violations(location, opa_account_num, client),
        get_permits(location, opa_account_num, client),
    )
    return licenses, violations, permits


def _row_to_license(r: dict) -> License:
    units = r.get("numberofunits")
    try:
        units = int(units) if units is not None else None
    except (TypeError, ValueError):
        units = None

    return License(
        licenseno=r.get("licensenum") or "",
        legalname=r.get("legalname") or "",
        licensetype=r.get("licensetype") or "",
        status=r.get("licensestatus") or "",
        expirationdate=r.get("expirationdate"),
        address=r.get("address") or "",
        opa_account_num=r.get("opa_account_num"),
        units=units,
    )


def _row_to_violation(r: dict) -> Violation:
    return Violation(
        casenumber=r.get("casenumber") or "",
        violationdesc=r.get("violationdescription") or "",
        violationdate=r.get("violationdate"),
        status=r.get("status") or "",
        resolutiondate=r.get("caseresolutiondate"),
        address=r.get("address") or "",
        ownername=r.get("ownername"),
    )


def _row_to_permit(r: dict) -> Permit:
    return Permit(
        permitnumber=r.get("permitnumber") or "",
        permittype=r.get("permittype") or "",
        permitdescription=r.get("permitdescription"),
        permitissuedate=r.get("permitissuedate"),
        status=r.get("status") or "",
        address=r.get("address") or "",
    )

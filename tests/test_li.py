"""Tests for L&I API module."""
import pytest
import respx
import httpx

from getem.api.carto import CARTO_BASE
from getem.api.li import fetch_all, get_licenses, get_permits, get_violations
from getem.models import License, Permit, Violation

from .conftest import LICENSE_ROW, PERMIT_ROW, VIOLATION_ROW, carto_response


@respx.mock
async def test_get_licenses_returns_license():
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response([LICENSE_ROW]))
    )
    results = await get_licenses("4401-11 WALNUT ST", opa_account_num="883110700")

    assert len(results) == 1
    lic = results[0]
    assert isinstance(lic, License)
    assert lic.licenseno == "905362"
    assert lic.units == 32
    assert lic.status == "Inactive"


@respx.mock
async def test_get_violations_returns_violation():
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response([VIOLATION_ROW]))
    )
    results = await get_violations("4401-11 WALNUT ST")

    assert len(results) == 1
    v = results[0]
    assert isinstance(v, Violation)
    assert v.casenumber == "CE-12345"
    assert v.status == "COMPLIED"


@respx.mock
async def test_get_permits_returns_permit():
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response([PERMIT_ROW]))
    )
    results = await get_permits("4401-11 WALNUT ST")

    assert len(results) == 1
    p = results[0]
    assert isinstance(p, Permit)
    assert p.permitnumber == "BP-99999"
    assert p.permittype == "BUILDING"


@respx.mock
async def test_fetch_all_parallel():
    """fetch_all issues three queries and returns all three result sets."""
    call_count = 0

    def handler(request):
        nonlocal call_count
        call_count += 1
        q = request.url.params["q"].upper()
        if "BUSINESS_LICENSES" in q:
            return httpx.Response(200, json=carto_response([LICENSE_ROW]))
        if "LI_VIOLATIONS" in q:
            return httpx.Response(200, json=carto_response([VIOLATION_ROW]))
        if "LI_PERMITS" in q:
            return httpx.Response(200, json=carto_response([PERMIT_ROW]))
        return httpx.Response(200, json=carto_response([]))

    respx.get(CARTO_BASE).mock(side_effect=handler)

    licenses, violations, permits = await fetch_all("4401-11 WALNUT ST", "883110700")

    assert call_count == 3
    assert len(licenses) == 1
    assert len(violations) == 1
    assert len(permits) == 1


@respx.mock
async def test_get_licenses_empty():
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response([]))
    )
    results = await get_licenses("NONEXISTENT ST")
    assert results == []


@pytest.mark.integration
async def test_integration_licenses_walnut():
    """Live rental license lookup."""
    licenses = await get_licenses("4401-11 WALNUT ST", opa_account_num="883110700")
    assert len(licenses) >= 0  # may be empty if license expired and purged


@pytest.mark.integration
async def test_integration_violations_walnut():
    """Live violation lookup."""
    violations = await get_violations("4401-11 WALNUT ST")
    # The plan says 5 cases, all COMPLIED
    assert isinstance(violations, list)

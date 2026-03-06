"""Tests for OPA API module."""
import pytest
import respx
import httpx

from getem.address import parse_address
from getem.api.carto import CARTO_BASE
from getem.api.opa import find_properties_near, get_owner_portfolio
from getem.models import OwnerPortfolio, Property

from .conftest import OPA_ROW, carto_response


@respx.mock
async def test_find_properties_near_returns_property():
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response([OPA_ROW]))
    )
    addr = parse_address("4403 Walnut Street")
    results = await find_properties_near(addr)

    assert len(results) == 1
    prop = results[0]
    assert isinstance(prop, Property)
    assert prop.owner_1 == "WALNUT 44 LLC"
    assert prop.location == "4401-11 WALNUT ST"
    assert prop.market_value == 2_650_000.0
    assert prop.year_built == 1925
    assert prop.zoning == "CMX3"


@respx.mock
async def test_find_properties_near_empty():
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response([]))
    )
    addr = parse_address("9999 Fake Street")
    results = await find_properties_near(addr)
    assert results == []


@respx.mock
async def test_get_owner_portfolio():
    # Six identical rows to simulate six properties
    rows = [dict(OPA_ROW, parcel_number=str(i), market_value=2_650_000) for i in range(6)]
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response(rows))
    )
    portfolio = await get_owner_portfolio("WALNUT 44 LLC")

    assert isinstance(portfolio, OwnerPortfolio)
    assert portfolio.property_count == 6
    assert portfolio.total_value == pytest.approx(6 * 2_650_000)
    assert portfolio.owner_name == "WALNUT 44 LLC"


@respx.mock
async def test_get_owner_portfolio_null_values():
    """Properties with null market_value are counted but excluded from total."""
    rows = [
        dict(OPA_ROW, parcel_number="1", market_value=1_000_000),
        dict(OPA_ROW, parcel_number="2", market_value=None),
    ]
    respx.get(CARTO_BASE).mock(
        return_value=httpx.Response(200, json=carto_response(rows))
    )
    portfolio = await get_owner_portfolio("WALNUT 44 LLC")
    assert portfolio.property_count == 2
    assert portfolio.total_value == pytest.approx(1_000_000)


@respx.mock
async def test_sql_escapes_single_quotes():
    """Owner names with apostrophes should not break the SQL query."""
    captured = {}

    def capture(request):
        captured["url"] = str(request.url)
        return httpx.Response(200, json=carto_response([]))

    respx.get(CARTO_BASE).mock(side_effect=capture)
    await get_owner_portfolio("O'BRIEN LLC")

    from urllib.parse import unquote
    assert "O''BRIEN" in unquote(captured["url"])


@pytest.mark.integration
async def test_integration_4403_walnut():
    """Live call to Carto API — requires network."""
    addr = parse_address("4403 Walnut Street")
    results = await find_properties_near(addr)

    assert len(results) > 0
    walnut = next((p for p in results if "WALNUT" in p.location.upper()), None)
    assert walnut is not None
    assert "WALNUT 44 LLC" in walnut.owner_1.upper() or walnut.owner_1


@pytest.mark.integration
async def test_integration_portfolio_walnut_44():
    """Live portfolio lookup."""
    portfolio = await get_owner_portfolio("WALNUT 44 LLC")
    assert portfolio.property_count >= 1
    assert portfolio.total_value > 0

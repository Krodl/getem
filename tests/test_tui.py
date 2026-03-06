"""TUI integration tests using Textual's Pilot."""
import pytest
import respx
import httpx
from textual.widgets import Input, Label, Static

from getem.api.carto import CARTO_BASE
from getem.tui.app import GetemApp

from .conftest import OPA_ROW, LICENSE_ROW, VIOLATION_ROW, PERMIT_ROW, carto_response


def _make_mock_handler():
    """Return a respx side_effect handler routing queries to fixture data."""

    def handler(request):
        q = request.url.params.get("q", "").upper()
        if "OPA_PROPERTIES_PUBLIC" in q:
            return httpx.Response(200, json=carto_response([OPA_ROW]))
        if "BUSINESS_LICENSES" in q:
            return httpx.Response(200, json=carto_response([LICENSE_ROW]))
        if "LI_VIOLATIONS" in q:
            return httpx.Response(200, json=carto_response([VIOLATION_ROW]))
        if "LI_PERMITS" in q:
            return httpx.Response(200, json=carto_response([PERMIT_ROW]))
        return httpx.Response(200, json=carto_response([]))

    return handler


async def _enter_address(pilot, app, address: str) -> None:
    """Helper: set the input value and press Enter on the SearchScreen."""
    inp = app.screen.query_one("#address-input", Input)
    inp.value = address
    await pilot.press("enter")


async def test_search_screen_renders():
    """SearchScreen should render with title and input."""
    app = GetemApp()
    async with app.run_test() as pilot:
        await pilot.pause()  # allow on_mount screen push to complete
        assert app.screen.query_one("#app-title", Label)
        assert app.screen.query_one("#address-input", Input)


@respx.mock
async def test_search_navigates_to_detail():
    """Setting an address and pressing Enter should navigate to DetailScreen."""
    respx.get(CARTO_BASE).mock(side_effect=_make_mock_handler())

    app = GetemApp()
    async with app.run_test(size=(120, 40)) as pilot:
        from getem.tui.screens.detail import DetailScreen

        await pilot.pause()
        await _enter_address(pilot, app, "4403 Walnut Street")
        await pilot.pause(0.5)

        assert isinstance(app.screen, DetailScreen)


@respx.mock
async def test_detail_shows_owner():
    """DetailScreen should display the owner name."""
    respx.get(CARTO_BASE).mock(side_effect=_make_mock_handler())

    app = GetemApp()
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        await _enter_address(pilot, app, "4403 Walnut Street")
        await pilot.pause(0.5)

        # Owner name is now a SourceLink (Static subclass), check all Static+Label
        from textual.widgets import Static as TStatic
        widgets = list(app.screen.query(Label)) + list(app.screen.query(TStatic))
        texts = [str(w.content) for w in widgets]
        assert any("WALNUT 44 LLC" in t for t in texts)


@respx.mock
async def test_back_returns_to_search():
    """Pressing 'b' from DetailScreen should return to SearchScreen."""
    respx.get(CARTO_BASE).mock(side_effect=_make_mock_handler())

    app = GetemApp()
    async with app.run_test(size=(120, 40)) as pilot:
        from getem.tui.screens.search import SearchScreen
        from getem.tui.screens.detail import DetailScreen

        await pilot.pause()
        await _enter_address(pilot, app, "4403 Walnut Street")
        await pilot.pause(0.5)
        assert isinstance(app.screen, DetailScreen)

        await pilot.press("b")
        await pilot.pause(0.1)
        assert isinstance(app.screen, SearchScreen)


@respx.mock
async def test_portfolio_screen_navigation():
    """Pressing 'p' from DetailScreen should push PortfolioScreen after data loads."""
    respx.get(CARTO_BASE).mock(side_effect=_make_mock_handler())

    app = GetemApp()
    async with app.run_test(size=(120, 40)) as pilot:
        from getem.tui.screens.portfolio import PortfolioScreen

        await pilot.pause()
        await _enter_address(pilot, app, "4403 Walnut Street")
        await pilot.pause(1.0)  # allow portfolio fetch to complete

        await pilot.press("p")
        await pilot.pause(0.2)
        assert isinstance(app.screen, PortfolioScreen)


async def test_not_found_shows_message():
    """When no properties found, show a helpful error message."""
    with respx.mock:
        respx.get(CARTO_BASE).mock(
            return_value=httpx.Response(200, json=carto_response([]))
        )
        app = GetemApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await _enter_address(pilot, app, "9999 Nonexistent Street")
            await pilot.pause(0.5)

            status = app.screen.query_one("#search-status", Static)
            assert "No properties found" in str(status.content)

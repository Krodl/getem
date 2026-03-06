"""Search screen — address input."""
from __future__ import annotations

from textual import work
from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.screen import Screen
from textual.widgets import Footer, Input, Label, Static


class SearchScreen(Screen):
    BINDINGS = [
        ("ctrl+q", "app.quit", "Quit"),
    ]

    def compose(self) -> ComposeResult:
        yield Container(
            Vertical(
                Label("getem", id="app-title"),
                Label("Philadelphia Property Research", id="app-subtitle"),
                Input(
                    placeholder="Enter address (e.g. 4403 Walnut Street)",
                    id="address-input",
                ),
                Static("Press Enter to search", id="search-hint"),
                Static("", id="search-status"),
                id="search-box",
            ),
            id="search-container",
        )
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#address-input", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        address_str = event.value.strip()
        if not address_str:
            return
        self._set_status("Searching…")
        self._do_search(address_str)

    def _set_status(self, msg: str) -> None:
        self.query_one("#search-status", Static).update(msg)

    @work(exclusive=True)
    async def _do_search(self, address_str: str) -> None:
        from ...address import parse_address
        from ...api.opa import find_properties_near
        from .detail import DetailScreen

        try:
            parsed = parse_address(address_str)
        except ValueError as exc:
            self._set_status(f"[red]Invalid address: {exc}[/red]")
            return

        try:
            properties = await find_properties_near(parsed)
        except Exception as exc:
            self._set_status(f"[red]Lookup error: {exc}[/red]")
            return

        if not properties:
            self._set_status(
                f"[red]No properties found for '{address_str}'.[/red]\n"
                "[dim]Check spelling or try a nearby number.[/dim]"
            )
            return

        # Best match: closest house number to input
        best = min(properties, key=lambda p: abs(p.house_number - parsed.house_number))
        self._set_status("")
        self.app.push_screen(DetailScreen(best, properties))

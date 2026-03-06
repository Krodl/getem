"""Portfolio screen — all properties for an owner."""
from __future__ import annotations

from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import ScrollableContainer
from textual.screen import Screen
from textual.widgets import DataTable, Footer, Static
from textual.widgets.data_table import RowKey

from ...models import OwnerPortfolio
from ..widgets import open_url, opa_url


def _fmt_money(v: float | None) -> str:
    if v is None:
        return "—"
    return f"${v:,.0f}"


class PortfolioScreen(Screen):
    BINDINGS = [
        ("b", "go_back", "Back"),
        ("c", "copy_owner", "Copy Owner"),
        ("e", "export", "Export"),
        Binding("j", "scroll_down", "Scroll ↓", priority=True),
        Binding("k", "scroll_up", "Scroll ↑", priority=True),
        ("ctrl+q", "app.quit", "Quit"),
    ]

    def __init__(self, portfolio: OwnerPortfolio) -> None:
        super().__init__()
        self._portfolio = portfolio
        self._row_urls: dict[RowKey, str] = {}

    def compose(self) -> ComposeResult:
        p = self._portfolio
        yield Static(
            f"Portfolio: {p.owner_name}  ·  {p.property_count} properties  ·  {_fmt_money(p.total_value)} total",
            id="portfolio-header",
        )
        with ScrollableContainer(id="portfolio-body"):
            yield DataTable(id="portfolio-table", cursor_type="row", show_cursor=True)
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#portfolio-table", DataTable)
        table.add_columns("Address", "Market Value", "Zoning", "Parcel #")
        for prop in self._portfolio.properties:
            row_key = table.add_row(
                prop.location,
                _fmt_money(prop.market_value),
                prop.zoning or "—",
                prop.parcel_number,
            )
            self._row_urls[row_key] = opa_url(prop.parcel_number)

        # Focus the table directly — arrow keys navigate rows, Enter opens OPA.
        table.focus()

    @on(DataTable.RowSelected, "#portfolio-table")
    def on_row_selected(self, event: DataTable.RowSelected) -> None:
        url = self._row_urls.get(event.row_key)
        if url:
            open_url(url, self.app)

    def action_go_back(self) -> None:
        self.app.pop_screen()

    def action_scroll_down(self) -> None:
        self.query_one("#portfolio-body").scroll_down()

    def action_scroll_up(self) -> None:
        self.query_one("#portfolio-body").scroll_up()

    def action_copy_owner(self) -> None:
        import subprocess

        name = self._portfolio.owner_name
        for cmd in (["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]):
            try:
                result = subprocess.run(cmd, input=name.encode(), timeout=2)
                if result.returncode == 0:
                    self.notify(f"Copied: {name}")
                    return
            except Exception:
                continue
        self.notify(f"Owner: {name}", title="Copy (manual)", severity="warning")

    def action_export(self) -> None:
        self._export_portfolio()

    @work(exclusive=False)
    async def _export_portfolio(self) -> None:
        import datetime

        p = self._portfolio
        lines = [
            f"getem Portfolio Report",
            f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"{'=' * 60}",
            f"Owner: {p.owner_name}",
            f"Total: {p.property_count} properties, {_fmt_money(p.total_value)}",
            f"",
            f"{'Address':<40} {'Value':>15} {'Zoning':>10} {'Parcel #':>15}",
            f"{'-'*80}",
        ]
        for prop in p.properties:
            lines.append(
                f"{prop.location:<40} {_fmt_money(prop.market_value):>15}"
                f" {(prop.zoning or '—'):>10} {prop.parcel_number:>15}"
            )

        slug = p.owner_name.replace(" ", "_").replace("/", "-")[:30]
        filename = f"getem_portfolio_{slug}_{datetime.date.today()}.txt"
        with open(filename, "w") as f:
            f.write("\n".join(lines))

        self.notify(f"Saved: {filename}")

"""Detail screen — full property report."""
from __future__ import annotations

import asyncio

from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.screen import Screen
from textual.widgets import Button, Collapsible, DataTable, Footer, Label, Static
from textual.widgets.data_table import RowKey

from ...models import (
    BusinessEntity,
    License,
    OwnerPortfolio,
    Permit,
    Property,
    Violation,
    is_business_entity,
)
from ..widgets import (
    InfoRow,
    SourceLink,
    corpwiki_url,
    open_url,
    opa_owner_url,
    opa_url,
    pa_dos_url,
)


def _fmt_money(v: float | None) -> str:
    return f"${v:,.0f}" if v is not None else "—"


def _fmt_str(v: str | None) -> str:
    return v or "—"


def _date(s: str | None) -> str:
    """Trim ISO datetime to just the date portion."""
    if not s:
        return "—"
    return s[:10]


def _license_style(status: str) -> str:
    s = status.upper()
    if "ACTIVE" in s:
        return "status-active"
    if "INACTIVE" in s or "EXPIR" in s:
        return "status-expired"
    return "status-pending"


class DetailScreen(Screen):
    BINDINGS = [
        ("b", "go_back", "Back"),
        ("p", "portfolio", "Portfolio"),
        ("e", "export", "Export"),
        # Priority: always scroll regardless of child focus (j/k never conflict with DataTable)
        Binding("j", "scroll_down", "↓", priority=True),
        Binding("k", "scroll_up", "↑", priority=True),
        # Non-priority fallback: fires when the focused widget doesn't consume the key
        # (Button, SourceLink, CollapsibleTitle don't use arrows; DataTable does, so
        # DataTable arrow navigation is unaffected)
        Binding("down", "scroll_down", "", show=False),
        Binding("up", "scroll_up", "", show=False),
        ("ctrl+q", "app.quit", "Quit"),
    ]

    def __init__(self, prop: Property, all_matches: list[Property]) -> None:
        super().__init__()
        self._prop = prop
        self._all_matches = all_matches
        self._portfolio: OwnerPortfolio | None = None
        # row key → URL maps for each DataTable
        self._license_urls: dict[RowKey, str] = {}
        self._violation_urls: dict[RowKey, str] = {}
        self._permit_urls: dict[RowKey, str] = {}

    def compose(self) -> ComposeResult:
        prop = self._prop

        # ── Header ──────────────────────────────────────────────────────────
        yield Horizontal(
            Button("← Back", id="btn-back", variant="default"),
            SourceLink(
                f"  {prop.location}",
                opa_url(prop.parcel_number),
                id="detail-location",
            ),
            id="detail-header",
        )

        with ScrollableContainer(id="detail-body"):
            # Multiple matches banner
            if len(self._all_matches) > 1:
                locs = ", ".join(p.location for p in self._all_matches[:5])
                suffix = f" …+{len(self._all_matches)-5}" if len(self._all_matches) > 5 else ""
                yield Static(
                    f"[dim]Matched {len(self._all_matches)} parcels: {locs}{suffix}[/dim]",
                    id="multi-match-note",
                )

            # ── Owner ────────────────────────────────────────────────────────
            with Vertical(classes="panel"):
                yield Label("Owner", classes="panel-title")
                yield InfoRow("Owner:", prop.owner_1, url=opa_owner_url(prop.owner_1))
                if prop.owner_2:
                    yield InfoRow("Owner 2:", prop.owner_2, url=opa_owner_url(prop.owner_2))
                yield InfoRow("Mailing:", _fmt_str(prop.mailing_address))
                if prop.mailing_city_state:
                    yield InfoRow("City/State:", prop.mailing_city_state)

            # ── Portfolio ────────────────────────────────────────────────────
            with Vertical(classes="panel", id="portfolio-panel"):
                yield Label("Portfolio  [dim](P to drill down)[/dim]", classes="panel-title")
                yield Static("Loading…", id="portfolio-summary")

            # ── Property Details ─────────────────────────────────────────────
            with Vertical(classes="panel"):
                yield Label("Property Details", classes="panel-title")
                yield InfoRow("Parcel #:", prop.parcel_number, url=opa_url(prop.parcel_number))
                yield InfoRow("Market Value:", _fmt_money(prop.market_value))
                yield InfoRow("Year Built:", str(prop.year_built or "—"))
                yield InfoRow("Zoning:", _fmt_str(prop.zoning))
                yield InfoRow(
                    "Livable Area:",
                    f"{prop.livable_area:,.0f} sq ft" if prop.livable_area else "—",
                )

            # ── Rental Licenses ──────────────────────────────────────────────
            with Collapsible(title="Rental Licenses", id="licenses-collapsible", collapsed=False):
                yield Static("Loading…", id="licenses-loading")
                yield DataTable(
                    id="licenses-table",
                    cursor_type="row",
                    show_cursor=True,
                )

            # ── Violations ───────────────────────────────────────────────────
            with Collapsible(title="Violations", id="violations-collapsible", collapsed=False):
                yield Static("Loading…", id="violations-loading")
                yield DataTable(
                    id="violations-table",
                    cursor_type="row",
                    show_cursor=True,
                )

            # ── Permits ──────────────────────────────────────────────────────
            with Collapsible(title="Permits", id="permits-collapsible", collapsed=False):
                yield Static("Loading…", id="permits-loading")
                yield DataTable(
                    id="permits-table",
                    cursor_type="row",
                    show_cursor=True,
                )

            # ── Business Entity ──────────────────────────────────────────────
            if is_business_entity(prop.owner_1):
                with Collapsible(title="Business Entity", id="entity-collapsible", collapsed=False):
                    yield Static("Loading…", id="entity-loading")

        yield Footer()

    def on_mount(self) -> None:
        lt = self.query_one("#licenses-table", DataTable)
        lt.add_columns("License #", "Entity", "Type", "Units", "Status", "Expires")

        vt = self.query_one("#violations-table", DataTable)
        vt.add_columns("Case #", "Date", "Description", "Status")

        pt = self.query_one("#permits-table", DataTable)
        pt.add_columns("Permit #", "Type", "Issued", "Status")

        # Defer focus to after Textual's auto-focus pass so the scroll body wins.
        self.call_after_refresh(self.query_one("#detail-body").focus)

        self._fetch_all()

    def action_scroll_down(self) -> None:
        self.query_one("#detail-body").scroll_down()

    def action_scroll_up(self) -> None:
        self.query_one("#detail-body").scroll_up()

    # ── DataTable row-selected handlers ─────────────────────────────────────

    @on(DataTable.RowSelected, "#licenses-table")
    def on_license_row_selected(self, event: DataTable.RowSelected) -> None:
        url = self._license_urls.get(event.row_key)
        if url:
            open_url(url, self.app)

    @on(DataTable.RowSelected, "#violations-table")
    def on_violation_row_selected(self, event: DataTable.RowSelected) -> None:
        url = self._violation_urls.get(event.row_key)
        if url:
            open_url(url, self.app)

    @on(DataTable.RowSelected, "#permits-table")
    def on_permit_row_selected(self, event: DataTable.RowSelected) -> None:
        url = self._permit_urls.get(event.row_key)
        if url:
            open_url(url, self.app)

    # ── Data loading ─────────────────────────────────────────────────────────

    @work(exclusive=True)
    async def _fetch_all(self) -> None:
        import httpx

        from ...api.li import fetch_all as li_fetch_all
        from ...api.opa import get_owner_portfolio
        from ...api.pa_dos import lookup_entity

        prop = self._prop

        async with httpx.AsyncClient(timeout=30.0) as client:
            tasks: list = [
                get_owner_portfolio(prop.owner_1, client),
                li_fetch_all(prop.location, prop.parcel_number, client),
            ]
            if is_business_entity(prop.owner_1):
                tasks.append(lookup_entity(prop.owner_1))

            results = await asyncio.gather(*tasks, return_exceptions=True)

        portfolio_result = results[0]
        if isinstance(portfolio_result, OwnerPortfolio):
            self._portfolio = portfolio_result
            self._update_portfolio(portfolio_result)
        else:
            self.query_one("#portfolio-summary", Static).update(
                f"[red]Error: {portfolio_result}[/red]"
            )

        li_result = results[1]
        if isinstance(li_result, tuple):
            licenses, violations, permits = li_result
            self._update_licenses(licenses)
            self._update_violations(violations)
            self._update_permits(permits)
        else:
            for wid in ("#licenses-loading", "#violations-loading", "#permits-loading"):
                try:
                    self.query_one(wid, Static).update(f"[red]Error: {li_result}[/red]")
                except Exception:
                    pass

        if len(results) > 2:
            entity_result = results[2]
            if isinstance(entity_result, BusinessEntity):
                self._update_entity(entity_result)
            else:
                try:
                    self.query_one("#entity-loading", Static).update(
                        f"[red]Error: {entity_result}[/red]"
                    )
                except Exception:
                    pass

    def _update_portfolio(self, p: OwnerPortfolio) -> None:
        summary = (
            f"{p.property_count} properties · {_fmt_money(p.total_value)} total value"
        )
        self.query_one("#portfolio-summary", Static).update(summary)

    def _update_licenses(self, licenses: list[License]) -> None:
        loading = self.query_one("#licenses-loading", Static)
        table = self.query_one("#licenses-table", DataTable)
        col = self.query_one("#licenses-collapsible", Collapsible)
        col.title = f"Rental Licenses ({len(licenses)})"

        if not licenses:
            loading.update("[dim]No rental licenses found.[/dim]")
            table.display = False
            return

        loading.display = False
        for lic in licenses:
            style = _license_style(lic.status)
            row_key = table.add_row(
                lic.licenseno,
                lic.legalname[:30],
                lic.licensetype[:20],
                str(lic.units) if lic.units is not None else "—",
                f"[{style}]{lic.status}[/{style}]",
                _date(lic.expirationdate),
            )
            # Use OPA parcel link — eCLIPSE direct cert links render blank pages
            parcel = lic.opa_account_num or self._prop.parcel_number
            self._license_urls[row_key] = opa_url(parcel)

    def _update_violations(self, violations: list[Violation]) -> None:
        loading = self.query_one("#violations-loading", Static)
        table = self.query_one("#violations-table", DataTable)
        col = self.query_one("#violations-collapsible", Collapsible)
        col.title = f"Violations ({len(violations)})"

        if not violations:
            loading.update("[dim]No violations found.[/dim]")
            table.display = False
            return

        loading.display = False
        for v in violations:
            row_key = table.add_row(
                v.casenumber,
                _date(v.violationdate),
                v.violationdesc[:55],
                v.status,
            )
            # eCLIPSE case links render blank — use OPA parcel page instead
            self._violation_urls[row_key] = opa_url(self._prop.parcel_number)

    def _update_permits(self, permits: list[Permit]) -> None:
        loading = self.query_one("#permits-loading", Static)
        table = self.query_one("#permits-table", DataTable)
        col = self.query_one("#permits-collapsible", Collapsible)
        col.title = f"Permits ({len(permits)})"

        if not permits:
            loading.update("[dim]No permits found.[/dim]")
            table.display = False
            return

        loading.display = False
        for p in permits:
            row_key = table.add_row(
                p.permitnumber,
                p.permittype[:25],
                _date(p.permitissuedate),
                p.status,
            )
            # eCLIPSE permit links render blank — use OPA parcel page instead
            self._permit_urls[row_key] = opa_url(self._prop.parcel_number)

    def _update_entity(self, entity: BusinessEntity) -> None:
        loading = self.query_one("#entity-loading", Static)

        if entity.error and not entity.officers and not entity.registered_agent:
            loading.update(
                f"[yellow]Could not retrieve entity info: {entity.error}[/yellow]"
            )
            return

        lines = [f"[bold]Source:[/bold] {entity.source}"]
        if entity.registered_agent:
            lines.append(f"[bold]Registered Agent:[/bold] {entity.registered_agent}")
        if entity.officers:
            lines.append(f"[bold]Officers/Directors:[/bold] {', '.join(entity.officers)}")
        if entity.filing_date:
            lines.append(f"[bold]Filing Date:[/bold] {entity.filing_date}")
        if entity.registered_address:
            lines.append(f"[bold]Reg. Address:[/bold] {entity.registered_address}")
        if entity.error:
            lines.append(f"[dim]Note: {entity.error}[/dim]")

        # Add source links
        lines.append("")
        lines.append(
            f"[dim]Search: "
            f"[link={pa_dos_url(entity.name)}]PA DOS[/link]  "
            f"[link={corpwiki_url(entity.name)}]CorporationWiki[/link][/dim]"
        )

        loading.update("\n".join(lines))

    # ── Actions ──────────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-back":
            self.action_go_back()

    def action_go_back(self) -> None:
        self.app.pop_screen()

    def action_portfolio(self) -> None:
        if self._portfolio:
            from .portfolio import PortfolioScreen
            self.app.push_screen(PortfolioScreen(self._portfolio))
        else:
            self.notify("Portfolio data not yet loaded", severity="warning")

    def action_export(self) -> None:
        self._export_report()

    @work(exclusive=False)
    async def _export_report(self) -> None:
        import datetime

        prop = self._prop
        lines = [
            "getem Property Report",
            f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "=" * 60,
            "",
            f"Address:      {prop.location}",
            f"Owner:        {prop.owner_1}",
        ]
        if prop.owner_2:
            lines.append(f"Owner 2:      {prop.owner_2}")
        lines += [
            f"Parcel #:     {prop.parcel_number}",
            f"Market Value: {_fmt_money(prop.market_value)}",
            f"Year Built:   {prop.year_built or '—'}",
            f"Zoning:       {_fmt_str(prop.zoning)}",
            "",
        ]
        if self._portfolio:
            p = self._portfolio
            lines += [
                f"Portfolio: {p.property_count} properties, {_fmt_money(p.total_value)} total",
                "",
            ]

        filename = f"getem_{prop.parcel_number}_{datetime.date.today()}.txt"
        with open(filename, "w") as f:
            f.write("\n".join(lines))

        self.notify(f"Saved: {filename}")

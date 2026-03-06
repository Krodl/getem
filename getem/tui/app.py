"""Textual application entry point for getem."""
from textual.app import App, ComposeResult
from textual.widgets import Footer, Header

from .screens.search import SearchScreen


class GetemApp(App):
    """Philadelphia property research TUI."""

    TITLE = "getem"
    SUB_TITLE = "Philadelphia Tenant Organizer Research Tool"

    DEFAULT_CSS = """
    /* ── Global ── */
    Screen {
        background: $surface;
    }

    /* ── Search screen ── */
    #search-container {
        align: center middle;
        width: 100%;
        height: 100%;
    }

    #search-box {
        width: 70;
        height: auto;
        border: tall $primary;
        padding: 2 4;
        background: $panel;
    }

    #app-title {
        text-align: center;
        color: rgb(0,178,178);
        text-style: bold;
        margin-bottom: 1;
        width: 100%;
        height: auto;
    }

    #app-subtitle {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
        width: 100%;
        height: auto;
    }

    #search-hint {
        text-align: center;
        color: $text-muted;
        margin-top: 1;
        width: 100%;
        height: auto;
    }

    #search-status {
        text-align: center;
        margin-top: 1;
        width: 100%;
        height: auto;
    }

    /* ── Detail screen ── */
    #detail-header {
        height: 3;
        background: $panel;
        border-bottom: solid $primary-darken-2;
        padding: 0 1;
        align: left middle;
    }

    #detail-location {
        color: rgb(0,178,178);
        text-style: bold underline;
        width: 1fr;
        height: 3;
        content-align: left middle;
    }

    #detail-body {
        width: 100%;
        height: 1fr;
    }

    #multi-match-note {
        height: auto;
        padding: 0 2;
        color: $text-muted;
    }

    .panel {
        height: auto;
        border: solid $primary-darken-2;
        padding: 1 2;
        margin: 0 1 1 1;
        background: $panel;
    }

    .panel-title {
        height: 1;
        color: rgb(0,178,178);
        text-style: bold;
        margin-bottom: 1;
    }

    InfoRow {
        height: 1;
        width: 100%;
    }

    .label {
        color: $text-muted;
        width: 20;
        height: 1;
    }

    .value {
        color: $text;
        width: 1fr;
        height: 1;
    }

    .status-active {
        color: $success;
    }

    .status-expired {
        color: $error;
    }

    .status-pending {
        color: $warning;
    }

    /* ── Portfolio screen ── */
    #portfolio-body {
        width: 100%;
        height: 1fr;
    }

    #portfolio-header {
        height: 3;
        padding: 0 2;
        background: $panel;
        border-bottom: solid $primary-darken-2;
        color: rgb(0,178,178);
        text-style: bold;
        content-align: left middle;
    }

    /* ── DataTable ── */
    DataTable {
        height: auto;
        max-height: 20;
    }

    /* ── Focus rings — visible on every focusable element ── */
    ScrollableContainer:focus {
        border: tall rgb(0,178,178);
    }

    DataTable:focus {
        border: tall rgb(0,178,178);
    }

    Button:focus {
        border: tall rgb(0,178,178);
        text-style: bold;
    }

    /* CollapsibleTitle gets focus when you Tab to a Collapsible section */
    CollapsibleTitle:focus {
        background: $boost;
        color: rgb(0,220,220);
        text-style: bold;
    }

    /* SourceLink already has :focus CSS in its DEFAULT_CSS, this reinforces it */
    SourceLink:focus {
        border: tall rgb(0,178,178);
        height: auto;
    }
    """

    BINDINGS = [
        ("ctrl+q", "quit", "Quit"),
    ]

    async def on_mount(self) -> None:
        await self.push_screen(SearchScreen())

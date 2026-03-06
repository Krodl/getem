"""Shared TUI widgets and source URL helpers for getem."""
from __future__ import annotations

import webbrowser
from urllib.parse import quote_plus

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Label, Static


# ── Source URL builders ─────────────────────────────────────────────────────

def opa_url(parcel_number: str) -> str:
    """Philadelphia OPA property assessment page."""
    return f"https://property.phila.gov/?p={parcel_number}"


def opa_owner_url(owner_name: str) -> str:
    """OPA search pre-filled with an owner name."""
    return f"https://property.phila.gov/?q={quote_plus(owner_name)}"


def li_case_url(casenumber: str) -> str:
    """Philadelphia L&I case summary (eCLIPSE)."""
    return f"https://li.phila.gov/caseSummary.aspx?caseNo={casenumber}"


def li_cert_url(certno: str) -> str:
    """Philadelphia L&I rental license / certificate summary (eCLIPSE)."""
    return f"https://li.phila.gov/certSummary.aspx?certno={certno}"


def li_permit_url(permitno: str) -> str:
    """Philadelphia L&I permit summary (eCLIPSE)."""
    return f"https://li.phila.gov/permitSummary.aspx?permitno={permitno}"


def pa_dos_url(entity_name: str) -> str:
    """PA Department of State corporation search."""
    return (
        "https://www.corporations.pa.gov/search/corpsearch"
        f"?q={quote_plus(entity_name)}"
    )


def corpwiki_url(entity_name: str) -> str:
    """CorporationWiki search."""
    return (
        "https://www.corporationwiki.com/search/results"
        f"?term={quote_plus(entity_name)}"
    )


# ── SourceLink widget ────────────────────────────────────────────────────────

class SourceLink(Static):
    """A focusable label that opens a source URL when clicked or Enter is pressed."""

    can_focus = True

    DEFAULT_CSS = """
    SourceLink {
        height: 1;
        color: rgb(0, 200, 200);
        text-style: underline;
    }
    SourceLink:hover {
        background: $boost;
        color: rgb(180, 255, 255);
    }
    SourceLink:focus {
        background: $boost;
        color: rgb(180, 255, 255);
        text-style: bold underline;
    }
    """

    def __init__(self, content: str, url: str, **kwargs) -> None:
        super().__init__(content, **kwargs)
        self._url = url

    def on_click(self) -> None:
        self._open()

    def on_key(self, event) -> None:
        if event.key == "enter":
            self._open()
            event.stop()

    def _open(self) -> None:
        webbrowser.open(self._url)
        self.app.notify("Opened in browser", timeout=2)


# ── InfoRow widget ───────────────────────────────────────────────────────────

class InfoRow(Horizontal):
    """A label/value pair row. When url is given, the value becomes a SourceLink."""

    def __init__(
        self, label: str, value: str, url: str | None = None, **kwargs
    ) -> None:
        super().__init__(**kwargs)
        self._label = label
        self._value = value
        self._url = url

    def compose(self) -> ComposeResult:
        yield Label(self._label, classes="label")
        if self._url:
            yield SourceLink(self._value, self._url, classes="value")
        else:
            yield Label(self._value, classes="value")


# ── Helper ───────────────────────────────────────────────────────────────────

def open_url(url: str, app) -> None:
    """Open url in system browser and show a notification."""
    webbrowser.open(url)
    app.notify("Opened in browser", timeout=2)

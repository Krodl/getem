"""PA DOS and CorporationWiki scraping — best-effort with graceful fallback."""
from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from urllib.parse import quote_plus

import httpx

from ..models import BusinessEntity

PA_DOS_SEARCH_URL = "https://www.corporations.pa.gov/search/corpsearch"
CORPWIKI_SEARCH_URL = "https://www.corporationwiki.com/search/results"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:122.0) Gecko/20100101 Firefox/122.0"
    ),
    "Accept": "text/html,application/xhtml+xml",
}


class _TableParser(HTMLParser):
    """Minimal HTML parser that extracts text from table cells."""

    def __init__(self) -> None:
        super().__init__()
        self._in_td = False
        self._in_th = False
        self.cells: list[str] = []
        self._buf = ""

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("td", "th"):
            self._in_td = True
            self._buf = ""

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th"):
            self._in_td = False
            self.cells.append(html.unescape(self._buf.strip()))

    def handle_data(self, data: str) -> None:
        if self._in_td:
            self._buf += data


def _extract_text(markup: str, pattern: str) -> str | None:
    """Return first regex group match in raw HTML."""
    m = re.search(pattern, markup, re.IGNORECASE | re.DOTALL)
    if m:
        raw = m.group(1)
        return re.sub(r"<[^>]+>", "", raw).strip() or None
    return None


async def lookup_pa_dos(entity_name: str) -> BusinessEntity:
    """Search PA DOS for a business entity. Returns BusinessEntity with error on failure."""
    result = BusinessEntity(name=entity_name, source="PA DOS")

    try:
        async with httpx.AsyncClient(
            timeout=20.0, headers=_HEADERS, follow_redirects=True
        ) as client:
            # POST the search form
            resp = await client.post(
                PA_DOS_SEARCH_URL,
                data={
                    "field": "SEARCHSTRING",
                    "value": entity_name,
                    "type": "ENTITY",
                    "search": "1",
                },
            )
            if resp.status_code != 200:
                result.error = f"PA DOS returned HTTP {resp.status_code}"
                return result

            markup = resp.text

            # Check for bot block
            if "999" in markup[:200] or "blocked" in markup.lower()[:500]:
                result.error = "PA DOS access blocked (bot protection)"
                return result

            # Try to extract entity detail link
            detail_link = _extract_text(
                markup, r'href="(/corps/[^"]*detail[^"]*)"'
            )
            if detail_link:
                detail_resp = await client.get(
                    f"https://www.corporations.pa.gov{detail_link}"
                )
                markup = detail_resp.text

            # Extract fields from table
            parser = _TableParser()
            parser.feed(markup)
            cells = parser.cells

            # Pair up label/value cells
            for i in range(0, len(cells) - 1, 2):
                label = cells[i].upper()
                value = cells[i + 1] if i + 1 < len(cells) else ""
                if not value:
                    continue
                if "AGENT" in label:
                    result.registered_agent = value
                elif "INCORP" in label or "ORGANIZ" in label or "OFFICER" in label:
                    if value not in result.officers:
                        result.officers.append(value)
                elif "DATE" in label and "INCORP" in label:
                    result.filing_date = value
                elif "ADDRESS" in label and result.registered_address is None:
                    result.registered_address = value

    except httpx.TimeoutException:
        result.error = "PA DOS request timed out"
    except Exception as exc:
        result.error = f"PA DOS lookup failed: {exc}"

    return result


async def lookup_corporationwiki(entity_name: str) -> BusinessEntity:
    """Search CorporationWiki for officers/directors. Returns BusinessEntity with error on failure."""
    result = BusinessEntity(name=entity_name, source="CorporationWiki")

    try:
        async with httpx.AsyncClient(
            timeout=20.0, headers=_HEADERS, follow_redirects=True
        ) as client:
            term = quote_plus(entity_name)
            resp = await client.get(
                CORPWIKI_SEARCH_URL, params={"term": entity_name}
            )
            if resp.status_code != 200:
                result.error = f"CorporationWiki returned HTTP {resp.status_code}"
                return result

            markup = resp.text

            # Find first profile link
            profile = _extract_text(
                markup, r'href="(https://www\.corporationwiki\.com/[^"]+/[^"]+\.aspx[^"]*)"'
            )
            if not profile:
                result.error = "No CorporationWiki profile found"
                return result

            detail_resp = await client.get(profile)
            detail = detail_resp.text

            # Extract person names from officer/director sections
            persons = re.findall(
                r'class="[^"]*person[^"]*"[^>]*>.*?<(?:a|span)[^>]*>([^<]+)</(?:a|span)>',
                detail,
                re.IGNORECASE | re.DOTALL,
            )
            result.officers = list(dict.fromkeys(p.strip() for p in persons if p.strip()))

            # Try to get registered agent
            agent = _extract_text(detail, r"Registered Agent[:\s]*</[^>]+>\s*([^<]{3,80})")
            if agent:
                result.registered_agent = agent

    except httpx.TimeoutException:
        result.error = "CorporationWiki request timed out"
    except Exception as exc:
        result.error = f"CorporationWiki lookup failed: {exc}"

    return result


async def lookup_entity(entity_name: str) -> BusinessEntity:
    """Try PA DOS first, fall back to CorporationWiki."""
    result = await lookup_pa_dos(entity_name)

    if result.error or (not result.officers and not result.registered_agent):
        wiki = await lookup_corporationwiki(entity_name)
        if not wiki.error:
            # Merge: use CorporationWiki officers if PA DOS had none
            if not result.officers:
                result.officers = wiki.officers
            if not result.registered_agent:
                result.registered_agent = wiki.registered_agent
            result.source = f"PA DOS + CorporationWiki"

    return result

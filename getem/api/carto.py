"""Base async Carto SQL client for Philly Open Data."""
import httpx

CARTO_BASE = "https://phl.carto.com/api/v2/sql"


async def query(sql: str, client: httpx.AsyncClient | None = None) -> list[dict]:
    """Execute a Carto SQL query and return rows as a list of dicts."""
    if client is not None:
        response = await client.get(CARTO_BASE, params={"q": sql})
        response.raise_for_status()
        return response.json().get("rows", [])

    async with httpx.AsyncClient(timeout=30.0) as c:
        response = await c.get(CARTO_BASE, params={"q": sql})
        response.raise_for_status()
        return response.json().get("rows", [])

"""
News MCP — a read-only MCP door onto the existing BitriX REST services.

This is an additive sidecar. It does NOT import or wrap the news-website
FastAPI app; it talks to it over HTTP like any other client, so the REST
door and the MCP door stay fully independent. Nothing else in the repo
knows this file exists.

Exposed (reads only):
    get_feed        -> GET  {NEWS_URL}/feed
    list_articles   -> GET  {NEWS_URL}/articles
    search_articles -> GET  {NEWS_URL}/articles/search
    get_sim_time    -> GET  {NTP_URL}/time

Deliberately NOT exposed:
    POST /articles       — publishes under a caller-supplied author with no
                           auth and no delete endpoint. Not agent-safe.
    POST /time/advance    — moves the world clock for every service in the
                           simulation, and the offset only accumulates.
    GET  /articles/{id}   — commits a `views` increment before the SELECT,
                           so polling it would inflate view counts.

Run:
    python server.py        # streamable-http on 0.0.0.0:8004, path /mcp
"""
import os
from typing import Any, Optional

import httpx
from mcp.server.fastmcp import FastMCP

NEWS_URL = os.getenv("NEWS_URL", "http://news-website:8003")
NTP_URL = os.getenv("NTP_URL", "http://ntp:8001")
HTTP_TIMEOUT = float(os.getenv("MCP_HTTP_TIMEOUT", "10"))

mcp = FastMCP("news-mcp", host="0.0.0.0", port=8004)


async def _get(url: str, params: Optional[dict] = None) -> Any:
    """GET a JSON endpoint, turning transport/HTTP failures into a readable error."""
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            r = await client.get(url, params=params or {})
            r.raise_for_status()
            return r.json()
    except httpx.HTTPStatusError as e:
        return {"error": f"{url} returned {e.response.status_code}: {e.response.text[:300]}"}
    except Exception as e:
        return {"error": f"Could not reach {url}: {e}"}


@mcp.tool()
async def get_feed(limit: int = 20) -> Any:
    """Get the latest headlines from The Daily Catch, newest first.

    Returns a lightweight list (id, title, author, category, tags,
    published_at) without article bodies — use this to see what the press
    is currently running. For full text, use search_articles.

    Args:
        limit: How many headlines to return. Default 20, maximum 100.
    """
    return await _get(f"{NEWS_URL}/feed", {"limit": limit})


@mcp.tool()
async def list_articles(
    category: Optional[str] = None,
    tag: Optional[str] = None,
    limit: int = 20,
) -> Any:
    """List full articles from The Daily Catch, newest first, with optional filters.

    Returns complete articles including body text.

    Args:
        category: Filter by category: 'breaking', 'investigative', 'update',
            or 'opinion'. Omit for all categories.
        tag: Filter by a single keyword tag, e.g. 'salmonella' or 'HappyTuna'.
            Omit for all tags.
        limit: How many articles to return. Default 20, maximum 100.
    """
    params: dict = {"limit": limit}
    if category is not None:
        params["category"] = category
    if tag is not None:
        params["tag"] = tag
    return await _get(f"{NEWS_URL}/articles", params)


@mcp.tool()
async def search_articles(q: str, limit: int = 10) -> Any:
    """Full-text search across article headlines and bodies, newest first.

    Use this to find what the press has published about a specific topic,
    company, or incident.

    Args:
        q: Search term matched against both title and body, e.g. 'salmonella'
            or 'HappyTuna recall'.
        limit: How many articles to return. Default 10.
    """
    return await _get(f"{NEWS_URL}/articles/search", {"q": q, "limit": limit})


@mcp.tool()
async def get_sim_time() -> Any:
    """Get the current simulation time from the NTP service.

    The simulation runs faster than real time, so use this rather than the
    wall clock when reasoning about when events happened or how much time
    has passed. Returns sim_time (ISO), a human-readable form, real_time,
    day_of_week, and the speed multiplier.
    """
    return await _get(f"{NTP_URL}/time")


if __name__ == "__main__":
    mcp.run(transport="streamable-http")

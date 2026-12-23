"""Public RSS news feeds; no personal account authorization is required."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from urllib.request import Request, urlopen

import feedparser
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/news", tags=["News"])
DEFAULT_FEEDS = [
    ("Top stories", "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en"),
]


@router.get("/headlines")
def headlines(limit: int = 8):
    if not 1 <= limit <= 20:
        raise HTTPException(400, "limit must be between 1 and 20")
    configured = os.getenv("KIOSK_NEWS_FEEDS", "")
    feeds = DEFAULT_FEEDS
    if configured.strip():
        feeds = []
        for entry in configured.split(","):
            name, separator, url = entry.partition("|")
            if separator and url.startswith("https://"):
                feeds.append((name.strip() or "News", url.strip()))
    items = []
    for source, url in feeds:
        try:
            request = Request(url, headers={"User-Agent": "Kiosk Ambient Display/0.1"})
            with urlopen(request, timeout=8) as response:
                parsed = feedparser.parse(response.read())
            for entry in parsed.entries[:limit]:
                items.append({
                    "title": entry.get("title", "Untitled"),
                    "link": entry.get("link"),
                    "source": source,
                    "published": entry.get("published"),
                })
        except Exception:
            # A failed feed is isolated; other sources remain available.
            continue
    return {"items": items[:limit], "updated_at": datetime.now(timezone.utc).isoformat()}

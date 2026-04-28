"""Walk arbitrary GraphQL JSON payloads from the Ads Library and extract ad nodes.

Meta renames its GraphQL `doc_id`s and outer field names every few months, so we
do NOT pin to a specific query name. Instead we walk every dict looking for the
stable inner shape: a node containing an `ad_archive_id` (or its alias
`adArchiveID`) plus a `snapshot` sub-object. That shape has held since the
Ads Library API was opened to the public web.
"""

from __future__ import annotations

from typing import Any, Iterator

from .models import Ad

ARCHIVE_ID_KEYS = ("ad_archive_id", "adArchiveID", "adArchiveId")


def _iter_ad_nodes(obj: Any) -> Iterator[dict[str, Any]]:
    """Yield every dict in `obj` that looks like an Ads Library ad node."""
    if isinstance(obj, dict):
        if any(k in obj for k in ARCHIVE_ID_KEYS) and "snapshot" in obj:
            yield obj
        for v in obj.values():
            yield from _iter_ad_nodes(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _iter_ad_nodes(v)


def _get(d: dict[str, Any] | None, *keys: str, default: Any = None) -> Any:
    """Safe nested dict accessor: _get(d, 'a', 'b') == d.get('a', {}).get('b')."""
    cur: Any = d or {}
    for k in keys:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(k)
        if cur is None:
            return default
    return cur


def _archive_id(node: dict[str, Any]) -> str:
    for k in ARCHIVE_ID_KEYS:
        v = node.get(k)
        if v:
            return str(v)
    return ""


def parse_ad(node: dict[str, Any]) -> Ad | None:
    """Convert a raw Ads Library GraphQL ad node into our typed Ad model."""
    library_id = _archive_id(node)
    if not library_id:
        return None

    snap = node.get("snapshot") or {}

    # Body text can live under snapshot.body.text or snapshot.body (string)
    body = snap.get("body")
    if isinstance(body, dict):
        primary_text = body.get("text") or body.get("markup", {}).get("__html") or ""
    else:
        primary_text = body or ""

    videos: list[str] = []
    for v in snap.get("videos") or []:
        url = (
            v.get("video_hd_url")
            or v.get("video_sd_url")
            or v.get("videoHdUrl")
            or v.get("videoSdUrl")
        )
        if url:
            videos.append(url)

    images: list[str] = []
    for img in snap.get("images") or []:
        url = (
            img.get("original_image_url")
            or img.get("resized_image_url")
            or img.get("originalImageUrl")
        )
        if url:
            images.append(url)

    # Cards (carousel ads) carry their own creative
    for card in snap.get("cards") or []:
        for k in ("video_hd_url", "video_sd_url"):
            if card.get(k):
                videos.append(card[k])
        for k in ("original_image_url", "resized_image_url"):
            if card.get(k):
                images.append(card[k])

    page_id = (
        node.get("page_id")
        or _get(snap, "page_id")
        or _get(snap, "pageId")
        or ""
    )
    advertiser = (
        node.get("page_name")
        or _get(snap, "page_name")
        or _get(snap, "pageName")
        or ""
    )

    return Ad(
        library_id=library_id,
        advertiser=str(advertiser),
        page_id=str(page_id),
        started_at=node.get("start_date") or node.get("startDate"),
        ended_at=node.get("end_date") or node.get("endDate"),
        is_active=bool(node.get("is_active") if "is_active" in node else node.get("isActive")),
        countries=list(node.get("reached_countries") or node.get("targeted_or_reached_countries") or []),
        platforms=list(node.get("publisher_platform") or node.get("publisherPlatform") or []),
        primary_text=str(primary_text or ""),
        headline=snap.get("title") or _get(snap, "title", "text"),
        description=snap.get("link_description") or snap.get("caption"),
        cta_text=snap.get("cta_text") or snap.get("ctaText"),
        landing_url=snap.get("link_url") or snap.get("linkUrl"),
        images=list(dict.fromkeys(images)),
        videos=list(dict.fromkeys(videos)),
        snapshot_url=f"https://www.facebook.com/ads/library/?id={library_id}",
        raw=node,
    )


def parse_payload(payload: Any) -> list[Ad]:
    """Extract every ad from an arbitrary GraphQL JSON response."""
    seen: set[str] = set()
    out: list[Ad] = []
    for node in _iter_ad_nodes(payload):
        ad = parse_ad(node)
        if ad and ad.library_id not in seen:
            seen.add(ad.library_id)
            out.append(ad)
    return out

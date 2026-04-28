"""Download Ads Library media (videos & preview images).

Meta's CDN URLs (`*.fbcdn.net`) are signed and expire after a few hours, so we
download immediately when an ad is captured. Files that already exist on disk
are skipped (resume support).
"""

from __future__ import annotations

import logging
from pathlib import Path

import httpx

from .models import Ad
from .utils import ensure_dir

log = logging.getLogger(__name__)

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"


def _download(client: httpx.Client, url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 0:
        return True
    try:
        with client.stream("GET", url, timeout=60.0) as r:
            r.raise_for_status()
            with dest.open("wb") as f:
                for chunk in r.iter_bytes(chunk_size=64 * 1024):
                    f.write(chunk)
        return True
    except Exception as e:
        log.warning("download failed %s -> %s: %s", url, dest, e)
        if dest.exists():
            dest.unlink(missing_ok=True)
        return False


def download_ad_media(ad: Ad, root: Path) -> dict[str, list[Path]]:
    """Download every video & image of `ad` into `root/<library_id>/`.

    Returns the local paths grouped by kind.
    """
    out_dir = ensure_dir(root / ad.library_id)
    paths: dict[str, list[Path]] = {"videos": [], "images": []}

    headers = {"User-Agent": UA, "Referer": "https://www.facebook.com/"}
    with httpx.Client(headers=headers, follow_redirects=True) as client:
        for i, url in enumerate(ad.videos):
            dest = out_dir / f"video_{i}.mp4"
            if _download(client, url, dest):
                paths["videos"].append(dest)
        for i, url in enumerate(ad.images):
            ext = ".jpg"
            dest = out_dir / f"image_{i}{ext}"
            if _download(client, url, dest):
                paths["images"].append(dest)

    return paths

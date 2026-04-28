from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Ad:
    library_id: str
    advertiser: str
    page_id: str
    started_at: int | None
    ended_at: int | None
    is_active: bool
    countries: list[str]
    platforms: list[str]
    primary_text: str
    headline: str | None
    description: str | None
    cta_text: str | None
    landing_url: str | None
    images: list[str]
    videos: list[str]
    snapshot_url: str
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Transcript:
    library_id: str
    video_url: str
    language: str
    duration: float
    text: str
    segments: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

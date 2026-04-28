"""Render Markdown reports per advertiser, plus a per-target index."""

from __future__ import annotations

from pathlib import Path

from .models import Ad, Transcript
from .utils import ensure_dir, epoch_to_iso


def _ad_markdown(ad: Ad, transcripts: list[Transcript]) -> str:
    lines: list[str] = []
    title = ad.headline or (ad.primary_text[:80] + ("…" if len(ad.primary_text) > 80 else ""))
    lines.append(f"# {ad.advertiser} — {title or 'Untitled ad'}")
    lines.append("")
    lines.append(f"**Library ID** · `{ad.library_id}`  ")
    lines.append(f"**Snapshot** · {ad.snapshot_url}  ")
    if ad.landing_url:
        lines.append(f"**Landing** · {ad.landing_url}  ")
    started = epoch_to_iso(ad.started_at)
    ended = epoch_to_iso(ad.ended_at)
    if started:
        lines.append(f"**Diffusion** · {started} → {ended or 'en cours'}  ")
    lines.append(f"**Active** · {'oui' if ad.is_active else 'non'}  ")
    if ad.platforms:
        lines.append(f"**Plateformes** · {', '.join(ad.platforms)}  ")
    if ad.countries:
        lines.append(f"**Pays** · {', '.join(ad.countries)}  ")
    if ad.cta_text:
        lines.append(f"**CTA** · {ad.cta_text}  ")
    lines.append("")
    lines.append("## Primary text")
    lines.append("")
    lines.append(ad.primary_text or "_(vide)_")
    lines.append("")
    if ad.headline or ad.description:
        lines.append("## Headline / Description")
        if ad.headline:
            lines.append(f"- **Headline** — {ad.headline}")
        if ad.description:
            lines.append(f"- **Description** — {ad.description}")
        lines.append("")
    if ad.images:
        lines.append("## Images")
        for u in ad.images:
            lines.append(f"- {u}")
        lines.append("")
    if ad.videos:
        lines.append("## Videos")
        for u in ad.videos:
            lines.append(f"- {u}")
        lines.append("")
    if transcripts:
        lines.append("## Transcription")
        for t in transcripts:
            lines.append(f"_Source · {t.video_url}_  ")
            lines.append(f"_Langue détectée · `{t.language}`, {t.duration:.1f}s_")
            lines.append("")
            lines.append("```")
            lines.append(t.text or "(transcription vide)")
            lines.append("```")
            lines.append("")
    return "\n".join(lines)


def write_ad_report(ad: Ad, transcripts: list[Transcript], out_dir: Path) -> Path:
    ensure_dir(out_dir)
    dest = out_dir / f"{ad.library_id}.md"
    dest.write_text(_ad_markdown(ad, transcripts), encoding="utf-8")
    return dest


def write_index(label: str, ads: list[Ad], out_dir: Path) -> Path:
    ensure_dir(out_dir)
    lines = [f"# {label} — {len(ads)} ads", ""]
    for ad in sorted(ads, key=lambda a: a.started_at or 0, reverse=True):
        started = epoch_to_iso(ad.started_at) or "?"
        title = (ad.headline or ad.primary_text[:60] or "(no copy)").replace("\n", " ")
        active = "ACTIVE" if ad.is_active else "off"
        lines.append(f"- [{active}] `{started}` — [{title}]({ad.library_id}.md)")
    dest = out_dir / "_index.md"
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dest

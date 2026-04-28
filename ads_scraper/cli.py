from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

import yaml

from .downloader import download_ad_media
from .models import Ad, Transcript
from .reporter import write_ad_report, write_index
from .scraper import TargetSpec, crawl
from .utils import ensure_dir

log = logging.getLogger("ads-scraper")


def _load_targets(config_path: Path) -> list[TargetSpec]:
    cfg: dict[str, Any] = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    defaults = cfg.get("defaults") or {}
    out: list[TargetSpec] = []
    for raw in cfg.get("targets") or []:
        if raw.get("enabled") is False:
            continue
        merged = {**defaults, **raw}
        out.append(
            TargetSpec(
                slug=merged["slug"],
                label=merged.get("label", merged["slug"]),
                page_id=str(merged.get("page_id") or ""),
                query=str(merged.get("query") or ""),
                country=str(merged.get("country", "FR")),
                active_status=str(merged.get("active_status", "all")),
                ad_type=str(merged.get("ad_type", "all")),
                max_scrolls=int(merged.get("max_scrolls", 50)),
                scroll_delay=float(merged.get("scroll_delay", 1.5)),
            )
        )
    if not out:
        raise SystemExit("No enabled targets found in config")
    return out


def _write_jsonl(ads: list[Ad], dest: Path) -> None:
    ensure_dir(dest.parent)
    with dest.open("w", encoding="utf-8") as f:
        for ad in ads:
            f.write(json.dumps(asdict(ad), ensure_ascii=False) + "\n")


def _load_jsonl(src: Path) -> list[Ad]:
    out: list[Ad] = []
    if not src.exists():
        return out
    for line in src.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        out.append(Ad(**d))
    return out


async def _cmd_scrape(args: argparse.Namespace) -> int:
    targets = _load_targets(Path(args.config))
    log.info("scraping %d target(s)", len(targets))
    results = await crawl(targets, headless=not args.headed)

    raw_root = Path(args.data_dir) / "raw"
    for slug, ads in results.items():
        dest = raw_root / slug / "ads.jsonl"
        _write_jsonl(ads, dest)
        log.info("[%s] wrote %d ads -> %s", slug, len(ads), dest)
    return 0


def _cmd_download(args: argparse.Namespace) -> int:
    raw_root = Path(args.data_dir) / "raw"
    media_root = Path(args.data_dir) / "media"
    for target_dir in sorted(raw_root.iterdir()) if raw_root.exists() else []:
        slug = target_dir.name
        ads = _load_jsonl(target_dir / "ads.jsonl")
        log.info("[%s] downloading media for %d ads", slug, len(ads))
        for ad in ads:
            paths = download_ad_media(ad, media_root / slug)
            log.info(
                "[%s] %s — %d videos / %d images",
                slug, ad.library_id, len(paths["videos"]), len(paths["images"]),
            )
    return 0


def _cmd_transcribe(args: argparse.Namespace) -> int:
    from .transcriber import Transcriber, write_transcript

    raw_root = Path(args.data_dir) / "raw"
    media_root = Path(args.data_dir) / "media"
    transcripts_root = Path(args.data_dir) / "transcripts"

    tx = Transcriber(model_size=args.model, device=args.device, language=args.language)

    for target_dir in sorted(raw_root.iterdir()) if raw_root.exists() else []:
        slug = target_dir.name
        ads = _load_jsonl(target_dir / "ads.jsonl")
        out_dir = transcripts_root / slug
        for ad in ads:
            ad_media = media_root / slug / ad.library_id
            if not ad_media.exists():
                continue
            videos = sorted(ad_media.glob("video_*.mp4"))
            if not videos:
                continue
            existing = out_dir / f"{ad.library_id}.json"
            if existing.exists() and not args.force:
                continue
            try:
                t = tx.transcribe_file(videos[0], ad.library_id, ad.videos[0] if ad.videos else "")
                write_transcript(t, out_dir)
                log.info("[%s] transcribed %s (%.1fs)", slug, ad.library_id, t.duration)
            except Exception as e:
                log.error("[%s] transcribe failed %s: %s", slug, ad.library_id, e)
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    raw_root = Path(args.data_dir) / "raw"
    transcripts_root = Path(args.data_dir) / "transcripts"
    reports_root = Path(args.data_dir) / "reports"

    targets = _load_targets(Path(args.config))
    label_by_slug = {t.slug: t.label for t in targets}

    for target_dir in sorted(raw_root.iterdir()) if raw_root.exists() else []:
        slug = target_dir.name
        ads = _load_jsonl(target_dir / "ads.jsonl")
        out_dir = reports_root / slug
        for ad in ads:
            tjson = transcripts_root / slug / f"{ad.library_id}.json"
            transcripts: list[Transcript] = []
            if tjson.exists():
                d = json.loads(tjson.read_text(encoding="utf-8"))
                transcripts.append(Transcript(**d))
            write_ad_report(ad, transcripts, out_dir)
        write_index(label_by_slug.get(slug, slug), ads, out_dir)
        log.info("[%s] wrote %d reports -> %s", slug, len(ads), out_dir)
    return 0


async def _cmd_all(args: argparse.Namespace) -> int:
    rc = await _cmd_scrape(args)
    if rc:
        return rc
    rc = _cmd_download(args)
    if rc:
        return rc
    if not args.skip_transcribe:
        rc = _cmd_transcribe(args)
        if rc:
            return rc
    return _cmd_report(args)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ads-scraper")
    parser.add_argument("--config", default="targets.yaml")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scrape = sub.add_parser("scrape", help="Crawl FB Ads Library and dump ads.jsonl")
    p_scrape.add_argument("--headed", action="store_true", help="Show the browser window")

    sub.add_parser("download", help="Download media for every scraped ad")

    p_tx = sub.add_parser("transcribe", help="Run Whisper on every downloaded video")
    p_tx.add_argument("--model", default="small")
    p_tx.add_argument("--device", default="auto")
    p_tx.add_argument("--language", default="fr")
    p_tx.add_argument("--force", action="store_true")

    sub.add_parser("report", help="Render Markdown reports from JSONL + transcripts")

    p_all = sub.add_parser("run", help="Scrape -> download -> transcribe -> report")
    p_all.add_argument("--headed", action="store_true")
    p_all.add_argument("--model", default="small")
    p_all.add_argument("--device", default="auto")
    p_all.add_argument("--language", default="fr")
    p_all.add_argument("--force", action="store_true")
    p_all.add_argument("--skip-transcribe", action="store_true")

    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if args.cmd == "scrape":
        return asyncio.run(_cmd_scrape(args))
    if args.cmd == "download":
        return _cmd_download(args)
    if args.cmd == "transcribe":
        return _cmd_transcribe(args)
    if args.cmd == "report":
        return _cmd_report(args)
    if args.cmd == "run":
        return asyncio.run(_cmd_all(args))
    return 2


if __name__ == "__main__":
    sys.exit(main())

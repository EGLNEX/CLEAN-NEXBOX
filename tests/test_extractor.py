"""Unit tests for extractor.parse_payload — validates that we still find ad
nodes even when Meta wraps them in deeply nested or renamed envelopes.
"""

from __future__ import annotations

from ads_scraper.extractor import parse_ad, parse_payload


SNAKE_NODE = {
    "ad_archive_id": "1234567890",
    "page_id": "5550000",
    "page_name": "Corentin Cailleau",
    "is_active": True,
    "start_date": 1738368000,
    "end_date": None,
    "publisher_platform": ["FACEBOOK", "INSTAGRAM"],
    "snapshot": {
        "body": {"text": "Tu veux passer de 0 à 5K€/mois en freelance ?"},
        "title": "La méthode 5K",
        "link_description": "Sans prospection agressive",
        "cta_text": "En savoir plus",
        "link_url": "https://playforfree.io",
        "videos": [
            {
                "video_hd_url": "https://video.fbcdn.net/v/abc.mp4",
                "video_sd_url": "https://video.fbcdn.net/v/abc-sd.mp4",
                "video_preview_image_url": "https://scontent.fbcdn.net/v/preview.jpg",
            }
        ],
        "images": [
            {"original_image_url": "https://scontent.fbcdn.net/v/img.jpg"},
        ],
    },
}

CAMEL_NODE = {
    "adArchiveID": "9876543210",
    "page_id": "660000",
    "page_name": "L'Académie",
    "isActive": False,
    "startDate": 1735689600,
    "endDate": 1736899200,
    "publisherPlatform": ["FACEBOOK"],
    "snapshot": {
        "body": "Texte direct sans wrapper",
        "title": "Hook VSL",
        "videos": [{"videoHdUrl": "https://video.fbcdn.net/v/zzz.mp4"}],
        "images": [],
    },
}


def test_parse_snake_case_node_full():
    ad = parse_ad(SNAKE_NODE)
    assert ad is not None
    assert ad.library_id == "1234567890"
    assert ad.advertiser == "Corentin Cailleau"
    assert ad.page_id == "5550000"
    assert ad.is_active is True
    assert ad.platforms == ["FACEBOOK", "INSTAGRAM"]
    assert ad.primary_text.startswith("Tu veux passer")
    assert ad.headline == "La méthode 5K"
    assert ad.cta_text == "En savoir plus"
    assert ad.landing_url == "https://playforfree.io"
    assert ad.videos == ["https://video.fbcdn.net/v/abc.mp4"]
    assert ad.images == ["https://scontent.fbcdn.net/v/img.jpg"]
    assert ad.snapshot_url == "https://www.facebook.com/ads/library/?id=1234567890"


def test_parse_camel_case_node():
    ad = parse_ad(CAMEL_NODE)
    assert ad is not None
    assert ad.library_id == "9876543210"
    assert ad.is_active is False
    assert ad.primary_text == "Texte direct sans wrapper"
    assert ad.videos == ["https://video.fbcdn.net/v/zzz.mp4"]


def test_parse_payload_walks_nested_envelopes():
    payload = {
        "data": {
            "ad_library_main": {
                "search_results_connection": {
                    "edges": [
                        {"node": {"collated_results": [SNAKE_NODE, CAMEL_NODE]}},
                        # Some payloads wrap nodes in another collation:
                        {"node": {"results": [SNAKE_NODE]}},
                    ]
                }
            }
        }
    }
    ads = parse_payload(payload)
    assert len(ads) == 2
    ids = {a.library_id for a in ads}
    assert ids == {"1234567890", "9876543210"}


def test_parse_payload_ignores_non_ad_nodes():
    payload = {"junk": [{"foo": "bar"}, {"ad_archive_id": "noise"}]}  # missing snapshot
    assert parse_payload(payload) == []


def test_parse_carousel_cards():
    node = {
        "ad_archive_id": "111",
        "page_name": "x",
        "snapshot": {
            "body": {"text": "carousel"},
            "cards": [
                {"video_hd_url": "https://v/1.mp4", "original_image_url": "https://i/1.jpg"},
                {"video_hd_url": "https://v/2.mp4", "original_image_url": "https://i/2.jpg"},
            ],
        },
    }
    ad = parse_ad(node)
    assert ad is not None
    assert ad.videos == ["https://v/1.mp4", "https://v/2.mp4"]
    assert ad.images == ["https://i/1.jpg", "https://i/2.jpg"]

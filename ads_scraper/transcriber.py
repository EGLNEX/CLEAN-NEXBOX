"""Transcribe ad videos using faster-whisper.

faster-whisper is the CTranslate2 port of Whisper — ~4x faster than
openai-whisper on CPU and supports GPU when available. Default model is
`small` which gives good FR quality without huge RAM cost.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from .models import Transcript
from .utils import ensure_dir

log = logging.getLogger(__name__)


class Transcriber:
    def __init__(
        self,
        model_size: str = "small",
        device: str = "auto",
        compute_type: str = "auto",
        language: str | None = "fr",
    ) -> None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as e:
            raise ImportError(
                "faster-whisper is not installed. Run: pip install faster-whisper"
            ) from e
        self._model = WhisperModel(model_size, device=device, compute_type=compute_type)
        self._language = language
        log.info("loaded whisper model=%s device=%s", model_size, device)

    def transcribe_file(self, video_path: Path, library_id: str, video_url: str) -> Transcript:
        segments_iter, info = self._model.transcribe(
            str(video_path),
            language=self._language,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )
        segs: list[dict[str, Any]] = []
        full_text_parts: list[str] = []
        for s in segments_iter:
            segs.append({"start": s.start, "end": s.end, "text": s.text.strip()})
            full_text_parts.append(s.text.strip())
        return Transcript(
            library_id=library_id,
            video_url=video_url,
            language=info.language,
            duration=info.duration,
            text=" ".join(full_text_parts).strip(),
            segments=segs,
        )


def write_transcript(t: Transcript, out_dir: Path) -> Path:
    ensure_dir(out_dir)
    dest = out_dir / f"{t.library_id}.json"
    dest.write_text(json.dumps(t.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return dest

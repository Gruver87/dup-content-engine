"""Edge-TTS word boundaries → ASS karaoke cues (honest timing, not CapCut magic)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from content_engine.ass_builder import _esc, _ts
from content_engine.caption_styles import layout_for, resolve_style
from content_engine.models import Scene, SceneTiming


def build_ass_from_words(
    scenes: list[Scene],
    timings: list[SceneTiming],
    word_tracks: dict[str, list[dict[str, Any]]],
    out_path: Path,
    *,
    width: int,
    height: int,
    style_name: str | None = None,
    max_words_per_cue: int = 4,
) -> Path:
    """
    word_tracks[scene_id] = [{text, offset_sec, duration_sec}, ...] relative to scene start.
    Falls back to full-scene line when a track is missing/empty.
    """
    style = resolve_style(style_name)
    lay = layout_for(width, height, style)
    fontsize = min(
        int(style.get("max_fontsize") or 52),
        max(36, height // int(style["ass_fontsize_div"])),
    )
    outline = int(style["ass_outline"])
    shadow = int(style["ass_shadow"])
    border_style = int(style["ass_border_style"])
    margin_lr = max(48, int(width * 0.08))
    margin_v = max(120, int(height * float(style.get("ass_margin_v_frac") or 0.30)))
    header = f"""[Script Info]
Title: DUP Content Engine (word cues)
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{fontsize},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,{border_style},{outline},{shadow},2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    t0 = 0.0
    by_id = {t.id: t for t in timings}
    used_words = 0
    for scene in scenes:
        timing = by_id.get(scene.id)
        dur = timing.duration_sec if timing else 3.0
        words = list(word_tracks.get(scene.id) or [])
        if not words:
            text = _esc(scene.text)
            wrap_at = lay["wrap_chars"]
            if len(text) > wrap_at:
                mid = text.rfind(" ", 0, wrap_at)
                if mid > 8:
                    text = text[:mid] + "\\N" + text[mid + 1 :]
            lines.append(
                f"Dialogue: 0,{_ts(t0)},{_ts(t0 + dur)},Default,,0,0,0,,{text}\n"
            )
            t0 += dur
            continue
        # Chunk words into short cues
        i = 0
        while i < len(words):
            chunk = words[i : i + max_words_per_cue]
            start = t0 + float(chunk[0].get("offset_sec") or 0.0)
            last = chunk[-1]
            end = t0 + float(last.get("offset_sec") or 0.0) + float(
                last.get("duration_sec") or 0.12
            )
            end = min(max(end, start + 0.08), t0 + dur)
            text = _esc(" ".join(str(w.get("text") or "") for w in chunk).strip())
            if text:
                lines.append(
                    f"Dialogue: 0,{_ts(start)},{_ts(end)},Default,,0,0,0,,{text}\n"
                )
                used_words += len(chunk)
            i += max_words_per_cue
        t0 += dur
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(lines), encoding="utf-8")
    # Sidecar meta
    meta = out_path.with_suffix(".words.json")
    import json

    meta.write_text(
        json.dumps(
            {
                "schema": "dup.content_caption_words.v1",
                "cues_from_words": used_words,
                "honesty": (
                    "Word cues from Edge TTS WordBoundary when available; "
                    "not CapCut AI karaoke / not Whisper unless separately enabled"
                ),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return out_path

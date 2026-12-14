# Content Engine Wave 5 — forced-align `audio_verified` (2026-12-14)

Principal backlog continuation after wave4.

## Done → v0.1.64

- `caption_align.py`: Edge↔ASR sequential token match
- Upgrade to `audio_verified` **only** when match_ratio ≥ 0.70 and median |drift| ≤ 80ms
- CLI `captions-align`; pipeline `run --align-captions` / brand `captions.align_captions`
- Soft-skip when faster-whisper missing — never fake verified from `audio_window_ok`

## Refuse

CapCut karaoke · inventing `audio_verified` from Edge alone · AI-video zoo

## Still open

- Publish keys (YT/TikTok/IG) when principal says ready
- Optional tighter aligner (phoneme / aeneas) later — not required for honesty gate

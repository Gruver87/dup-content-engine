# Content Engine Wave 4 — principal backlog ship (2026-12-14)

Continuation of wave2/3 maximize list (no new Qwen/DeepSeek call this turn — backlog already decided).

## Done → v0.1.63

1. **freezedetect** in Media QA (soft: `freeze_ok_soft`, gate check `media_qa_freeze` always soft)
2. **Edge caption timing honesty**: `caption_timing.annotate_edge_words` → `tts_declared` | `audio_window_ok`  
   Never claims forced-align `audio_verified` from Edge alone (open in GAP_SCAN)
3. **CC0 procedural BGM**: `bgm --ensure-cc0` → `assets/music/dup_soft_bed_98hz.mp3` + license sidecar
4. **Contact sheet** + stream probe + soft duration_drift in Media QA / pipeline

## Refuse (unchanged)

CapCut clone · AI-video zoo · auto-vibe scrape · hard-fail unknown BGM · invent PASS/virality

## Still open (next maximize)

- Forced-align path for true `audio_verified`
- Publish keys only when ready

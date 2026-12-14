# Gap scan — honest status table (2026-12-14)

Interactive board: open the Cursor canvas `content-engine-gap-scan` beside chat when available.

> Demo `ALLOW` ≠ audience growth. Gate scope = **structural_only**.

## Verdict

Do **not** clone CapCut. Keep industrial shape (contracts, gate, packs, honest publish). Fill gaps below; keep the refuse list.

## Platforms reviewed

CapCut · Opus Clip · Descript · ElevenLabs · InVideo · HeyGen · Remotion · Shotstack · Veed · YouTube Data API · TikTok Content Posting API · Instagram Graph · MoneyPrinterTurbo · ShortGPT.

## Status table

| Item | Status | Evidence |
|------|--------|----------|
| Script JSON + fixtures | shipped | `fixtures/`, `models.Script` |
| edge-tts / offline TTS | shipped | `voice.py`, demo `--offline-tts` |
| Synthetic / Pexels / Pixabay / Pollinations / Manim | shipped / partial | `visuals*.py`; Manim optional extra |
| FFmpeg mux + ASS/caption burn | shipped | `render.py`, `caption_burn.py` |
| Policy gate + verified pack | shipped | `gate.py`, `verified_pack_*.json` |
| Gate honesty (`scope` / not_a_verdict_on) | shipped | `models.GateResult`, CLI stderr lines |
| `quickstart` first-run | shipped | `quickstart` CLI → `out/quickstart/` |
| `plan` unified day/week/series/calendar | shipped | `plan` CLI; old cmds deprecated aliases |
| Export / finish / bundle zip | shipped | `export`, `finish`, `bundle` |
| YouTube / IG / TikTok official dry-run | shipped | `*_publish.py` + CLI |
| Publish readiness (`publish status`) | shipped | booleans; TikTok via Credential Manager |
| TikTok inbox (не лента) product path | shipped | `video.upload`; probe `inbox_ready`; default `--mode inbox` |
| TikTok status poll + publish inbox | shipped | `tiktok-status` / `publish fetch` / `publish inbox [--live]` |
| Publish evidence + ops console | shipped | `out/publish/last_publish.json`; `/api/publish/*` |
| Publish preflight (cap/gap/scope) | shipped | `publish preflight`; blocks `--live` until ok |
| Publish next countdown | shipped | `publish next` + ready soft + console card |
| Local templates CLI | shipped | `templates` / fixtures — not CapCut |
| Live evidence vs dry-run split | shipped | `last_publish.json` vs `last_dry_run.json` |
| YT/IG status honesty | shipped | missing[] + optional flags; keys still optional |
| Analytics ingest (real files only) | shipped | `analytics` CLI |
| Hook score | shipped (uncalibrated) | `score` + `calibrated=false` |
| Local ops console + HTTP API | shipped | `console` / `serve`, `/api/openapi.json` |
| Optional rewrite-if-score-below | shipped | `run --rewrite-if-score-below N` |
| Avatar adapter | experimental | `avatar` CLI (no vendor SLA) |
| MCP (`dup-content-mcp`) | experimental | optional extra; prefer HTTP |
| Media QA silence/black/freeze/contact | shipped (soft) | `media_qa.py` + freezedetect + contact sheet |
| Edge word-boundary captions | shipped | `caption_words` + `caption_timing` (`tts_declared`/`audio_window_ok`) |
| Local assets inventory | shipped | CLI `assets` + `.license.json` |
| CapCut-class templates / stock beauty | partial | `templates` + `looks` + `/api/looks`; stock zoo still refuse |
| Full non-engineer WebUI polish | partial | console 5 langs + publish next + looks strip; not CapCut |
| Finish soft Media QA | shipped | `finish` / `ready` `media_qa_soft` (does not flip ok) |
| Media QA API | shipped | CLI `media-qa` + POST `/api/media-qa` |
| Whisper labeled captions | shipped (opt-in) | `captions-asr` CLI |
| verify-bundle SHA256SUMS | shipped | `verify-bundle` + ship `SHA256SUMS` |
| LUFS / true-peak soft QA | shipped | ebur128 in `media_qa` |
| BGM local inventory + CC0 bed | shipped | `bgm` / `bgm --ensure-cc0` |
| Forced-align `audio_verified` | shipped (opt-in) | `captions-align` / `run --align-captions` + `[whisper]` |
| Calibrated virality model | **refuse** | never |
| AI-video / stock provider zoo | **refuse** | local assets + honesty |

## Refuse (keep)

Cookie bots · donor scrape · virality-as-guarantee · ALLOW-as-growth · trading auto-post as “content” · silent auto-publish.

## Keys

- TikTok: Credential Manager + inbox path shipped (`publish probe` / `publish inbox --live`).
- YouTube / Instagram / ElevenLabs / Pexels: optional — engine stays demo-green offline without them.

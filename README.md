<p align="center">
  <a href="https://github.com/Gruver87">
    <img src="https://raw.githubusercontent.com/Gruver87/Gruver87/main/assets/card-dup-content-engine.png" alt="dup-content-engine — Automated Script-to-Cinema Pipeline" width="880" />
  </a>
</p>

# DUP Content Engine

**Fail-closed laptop media pipeline** — script → TTS → visuals → FFmpeg → policy gate → verified pack.

Industrial shape, beginner entry: one install, one `demo`, one evidence folder. No GPU required. System FFmpeg optional (`imageio-ffmpeg` ships a binary). TikTok = **file export + manual upload** (no cookie bots, no donor scrape).

**Beginner?** → [`docs/START_HERE.md`](docs/START_HERE.md) · Console → [`docs/CONSOLE.md`](docs/CONSOLE.md)

| Русский | English |
|---------|---------|
| ![пульт RU](docs/console/console-ru.png) | ![console EN](docs/console/console-en.png) |

> Demo `ALLOW` ≠ audience growth. A green gate means the file passed policy checks — not that it will go viral.

## Why this exists

Most “AI Shorts” repos stop at a pretty mp4. This one treats publish as a **trust boundary**:

| Stage | What happens | Evidence |
|-------|----------------|----------|
| Script | Typed JSON scenes + visual queries | `fixtures/*.json` |
| Voice | edge-tts (or offline tone bed) | per-scene mp3 |
| Visuals | Synthetic CPU beds; optional Pexels | per-scene mp4 |
| Render | Concat + mux + ASS captions | `out/**.mp4` |
| Gate | Duration, A/V, size, stopwords, daily cap | `audit.jsonl` |
| Pack | SHA-256 + gate snapshot | `verified_pack_*.json` |

```text
script.json ──► TTS ──► scene clips ──► FFmpeg mux
                              │              │
                              └─ ASS ────────┘
                                             ▼
                                    policy gate ──► ALLOW → verified_pack
                                                  └► REFUSE → report only
```

## Quick start

```bash
python -m pip install -e ".[dev]"
python -m content_engine doctor --fix-hints
# First openable short + honest README (preferred first run):
python -m content_engine quickstart --topic "your topic" --offline-tts
# Local ops console / WebUI + HTTP API (alias: serve):
python -m content_engine serve
python -m content_engine demo --out out/demo --offline-tts
# Planner (day|week|series|calendar) — prefer over batch/day/series:
# python -m content_engine plan --horizon day topics.txt
# Evidence / QA:
# python -m content_engine media-qa out/quickstart/*.mp4
# python -m content_engine verify-bundle out/ship/<folder>
# python -m content_engine captions-asr clip.mp4 --out out/captions_asr  # needs [whisper]
# python -m content_engine captions-align scene.mp3 --edge-words words.json  # audio_verified opt-in
# python -m content_engine run script.json --align-captions  # needs [whisper]
# python -m content_engine assets && python -m content_engine bgm --ensure-cc0
```

Windows verify:

```powershell
.\scripts\verify.ps1
```

Unix:

```bash
bash scripts/verify.sh
# or: make verify
```

Artifacts land under `out/demo/`:

- `{run_id}.mp4` — vertical short
- `verified_pack_{run_id}.json` — only on ALLOW
- `{run_id}.report.json` — full run report
- `audit.jsonl` — append-only gate log at repo root

## CLI

| Command | Purpose |
|---------|---------|
| `dup-content doctor` | Toolchain + paths |
| `dup-content demo` | Fixture → pack |
| `dup-content run script.json` | Custom script |
| `dup-content gate video.mp4 --script …` | Re-check only |
| `dup-content export video.mp4` | Copy to drop folder for manual TikTok/YT |
| `dup-content teaser README.md` | README → ~30s teaser + optional `--export` |
| `dup-content write-script "topic"` | Topic → script.json (`--offline` / optional LLM) |
| `dup-content score script.json` | Hook heuristic (not a virality claim) |
| `dup-content batch topics.txt` | A/B variants; `--scripts-only` or full renders |
| `dup-content preview --out out/demo` | Local HTML preview |
| `dup-content youtube video.mp4 --pack …` | Official YouTube upload (`--dry-run` safe) |
| `dup-content instagram video.mp4 --pack …` | Official IG Reels (`--dry-run` / `--video-url`) |
| `dup-content tiktok video.mp4 --pack …` | Official TikTok inbox/direct (`--dry-run`) |
| `dup-content analytics export.csv` | Ingest real metrics (never invents views) |
| `dup-content clip long.mp4` | Long→Shorts candidates |
| `dup-content avatar --dry-run` | Optional HeyGen-class presenter |
| `dup-content calendar topics.txt` | Local publish plan (no keys / no post) |
| `dup-content aspects video.mp4` | Reframe to 9:16 / 1:1 / 16:9 |
| `dup-content thumb video.mp4` | Cover JPG |
| `dup-content-mcp` | Optional Cursor MCP (`pip install '.[mcp]'`) |
| `dup-content day topics.txt` | Today's best A/B → offline render |
| `dup-content series topics.txt --limit N` | Multi-topic series + AB report |
| `dup-content jobs` | Local jobs.jsonl tail |
| `dup-content copy --script …` | Offline caption/hashtags for manual paste |
| `dup-content bundle video.mp4 --pack …` | ALLOW ship folder/zip (no keys) |
| `dup-content icon` | Local 1024×1024 brand PNG |
| `dup-content styles` | List caption presets (`clean`/`boxed`/`bold`) |
| `dup-content looks` | Local grade presets (`warm`/`cool`/`teal`/`cinematic` — not CapCut LUTs) |
| `dup-content media-qa video.mp4` | Soft silence/black/freeze/LUFS probes (not taste) |
| `dup-content templates` | Local fixture scripts (not CapCut cloud packs) |
| `dup-content normalize video.mp4` | Optional loudnorm polish |
| `dup-content status` | Local audit/jobs digest (+ publish next soft) |
| `dup-content chapters --script …` | Paste-ready YT chapter marks |
| `dup-content inbox` | Process `inbox/*.json` offline |
| `dup-content ready --out out/demo` | Checklist: ALLOW artifacts for manual ship |
| `dup-content finish video.mp4 --pack …` | Copy + ship zip (no auto-post) |
| `dup-content publish probe` | TikTok inbox_ready (no upload) |
| `dup-content publish next` | Hours until live inbox allowed |
| `dup-content publish inbox` | Dry-run TikTok входящие (`--live` only when explicit) |
| `dup-content day topics.ru.example.txt --language ru` | RU day short + finish kit |
| `dup-content tiktok-refresh` | Refresh access token via refresh_token |
| `dup-content ideas --language ru` | Topic ideas (not a virality claim) |

## Policy

`configs/policy.toml` is the publish contract: canvas, duration window, min size, A/V slack, stopwords, daily cap. Edit there — do not hardcode “green” in marketing copy.

Optional stock: set `PEXELS_API_KEY` / `PIXABAY_API_KEY` and `visuals.provider = "auto"` (pexels → pixabay → Pollinations → synthetic).  
`visuals.provider = "pollinations"` — free stills from `image.pollinations.ai` + FFmpeg Ken Burns (no API key; rate-limited; Classic ~768² area). Explicit miss → GATE REFUSE.  
Per-scene: `"visual_type": "pollinations"` or `"manim"` in the script JSON. Manim is optional (`pip install 'dup-content-engine[manim]'`); missing Manim on explicit `visual_type=manim` → GATE REFUSE (no silent swap).  
Local B-roll: drop files in `assets/` and record them in `assets/licenses.json`.  
TTS providers: `edge` (default), `elevenlabs`, `azure` via env — see `.env.example`.

## What we refuse

- Scraping donor channels for “inspiration” clips
- TikTok Playwright / cookie session bots
- Claiming demo PASS as growth or monetization proof
- Futures / trading auto-post disguised as content (see DUP Labs skills)

## Niche lanes (A/B)

Use `topics.example.txt` as a seed list — diversify; do not lock the brand to one meme format.

## Related

- [dup-lab](https://github.com/Gruver87/dup-lab) — ecosystem bootstrap
- Docs: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · [`docs/HONESTY.md`](docs/HONESTY.md) · [`docs/PUBLISH.md`](docs/PUBLISH.md)

## License

MIT © DUP Labs

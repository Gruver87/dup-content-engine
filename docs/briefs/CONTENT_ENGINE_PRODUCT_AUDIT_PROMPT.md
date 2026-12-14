# DUP Content Engine — product audit brief (2026-12-14)

## Product

**dup-content-engine** v0.1.59 — fail-closed laptop pipeline:  
`script.json → TTS → visuals → FFmpeg → policy gate → verified_pack`.

Repo: https://github.com/Gruver87/dup-content-engine  
Not a trading bot. Demo ALLOW ≠ virality.

## Current shape (honest)

- ~60 Python modules under `src/content_engine/`, ~37 tests
- CLI: doctor, demo, run, gate, export, teaser, write-script, score, batch, day, series, youtube/ig/tiktok (official dry-run), analytics ingest, clip, avatar adapter, calendar, aspects, thumb, copy, bundle, MCP optional
- Voice: edge-tts / elevenlabs / azure / offline sine
- Visuals: synthetic → Pexels/Pixabay → Pollinations (keyless Ken Burns) → Manim optional; local `assets/` first
- Gate: duration, A/V, size, stopwords, daily cap, portrait; ASS/caption burn with honest fallback notes
- Ops: local console (`ops_console.html`), inbox, jobs journal
- Docs: START_HERE, ARCHITECTURE, GAP_SCAN (historical P0–P8 largely shipped), HONESTY

## Competitors / peers to compare

| Project | Notes |
|---------|--------|
| MoneyPrinterTurbo (~100k+★) | Topic→script→stock→Edge TTS→subs→MoviePy; WebUI+API; beauty UX |
| MoneyPrinter / V2 | Ollama-first / image slideshow paths; broader bot scope |
| ShortGPT | LLM editing framework; less actively maintained |
| CapCut / Opus Clip / Descript / InVideo | Closed SaaS UX benchmarks (not clone targets) |
| Remotion / Shotstack | Pro render / API cinema (different layer; Presenter owns Remotion) |

## Differentiation claim (to stress-test)

Industrial fail-closed gate + verified packs + honest publish boundary vs “pretty mp4 factories.”

## Ask

1. Decompose the product as shipped (strengths / dead weight / honesty risks).
2. Gap vs MoneyPrinterTurbo / ShortGPT / CapCut-class UX — what users feel is missing.
3. Concrete P0/P1/P2 backlog: add / fix / delete — production-ready, no PASS/soak language.
4. Positioning: who is the buyer and one-line wedge vs Turbo.
5. What NOT to build (refuse list).

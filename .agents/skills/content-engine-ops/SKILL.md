---
name: content-engine-ops
description: >-
  Run DUP Content Engine offline: day/series renders, calendar, score, verify.
  Use when making Shorts without API keys, or before wiring YT/TikTok/IG publish.
license: MIT
compatibility: Local laptop; sibling of dup-lab. Keys optional and late.
metadata:
  author: dup-labs
  version: "0.1.12"
  product: dup-content-engine
---

# Content Engine ops (keys later)

## When to Use

- Produce or plan Shorts without platform API keys
- Pick A/B hooks, build a day pack, verify ALLOW artifacts
- Before enabling YouTube / TikTok / Instagram publish

## Steps

1. `python -m content_engine doctor --fix-hints`
2. First openable short: `python -m content_engine quickstart --offline-tts`
3. Local fixtures / looks (not CapCut): `templates` · `looks`
4. Plan: `python -m content_engine plan --horizon day topics.example.txt`
5. Today: `python -m content_engine day topics.example.txt --out out/series`
   - RU: `day topics.ru.example.txt --language ru`
   - On ALLOW: auto `finish` → copy + ship zip (no auto-post; soft Media QA in finish)
6. Checklist: `python -m content_engine ready --out out/demo`
7. Ops digest: `status` (includes soft `publish next` countdown)
8. Queue: drop scripts in `inbox/` → `python -m content_engine inbox`
9. Export: `python -m content_engine export <mp4> --pack <pack>`
10. TikTok inbox product path (входящие, не лента):
    - `publish probe` → `publish preflight` → `publish next`
    - dry-run: `publish inbox`
    - live only when preflight ok **and** user said «залей»: `publish inbox --live`
11. Ops UI (RU/EN/ES/PT/DE): `python -m content_engine serve`

## Refuse

- Inventing views or virality from hook scores
- Cookie bots / donor scrapes
- CapCut cloud template marketplace / stock beauty zoo as default
- Equating demo ALLOW with growth
- Silent auto-publish

## Honesty

Hook score = heuristic. ALLOW = media/policy gate. Finish Media QA = soft structural. Publish still needs your keys + explicit live.

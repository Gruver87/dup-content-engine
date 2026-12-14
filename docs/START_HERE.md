# Start here (plain language)

**What:** lab pipeline **script → voice (TTS) → short video** for demos/teasers.  
Used e.g. from `dup-lab` promo helpers.

**Not:** a trading system. No exchange keys.

```powershell
cd dup-content-engine
python -m pip install -e ".[dev]"
# First video (offline tone bed + honest README):
python -m content_engine quickstart --offline-tts
# Local fixtures / grade looks (not CapCut):
python -m content_engine templates
python -m content_engine looks
# Soft structural Media QA (not taste):
# python -m content_engine media-qa out/quickstart/*.mp4
# TikTok inbox countdown (after a live upload, wait min_gap):
python -m content_engine publish next
# Ops UI + HTTP API (RU/EN/ES/PT/DE):
python -m content_engine serve
# Live inbox only when you explicitly say «залей» and preflight ok
# see README + docs/PUBLISH.md + docs/CONSOLE.md
```

Free AI stills (no API key): set `configs/policy.toml` → `[visuals] provider = "pollinations"`, then run as usual. Rate-limited Classic endpoint; not PASS. Optional diagrams: `pip install -e ".[manim]"` + scene `"visual_type": "manim"`.

RU: движок коротких роликов из текста. Для промо стека, не для биржи.  
Pollinations — бесплатные картинки + Ken Burns без ключа (лимиты IP). Manim — опционально.

> If you have local uncommitted fixture experiments on the Desktop checkout, commit them separately only when you intend to publish them.

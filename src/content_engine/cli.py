"""CLI for DUP Content Engine."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from content_engine import __version__
from content_engine.ffmpeg_util import ffmpeg_bin
from content_engine.pipeline import (
    DEFAULT_BRAND,
    DEFAULT_FIXTURE,
    DEFAULT_POLICY,
    PACKAGE_ROOT,
    load_script,
    run_pipeline,
)
from content_engine.publisher import export_ready


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="dup-content",
        description=(
            "Fail-closed laptop media pipeline "
            "(script → TTS → visuals → FFmpeg → evidence pack)."
        ),
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    demo = sub.add_parser("demo", help="Offline-friendly fixture → mp4 + verified pack")
    demo.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "demo")
    demo.add_argument("--keep-workspace", action="store_true")
    demo.add_argument("--offline-tts", action="store_true")

    qs = sub.add_parser(
        "quickstart",
        help="One command → out/quickstart mp4 + manifest + README (first-run path)",
    )
    qs.add_argument("--topic", type=str, default=None, help="Optional topic (else demo fixture)")
    qs.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "quickstart")
    qs.add_argument("--language", default="en")
    qs.add_argument(
        "--offline-tts",
        action="store_true",
        default=True,
        help="Tone bed (default). Pass --online-tts for edge-tts speech",
    )
    qs.add_argument(
        "--online-tts",
        action="store_true",
        help="Use edge-tts speech instead of offline tone bed",
    )

    run = sub.add_parser("run", help="Run pipeline on a script.json")
    run.add_argument("script", type=Path)
    run.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "runs")
    run.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    run.add_argument("--brand", type=Path, default=DEFAULT_BRAND)
    run.add_argument("--keep-workspace", action="store_true")
    run.add_argument("--offline-tts", action="store_true")
    run.add_argument(
        "--rewrite-if-score-below",
        type=int,
        default=None,
        metavar="N",
        help="Optional: offline hook rewrite loop until heuristic score ≥ N (uncalibrated)",
    )
    run.add_argument("--rewrite-max", type=int, default=2)
    run.add_argument(
        "--align-captions",
        action="store_true",
        help="[opt-in] Edge↔Whisper forced-align → audio_verified when drift OK (needs [whisper])",
    )
    run.add_argument(
        "--align-model",
        type=str,
        default="base",
        help="faster-whisper model size for --align-captions",
    )

    gate = sub.add_parser("gate", help="Re-evaluate gate on an existing mp4 + script")
    gate.add_argument("mp4", type=Path)
    gate.add_argument("--script", type=Path, required=True)
    gate.add_argument("--policy", type=Path, default=DEFAULT_POLICY)

    exp = sub.add_parser("export", help="Copy ALLOW mp4 to drop folder for manual TikTok/YT")
    exp.add_argument("mp4", type=Path)
    exp.add_argument("--pack", type=Path, default=None)
    exp.add_argument("--dest", type=Path, default=PACKAGE_ROOT / "out" / "export")

    teaser = sub.add_parser(
        "teaser",
        help="[deprecated → clip --mode teaser] README.md → ~30s vertical teaser",
    )
    teaser.add_argument("readme", type=Path)
    teaser.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "teaser")
    teaser.add_argument("--target-sec", type=float, default=30.0)
    teaser.add_argument("--name", type=str, default=None)
    teaser.add_argument("--script-only", action="store_true")
    teaser.add_argument("--export", action="store_true")
    teaser.add_argument("--offline-tts", action="store_true")
    teaser.add_argument("--keep-workspace", action="store_true")
    teaser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)

    ws = sub.add_parser("write-script", help="Topic → script.json (offline or optional LLM)")
    ws.add_argument("topic", type=str)
    ws.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "scripts" / "script.json")
    ws.add_argument("--language", default="en")
    ws.add_argument("--offline", action="store_true")
    ws.add_argument("--run", action="store_true")
    ws.add_argument("--offline-tts", action="store_true")

    sc = sub.add_parser(
        "score",
        help="Hook heuristic (uncalibrated) — not a virality or publish decision",
    )
    packs = sub.add_parser(
        "hook-packs",
        help="Offline hook/CTA template packs (not a virality claim)",
    )
    packs.add_argument("--list", action="store_true", help="List packs")
    packs.add_argument("--pack", type=str, default="curiosity")
    packs.add_argument("--topic", type=str, default=None)
    packs.add_argument("--language", type=str, default="ru")
    packs.add_argument(
        "--apply",
        action="store_true",
        help="Write offline script then apply pack (needs --topic)",
    )
    sc.add_argument("script", type=Path)

    plan = sub.add_parser(
        "plan",
        help="Unified planner: --horizon day|week|series|calendar (prefer over batch/day/series)",
    )
    plan.add_argument(
        "topics",
        type=Path,
        nargs="?",
        default=PACKAGE_ROOT / "topics.example.txt",
    )
    plan.add_argument(
        "--horizon",
        choices=["day", "week", "series", "calendar"],
        default="day",
    )
    plan.add_argument("--out", type=Path, default=None)
    plan.add_argument("--variants", default="A,B")
    plan.add_argument("--limit", type=int, default=None)
    plan.add_argument("--scripts-only", action="store_true")
    plan.add_argument("--offline-tts", action="store_true", default=True)
    plan.add_argument("--online-tts", action="store_true")
    plan.add_argument("--language", default="en")
    plan.add_argument("--no-finish", action="store_true")
    plan.add_argument("--start", type=str, default=None, help="calendar: YYYY-MM-DD UTC")
    plan.add_argument("--per-day", type=int, default=1)
    plan.add_argument("--gap-hours", type=float, default=3.0)
    plan.add_argument("--schedule", action="store_true")
    plan.add_argument("--platforms", type=str, default="tiktok,youtube,instagram")
    plan.add_argument("--platform-gap-hours", type=float, default=1.0)

    batch = sub.add_parser(
        "batch",
        help="[deprecated → plan --horizon week] Topics file → A/B variants",
    )
    batch.add_argument(
        "topics",
        type=Path,
        nargs="?",
        default=PACKAGE_ROOT / "topics.example.txt",
    )
    batch.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "batch")
    batch.add_argument("--variants", default="A,B")
    batch.add_argument("--limit", type=int, default=None)
    batch.add_argument("--scripts-only", action="store_true")
    batch.add_argument("--offline-tts", action="store_true", default=True)
    batch.add_argument("--online-tts", action="store_true")

    prev = sub.add_parser("preview", help="Write local HTML preview for latest run under --out")
    prev.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "demo")
    prev.add_argument("--open", action="store_true", help="Print file URI")

    yt = sub.add_parser("youtube", help="Upload ALLOW mp4 via YouTube Data API (official)")
    yt.add_argument("mp4", type=Path)
    yt.add_argument("--pack", type=Path, required=True)
    yt.add_argument("--title", type=str, default=None)
    yt.add_argument("--description", type=str, default="")
    yt.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    yt.add_argument("--dry-run", action="store_true")
    yt.add_argument("--client-secrets", type=Path, default=None)
    yt.add_argument("--token", type=Path, default=None)

    ig = sub.add_parser("instagram", help="Instagram Reels via Graph API (official)")
    ig.add_argument("mp4", type=Path)
    ig.add_argument("--pack", type=Path, required=True)
    ig.add_argument("--caption", type=str, default="")
    ig.add_argument("--video-url", type=str, default=None, help="Public HTTPS URL for Graph")
    ig.add_argument("--dry-run", action="store_true")

    tt = sub.add_parser(
        "tiktok",
        help="TikTok official API — default inbox (входящие/draft), not feed",
    )
    tt.add_argument("mp4", type=Path)
    tt.add_argument("--pack", type=Path, required=True)
    tt.add_argument(
        "--mode",
        choices=["inbox", "direct"],
        default="inbox",
        help="inbox=входящие/draft (default); direct=лента attempt (needs audit)",
    )
    tt.add_argument("--caption", type=str, default="")
    tt.add_argument("--dry-run", action="store_true")

    pub = sub.add_parser(
        "publish",
        help="Publish readiness / TikTok inbox (official APIs; --dry-run first)",
    )
    pub_sub = pub.add_subparsers(dest="publish_cmd", required=True)
    pub_st = pub_sub.add_parser(
        "status", help="Booleans only: which platform keys are attached"
    )
    pub_st.add_argument(
        "--probe",
        action="store_true",
        help="Also call TikTok creator_info (no upload) to verify token",
    )
    pub_sub.add_parser(
        "probe",
        help="TikTok creator_info / inbox_ready — proves token scopes, no video upload",
    )
    pub_fetch = pub_sub.add_parser(
        "fetch",
        help="Poll TikTok publish status by publish_id (no re-upload)",
    )
    pub_fetch.add_argument(
        "publish_id",
        type=str,
        nargs="?",
        default="",
        help="Optional; defaults to out/publish/last_publish.json",
    )
    pub_sub.add_parser("last", help="Show out/publish/last_publish.json evidence")
    pub_sub.add_parser(
        "restore-live",
        help="Repair last_publish.json from newest live history row",
    )
    pub_sub.add_parser(
        "preflight",
        help="Daily cap + min_gap + inbox_ready before --live",
    )
    pub_sub.add_parser(
        "next",
        help="Hours until next live inbox is allowed (min_gap countdown)",
    )

    tmpl = sub.add_parser(
        "templates",
        help="List local fixture templates (not CapCut cloud packs)",
    )
    tmpl.add_argument(
        "--to-inbox",
        type=str,
        default=None,
        metavar="ID",
        help="Copy fixtures/<id>.json into inbox/",
    )
    pub_inbox = pub_sub.add_parser(
        "inbox",
        help="Latest ALLOW under out/ → TikTok inbox (dry-run unless --live)",
    )
    pub_inbox.add_argument("--caption", type=str, default="")
    pub_inbox.add_argument(
        "--live",
        action="store_true",
        help="Real inbox upload (default is dry-run)",
    )
    pub_inbox.add_argument(
        "--skip-preflight",
        action="store_true",
        help="Skip daily_cap/min_gap/inbox_ready gate (not recommended)",
    )
    pub_tt = pub_sub.add_parser(
        "tiktok",
        help="Alias of tiktok CLI — Content Posting API (inbox default)",
    )
    pub_tt.add_argument("mp4", type=Path)
    pub_tt.add_argument("--pack", type=Path, required=True)
    pub_tt.add_argument("--mode", choices=["inbox", "direct"], default="inbox")
    pub_tt.add_argument("--caption", type=str, default="")
    pub_tt.add_argument("--dry-run", action="store_true")

    tt_st = sub.add_parser(
        "tiktok-status",
        help="Poll TikTok publish_id status (official status/fetch)",
    )
    tt_st.add_argument("publish_id", type=str)

    an = sub.add_parser("analytics", help="Ingest real CSV/JSON metrics (never invents views)")
    an.add_argument("path", type=Path)
    an.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "analytics" / "summary.json")

    clip = sub.add_parser(
        "clip",
        help="Long→Shorts candidates, or --mode teaser for README→teaser",
    )
    clip.add_argument(
        "source",
        type=Path,
        nargs="?",
        default=None,
        help="Long mp4 (excerpt) or README.md (teaser mode)",
    )
    clip.add_argument(
        "--mode",
        choices=["excerpt", "teaser"],
        default="excerpt",
        help="excerpt=loudness/whisper windows; teaser=README→~30s short",
    )
    clip.add_argument("--out", type=Path, default=None)
    clip.add_argument("--window-sec", type=float, default=30.0)
    clip.add_argument("--top-k", type=int, default=5)
    clip.add_argument("--no-whisper", action="store_true")
    clip.add_argument("--target-sec", type=float, default=30.0)
    clip.add_argument("--name", type=str, default=None)
    clip.add_argument("--script-only", action="store_true")
    clip.add_argument("--export", action="store_true")
    clip.add_argument("--offline-tts", action="store_true")
    clip.add_argument("--keep-workspace", action="store_true")
    clip.add_argument("--policy", type=Path, default=DEFAULT_POLICY)

    av = sub.add_parser(
        "avatar",
        help="[experimental] Optional HeyGen-class avatar — no vendor SLA",
    )
    av.add_argument("--text", type=str, default=None, help="Spoken script text")
    av.add_argument("--script", type=Path, default=None, help="Or script.json (concat scene texts)")
    av.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "avatar")
    av.add_argument("--dry-run", action="store_true")
    av.add_argument("--provider", type=str, default=None)

    chp = sub.add_parser(
        "character-preview",
        help="Local character plate PNG (cartoon/anime/… — not HeyGen photoreal)",
    )
    chp.add_argument("--style", type=str, default="cartoon")
    chp.add_argument("--speaker", type=str, default="Hero")
    chp.add_argument("--emotion", type=str, default="neutral")
    chp.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "characters")
    chp.add_argument("--width", type=int, default=540)
    chp.add_argument("--height", type=int, default=960)
    chp.add_argument(
        "--cast",
        action="store_true",
        help="Export plates for full roster (Лиса/Зайка/…)",
    )
    chp.add_argument(
        "--reel",
        action="store_true",
        help="Build cast reel mp4 + HTML sheet (offline TTS by default)",
    )
    chp.add_argument(
        "--talk",
        action="store_true",
        help="Lip-animate talking clip from --text (optional TTS mux)",
    )
    chp.add_argument("--text", type=str, default=None, help="Dialogue line for --talk")
    chp.add_argument("--layout", type=str, default=None, choices=["pip", "full"])
    chp.add_argument("--language", type=str, default="ru")
    chp.add_argument("--online-tts", action="store_true", help="Allow edge-tts for cast reel / talk")
    chp.add_argument("--no-audio", action="store_true", help="--talk without TTS mux")

    cal = sub.add_parser(
        "calendar",
        help="[deprecated → plan --horizon calendar] Local content calendar (no publish)",
    )
    cal.add_argument(
        "topics",
        type=Path,
        nargs="?",
        default=PACKAGE_ROOT / "topics.example.txt",
    )
    cal.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "calendar")
    cal.add_argument("--start", type=str, default=None, help="YYYY-MM-DD UTC")
    cal.add_argument("--per-day", type=int, default=1)
    cal.add_argument("--gap-hours", type=float, default=3.0)
    cal.add_argument(
        "--schedule",
        action="store_true",
        help="Also write multi-platform SCHEDULE.json (plan only)",
    )
    cal.add_argument(
        "--platforms",
        type=str,
        default="tiktok,youtube,instagram",
        help="Comma list for --schedule: manual,tiktok,youtube,instagram",
    )
    cal.add_argument("--platform-gap-hours", type=float, default=1.0)

    asp = sub.add_parser("aspects", help="Reframe master mp4 to 9:16 / 1:1 / 16:9")
    asp.add_argument("mp4", type=Path)
    asp.add_argument("--out", type=Path, default=None)
    asp.add_argument("--list", default="9:16,1:1,16:9")

    thumb = sub.add_parser("thumb", help="Build cover JPG from an mp4 + title")
    thumb.add_argument("mp4", type=Path)
    thumb.add_argument("--title", type=str, default=None)
    thumb.add_argument("--out", type=Path, default=None)

    series = sub.add_parser(
        "series",
        help="[deprecated → plan --horizon series] Render N topics; pick best A/B",
    )
    series.add_argument(
        "topics",
        type=Path,
        nargs="?",
        default=PACKAGE_ROOT / "topics.example.txt",
    )
    series.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "series")
    series.add_argument("--limit", type=int, default=1, help="How many topics (day=1)")
    series.add_argument("--variants", default="A,B")
    series.add_argument("--pick", choices=["best", "all"], default="best")
    series.add_argument("--scripts-only", action="store_true")
    series.add_argument(
        "--offline-tts",
        action="store_true",
        help="Tone bed instead of spoken edge-tts (CI/no network)",
    )
    series.add_argument("--language", default="en", help="en|ru script+voice")
    series.add_argument("--no-finish", action="store_true", help="Skip copy/bundle after ALLOW")

    day = sub.add_parser(
        "day",
        help="[deprecated → plan --horizon day] Alias: series --limit 1",
    )
    day.add_argument(
        "topics",
        type=Path,
        nargs="?",
        default=PACKAGE_ROOT / "topics.example.txt",
    )
    day.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "series")
    day.add_argument("--variants", default="A,B")
    day.add_argument("--scripts-only", action="store_true")
    day.add_argument(
        "--offline-tts",
        action="store_true",
        help="Tone bed instead of spoken edge-tts",
    )
    day.add_argument("--language", default="en", help="en|ru script+voice")
    day.add_argument("--no-finish", action="store_true", help="Skip copy/bundle after ALLOW")

    abr = sub.add_parser("ab-report", help="Build HTML A/B report from SERIES.json")
    abr.add_argument("series_json", type=Path)

    jobs = sub.add_parser("jobs", help="Show recent local jobs.jsonl entries")
    jobs.add_argument("--limit", type=int, default=20)

    copy_p = sub.add_parser(
        "copy",
        help="Offline titles/captions/hashtags for manual upload (no keys)",
    )
    copy_p.add_argument("--script", type=Path, default=None)
    copy_p.add_argument("--pack", type=Path, default=None)
    copy_p.add_argument(
        "--out",
        type=Path,
        default=PACKAGE_ROOT / "out" / "copy" / "COPY.json",
    )
    copy_p.add_argument("--brand", type=Path, default=DEFAULT_BRAND)

    bun = sub.add_parser(
        "bundle",
        help="Ship folder/zip of ALLOW mp4+pack(+srt/thumb/copy) for manual upload",
    )
    bun.add_argument("mp4", type=Path)
    bun.add_argument("--pack", type=Path, required=True)
    bun.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "ship")
    bun.add_argument("--srt", type=Path, default=None)
    bun.add_argument("--thumb", type=Path, default=None)
    bun.add_argument("--script", type=Path, default=None)
    bun.add_argument("--no-zip", action="store_true")
    bun.add_argument("--with-copy", action="store_true", help="Generate COPY.json into bundle")

    icn = sub.add_parser("icon", help="Write local brand icon PNG (default 1024×1024)")
    icn.add_argument(
        "--out",
        type=Path,
        default=PACKAGE_ROOT / "out" / "brand" / "icon_1024.png",
    )
    icn.add_argument("--size", type=int, default=1024)
    icn.add_argument("--brand", type=Path, default=DEFAULT_BRAND)
    icn.add_argument("--solid", action="store_true", help="Flat accent fill (no rounded tile)")

    norm = sub.add_parser("normalize", help="Optional loudnorm pass on an mp4 (no keys)")
    norm.add_argument("mp4", type=Path)
    norm.add_argument("--out", type=Path, default=None)
    norm.add_argument("--lufs", type=float, default=-14.0)

    styles = sub.add_parser("styles", help="List offline caption style presets")
    styles.add_argument("--json", action="store_true")

    looks = sub.add_parser(
        "looks",
        help="List local color grade presets (ffmpeg eq — not CapCut LUTs)",
    )
    looks.add_argument("--json", action="store_true")
    looks.add_argument(
        "--apply",
        type=Path,
        default=None,
        metavar="MP4",
        help="Apply a preset to an mp4 (requires --preset)",
    )
    looks.add_argument(
        "--preset",
        type=str,
        default="warm",
        help="Grade preset id: none|warm|cool|teal|contrast|fade|cinematic",
    )
    looks.add_argument("--out", type=Path, default=None)

    sub.add_parser("status", help="Local audit/jobs digest (never invents views)")

    ch = sub.add_parser("chapters", help="Paste-ready YouTube chapters from script/SRT")
    ch.add_argument("--script", type=Path, default=None)
    ch.add_argument("--srt", type=Path, default=None)
    ch.add_argument(
        "--out",
        type=Path,
        default=PACKAGE_ROOT / "out" / "chapters" / "CHAPTERS.json",
    )

    ib = sub.add_parser(
        "inbox",
        help="Process inbox/*.json scripts offline (move to done/refuse)",
    )
    ib.add_argument(
        "--dir",
        type=Path,
        default=PACKAGE_ROOT / "inbox",
        help="Inbox folder (default: ./inbox)",
    )
    ib.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "inbox")
    ib.add_argument("--limit", type=int, default=None)
    ib.add_argument(
        "--offline-tts",
        action="store_true",
        help="Tone bed instead of spoken edge-tts",
    )
    ib.add_argument("--dry-run", action="store_true", help="List pending only")
    ib.add_argument("--no-finish", action="store_true", help="Skip copy/bundle after ALLOW")

    ready = sub.add_parser("ready", help="Checklist: mp4+pack ALLOW ready for manual ship")
    ready.add_argument("--mp4", type=Path, default=None)
    ready.add_argument("--pack", type=Path, default=None)
    ready.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "demo")

    fin = sub.add_parser("finish", help="ALLOW → copy + ship zip + ready (no auto-post)")
    fin.add_argument("mp4", type=Path)
    fin.add_argument("--pack", type=Path, required=True)
    fin.add_argument("--script", type=Path, default=None)
    fin.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "ship")
    fin.add_argument("--loudnorm", action="store_true")

    sub.add_parser(
        "tiktok-refresh",
        help="Refresh TIKTOK_ACCESS_TOKEN via TIKTOK_REFRESH_TOKEN (official)",
    )

    ideas = sub.add_parser(
        "ideas",
        help="Suggest Short topics (offline + optional Google Trends RSS; not virality)",
    )
    ideas.add_argument("--language", default="en", help="en|ru")
    ideas.add_argument("--geo", default="US", help="Google Trends geo when language!=ru")
    ideas.add_argument("--limit", type=int, default=8)
    ideas.add_argument("--niche", type=str, default=None)
    ideas.add_argument("--offline", action="store_true", help="Skip online trends fetch")
    ideas.add_argument(
        "--out",
        type=Path,
        default=PACKAGE_ROOT / "out" / "ideas" / "topics.ideas.txt",
    )
    ideas.add_argument(
        "--run-day",
        action="store_true",
        help="After ideas: run day on the generated topics file (scripts+render)",
    )

    assets = sub.add_parser(
        "assets",
        help="Inventory local assets/ with optional .license.json sidecars (honest)",
    )
    assets.add_argument(
        "--dir",
        type=Path,
        default=PACKAGE_ROOT / "assets",
        help="Assets folder (default ./assets)",
    )
    assets.add_argument(
        "--out",
        type=Path,
        default=PACKAGE_ROOT / "out" / "assets_inventory.json",
    )

    mqa = sub.add_parser(
        "media-qa",
        help="Silence/black/freeze/LUFS/contact-sheet Media QA (structural; not taste)",
    )
    mqa.add_argument("mp4", type=Path)
    mqa.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Optional JSON report path",
    )
    mqa.add_argument(
        "--contact-sheet",
        type=Path,
        default=None,
        help="Optional JPG contact sheet path (default: beside --out or <mp4>.contact_sheet.jpg)",
    )
    mqa.add_argument(
        "--expected-duration",
        type=float,
        default=None,
        help="Optional expected duration sec for soft drift check",
    )

    caps = sub.add_parser(
        "captions-asr",
        help="[opt-in] Whisper word captions labeled asr_estimated (needs [whisper])",
    )
    caps.add_argument("media", type=Path, help="mp4 or audio")
    caps.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "captions_asr")
    caps.add_argument("--language", type=str, default=None)
    caps.add_argument("--model", type=str, default="base")

    calign = sub.add_parser(
        "captions-align",
        help="[opt-in] Align Edge word JSON vs Whisper ASR → audio_verified when drift OK",
    )
    calign.add_argument("media", type=Path, help="scene audio/mp4 for ASR")
    calign.add_argument(
        "--edge-words",
        type=Path,
        required=True,
        help="JSON list of {text,offset_sec,duration_sec} or {words:[...]}",
    )
    calign.add_argument("--out", type=Path, default=PACKAGE_ROOT / "out" / "captions_align")
    calign.add_argument("--language", type=str, default=None)
    calign.add_argument("--model", type=str, default="base")
    calign.add_argument("--max-drift", type=float, default=0.08)
    calign.add_argument("--min-match-ratio", type=float, default=0.70)

    vb = sub.add_parser(
        "verify-bundle",
        help="Offline SHA256SUMS verify of a ship folder (no network)",
    )
    vb.add_argument("folder", type=Path)

    bgm = sub.add_parser(
        "bgm",
        help="Local BGM inventory under assets/music (soft; no auto-vibe)",
    )
    bgm.add_argument(
        "--dir",
        type=Path,
        default=PACKAGE_ROOT / "assets" / "music",
    )
    bgm.add_argument(
        "--out",
        type=Path,
        default=PACKAGE_ROOT / "out" / "bgm_inventory.json",
    )
    bgm.add_argument(
        "--ensure-cc0",
        action="store_true",
        help="Write procedural CC0 soft bed + license sidecar if missing",
    )

    doc = sub.add_parser("doctor", help="Show toolchain + paths")
    doc.add_argument(
        "--fix-hints",
        action="store_true",
        help="Include concrete fix commands (no autofix)",
    )
    cons = sub.add_parser(
        "console",
        help="Local ops console (browser) — studio / inbox / library / ship",
    )
    cons.add_argument("--host", default="127.0.0.1")
    cons.add_argument("--port", type=int, default=8765)
    cons.add_argument("--no-open", action="store_true", help="Do not open browser")
    serve = sub.add_parser(
        "serve",
        help="Alias of console — local WebUI + HTTP API (localhost)",
    )
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--no-open", action="store_true", help="Do not open browser")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cmd == "templates":
        from content_engine.templates_local import copy_template_to_inbox, list_templates

        if args.to_inbox:
            result = copy_template_to_inbox(args.to_inbox)
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        print(json.dumps(list_templates(), indent=2))
        return 0

    if args.cmd == "assets":
        from content_engine.assets_inventory import inventory_assets

        report = inventory_assets(args.dir, write_json=args.out)
        print(json.dumps(report, indent=2))
        return 0 if not report.get("warn_empty") else 0

    if args.cmd == "media-qa":
        from content_engine.media_qa import run_media_qa

        if not args.mp4.is_file():
            print(f"mp4 missing: {args.mp4}", file=sys.stderr)
            return 2
        sheet = args.contact_sheet
        if sheet is None:
            if args.out:
                sheet = args.out.with_suffix(".contact_sheet.jpg")
            else:
                sheet = args.mp4.with_suffix(".contact_sheet.jpg")
        report = run_media_qa(
            args.mp4,
            expected_duration_sec=args.expected_duration,
            contact_sheet_path=sheet,
        )
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            report["written"] = str(args.out)
        print(json.dumps(report, indent=2))
        return 0 if report.get("ok") else 1

    if args.cmd == "captions-asr":
        from content_engine.caption_whisper import write_whisper_captions

        if not args.media.is_file():
            print(f"media missing: {args.media}", file=sys.stderr)
            return 2
        result = write_whisper_captions(
            args.media,
            args.out,
            language=args.language,
            model_size=args.model,
        )
        print(json.dumps(result, indent=2))
        print(
            "captions-asr: timing_kind=asr_estimated (opt-in Whisper) — not Edge/CapCut",
            file=sys.stderr,
        )
        return 0 if result.get("ok") else 1

    if args.cmd == "captions-align":
        from content_engine.caption_align import verify_edge_words_against_audio

        if not args.media.is_file():
            print(f"media missing: {args.media}", file=sys.stderr)
            return 2
        if not args.edge_words.is_file():
            print(f"edge-words missing: {args.edge_words}", file=sys.stderr)
            return 2
        raw = json.loads(args.edge_words.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            edge = list(raw.get("words") or [])
        elif isinstance(raw, list):
            edge = raw
        else:
            print("edge-words JSON must be list or {words:[...]}", file=sys.stderr)
            return 2
        result = verify_edge_words_against_audio(
            edge,
            args.media,
            language=args.language,
            model_size=args.model,
            max_median_drift_sec=float(args.max_drift),
            min_match_ratio=float(args.min_match_ratio),
        )
        args.out.mkdir(parents=True, exist_ok=True)
        out_path = args.out / "captions.align.json"
        out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        result["written"] = str(out_path)
        print(json.dumps(result, indent=2))
        print(
            "captions-align: audio_verified only when Edge↔ASR drift OK — else unchanged",
            file=sys.stderr,
        )
        return 0 if result.get("ok") else 1

    if args.cmd == "verify-bundle":
        from content_engine.verify_bundle import verify_bundle

        report = verify_bundle(args.folder)
        print(json.dumps(report, indent=2))
        return 0 if report.get("ok") else 2

    if args.cmd == "bgm":
        from content_engine.bgm_inventory import inventory_bgm

        if args.ensure_cc0:
            from content_engine.bgm_cc0 import ensure_cc0_soft_bed

            ensured = ensure_cc0_soft_bed(args.dir)
            print(json.dumps(ensured, indent=2))
            if not ensured.get("ok"):
                return 1
        report = inventory_bgm(args.dir, write_json=args.out)
        print(json.dumps(report, indent=2))
        return 0

    if args.cmd == "doctor":
        from content_engine.caption_burn import find_font
        from content_engine.doctor_hints import doctor_with_hints
        from content_engine.policy import load_policy
        from content_engine.visuals_manim import manim_status
        from content_engine.visuals_pollinations import probe_pollinations_reachable
        from content_engine.voice import resolve_provider

        pol = load_policy(DEFAULT_POLICY)
        vis_prov = str((pol.get("visuals") or {}).get("provider") or "synthetic")
        try:
            import faster_whisper  # noqa: F401

            whisper_info = {"available": True, "package": "faster-whisper"}
        except ImportError:
            whisper_info = {
                "available": False,
                "hint": "pip install 'dup-content-engine[whisper]'",
            }
        from content_engine.publish_status import publish_status

        pubs = publish_status()
        info = {
            "version": __version__,
            "ffmpeg": ffmpeg_bin(),
            "font": str(find_font()) if find_font() else None,
            "tts_provider": resolve_provider(),
            "visuals_provider": vis_prov,
            "pollinations": probe_pollinations_reachable(),
            "manim": manim_status(),
            "whisper": whisper_info,
            "publish": {
                "tiktok_ready": pubs["tiktok"]["ready"],
                "youtube_ready": pubs["youtube"]["ready"],
                "instagram_ready": pubs["instagram"]["ready"],
                "credstore_tiktok": pubs["tiktok"]["credstore"],
            },
            "fixture": str(DEFAULT_FIXTURE),
            "policy": str(DEFAULT_POLICY),
            "brand": str(DEFAULT_BRAND),
            "assets": str(PACKAGE_ROOT / "assets"),
            "inbox": str(PACKAGE_ROOT / "inbox"),
            "caption_style_hint": "configs/brand.toml [captions].style = clean|boxed|bold",
            "mcp_note": (
                "dup-content-mcp is experimental (pip install '.[mcp]'); "
                "prefer HTTP via serve/console until API contract stabilizes"
            ),
            "note": "ALLOW ≠ growth; TikTok/YT/IG official APIs only — no cookie bots",
        }
        if args.fix_hints:
            info = doctor_with_hints(info)
        print(json.dumps(info, indent=2))
        return 0

    if args.cmd == "quickstart":
        from content_engine.gate_format import print_gate_honesty
        from content_engine.quickstart import run_quickstart

        offline = not bool(getattr(args, "online_tts", False))
        manifest = run_quickstart(
            topic=args.topic,
            out_dir=args.out,
            language=args.language,
            offline_tts=offline,
        )
        print(json.dumps(manifest, indent=2))
        from content_engine.models import GateResult

        gate = GateResult(
            ok=bool(manifest.get("ok")),
            allowed=bool(manifest.get("ok")),
            checks=(manifest.get("gate") or {}).get("checks") or [],
            detail=str((manifest.get("gate") or {}).get("detail") or ""),
        )
        # Prefer full gate dict from manifest when present
        gdict = manifest.get("gate") or {}
        if gdict:
            gate = GateResult(
                ok=bool(gdict.get("ok")),
                allowed=bool(gdict.get("allowed")),
                checks=list(gdict.get("checks") or []),
                detail=str(gdict.get("detail") or ""),
            )
        print_gate_honesty(gate)
        print(
            f"\nRESULT: {'ALLOW' if manifest.get('ok') else 'REFUSE'} "
            f"→ {manifest.get('output_mp4')} (see {manifest.get('readme')})",
            file=sys.stderr,
        )
        return 0 if manifest.get("ok") else 1

    if args.cmd == "demo":
        from content_engine.gate_format import print_gate_honesty

        report = run_pipeline(
            DEFAULT_FIXTURE,
            work_dir=PACKAGE_ROOT / "workspace",
            out_dir=args.out,
            allow_network_tts=not args.offline_tts,
            keep_workspace=args.keep_workspace,
        )
        print(json.dumps(report.to_dict(), indent=2))
        print_gate_honesty(report.gate)
        print(
            f"\nRESULT: {'ALLOW' if report.ok else 'REFUSE'} → {report.output_mp4}",
            file=sys.stderr,
        )
        return 0 if report.ok else 1

    if args.cmd == "run":
        from content_engine.gate_format import print_gate_honesty

        script_path = args.script
        if args.rewrite_if_score_below is not None:
            from content_engine.rewrite_loop import rewrite_until_score

            rewritten = args.out / "_rewrite" / "script.json"
            meta = rewrite_until_score(
                args.script,
                threshold=int(args.rewrite_if_score_below),
                out_path=rewritten,
                max_iters=int(args.rewrite_max),
            )
            print(json.dumps({"rewrite": meta}, indent=2))
            script_path = Path(meta["script"])
        report = run_pipeline(
            script_path,
            work_dir=PACKAGE_ROOT / "workspace",
            out_dir=args.out,
            policy_path=args.policy,
            brand_path=args.brand,
            allow_network_tts=not args.offline_tts,
            keep_workspace=args.keep_workspace,
            align_captions=bool(args.align_captions),
            align_model_size=str(args.align_model),
        )
        print(json.dumps(report.to_dict(), indent=2))
        print_gate_honesty(report.gate)
        return 0 if report.ok else 1

    if args.cmd == "gate":
        from content_engine.gate import evaluate_gate
        from content_engine.gate_format import print_gate_honesty
        from content_engine.policy import load_policy

        script = load_script(args.script)
        gate = evaluate_gate(args.mp4, script, load_policy(args.policy))
        print(json.dumps(gate.to_dict(), indent=2))
        print_gate_honesty(gate)
        return 0 if gate.allowed else 1

    if args.cmd == "plan":
        from content_engine.plan import run_plan

        offline = not bool(getattr(args, "online_tts", False))
        summary = run_plan(
            args.topics,
            horizon=args.horizon,
            out_dir=args.out,
            variants=args.variants,
            limit=args.limit,
            scripts_only=args.scripts_only,
            offline_tts=offline,
            language=args.language,
            no_finish=args.no_finish,
            start=args.start,
            per_day=args.per_day,
            gap_hours=args.gap_hours,
            schedule=args.schedule,
            platforms=args.platforms,
            platform_gap_hours=args.platform_gap_hours,
        )
        print(json.dumps(summary, indent=2))
        if args.horizon == "calendar":
            return 0 if summary.get("ok") else 1
        return 0 if summary.get("allow_count", 0) > 0 or args.scripts_only or summary.get("ok") else 1

    if args.cmd == "export":
        copied = export_ready(args.mp4, args.pack, args.dest)
        print(json.dumps(copied, indent=2))
        return 0

    if args.cmd == "teaser":
        print(
            "deprecated: use `clip --mode teaser <README.md>` (teaser still works)",
            file=sys.stderr,
        )
        from content_engine.readme_teaser import readme_to_script, teaser_meta, write_script

        if not args.readme.is_file():
            print(f"README not found: {args.readme}", file=sys.stderr)
            return 2
        script = readme_to_script(
            args.readme, target_sec=args.target_sec, project_name=args.name
        )
        args.out.mkdir(parents=True, exist_ok=True)
        script_path = args.out / "teaser_script.json"
        write_script(script, script_path)
        print(json.dumps({"script": str(script_path), "meta": teaser_meta(script, args.target_sec)}, indent=2))
        if args.script_only:
            return 0
        report = run_pipeline(
            script_path,
            work_dir=PACKAGE_ROOT / "workspace",
            out_dir=args.out,
            policy_path=args.policy,
            allow_network_tts=not args.offline_tts,
            keep_workspace=args.keep_workspace,
        )
        print(json.dumps(report.to_dict(), indent=2))
        print(
            f"\nRESULT: {'ALLOW' if report.ok else 'REFUSE'} → {report.output_mp4}",
            file=sys.stderr,
        )
        if report.ok and args.export and report.output_mp4:
            copied = export_ready(
                Path(report.output_mp4),
                Path(report.pack_path) if report.pack_path else None,
                args.out / "export",
                script_path=script_path,
            )
            print(json.dumps({"export": copied}, indent=2))
        return 0 if report.ok else 1

    if args.cmd == "write-script":
        from content_engine.script_writer import write_topic_script

        script, source = write_topic_script(
            args.topic,
            args.out,
            language=args.language,
            prefer_llm=not args.offline,
        )
        print(json.dumps({"source": source, "script": str(args.out), "title": script.title}, indent=2))
        if not args.run:
            return 0
        report = run_pipeline(
            args.out,
            work_dir=PACKAGE_ROOT / "workspace",
            out_dir=args.out.parent / "runs",
            allow_network_tts=not args.offline_tts,
        )
        print(json.dumps(report.to_dict(), indent=2))
        return 0 if report.ok else 1

    if args.cmd == "score":
        from content_engine.hook_score import score_script

        script = load_script(args.script)
        result = score_script(script)
        print("score: heuristic (uncalibrated) — not a publish decision", file=sys.stderr)
        print(json.dumps(result, indent=2))
        return 0

    if args.cmd == "hook-packs":
        from content_engine.hook_packs import apply_to_script, catalog, render_pack
        from content_engine.script_writer import offline_topic_script

        if args.list or not args.topic:
            print(json.dumps(catalog(language=args.language), indent=2, ensure_ascii=False))
            return 0
        if args.apply:
            script = offline_topic_script(args.topic, language=args.language)
            result = apply_to_script(script, pack_id=args.pack, language=args.language)
        else:
            result = render_pack(topic=args.topic, pack_id=args.pack, language=args.language)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get("ok") else 1

    if args.cmd == "batch":
        print(
            "deprecated: prefer `plan --horizon week` (batch still works)",
            file=sys.stderr,
        )
        from content_engine.batch import run_batch

        variants = [v.strip() for v in args.variants.split(",") if v.strip()]
        summary = run_batch(
            args.topics,
            out_dir=args.out,
            variants=variants,
            limit=args.limit,
            offline_tts=not args.online_tts,
            offline_scripts=True,
            scripts_only=args.scripts_only,
        )
        print(json.dumps(summary, indent=2))
        return 0 if summary.get("allow_count", 0) > 0 or args.scripts_only else 1

    if args.cmd == "preview":
        from content_engine.preview import build_preview_html

        result = build_preview_html(args.out)
        print(json.dumps(result, indent=2))
        if args.open and result.get("uri"):
            print(result["uri"], file=sys.stderr)
        return 0 if result.get("ok") else 1

    if args.cmd == "youtube":
        from content_engine.youtube_publish import youtube_upload

        pack = json.loads(args.pack.read_text(encoding="utf-8")) if args.pack.is_file() else {}
        title = args.title or pack.get("title") or args.mp4.stem
        result = youtube_upload(
            args.mp4,
            title=title,
            description=args.description or "Published via DUP Content Engine (official API).",
            tags=pack.get("tags") if isinstance(pack.get("tags"), list) else ["dup-labs"],
            client_secrets=args.client_secrets,
            token_path=args.token,
            privacy=args.privacy,
            dry_run=args.dry_run,
            pack_path=args.pack,
            audit_path=PACKAGE_ROOT / "audit.jsonl",
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "instagram":
        from content_engine.instagram_publish import instagram_reels_publish

        pack = json.loads(args.pack.read_text(encoding="utf-8")) if args.pack.is_file() else {}
        caption = args.caption or pack.get("title") or ""
        result = instagram_reels_publish(
            args.mp4,
            caption=str(caption),
            pack_path=args.pack,
            video_url=args.video_url,
            dry_run=args.dry_run,
            audit_path=PACKAGE_ROOT / "audit.jsonl",
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "tiktok":
        from content_engine.tiktok_publish import tiktok_publish

        result = tiktok_publish(
            args.mp4,
            pack_path=args.pack,
            mode=args.mode,
            dry_run=args.dry_run,
            caption=args.caption,
            audit_path=PACKAGE_ROOT / "audit.jsonl",
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "publish":
        if args.publish_cmd == "status":
            from content_engine.publish_status import publish_status

            print(
                json.dumps(
                    publish_status(probe_tiktok=bool(getattr(args, "probe", False))),
                    indent=2,
                )
            )
            return 0
        if args.publish_cmd == "probe":
            from content_engine.tiktok_probe import probe_tiktok

            result = probe_tiktok()
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        if args.publish_cmd == "fetch":
            from content_engine.publish_evidence import read_last_publish, sync_status_into_last
            from content_engine.tiktok_status import fetch_publish_status

            pid = (args.publish_id or "").strip()
            if not pid:
                last = read_last_publish()
                pid = str(last.get("publish_id") or "")
            if not pid:
                print(json.dumps({"ok": False, "error": "publish_id missing"}, indent=2))
                return 2
            result = fetch_publish_status(pid)
            if result.get("ok"):
                result["evidence"] = sync_status_into_last(result)
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        if args.publish_cmd == "last":
            from content_engine.publish_evidence import read_last_publish

            print(json.dumps(read_last_publish(), indent=2))
            return 0
        if args.publish_cmd == "restore-live":
            from content_engine.publish_evidence import restore_last_live_from_history

            result = restore_last_live_from_history()
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        if args.publish_cmd == "preflight":
            from content_engine.publish_preflight import publish_preflight

            result = publish_preflight(live=True, probe=True)
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        if args.publish_cmd == "next":
            from content_engine.publish_preflight import publish_next

            result = publish_next()
            print(json.dumps(result, indent=2))
            return 0
        if args.publish_cmd == "inbox":
            from content_engine.publish_inbox import publish_latest_inbox

            live = bool(getattr(args, "live", False))
            result = publish_latest_inbox(
                dry_run=not live,
                caption=args.caption or "",
                skip_preflight=bool(getattr(args, "skip_preflight", False)),
            )
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        if args.publish_cmd == "tiktok":
            from content_engine.tiktok_publish import tiktok_publish

            result = tiktok_publish(
                args.mp4,
                pack_path=args.pack,
                mode=args.mode,
                dry_run=args.dry_run,
                caption=args.caption,
                audit_path=PACKAGE_ROOT / "audit.jsonl",
            )
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        print("unknown publish subcommand", file=sys.stderr)
        return 2

    if args.cmd == "tiktok-status":
        from content_engine.tiktok_status import fetch_publish_status

        result = fetch_publish_status(args.publish_id)
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "analytics":
        from content_engine.analytics import summarize_analytics

        result = summarize_analytics(args.path, out_path=args.out)
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "clip":
        mode = getattr(args, "mode", "excerpt") or "excerpt"
        if mode == "teaser":
            from content_engine.gate_format import print_gate_honesty
            from content_engine.readme_teaser import readme_to_script, teaser_meta, write_script

            readme = args.source
            if readme is None or not readme.is_file():
                print("teaser mode needs README path as source", file=sys.stderr)
                return 2
            out = args.out or (PACKAGE_ROOT / "out" / "teaser")
            script = readme_to_script(
                readme, target_sec=args.target_sec, project_name=args.name
            )
            out.mkdir(parents=True, exist_ok=True)
            script_path = out / "teaser_script.json"
            write_script(script, script_path)
            print(
                json.dumps(
                    {
                        "script": str(script_path),
                        "meta": teaser_meta(script, args.target_sec),
                    },
                    indent=2,
                )
            )
            if args.script_only:
                return 0
            report = run_pipeline(
                script_path,
                work_dir=PACKAGE_ROOT / "workspace",
                out_dir=out,
                policy_path=args.policy,
                allow_network_tts=not args.offline_tts,
                keep_workspace=args.keep_workspace,
            )
            print(json.dumps(report.to_dict(), indent=2))
            print_gate_honesty(report.gate)
            if report.ok and args.export and report.output_mp4:
                copied = export_ready(
                    Path(report.output_mp4),
                    Path(report.pack_path) if report.pack_path else None,
                    out / "export",
                    script_path=script_path,
                )
                print(json.dumps({"export": copied}, indent=2))
            return 0 if report.ok else 1

        from content_engine.clipper import clip_longform

        if args.source is None or not args.source.is_file():
            print(f"source missing: {args.source}", file=sys.stderr)
            return 2
        out = args.out or (PACKAGE_ROOT / "out" / "clips")
        result = clip_longform(
            args.source,
            out,
            window_sec=args.window_sec,
            top_k=args.top_k,
            prefer_whisper=not args.no_whisper,
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("candidates") else 1

    if args.cmd == "avatar":
        print(
            "experimental: avatar has no vendor SLA — not part of core demo path",
            file=sys.stderr,
        )
        from content_engine.avatar import avatar_render

        text = args.text or ""
        if args.script and args.script.is_file():
            script = load_script(args.script)
            text = " ".join(s.text for s in script.scenes)
        if not text.strip() and not args.dry_run:
            print("Provide --text or --script", file=sys.stderr)
            return 2
        result = avatar_render(
            text or "dry-run placeholder",
            out_dir=args.out,
            dry_run=args.dry_run,
            provider=args.provider,
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "character-preview":
        from content_engine.character_kit import (
            build_cast_reel,
            build_cast_sheet,
            export_cast_plates,
            preview_plate,
            preview_talking_clip,
        )

        if args.reel:
            result = build_cast_reel(
                out_dir=(args.out / "cast") if args.out else None,
                language=args.language,
                width=args.width,
                height=args.height,
                allow_network_tts=bool(args.online_tts),
            )
        elif args.talk:
            line = args.text or "Ты слышишь? Кажется, рядом кто-то есть."
            result = preview_talking_clip(
                text=line,
                style=args.style,
                speaker=args.speaker,
                emotion=args.emotion,
                width=args.width,
                height=args.height,
                layout=args.layout,
                language=args.language,
                out_dir=args.out,
                allow_network_tts=bool(args.online_tts),
                with_audio=not bool(args.no_audio),
            )
        elif args.cast:
            result = export_cast_plates(
                out_dir=args.out / "cast" if args.out else None,
                width=args.width,
                height=args.height,
            )
            sheet = build_cast_sheet(
                plates=result.get("plates"),
                out_dir=Path(result["dir"]) if result.get("dir") else None,
                language=args.language,
            )
            result = {**result, "sheet": sheet}
        else:
            result = preview_plate(
                style=args.style,
                speaker=args.speaker,
                emotion=args.emotion,
                width=args.width,
                height=args.height,
                out_dir=args.out,
                layout=args.layout,
            )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get("ok") else 1

    if args.cmd == "calendar":
        print(
            "deprecated: prefer `plan --horizon calendar` (calendar still works)",
            file=sys.stderr,
        )
        from content_engine.calendar import build_calendar, build_multi_schedule

        if args.schedule:
            result = build_multi_schedule(
                args.topics,
                out_dir=args.out,
                start_date=args.start,
                per_day=args.per_day,
                gap_hours=args.gap_hours,
                platform_gap_hours=args.platform_gap_hours,
                platforms=args.platforms,
            )
        else:
            result = build_calendar(
                args.topics,
                out_dir=args.out,
                start_date=args.start,
                per_day=args.per_day,
                gap_hours=args.gap_hours,
            )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get("ok") else 1

    if args.cmd == "aspects":
        from content_engine.aspect import export_aspects

        if not args.mp4.is_file():
            print(f"mp4 missing: {args.mp4}", file=sys.stderr)
            return 2
        out = args.out or (args.mp4.parent / "aspects")
        aspects = [a.strip() for a in args.list.split(",") if a.strip()]
        result = export_aspects(args.mp4, out, aspects=aspects)
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "thumb":
        from content_engine.brand import load_brand
        from content_engine.thumbnail import make_thumbnail

        if not args.mp4.is_file():
            print(f"mp4 missing: {args.mp4}", file=sys.stderr)
            return 2
        out = args.out or args.mp4.with_suffix(".thumb.jpg")
        path = make_thumbnail(
            args.mp4,
            out,
            title=args.title or args.mp4.stem,
            brand=load_brand(DEFAULT_BRAND),
        )
        print(json.dumps({"ok": True, "thumbnail": str(path)}, indent=2))
        return 0

    if args.cmd in {"series", "day"}:
        print(
            f"deprecated: prefer `plan --horizon {'day' if args.cmd == 'day' else 'series'}` "
            f"({args.cmd} still works)",
            file=sys.stderr,
        )
        from content_engine.series import run_series

        limit = 1 if args.cmd == "day" else args.limit
        variants = [v.strip() for v in args.variants.split(",") if v.strip()]
        summary = run_series(
            args.topics,
            out_dir=args.out,
            limit=limit,
            variants=variants,
            pick="best" if args.cmd == "day" else getattr(args, "pick", "best"),
            offline_tts=bool(getattr(args, "offline_tts", False)),
            scripts_only=args.scripts_only,
            language=getattr(args, "language", "en"),
            finish=not getattr(args, "no_finish", False),
        )
        print(json.dumps(summary, indent=2))
        return 0 if summary.get("allow_count", 0) > 0 or args.scripts_only else 1

    if args.cmd == "ab-report":
        from content_engine.ab_report import report_from_series_json

        if not args.series_json.is_file():
            print(f"missing: {args.series_json}", file=sys.stderr)
            return 2
        result = report_from_series_json(args.series_json)
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "jobs":
        from content_engine.journal import read_jobs

        rows = read_jobs(limit=args.limit)
        print(json.dumps({"count": len(rows), "jobs": rows}, indent=2))
        return 0

    if args.cmd == "copy":
        from content_engine.brand import load_brand
        from content_engine.copydesk import copy_from_paths

        result = copy_from_paths(
            script_path=args.script,
            pack_path=args.pack,
            brand=load_brand(args.brand),
            out_path=args.out,
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "bundle":
        from content_engine.brand import load_brand
        from content_engine.bundle import build_bundle
        from content_engine.copydesk import copy_from_paths

        if not args.mp4.is_file():
            print(f"mp4 missing: {args.mp4}", file=sys.stderr)
            return 2
        copy_json = None
        if args.with_copy:
            copy_out = args.out / "_copy_tmp" / "COPY.json"
            c = copy_from_paths(
                script_path=args.script,
                pack_path=args.pack,
                brand=load_brand(DEFAULT_BRAND),
                out_path=copy_out,
            )
            if c.get("ok"):
                copy_json = copy_out
        result = build_bundle(
            args.mp4,
            pack_path=args.pack,
            out_dir=args.out,
            srt=args.srt,
            thumb=args.thumb,
            script_path=args.script,
            copy_json=copy_json,
            zip_it=not args.no_zip,
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "icon":
        from content_engine.brand import load_brand
        from content_engine.icon import make_icon

        result = make_icon(
            args.out,
            brand=load_brand(args.brand),
            size=args.size,
            solid=args.solid,
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "normalize":
        from content_engine.loudnorm import normalize_mp4

        if not args.mp4.is_file():
            print(f"mp4 missing: {args.mp4}", file=sys.stderr)
            return 2
        result = normalize_mp4(args.mp4, out=args.out, integrated_lufs=args.lufs)
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "styles":
        from content_engine.caption_styles import STYLES, list_styles

        if args.json:
            print(json.dumps({"styles": list_styles(), "detail": STYLES}, indent=2))
        else:
            print("\n".join(list_styles()))
        return 0

    if args.cmd == "looks":
        from content_engine.montage import apply_grade_preset, list_grade_presets

        if args.apply:
            src = Path(args.apply)
            if not src.is_file():
                print(json.dumps({"ok": False, "error": f"mp4 missing: {src}"}, indent=2))
                return 1
            dest = args.out or (
                PACKAGE_ROOT / "out" / "looks" / f"{src.stem}_{args.preset}.mp4"
            )
            dest.parent.mkdir(parents=True, exist_ok=True)
            result = apply_grade_preset(src, dest, preset=str(args.preset))
            print(json.dumps(result, indent=2))
            return 0 if result.get("ok") else 1
        report = list_grade_presets()
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            for kid, meta in (report.get("presets") or {}).items():
                print(f"{kid}\t{(meta or {}).get('label') or kid}")
            print(report.get("honesty") or "")
        return 0

    if args.cmd == "status":
        from content_engine.status_digest import build_status

        print(json.dumps(build_status(), indent=2))
        return 0

    if args.cmd == "chapters":
        from content_engine.chapters import build_chapters

        script = None
        if args.script and args.script.is_file():
            script = load_script(args.script)
        result = build_chapters(script, srt_path=args.srt, out_path=args.out)
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "inbox":
        from content_engine.inbox import process_inbox

        result = process_inbox(
            args.dir,
            out_dir=args.out,
            offline_tts=bool(args.offline_tts),
            limit=args.limit,
            dry_run=args.dry_run,
            finish=not args.no_finish,
        )
        print(json.dumps(result, indent=2))
        if args.dry_run:
            return 0
        return 0 if result.get("processed", 0) == 0 or result.get("allow_count", 0) > 0 else 1

    if args.cmd == "ready":
        from content_engine.ready_check import check_ready

        result = check_ready(mp4=args.mp4, pack_path=args.pack, out_dir=args.out)
        print(json.dumps(result, indent=2))
        return 0 if result.get("ready") else 1

    if args.cmd == "finish":
        from content_engine.finish_kit import finish_allow_run

        if not args.mp4.is_file():
            print(f"mp4 missing: {args.mp4}", file=sys.stderr)
            return 2
        result = finish_allow_run(
            args.mp4,
            args.pack,
            script_path=args.script,
            ship_dir=args.out,
            loudnorm=args.loudnorm,
        )
        print(json.dumps(result, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "tiktok-refresh":
        from content_engine.tiktok_auth import refresh_access_token

        result = refresh_access_token(persist=True)
        # Never print raw tokens
        if result.get("ok"):
            safe = {
                "ok": True,
                "access_token_len": result.get("access_token_len"),
                "access_token_last4": result.get("access_token_last4"),
                "expires_in": result.get("expires_in"),
                "refresh_rotated": result.get("refresh_rotated"),
                "persisted": result.get("persisted"),
                "note": result.get("note"),
            }
        else:
            safe = result
        print(json.dumps(safe, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "ideas":
        from content_engine.trends import suggest_ideas

        result = suggest_ideas(
            language=args.language,
            geo=args.geo,
            limit=args.limit,
            online=not args.offline,
            niche=args.niche,
            out_path=args.out,
        )
        print(json.dumps(result, indent=2))
        if not result.get("ok"):
            return 1
        if args.run_day:
            from content_engine.series import run_series

            topics = Path(result["topics_file"])
            summary = run_series(
                topics,
                out_dir=PACKAGE_ROOT / "out" / "series",
                limit=1,
                variants=["A", "B"],
                pick="best",
                offline_tts=False,
                scripts_only=False,
                language=args.language,
                finish=True,
            )
            print(json.dumps({"day": summary}, indent=2))
            return 0 if summary.get("allow_count", 0) > 0 else 1
        return 0

    if args.cmd in {"console", "serve"}:
        from content_engine.ops_server import serve

        serve(host=args.host, port=args.port, open_browser=not args.no_open)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())

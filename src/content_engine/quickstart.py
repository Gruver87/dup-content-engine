"""One-command path to first openable mp4 + honest README."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from content_engine.gate_format import format_gate_lines
from content_engine.pipeline import PACKAGE_ROOT, run_pipeline
from content_engine.script_writer import write_topic_script


def run_quickstart(
    *,
    topic: str | None = None,
    out_dir: Path | None = None,
    language: str = "en",
    offline_tts: bool = True,
) -> dict[str, Any]:
    """Topic or fixture → out/quickstart with mp4, pack/report, README.txt."""
    out = out_dir or (PACKAGE_ROOT / "out" / "quickstart")
    out.mkdir(parents=True, exist_ok=True)

    script_path: Path
    source: str
    if topic and topic.strip():
        script_path = out / "script.json"
        _script, source = write_topic_script(
            topic.strip(),
            script_path,
            language=language,
            prefer_llm=False,
        )
    else:
        from content_engine.pipeline import DEFAULT_FIXTURE

        script_path = DEFAULT_FIXTURE
        source = "fixture"

    report = run_pipeline(
        script_path,
        work_dir=PACKAGE_ROOT / "workspace" / "quickstart",
        out_dir=out,
        allow_network_tts=not offline_tts,
        keep_workspace=False,
    )

    readme = out / "README.txt"
    lines = [
        "DUP Content Engine — quickstart",
        "================================",
        f"source: {source}",
        f"run_id: {report.run_id}",
        f"result: {'ALLOW' if report.ok else 'REFUSE'}",
        f"mp4: {report.output_mp4 or '(none)'}",
        f"pack: {report.pack_path or '(none — refused or missing)'}",
        "",
        "Gate is STRUCTURAL ONLY — not virality, taste, or growth.",
        "",
        *format_gate_lines(report.gate),
        "",
        "What next:",
        "  1) Open the mp4 locally.",
        "  2) If REFUSE — fix the failed check= lines above, then:",
        "       python -m content_engine run <script.json> --out out/runs --offline-tts",
        "  3) Manual ship (no auto-post):",
        "       python -m content_engine finish <mp4> --pack <verified_pack_*.json>",
        "  4) Ops UI: python -m content_engine console   (alias: serve)",
        "",
        "Docs: docs/START_HERE.md · docs/HONESTY.md",
        "",
    ]
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {
        "schema": "dup.content_quickstart.v1",
        "ok": report.ok,
        "source": source,
        "topic": topic,
        "language": language,
        "offline_tts": offline_tts,
        "run_id": report.run_id,
        "output_mp4": report.output_mp4,
        "pack_path": report.pack_path,
        "readme": str(readme),
        "gate": report.gate.to_dict(),
        "notes": list(report.notes),
        "next": [
            "Open mp4",
            "finish → ship zip for manual upload",
            "console / serve for ops UI",
        ],
    }
    man_path = out / "manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

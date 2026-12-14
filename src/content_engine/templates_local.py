"""Local script fixtures as honest templates — not CapCut cloud packs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from content_engine.pipeline import PACKAGE_ROOT

FIXTURES = PACKAGE_ROOT / "fixtures"


def list_templates() -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    if FIXTURES.is_dir():
        for p in sorted(FIXTURES.glob("*.json")):
            if p.name.startswith("analytics"):
                continue
            title = p.stem
            language = None
            scenes = None
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                title = str(data.get("title") or title)
                language = data.get("language")
                sc = data.get("scenes")
                scenes = len(sc) if isinstance(sc, list) else None
            except (OSError, json.JSONDecodeError):
                pass
            items.append(
                {
                    "id": p.stem,
                    "path": str(p),
                    "rel": f"fixtures/{p.name}",
                    "title": title,
                    "language": language,
                    "scenes": scenes,
                }
            )
    return {
        "schema": "dup.content_templates_local.v1",
        "ok": True,
        "count": len(items),
        "items": items,
        "honesty": (
            "Local JSON fixtures only — not CapCut templates, not cloud beauty packs, "
            "not stock zoo. Use: python -m content_engine run fixtures/<name>.json"
        ),
        "refuse": [
            "CapCut cloud template download / marketplace sync",
            "Donor CapCut project import as growth claim",
            "Stock beauty pack zoo as default path",
        ],
        "next": (
            "python -m content_engine run fixtures/demo_script.json --offline-tts"
            if items
            else "add fixtures/*.json"
        ),
    }


def copy_template_to_inbox(template_id: str) -> dict[str, Any]:
    """Drop a fixture into inbox/ for queue processing."""
    from content_engine.inbox import DEFAULT_INBOX

    stem = Path(template_id).stem
    src = FIXTURES / f"{stem}.json"
    if not src.is_file():
        return {"ok": False, "error": f"template missing: {stem}"}
    DEFAULT_INBOX.mkdir(parents=True, exist_ok=True)
    dest = DEFAULT_INBOX / src.name
    dest.write_bytes(src.read_bytes())
    return {
        "ok": True,
        "copied": str(dest),
        "rel": f"inbox/{dest.name}",
        "note": "Queued local fixture — run: python -m content_engine inbox",
    }

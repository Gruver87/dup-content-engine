"""Optional score → rewrite → score (explicit flag only; not auto publish)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from content_engine.batch import apply_hook_variant
from content_engine.hook_score import score_script
from content_engine.models import Script
from content_engine.pipeline import load_script


def rewrite_until_score(
    script_path: Path,
    *,
    threshold: int,
    out_path: Path,
    max_iters: int = 2,
    topic_hint: str | None = None,
) -> dict[str, Any]:
    """Try hook variants A/B/C until score >= threshold or iters exhausted."""
    script = load_script(script_path)
    topic = topic_hint or script.title
    iterations: list[dict[str, Any]] = []
    best = script
    best_score = score_script(script)
    iterations.append({"iter": 0, "variant": "base", "score": best_score})

    if int(best_score.get("score") or 0) >= threshold:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(script.to_dict(), indent=2) + "\n", encoding="utf-8")
        return {
            "ok": True,
            "script": str(out_path),
            "iterations": iterations,
            "final_score": best_score,
            "rewrote": False,
        }

    for i, var in enumerate(["A", "B", "C"][: max(0, max_iters)], start=1):
        candidate: Script = apply_hook_variant(script, var, topic)
        scored = score_script(candidate)
        iterations.append({"iter": i, "variant": var, "score": scored})
        if int(scored.get("score") or 0) >= int(best_score.get("score") or 0):
            best = candidate
            best_score = scored
        if int(scored.get("score") or 0) >= threshold:
            break

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(best.to_dict(), indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "script": str(out_path),
        "iterations": iterations,
        "final_score": best_score,
        "rewrote": True,
        "note": "rewrite uses offline hook variants; score remains uncalibrated heuristic",
    }

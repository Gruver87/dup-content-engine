"""Unified plan entry — day / week / series / calendar horizons."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from content_engine.pipeline import PACKAGE_ROOT


def run_plan(
    topics: Path,
    *,
    horizon: str = "day",
    out_dir: Path | None = None,
    variants: str = "A,B",
    limit: int | None = None,
    scripts_only: bool = False,
    offline_tts: bool = True,
    language: str = "en",
    no_finish: bool = False,
    start: str | None = None,
    per_day: int = 1,
    gap_hours: float = 3.0,
    schedule: bool = False,
    platforms: str = "tiktok,youtube,instagram",
    platform_gap_hours: float = 1.0,
) -> dict[str, Any]:
    h = (horizon or "day").strip().lower()
    variant_list = [v.strip() for v in variants.split(",") if v.strip()]

    if h == "calendar":
        from content_engine.calendar import build_calendar, build_multi_schedule

        out = out_dir or (PACKAGE_ROOT / "out" / "calendar")
        if schedule:
            return build_multi_schedule(
                topics,
                out_dir=out,
                start_date=start,
                per_day=per_day,
                gap_hours=gap_hours,
                platform_gap_hours=platform_gap_hours,
                platforms=platforms,
            )
        return build_calendar(
            topics,
            out_dir=out,
            start_date=start,
            per_day=per_day,
            gap_hours=gap_hours,
        )

    if h == "week":
        from content_engine.batch import run_batch

        out = out_dir or (PACKAGE_ROOT / "out" / "batch")
        return run_batch(
            topics,
            out_dir=out,
            variants=variant_list,
            limit=limit if limit is not None else 7,
            offline_tts=offline_tts,
            offline_scripts=True,
            scripts_only=scripts_only,
        )

    # day | series
    from content_engine.series import run_series

    out = out_dir or (PACKAGE_ROOT / "out" / "series")
    series_limit = 1 if h == "day" else (limit if limit is not None else 3)
    return run_series(
        topics,
        out_dir=out,
        limit=series_limit,
        variants=variant_list,
        pick="best",
        scripts_only=scripts_only,
        offline_tts=offline_tts,
        language=language,
        finish=not no_finish,
    )

"""Optional Manim technical scenes — not a required dependency.

Explicit ``visual_type=manim`` without Manim installed → VisualGateRefuse (no silent swap).
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import textwrap
from pathlib import Path

from content_engine.visuals import AssetLicense
from content_engine.visuals_pollinations import VisualGateRefuse


def manim_status() -> dict:
    which = shutil.which("manim")
    spec = importlib.util.find_spec("manim")
    installed = bool(which or spec)
    return {
        "installed": installed,
        "which": which,
        "importable": bool(spec),
        "hint": None
        if installed
        else "pip install 'dup-content-engine[manim]'  # or: pip install manim",
    }


def _escape_manim_text(s: str) -> str:
    return (
        (s or "")
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", " ")
        .strip()[:180]
    )


def _write_scene_script(
    path: Path,
    *,
    title: str,
    subtitle: str,
    width: int,
    height: int,
    fps: int,
) -> None:
    t = _escape_manim_text(title)
    sub = _escape_manim_text(subtitle)
    path.write_text(
        textwrap.dedent(
            f'''\
            from manim import *  # noqa: F403

            config.pixel_width = {int(width)}
            config.pixel_height = {int(height)}
            config.frame_rate = {int(fps)}
            config.background_color = "#0b111d"


            class DupTechScene(Scene):
                def construct(self):
                    title = Text("{t}", font_size=42, color="#e8eef4")
                    title.shift(UP * 0.6)
                    line = Line(LEFT * 3, RIGHT * 3, color="#00e0c6")
                    sub = Text("{sub}", font_size=28, color="#8ea0b8")
                    sub.next_to(line, DOWN, buff=0.35)
                    self.play(FadeIn(title, shift=UP * 0.2), run_time=0.8)
                    self.play(Create(line), run_time=0.6)
                    self.play(FadeIn(sub), run_time=0.5)
                    self.wait(1.2)
            '''
        ),
        encoding="utf-8",
    )


def make_manim_clip(
    out_mp4: Path,
    *,
    title: str,
    subtitle: str,
    duration_sec: float,
    width: int,
    height: int,
    fps: int,
    work_dir: Path | None = None,
) -> tuple[Path, AssetLicense]:
    status = manim_status()
    if not status["installed"]:
        raise VisualGateRefuse(
            "GATE REFUSE: visual_type=manim but Manim is not installed. "
            f"{status['hint']}"
        )

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    root = work_dir or out_mp4.parent / "_manim_work"
    root.mkdir(parents=True, exist_ok=True)
    script = root / "dup_tech_scene.py"
    _write_scene_script(
        script,
        title=title or "Diagram",
        subtitle=subtitle or "dup-content-engine",
        width=width,
        height=height,
        fps=fps,
    )

    # -ql is fast CPU; we still scale/pad to policy size afterward if needed.
    quality = "-ql" if max(width, height) <= 1280 else "-qm"
    media_dir = root / "media"
    cmd: list[str]
    if status["which"]:
        cmd = [
            status["which"],
            "render",
            str(script),
            "DupTechScene",
            quality,
            "--media_dir",
            str(media_dir),
            "--fps",
            str(int(fps)),
        ]
    else:
        cmd = [
            "python",
            "-m",
            "manim",
            "render",
            str(script),
            "DupTechScene",
            quality,
            "--media_dir",
            str(media_dir),
            "--fps",
            str(int(fps)),
        ]

    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(root))
    if proc.returncode != 0:
        raise VisualGateRefuse(
            "GATE REFUSE: manim render failed: "
            + (proc.stderr or proc.stdout or "")[-1500:]
        )

    rendered = sorted(media_dir.rglob("*.mp4"))
    if not rendered:
        raise VisualGateRefuse("GATE REFUSE: manim produced no mp4")
    src = rendered[-1]

    # Fit to policy duration/size via ffmpeg (reuse visuals helper)
    from content_engine.visuals import _fit_clip

    _fit_clip(src, out_mp4, duration_sec=duration_sec, width=width, height=height)
    meta = root / "manim_meta.json"
    meta.write_text(
        json.dumps({"cmd": cmd, "src": str(src)}, indent=2) + "\n",
        encoding="utf-8",
    )
    lic = AssetLicense(
        provider="manim",
        query=title,
        license="generated-in-pipeline (Manim Community)",
        attribution="optional Manim scene — not 3Blue1Brown brand / not PASS",
        local_path=str(out_mp4),
    )
    return out_mp4, lic

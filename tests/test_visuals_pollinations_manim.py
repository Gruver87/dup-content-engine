"""Pollinations Ken Burns + Manim GATE REFUSE (mocked HTTP / no Manim install)."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest

from content_engine.visuals import make_scene_clip
from content_engine.visuals_manim import make_manim_clip, manim_status
from content_engine.visuals_pollinations import (
    VisualGateRefuse,
    deterministic_seed,
    ken_burns_zoompan_filter,
    make_pollinations_clip,
    pollinations_url,
)


def test_deterministic_seed_stable() -> None:
    a = deterministic_seed(scene_index=2, text="hello")
    b = deterministic_seed(scene_index=2, text="hello")
    c = deterministic_seed(scene_index=3, text="hello")
    assert a == b
    assert a != c


def test_pollinations_url_encodes_and_params() -> None:
    url = pollinations_url("neon server room", width=1080, height=1920, seed=42)
    assert url.startswith("https://image.pollinations.ai/prompt/")
    assert "neon%20server%20room" in url or "neon" in url
    assert "width=1080" in url
    assert "height=1920" in url
    assert "seed=42" in url
    assert "nologo=true" in url


def test_ken_burns_filter_contains_zoompan() -> None:
    vf = ken_burns_zoompan_filter(width=1080, height=1920, fps=30, duration_sec=3.0)
    assert "zoompan=" in vf
    assert "fps=30" in vf
    assert "1080x1920" in vf


def test_offline_pollinations_refuses() -> None:
    with pytest.raises(VisualGateRefuse, match="offline"):
        make_pollinations_clip(
            Path("out_unused.mp4"),
            visual_query="test",
            duration_sec=2.0,
            width=1080,
            height=1920,
            fps=30,
            allow_network=False,
        )


def test_pollinations_download_and_ken_burns(tmp_path: Path) -> None:
    fake_jpg = b"\xff\xd8\xff" + (b"\x00" * 12_000)
    out_mp4 = tmp_path / "scene.mp4"

    class _Resp:
        status_code = 200
        content = fake_jpg
        headers: dict = {}

    class _Client:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, url):
            return _Resp()

    captured: dict = {}

    def _fake_run_ffmpeg(args: list[str]):
        captured["args"] = list(args)
        # create empty mp4 so callers see a file
        Path(args[-1]).write_bytes(b"\x00" * 64)

    with mock.patch("content_engine.visuals_pollinations.httpx.Client", _Client), mock.patch(
        "content_engine.visuals_pollinations.run_ffmpeg", side_effect=_fake_run_ffmpeg
    ):
        path, lic = make_pollinations_clip(
            out_mp4,
            visual_query="cyan abstract",
            duration_sec=2.5,
            width=1080,
            height=1920,
            fps=30,
            scene_index=1,
            scene_text="cyan abstract",
            allow_network=True,
        )
    assert path == out_mp4
    assert lic.provider == "pollinations"
    assert out_mp4.is_file()
    joined = " ".join(captured["args"])
    assert "zoompan" in joined
    assert "libx264" in joined
    assert "veryfast" in joined


def test_pollinations_http_error_refuses(tmp_path: Path) -> None:
    class _Resp:
        status_code = 500
        content = b"err"
        headers: dict = {}

    class _Client:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, url):
            return _Resp()

    with mock.patch("content_engine.visuals_pollinations.httpx.Client", _Client), mock.patch(
        "content_engine.visuals_pollinations.time.sleep", return_value=None
    ):
        with pytest.raises(VisualGateRefuse, match="pollinations download failed"):
            make_pollinations_clip(
                tmp_path / "x.mp4",
                visual_query="fail",
                duration_sec=1.0,
                width=640,
                height=640,
                fps=30,
                allow_network=True,
            )


def test_make_scene_clip_explicit_pollinations_offline_raises(tmp_path: Path) -> None:
    with pytest.raises(VisualGateRefuse):
        make_scene_clip(
            tmp_path / "x.mp4",
            duration_sec=1.0,
            width=1080,
            height=1920,
            fps=30,
            visual_query="q",
            provider="pollinations",
            allow_network=False,
        )


def test_manim_status_shape() -> None:
    st = manim_status()
    assert "installed" in st
    assert "hint" in st


def test_manim_missing_gate_refuse(tmp_path: Path) -> None:
    with mock.patch(
        "content_engine.visuals_manim.manim_status",
        return_value={
            "installed": False,
            "which": None,
            "importable": False,
            "hint": "pip install 'dup-content-engine[manim]'",
        },
    ):
        with pytest.raises(VisualGateRefuse, match="GATE REFUSE"):
            make_manim_clip(
                tmp_path / "m.mp4",
                title="Schema",
                subtitle="test",
                duration_sec=2.0,
                width=1080,
                height=1920,
                fps=30,
            )


def test_make_scene_clip_manim_type_refuses_without_install(tmp_path: Path) -> None:
    with mock.patch(
        "content_engine.visuals_manim.manim_status",
        return_value={
            "installed": False,
            "which": None,
            "importable": False,
            "hint": "pip install manim",
        },
    ):
        with pytest.raises(VisualGateRefuse, match="manim"):
            make_scene_clip(
                tmp_path / "m.mp4",
                duration_sec=1.0,
                width=1080,
                height=1920,
                fps=30,
                visual_query="diagram",
                provider="auto",
                visual_type="manim",
                allow_network=True,
            )


def test_auto_falls_back_to_synthetic_when_pollinations_fails(tmp_path: Path) -> None:
    """auto must not raise — synthetic bed after Pollinations refuse."""
    out = tmp_path / "auto.mp4"

    def _boom(*a, **k):
        raise VisualGateRefuse("forced")

    with mock.patch(
        "content_engine.visuals_pollinations.make_pollinations_clip", side_effect=_boom
    ), mock.patch(
        "content_engine.visuals.pick_local_asset", return_value=None
    ), mock.patch(
        "content_engine.visuals.fetch_pexels_clip", return_value=None
    ), mock.patch(
        "content_engine.visuals.fetch_pixabay_clip", return_value=None
    ), mock.patch(
        "content_engine.visuals.run_ffmpeg",
        side_effect=lambda args: Path(args[-1]).write_bytes(b"\x00" * 32),
    ):
        path, lic = make_scene_clip(
            out,
            duration_sec=1.0,
            width=320,
            height=560,
            fps=30,
            visual_query="fallback",
            provider="auto",
            allow_network=True,
            use_character=False,
            assets_dir=tmp_path / "empty_assets",
        )
    assert path == out
    assert lic.provider == "synthetic"

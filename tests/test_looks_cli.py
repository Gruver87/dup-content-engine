"""Local looks / grade presets — not CapCut LUTs."""

from __future__ import annotations

from content_engine.montage import list_grade_presets


def test_list_grade_presets():
    report = list_grade_presets()
    assert report["ok"] is True
    assert "warm" in report["presets"]
    assert "cool" in report["presets"]
    assert "contrast" in report["presets"]
    assert "fade" in report["presets"]
    assert "cinematic" in report["presets"]
    assert "CapCut" in report["honesty"] or "LUT" in report["honesty"]


def test_templates_refuse_capcut_cloud():
    from content_engine.templates_local import list_templates

    report = list_templates()
    assert any("CapCut" in r for r in (report.get("refuse") or []))

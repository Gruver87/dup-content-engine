"""P0 audit follow-up: gate honesty, score calibrated flag, quickstart helpers."""

from __future__ import annotations

import json
from pathlib import Path

from content_engine.gate import evaluate_gate
from content_engine.gate_format import format_gate_lines
from content_engine.hook_score import score_script
from content_engine.models import GATE_SCOPE, Script
from content_engine.policy import load_policy
from content_engine.rewrite_loop import rewrite_until_score
from content_engine.script_writer import offline_topic_script

ROOT = Path(__file__).resolve().parents[1]


def test_gate_dict_has_scope():
    script = Script.from_dict(
        json.loads((ROOT / "fixtures" / "demo_script.json").read_text(encoding="utf-8"))
    )
    pol = load_policy(ROOT / "configs" / "policy.toml")
    gate = evaluate_gate(ROOT / "nope.mp4", script, pol)
    d = gate.to_dict()
    assert d["scope"] == GATE_SCOPE
    assert "virality" in d["not_a_verdict_on"]
    assert d["verdict"] == "REFUSE"
    lines = format_gate_lines(gate)
    assert any(x.startswith("gate.scope=") for x in lines)
    assert any(x.startswith("check=") for x in lines)


def test_score_calibrated_false():
    result = score_script(offline_topic_script("fail-closed checks"))
    assert result["heuristic"] is True
    assert result["calibrated"] is False
    assert "uncalibrated" in result["note"]


def test_rewrite_loop_writes_script(tmp_path: Path):
    base = tmp_path / "base.json"
    base.write_text(
        json.dumps(offline_topic_script("agents fail closed").to_dict(), indent=2),
        encoding="utf-8",
    )
    out = tmp_path / "out.json"
    meta = rewrite_until_score(base, threshold=101, out_path=out, max_iters=2)
    assert meta["ok"] is True
    assert out.is_file()
    assert meta["iterations"]

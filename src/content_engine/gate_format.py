"""Human-readable gate lines for CLI stdout (honesty-first)."""

from __future__ import annotations

from content_engine.models import GateResult


def format_gate_lines(gate: GateResult) -> list[str]:
    lines = [
        f"gate.scope={gate.scope}",
        f"gate.verdict={'ALLOW' if gate.allowed else 'REFUSE'}",
        "gate.note=structural checks only; not a virality/quality verdict",
        "gate.not_a_verdict_on=" + ",".join(gate.not_a_verdict_on),
    ]
    for c in gate.checks:
        status = "pass" if c.get("ok") else "fail"
        soft = "" if c.get("hard", True) else " soft"
        lines.append(
            f"check={c.get('name')} status={status}{soft} reason={c.get('detail')}"
        )
    return lines


def print_gate_honesty(gate: GateResult, *, file=None) -> None:
    import sys

    out = file or sys.stderr
    for line in format_gate_lines(gate):
        print(line, file=out)

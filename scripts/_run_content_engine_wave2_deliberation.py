#!/usr/bin/env python3
"""Real DeepSeek + Qwen4-Max (Token Plan): Content Engine wave 2."""
from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIEF = (ROOT / "docs/briefs/CONTENT_ENGINE_WAVE2_PROMPT.md").read_text(encoding="utf-8")
DATE = "2026-12-14"
OUT_DS = ROOT / f"docs/deliberation/deepseek_content_engine_wave2_{DATE}.md"
OUT_QW = ROOT / f"docs/deliberation/qwen_max_content_engine_wave2_{DATE}.md"

SYSTEM = (
    "Ты lead по fail-closed Shorts пайплайнам DUP Labs. "
    "Отвечай по-русски, конкретно. Без PASS/soak/виральности. "
    "Не предлагай клонировать MoneyPrinterTurbo WebUI/AI-video zoo."
)
USER = BRIEF + "\n\nВыдай 1)–4) как в брифе. Макс ~120 строк, actionable."


def _post(url: str, key: str, model: str, timeout: float = 420.0) -> tuple[str, str]:
    payload = {
        "model": model,
        "temperature": 0.35,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": USER},
        ],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    text = (body.get("choices") or [{}])[0].get("message", {}).get("content") or ""
    return text.strip(), f"Runner: {model} @ {url.split('://',1)[-1].split('/')[0]}"


def deepseek() -> tuple[str, str]:
    key = (os.environ.get("DUP_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if not key:
        return "", "FAIL: no DUP_LLM_API_KEY"
    base = (os.environ.get("DUP_LLM_BASE_URL") or "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("DUP_LLM_MODEL") or "deepseek-chat"
    try:
        return _post(f"{base}/chat/completions", key, model)
    except Exception as e:  # noqa: BLE001
        return "", f"FAIL DeepSeek: {type(e).__name__}: {e}"


def qwen_max() -> tuple[str, str]:
    # Prefer Token Plan (qwen4-max); DashScope classic often 401 on sk-sp-
    key = (
        os.environ.get("OPENAI_API_KEY")
        or os.environ.get("DASHSCOPE_API_KEY")
        or ""
    ).strip()
    base = (
        os.environ.get("OPENAI_BASE_URL")
        or "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ).rstrip("/")
    model = os.environ.get("DASHSCOPE_MODEL") or "qwen4-max"
    if not key:
        return "", "FAIL: no OPENAI_API_KEY / DASHSCOPE_API_KEY"
    try:
        return _post(f"{base}/chat/completions", key, model, timeout=480.0)
    except Exception as e:  # noqa: BLE001
        return "", f"FAIL Qwen: {type(e).__name__}: {e}"


def write_pack(path: Path, title: str, runner: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# {title}\n\nDate: {DATE}\n\n{runner}\n\n---\n\n{(body or '_(empty)_').strip()}\n",
        encoding="utf-8",
    )


def main() -> int:
    ds, ds_r = deepseek()
    write_pack(OUT_DS, "DeepSeek — Content Engine wave 2", ds_r, ds)
    print(ds_r, "chars", len(ds))
    qw, qw_r = qwen_max()
    write_pack(OUT_QW, "Qwen4-Max — Content Engine wave 2", qw_r, qw)
    print(qw_r, "chars", len(qw))
    return 0 if ds and qw else 1


if __name__ == "__main__":
    raise SystemExit(main())

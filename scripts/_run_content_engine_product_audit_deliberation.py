#!/usr/bin/env python3
"""Real DeepSeek + Ollama Qwen: DUP Content Engine product audit.

Writes docs/deliberation/*_content_engine_product_audit_2026-12-14.md
Never prints API keys. Never invents PASS/soak.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIEF = (ROOT / "docs/briefs/CONTENT_ENGINE_PRODUCT_AUDIT_PROMPT.md").read_text(encoding="utf-8")
OUT_DS = ROOT / "docs/deliberation/deepseek_content_engine_product_audit_2026-12-14.md"
OUT_QW = ROOT / "docs/deliberation/qwen_content_engine_product_audit_2026-12-14.md"
DATE = "2026-12-14"

SYSTEM = (
    "Ты — product/eng lead по open-source Shorts пайплайнам. "
    "Отвечай по-русски, конкретно, production-ready. "
    "Без PASS/soak/«готово к вирусу». Не выдумывай звёзды/метрики — "
    "ориентируйся на бриф. Сравнивай с MoneyPrinterTurbo / ShortGPT честно."
)

USER = f"""
# Задача
Полный продуктовый аудит DUP Content Engine + идеи апгрейда.

Прочитай бриф ниже и выдай структурированный ответ:

## 1) Разбор как есть
Сильные стороны, слабые, что выглядит «раздутым CLI», риски честности (ALLOW vs growth).

## 2) Сравнение с топами
MoneyPrinterTurbo, ShortGPT/MoneyPrinter, SaaS (CapCut/Opus) — таблица: они лучше / мы лучше / паритет.
Что пользователь почувствует через 15 минут на Turbo vs на нас.

## 3) Бэклог
P0 (1–2 недели), P1, P2 — add / fix / delete. Каждый пункт: зачем, критерий «сделано» (артефакт на диске / UX), без PASS.

## 4) Позиционирование
Одна строка wedge + кому НЕ продаём.

## 5) Refuse
Что не строить (cookie bots, donor scrape, fake analytics, …).

# Бриф
{BRIEF}
"""


def _post_json(url: str, payload: dict, headers: dict, timeout: float = 420.0) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call_deepseek() -> tuple[str, str]:
    key = (os.environ.get("DUP_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if not key:
        return "", "FAIL: no DUP_LLM_API_KEY / DEEPSEEK_API_KEY"
    base = (os.environ.get("DUP_LLM_BASE_URL") or "https://api.deepseek.com/v1").rstrip("/")
    model = os.environ.get("DUP_LLM_MODEL") or "deepseek-chat"
    try:
        body = _post_json(
            f"{base}/chat/completions",
            {
                "model": model,
                "temperature": 0.4,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER},
                ],
            },
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=420.0,
        )
        text = (body.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        return text.strip(), f"Runner: {model} @ {base.replace('https://', '').split('/')[0]}"
    except Exception as e:  # noqa: BLE001 — surface real API failure
        return "", f"FAIL DeepSeek: {type(e).__name__}: {e}"


def call_qwen_ollama() -> tuple[str, str]:
    model = os.environ.get("OLLAMA_QWEN_MODEL") or "qwen2.5:14b"
    url = (os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/") + "/api/chat"
    try:
        body = _post_json(
            url,
            {
                "model": model,
                "stream": False,
                "options": {"temperature": 0.4},
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": USER},
                ],
            },
            {"Content-Type": "application/json"},
            timeout=600.0,
        )
        text = (body.get("message") or {}).get("content") or ""
        return text.strip(), f"Runner: Ollama {model}"
    except urllib.error.URLError as e:
        return "", f"FAIL Ollama: {e}"
    except Exception as e:  # noqa: BLE001
        return "", f"FAIL Ollama: {type(e).__name__}: {e}"


def write_pack(path: Path, title: str, runner: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not body:
        path.write_text(
            f"# {title}\n\nDate: {DATE}\n\n{runner}\n\n_(empty — call failed)_\n",
            encoding="utf-8",
        )
        return
    path.write_text(
        f"# {title}\n\nDate: {DATE}\n\n{runner}\n\n---\n\n{body.strip()}\n",
        encoding="utf-8",
    )


def main() -> int:
    ds_text, ds_run = call_deepseek()
    write_pack(OUT_DS, "DeepSeek — Content Engine product audit", ds_run, ds_text)
    print(ds_run)
    print(f"wrote {OUT_DS} chars={len(ds_text)}")

    qw_text, qw_run = call_qwen_ollama()
    write_pack(OUT_QW, "Qwen — Content Engine product audit", qw_run, qw_text)
    print(qw_run)
    print(f"wrote {OUT_QW} chars={len(qw_text)}")

    ok = bool(ds_text) and bool(qw_text)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

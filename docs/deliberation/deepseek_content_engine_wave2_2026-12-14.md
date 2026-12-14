# DeepSeek — Content Engine wave 2

Date: 2026-12-14

Runner: deepseek-chat @ api.deepseek.com

---

# DUP Content Engine — wave 2 (v0.1.61)

## 1) Gap table

| Turbo/CapCut имеют | у нас нет | DUP-ответ |
|---|---|---|
| Edge/Whisper word-level subs | нет word-timestamp captions | **P0**: Edge word-ts captions + `captions.manifest.json` с `source: edge_tts_word_boundary`, `confidence`, `fallback: none`; Whisper — опциональный путь с явным `source: whisper_local`, `model`, `device`, `not_verified` если не запущен |
| Media QA (визуально «норм») | нет плотного QA-артефакта | **P0**: `media_qa.report.json` — per-scene: duration, fps, resolution, audio LUFS, silence gaps, black frames, caption overlap, safe-area violations; каждый чек с `status: pass|fail|skipped` + `reason` |
| Stock/AI-video zoo | нет инвентаря ассетов | **P0**: `assets.inventory.json` — локальные файлы, `license_row` (SPDX/CC/own), `source_url`, `sha256`, `used_in_scenes[]`; fail-closed если license_row пуст |
| BGM | нет | **P1/refuse**: не в этой волне; BGM без license-row = нарушение fail-closed |
| 1-click beauty | нет | **refuse** — противоречит honesty console |
| Word subs styling (CapCut) | нет | **P0**: только safe-area + readability checks в media_qa, без «красоты» |
| Auto-post | нет | **refuse** (уже в refuse-листе) |
| Whisper local path | нет | **P0**: `captions.manifest.json` поле `whisper_path: {enabled, model, device, ran, verified}` — если `ran=false` → `status: skipped`, не PASS |
| Evidence bundle | есть частично | **P0**: `ship.evidence/` — единый манифест `evidence.index.json` со ссылками на все артефакты + `sha256` каждого |

## 2) P0 implement-now (v0.1.61)

**P0-1. Edge word-timestamp captions + honesty manifest**
- Why: Turbo имеет word subs; мы делаем их с provenance.
- Artifact: `captions.manifest.json` — `{source: "edge_tts_word_boundary", words: [{text, start_ms, end_ms}], confidence: "provider_reported", fallback: null, generated_at}`. Если Edge не дал word boundaries → `status: "degraded"`, `reason: "no_word_boundaries"`, не PASS.

**P0-2. Media QA report (denser than Turbo)**
- Why: trust/evidence — наш дифференциатор.
- Artifact: `media_qa.report.json` — массив `checks[]`: `{id, scene_id, status, measured, threshold, reason}`. Минимум: `duration_match`, `fps_match`, `resolution_match`, `audio_lufs`, `silence_gaps`, `black_frames`, `caption_safe_area`, `caption_overlap`, `caption_readability_wpm`. Каждый `fail` блокирует ship.

**P0-3. Local assets inventory + license rows**
- Why: fail-closed на права; Turbo это не делает.
- Artifact: `assets.inventory.json` — `{assets: [{path, sha256, bytes, kind, license_row: {spdx, holder, source_url, verified_at}, used_in: [scene_ids]}]}`. Пустой `license_row` → gate fail `ASSET_LICENSE_MISSING`.

**P0-4. Optional Whisper caption path (labeled)**
- Why: закрыть gap без вранья.
- Artifact: `captions.manifest.json` → `whisper_path: {enabled, model, device, ran, verified, transcript_sha256}`. `ran=false` → `status: "skipped"`, никогда не PASS. CLI: `dup captions --engine whisper --model <name>`.

**P0-5. Ship evidence bundle (`evidence.index.json`)**
- Why: «evidence on disk» как в Presenter/BlackBox.
- Artifact: `ship.evidence/evidence.index.json` — `{version, created_at, artifacts: [{name, path, sha256, gate_status}], gates: [{id, status, reason}], overall: "pass"|"fail"|"incomplete"}`. `overall` не может быть `pass` если любой gate `fail` или `incomplete`.

**P0-6. Gate: `media_qa` + `assets_license` + `captions_honesty` в scope**
- Why: связать P0-1..5 в fail-closed цепочку.
- Artifact: `gate.scope` расширен: `structural_only` → `structural_only | media_qa | assets_license | captions_honesty | full`. `full` требует все три; отсутствие артефакта = `incomplete`, не PASS.

## 3) What NOT to add this wave

- BGM / music library (нет license-row инфраструктуры — будет в wave 3 после P0-3).
- AI-video provider zoo (paid, против fail-closed).
- WebUI / 1-click beauty (refuse).
- CapCut-style caption styling / animations.
- Auto-post / scheduling.
- Whisper как default (только opt-in, labeled).
- Stock downloader / donor scrape (refuse).
- Виральность-скоринг / fake metrics.
- Клонирование MoneyPrinterTurbo CLI-флагов 1:1.

## 4) MEGA acceptance checklist — v0.1.61

```
[ ] captions.manifest.json существует для каждого рендера
[ ] captions.manifest.json.source ∈ {edge_tts_word_boundary, whisper_local, none}
[ ] если source=edge_tts_word_boundary → words[] непуст, confidence указан
[ ] если source=whisper_local → whisper_path.ran=true И verified=true, иначе status=skipped
[ ] captions.manifest.json НЕ содержит status=pass при fallback!=null
[ ] media_qa.report.json существует, checks[] ≥ 9 id из P0-2
[ ] каждый check имеет status ∈ {pass, fail, skipped} + reason
[ ] media_qa.report.json НЕ содержит pass если хоть один check=fail
[ ] assets.inventory.json существует, каждый asset имеет license_row.spdx непустой
[ ] assets.inventory.json.sha256 совпадает с фактическим файлом на диске
[ ] gate.scope=full → все три артефакта (captions, media_qa, assets) присутствуют
[ ] gate.scope=full и любой артефакт отсутствует → overall=incomplete, НЕ pass
[ ] ship.evidence/evidence.index.json существует, artifacts[] ≥ 5
[ ] evidence.index.json.overall=pass только если gates[] все pass
[ ] evidence.index.json содержит sha256 для каждого artifact
[ ] CLI: `dup captions --engine whisper` при отсутствии whisper → exit≠0, manifest.status=skipped
[ ] CLI: `dup gate --scope full` без assets.inventory.json → exit≠0, reason=ASSET_LICENSE_MISSING
[ ] doctor --fix-hints покрывает новые gate-коды (ASSET_LICENSE_MISSING, CAPTION_DEGRADED, MEDIA_QA_FAIL)
[ ] нет новых зависимостей от paid AI-video провайдеров
[ ] нет auto-post / scheduling кода в diff
[ ] README/GAP_SCAN обновлены: Whisper=opt-in, BGM=wave3, zoo=refuse
[ ] все новые артефакты пишутся в ship.evidence/ с относительными путями
[ ] ни один gate не возвращает pass при skipped check (fail-closed)
```

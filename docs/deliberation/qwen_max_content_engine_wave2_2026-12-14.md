# Qwen4-Max — Content Engine wave 2

Date: 2026-12-14

Runner: qwen4-max @ token-plan.ap-southeast-1.maas.aliyuncs.com

---

# DUP Content Engine — wave 2 (v0.1.61)

## 1) Gap table

| Turbo/CapCut имеют | У нас нет | DUP-ответ / отказ |
|---|---|---|
| WebUI 1-click | только CLI | **Отказ** этой волной. Вместо UI — `report.md` + `evidence/index.html` (статика, офлайн, из артефактов) |
| Edge word subs «из коробки» | нет word-timings | **P0-1**: Edge `WordBoundary` → `captions.json`, каждое слово с `t_start/t_end/source` |
| Whisper-выравнивание | нет | **P0-1b**: опциональный локальный Whisper-путь, помечен `alignment_source=whisper_local`, не дефолт |
| Субтитры «просто красиво» | нет проверки переполнения | **P0-2**: safe-area/overflow/коллизии как gate, а не как вкус |
| Stock/AI-video zoo (Pika/Kling/Runway) | нет | **Отказ**: платный zoo не добавляем. `visuals.source_chain` + локальный inventory |
| BGM-библиотека | нет | **Ограниченно**: только локальные треки с license-row (P0-3), без скачивания |
| Авто-постинг | нет | **Отказ**: silent auto-post запрещён; максимум `publish_plan.json` (dry-run, без сети) |
| Батч/параллель | нет | Волна 3. Сейчас — детерминизм одного рана (P0-4) |
| «Виральность»/оценки | `score uncalibrated` | **Отказ** калибровать без датасета. Метка остаётся |
| provenance/licensing | нет | **P0-3**: `assets.lock.json` + license ledger, unknown → блок |
| Media QA | базовый | **P0-2**: плотнее Turbo (10 проверок + contact sheet) |
| Replay/аудит | нет | **P0-4**: hash-chain манифест + `engine verify` офлайн |

## 2) P0 — implement now (5)

**P0-1 · Captions honesty layer (Edge word-timestamps + labeled Whisper)**
Зачем: Turbo жжёт слова без доказательства таймингов. Мы обязаны знать источник каждого слова.
Делать: сбор `WordBoundary` из Edge TTS → нормализация в `captions.json` (`words[]`, `cues[]`, `alignment_source ∈ {edge_wordboundary, whisper_local, estimated}`, `coverage_ratio`, `drift_ms`). Whisper — флаг `--align whisper_local`, требует локальной модели, без сети. `estimated` (равномерное распределение) допустим **только** для cue-level, не для word-burn-in.
Gate: `CAPTION_ALIGNMENT_UNVERIFIED` (word-burn-in при `estimated`), `CAPTION_COVERAGE_LOW` (<0.95 слов покрыто), `CAPTION_DRIFT_HIGH` (>120 мс на хвосте).
Артефакты: `runs/<id>/captions/captions.json`, `captions_report.md` (таблица: cue, words, source, drift), `captions/alignment_diff.json` (если оба пути прогнаны).

**P0-2 · Media QA плотнее Turbo**
Зачем: у Turbo нет ни одной проверки выходного файла — это наше главное преимущество.
Проверки (ffprobe/ffmpeg-фильтры, все с числами и порогом в конфиге): `blackdetect`, `freezedetect`, `silencedetect`, loudness I/TP/LRA (EBU R128), clipping-peak-count, `duration_drift` (render vs script-estimate), aspect/resolution/fps vs plan, subtitle safe-area + overflow строк, last-frame non-black, audio/video stream presence + codec sanity.
Артефакты: `media_qa/media_qa.json` (per-check: `value`, `threshold`, `state ∈ {ok, gap, block}`, `evidence_ref`), `media_qa/contact_sheet.jpg` (12 кадров), `media_qa/loudness.txt`, `media_qa/probe.json`.
Gate-коды: `MEDIA_QA_BLACK|FREEZE|SILENCE|LOUDNESS|CLIP|ASPECT|SUB_OVERFLOW|DURATION_DRIFT|TAIL_BLACK|STREAM_MISSING`.

**P0-3 · Local assets inventory + license rows**
Зачем: faceless-Shorts живут на чужих ассетах; без ledger это юридический GAP, а не фича.
Делать: `engine assets scan <dir>` → `assets.lock.json`: `path, sha256, bytes, kind, duration, source, license_id, license_url, attribution, commercial_use, redistribution, verified_at, verified_by`. Неизвестная лицензия = `unknown`, не `assumed_ok`. Рендер блокируется, если в `source_chain` есть ассет без строки.
Артефакты: `assets.lock.json`, `license_report.md` (таблица + список unknown), `attribution.txt` (готовый блок для описания).
Gate: `ASSET_LICENSE_UNKNOWN`, `ASSET_HASH_MISMATCH`, `ASSET_ATTRIBUTION_REQUIRED`.

**P0-4 · Evidence bundle + offline verify + gate registry**
Зачем: «evidence on disk» должно быть проверяемым третьей стороной без нашего кода-состояния.
Делать: `evidence/manifest.json` — hash-chain (`prev_hash`, `sha256` каждого артефакта), env fingerprint (версии ffmpeg/edge-tts/whisper/python), seed, полный argv, `replay_cmd`. `gates.json` — единый реестр: `code, scope, state, reason, artifact_ref`. Exit-коды: `0` ok, `2` honest GAP, `3` gate block, `4` evidence broken, `5` usage. `engine verify runs/<id>` — офлайн, без сети, пересчитывает хэши и решения.
Артефакты: `evidence/manifest.json`, `evidence/index.html`, `gates.json`, `report.md`, `bundle.tar.zst`.
Gate: `EVIDENCE_HASH_BROKEN`, `EVIDENCE_MISSING_ARTIFACT`, `GATE_SCOPE_UNKNOWN`.

**P0-5 · TTS provenance / no silent fallback**
Зачем: молчаливый откат Edge→другой голос = подмена продукта в кадре.
Делать: `tts/tts_provenance.json`: запрошенный voice vs фактический, rate/pitch/volume, retries, `fallback_used`, `fallback_reason`, сегментные хэши аудио. Любой fallback без явного `--allow-voice-fallback` → блок.
Gate: `TTS_FALLBACK_UNDECLARED`, `TTS_VOICE_MISMATCH`, `TTS_SEGMENT_MISSING`.

## 3) Что НЕ добавляем этой волной

- WebUI/дашборд-клон Turbo; любой серверный рендер-оркестратор.
- Платный AI-video zoo (Pika/Kling/Runway/Sora), авто-скачивание стоков и BGM из сети.
- Cookie-боты, donor scrape, обход rate-limit, «прогрев» аккаунтов.
- Silent auto-post / планировщик публикаций с токенами. `publish_plan.json` — только dry-run.
- Калибровка `score` и любые метрики виральности/охвата — датасета нет.
- CapCut-templates, «beauty presets», авто-переходы ради красоты.
- Батч-параллель, очередь, retry-воркеры, облачная синхронизация, мультитенант.
- Слияние с Presenter (Remotion cinema остаётся отдельным продуктом; общий только формат evidence).
- Расширение `gate.scope` за пределы `structural_only|media_qa|captions|license` — без выдуманных уровней зрелости.

## 4) MEGA acceptance checklist — v0.1.61

Артефакт-корень: `runs/<run_id>/`. Всё ниже проверяется офлайн после одного рендера.

**Сборка / CLI**
- [ ] `engine doctor --fix-hints` перечисляет ffmpeg, ffprobe, edge-tts, опц. whisper; отсутствие whisper = GAP, не ошибка.
- [ ] `engine plan` → `plan.json` содержит `captions.alignment_source`, `media_qa.thresholds`, `assets.policy`.
- [ ] `engine assets scan ./assets` → `assets.lock.json` + `license_report.md`, unknown явно помечены.
- [ ] `engine render` без сети после скачивания TTS-сегментов (проверить `--offline` на готовом кэше).
- [ ] `engine verify runs/<id>` работает без сети и без исходных ассетов (только по хэшам).

**Captions**
- [ ] Edge-путь: `captions.json.words[]` непустой, `alignment_source=edge_wordboundary`, `coverage_ratio ≥ 0.95`.
- [ ] `--align whisper_local`: `alignment_source=whisper_local`, в `captions_report.md` явная метка пути и версии модели.
- [ ] Негатив: подменить `alignment_source=estimated` + word-burn-in → exit `3`, `CAPTION_ALIGNMENT_UNVERIFIED`.
- [ ] Негатив: обрезать 30% слов → `CAPTION_COVERAGE_LOW`, exit `3`.
- [ ] `alignment_diff.json` содержит per-word drift, если прогнаны оба пути.

**Media QA (негатив-инъекции обязательны)**
- [ ] Вставить 1.5 с чёрного → `MEDIA_QA_BLACK`, exit `3`, кадр в contact sheet.
- [ ] Заморозить 3 с → `MEDIA_QA_FREEZE`.
- [ ] Заглушить 2 с аудио → `MEDIA_QA_SILENCE`.
- [ ] Поднять громкость до клиппинга → `MEDIA_QA_CLIP` + `MEDIA_QA_LOUDNESS` с числами I/TP.
- [ ] Сменить разрешение на 1080x1080 при плане 9:16 → `MEDIA_QA_ASPECT`.
- [ ] Длинная строка субтитров → `MEDIA_QA_SUB_OVERFLOW` с указанием cue id.
- [ ] Чёрный последний кадр → `MEDIA_QA_TAIL_BLACK`.
- [ ] `media_qa.json`: у каждой проверки есть `value`, `threshold`, `state`, `evidence_ref`; ни одной без числа.

**Assets / license**
- [ ] Ассет без license-row в `source_chain` → `ASSET_LICENSE_UNKNOWN`, exit `3`, рендер не производится.
- [ ] Изменить байты ассета после scan → `ASSET_HASH_MISMATCH` на verify.
- [ ] `attribution.txt` генерируется и покрывает все использованные ассеты 1:1.

**TTS**
- [ ] Форсировать недоступный voice без флага → `TTS_FALLBACK_UNDECLARED`, exit `3`.
- [ ] С флагом `--allow-voice-fallback` → рендер идёт, но `fallback_used=true` виден в `report.md` и `gates.json` как GAP.

**Evidence / gates**
- [ ] `manifest.json`: hash-chain непрерывен, каждый артефакт имеет sha256.
- [ ] Правка одного байта в `media_qa.json` → `engine verify` exit `4`, `EVIDENCE_HASH_BROKEN`.
- [ ] Удаление артефакта → `EVIDENCE_MISSING_ARTIFACT`, exit `4`.
- [ ] `gates.json` покрывает все сработавшие коды; нет кода вне реестра → иначе `GATE_SCOPE_UNKNOWN`.
- [ ] `replay_cmd` из манифеста воспроизводит тот же `plan.json` и те же хэши детерминированных артефактов.
- [ ] `evidence/index.html` открывается офлайн, показывает contact sheet, license-таблицу, gates.
- [ ] `bundle.tar.zst` распаковывается и проходит `engine verify` в чистом каталоге.

**Честность**
- [ ] Ни в одном артефакте нет строки `PASS`; состояния только `ok|gap|block`.
- [ ] `score` помечен `uncalibrated` в `plan.json`, `report.md`, `index.html`.
- [ ] `GAP_SCAN` перечисляет отсутствующее (whisper, BGM-лицензии, publish) без занижения.
- [ ] `report.md` первой секцией показывает blockers, второй — GAP, и только потом ok-проверки.
- [ ] README/CHANGELOG 0.1.61 описывает новые gate-коды и exit-коды; пример негатив-прогона приложен.

# DeepSeek wave3\n\nRunner: deepseek-chat\n\n---\n\nP0 (implement-now, критерий «сделано» — артефакт на диске)

1. Whisper captions OPT-IN, labeled `asr_estimated`
   - Сделано: флаг `--captions asr` (default off) в CLI; при включении пишется `captions.asr.json` + `captions.asr.srt` с полем `"source": "asr_estimated"` в каждой реплике; в манифесте бандла `captions.mode = "asr_estimated"`; без флага файлы не создаются; тест `test_captions_asr_optin.py` зелёный; README-секция «ASR captions (opt-in)».

2. LUFS / true-peak denser media QA (soft)
   - Сделано: `media_qa.json` содержит `lufs_integrated`, `true_peak_dbtp`, `lra`, `sample_rate`, `channels`; пороги из `qa_thresholds.yaml` (LUFS ±, TP ceiling); нарушения пишутся как `severity: "soft"` в `media_qa.warnings[]`, никогда не роняют пайплайн; тест `test_media_qa_loudness.py` с фикстурой (тихий/громкий/клиппинг) зелёный; отчёт `media_qa.md` генерится рядом.

3. verify-bundle SHA256SUMS offline
   - Сделано: `verify-bundle <dir>` читает `SHA256SUMS`, сверяет все файлы локально (без сети), exit 0 при совпадении, exit 2 при mismatch/missing; вывод `OK n/n` или список расхождений; `SHA256SUMS` пишется при сборке бандла (sorted, relative paths); тест `test_verify_bundle.py` (ok, tampered, missing) зелёный; команда задокументирована в README.

4. BGM local inventory (soft)
   - Сделано: `bgm_inventory.json` сканирует локальную папку `assets/bgm/` (расширения, длительность, sample rate, channels, sha256, license-поле из sidecar `.json` если есть); отсутствие лицензии → `severity: "soft"` warning, не блок; пустая папка → пустой inventory + warning; тест `test_bgm_inventory.py` зелёный; путь настраивается `--bgm-dir`.

Refuse (не делаем)
- WebUI CapCut-подобный редактор.
- AI-video zoo / генерация видео-моделей.
- Auto-post в соцсети.
- Hard-fail на отсутствие лицензии (только soft warning).\n
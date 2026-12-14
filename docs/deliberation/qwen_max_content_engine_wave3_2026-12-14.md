# Qwen4-Max wave3\n\nRunner: qwen4-max @ token-plan\n\n---\n\n**P0 — Wave3 (implement-now, всё soft кроме verify-bundle)**

**P0-1. Whisper captions, OPT-IN, метка `asr_estimated`**
- Флаг `--asr whisper` (default OFF) + `--asr-model <local_path>`; сеть запрещена, модель только с диска, sha256 модели в манифест.
- Артефакты: `out/captions.srt`, `out/captions.json` (`source:"asr_estimated"`, `model_sha256`, `lang`, `segments[].conf`), запись `captions.source` в `manifest.json`.
- Метка обязательна в 3 местах: JSON, SRT-комментарий шапкой, оверлей/сайдкар `ASR≈` при burn-in. Значение `verified_transcript` не существует в схеме.
- OFF → файлов captions нет, `manifest.captions=null`, остаются edge word cues (без изменений 0.1.61).
- Сделано: прогон OFF даёт нулевые captions-артефакты; прогон ON даёт SRT+JSON, каждый cue с `source:"asr_estimated"`; `conf<0.60` → `warnings:[ASR_LOW_CONF]`, exit 0; удаление модели → exit≠0 с `ASR_MODEL_MISSING` (не тихий пропуск).

**P0-2. LUFS/true-peak, плотный media QA (soft)**
- Замер на каждом аудио-ассете и на финальном миксе (не только финал): ffmpeg `ebur128`/`loudnorm print_format json`.
- `reports/media_qa.json`: `audio[].{integrated_lufs, lra, true_peak_dbtp, target:-14.0, tol:1.5, tp_max:-1.0, status}`.
- Коды soft: `QA_LUFS_OFF`, `QA_TP_OVER`, `QA_AUDIO_UNMEASURED`; exit 0, publish-gate не блокируют.
- Fail-closed на evidence: не удалось замерить → `status:"unmeasured"` + warning, никогда `ok` по умолчанию.
- Сделано: клип с заведомо горячим мастером даёт `QA_TP_OVER` и exit 0; битый аудио-файл даёт `unmeasured`, не `ok`; в отчёте ровно N+1 записей (N ассетов + финал).

**P0-3. verify-bundle SHA256SUMS, offline (единственный hard)**
- Build пишет `SHA256SUMS` по всем файлам бандла кроме себя, детерминированный порядок, LF, относительные пути.
- `dup verify-bundle <dir>`: без сети, без модели, без ffmpeg; пересчёт локально.
- Exit: 0 ok / 2 hash mismatch / 3 missing / 4 unlisted extra; отчёт `verify.json` `{checked, mismatched[], missing[], extra[]}`.
- Сделано: правка 1 байта → exit 2 с именем файла; удаление → 3; подброс файла → 4; прогон при отключённой сети → 0; пустой/отсутствующий SHA256SUMS → exit≠0, не «ok».

**P0-4. BGM local inventory (soft)**
- Скан только `assets/bgm/`, без сетевых источников; `assets/bgm_inventory.json`: `sha256, duration_s, license_sidecar, license_status: licensed|unknown`.
- Нет `LICENSE`/`*.license.txt` рядом → `unknown` + `BGM_LICENSE_UNKNOWN`, exit 0.
- Авто-подбор трека берёт только `licensed`; `unknown` доступен лишь явным `--bgm <path>`.
- Сделано: трек без сайдкара попадает в inventory как `unknown`, сборка проходит exit 0, в авто-подбор не попадает; пустая папка → `BGM_NONE` warning, сборка без BGM, не падение.

**Refuse (не делаем в Wave3)**
- WebUI/CapCut-экспорт, XML/проектные форматы монтажёрок, любой GUI.
- AI-video zoo: генеративные видео/аватары/голосовые клоны, новые модельные пайплайны кроме локального Whisper.
- Auto-post: загрузка, планировщик, OAuth, любые сетевые вызовы в verify-bundle и inventory.
- Hard-fail на нелицензированной/unknown BGM — только soft warn + исключение из авто-подбора.
- Выдача ASR-текста за выверенный транскрипт; `ok` при неизмеренном аудио.
- Клонирование Turbo zoo: новые сущности/скриптовые слои поверх существующих media_qa/cues/inventory не вводим — только расширяем их поля.\n
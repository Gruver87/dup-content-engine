# Triple deliberation — DUP Content Engine product audit

Date: 2026-12-14  
Principal: Composer (this agent) after real DeepSeek + Ollama Qwen.

| Runner | Status |
|--------|--------|
| DeepSeek `deepseek-chat` @ api.deepseek.com | OK — `deepseek_content_engine_product_audit_2026-12-14.md` (~12k chars) |
| Ollama `qwen2.5:14b` | OK (condensed prompt) — `qwen_content_engine_product_audit_2026-12-14.md` |
| DashScope | **401 Unauthorized** — key present in env, not used; no Grok swap |
| Brief | `docs/briefs/CONTENT_ENGINE_PRODUCT_AUDIT_PROMPT.md` |

Peers checked (public): MoneyPrinterTurbo (~100k+★, WebUI+stock+Edge), ShortGPT (framework, cooler), CapCut/Opus-class SaaS UX. Stars not re-verified live in this run beyond prior search.

---

## Principal verdict (итоговый вывод)

**Согласен с DeepSeek по ядру:** моат engine — **fail-closed gate + verified_pack + честный publish dry-run**, не «красивый mp4». Turbo выигрывает **первый клик и WebUI**; мы выигрываем **доверие к артефакту**. Qwen верно назвал раздутый CLI и отсутствие WebUI, но его wedge («интуитивный + авто-оптимизация») **отвергаю** — это путь в Turbo-клоны и в fake growth language.

**Не делать P0 = полный WebUI.** Сначала сузить вход и честность ALLOW. WebUI — P1 после `quickstart` + CLI fold + gate.scope в манифесте.

**Визуал** — реальное слабое место vs ленты (Pollinations/Ken Burns ≠ CapCut). Не чинится «авто-оптимизацией платформ»; чинится **локальными assets + явной цепочкой источников + (позже) лучшим b-roll UX**.

**GAP_SCAN «largely shipped»** — дыра честности; починить таблицей артефактов.

---

## Согласованный бэклог (делаем в этом порядке)

### P0 — доделать «продукт понятен» (1–2 недели)

1. **`quickstart`** — одна команда → `out/quickstart/{mp4,manifest,README.txt}` с next-steps.  
2. **Gate honesty в stdout + pack** — `gate.scope: structural_only`, явный `not_a_verdict_on: virality|quality|…`.  
3. **CLI fold** — `batch|day|series|calendar` → `plan` (+ deprecation aliases); `teaser` под `clip --mode`.  
4. **`score` label** — heuristic/uncalibrated везде.  
5. **Avatar + MCP** — в experimental / не в главном `--help` (или явный `experimental` sub).  
6. **GAP_SCAN** — таблица shipped/partial/open + тест/артефакт, без «largely».

### P1 — доступность

1. Минимальный **`serve` WebUI**: новый ролик / inbox packs / settings (без fake analytics).  
2. Тонкий **HTTP API** поверх `run` (потом MCP осмыслен).  
3. `visuals.source_chain` в манифесте + warn до генерации если нет local assets.  
4. Опциональный `score → rewrite → score` только с флагом.

### P2 — polish

Caption presets уже частично есть — выровнять UX; `doctor --fix-hints`; zip export pack; ops_console жёстко к journal+gate verdict.

### Refuse (все трое + principal)

Cookie bots · donor scrape · fake virality/analytics · silent auto-post · строить CapCut/Opus · MCP до стабильного API · вендор-лок TTS.

---

## Wedge (финальная строка)

**Локальный Shorts-пайплайн с fail-closed gate: на выходе не «просто mp4», а verified pack + причина отказа — для команд, которым важен аудит того, что ушло в публикацию.**

Не для: 1-клик криэйторов (Turbo/CapCut), охотников за «предсказанием виральности», silent auto-post.

---

## Что principal видит сверх моделей

- Changelog 0.1.50–0.1.59 показывает **плотный FX/xfade/ops** — риск «студия монтажа» вместо wedge; не раздувать FX дальше в P0.  
- Pollinations+Manim (0.1.59) — честный шаг, не замена стоков.  
- Sibling **dup-presenter** уже владеет Remotion/cinema — content-engine не должен дублировать 3D-шоу; держать Shorts/faceless + gate.  
- Qwen-pack короткий и generic — вес решений брать из DeepSeek + этот triple, не из Qwen alone.

## Next (когда скажешь «продолжай» / «делай P0»)

Начать с P0.1–P0.2 (`quickstart` + gate.scope) — без WebUI в том же коммите.

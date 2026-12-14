# Changelog

## 0.1.75 — 2026-12-14

- `finish` soft Media QA summary (`media_qa_soft` — does not flip ok)
- `ready` soft Media QA when mp4 >250KB (does not flip ready)
- `/api/looks` + `/api/media-qa` + overview looks strip + Media QA button; skill/GAP_SCAN + 5 langs
- Docs: refresh `docs/console` RU/EN screenshots (5 langs + Media QA); START_HERE pointers
- Tests: **163 passed** (local suite, 2026-12-14)

## 0.1.74 — 2026-12-14

- Ops console languages: RU/EN/ES/PT/DE (same five as ProofPack / BlackBox)

## 0.1.73 — 2026-12-14

- Docs: live ops console screenshots RU/EN (`docs/console/`) + `docs/CONSOLE.md`
- `ready` / doctor / `status` wire `publish next` countdown + YT/IG optional hints
- `publish status`: youtube/instagram `missing[]`, `credentials_present`, HTTPS note
- `looks` CLI — local grade presets (ffmpeg eq; not CapCut LUT marketplace)
- OpenAPI: `/api/publish/preflight|next` + `/api/templates`
- Console overview: YT/IG missing strip; finish COPY notes publish next
- `looks` presets: +`contrast` / +`fade`; doctor + START_HERE pointers
- Studio COLOR_GRADES: +`teal` / +`fade`; console grade selects + honesty tplHint
- `looks` + montage: `cinematic` (eq+vignette); templates `refuse[]` CapCut cloud
- PUBLISH.md + README: inbox product path + `publish next` / `templates` / `looks`
- Tests: **158 passed** (local suite, 2026-12-14)

## 0.1.72 — 2026-12-14

- `publish next` — hours until live inbox allowed (min_gap countdown)
- `templates` — local fixture list / `--to-inbox` (not CapCut cloud packs)
- Ops snapshot + overview: publish next card + templates strip

## 0.1.71 — 2026-12-14

- Dry-run no longer clobbers live `last_publish.json` → writes `last_dry_run.json`
- `publish restore-live` repairs pointer from history
- `ready` soft `publish_preflight_soft` + clearer next steps when min_gap blocks
- Ship README documents inbox API path (входящие)

## 0.1.70 — 2026-12-14

- `publish preflight` — daily_cap + min_gap_hours + inbox_ready before `--live`
- Live `publish inbox` refuses when preflight fails (`--skip-preflight` escape)
- Console: Preflight button + last evidence panel on Publish tab
- `out/publish/README.txt` evidence folder guide

## 0.1.69 — 2026-12-14

- Live TikTok inbox upload auto-polls `status/fetch` once → evidence
- `status` includes `publish.last`; finish writes `COPY.txt` beside mp4 + `next_publish`
- OpenAPI lists `/api/publish/*`; doctor hints for inbox/last/fetch
- GAP_SCAN: TikTok keys section updated (YT/IG still optional)

## 0.1.68 — 2026-12-14

- `out/publish/last_publish.json` + history after TikTok inbox (no secrets)
- Ops API: `/api/publish/probe|inbox|fetch|last` — console Probe / dry-run / live / status
- CLI: `publish last`, `publish fetch` without id uses last evidence
- Live inbox still requires explicit `--live` / confirm in console

## 0.1.67 — 2026-12-14

- `tiktok-status` / `publish fetch <publish_id>` — official status/fetch poll
- `publish inbox` — latest ALLOW under `out/` → TikTok inbox (dry-run; `--live` for real)
- Empty `--caption` → soft COPY from pack for TikTok paste/inbox metadata
- Product path remains inbox/входящие (not feed)

## 0.1.66 — 2026-12-14

- TikTok **product path = inbox/входящие** (not feed): CLI/docs/probe honesty
- `tiktok-refresh` reports `scopes` / `has_video_upload` / `has_video_publish`
- `publish probe`: creator_info 401 + `video.upload` → still `inbox_ready=true`
- Refuse implying лента without `video.publish` + app audit

## 0.1.65 — 2026-12-14

- **Publish readiness** (TikTok keys already in Credential Manager on this machine):
  - `publish status` — booleans only (tiktok/youtube/instagram)
  - `publish probe` / `publish status --probe` — TikTok `creator_info` (no upload)
  - `publish tiktok` alias of `tiktok` CLI
  - `status` / `doctor --fix-hints` / `ready` include publish next-steps
- No silent auto-post. Live upload still needs explicit `tiktok` without `--dry-run`.

## 0.1.64 — 2026-12-14

- **Wave 5** forced-align captions (honest `audio_verified`):
  - `caption_align.align_edge_to_asr` — Edge↔ASR sequential match; upgrade only when
    median |drift| ≤ 80ms and match_ratio ≥ 0.70
  - CLI `captions-align`; `run --align-captions` (needs `[whisper]`); brand `captions.align_captions`
  - Never claims `audio_verified` from Edge window alone or when Whisper missing
  - Doctor: whisper/align fix-hints; montage watermark `fontfile=` (Windows fontconfig)
- Not CapCut / not virality.

## 0.1.63 — 2026-12-14

- **Wave 4** maximize Media QA + caption honesty + local BGM:
  - Media QA: ffmpeg **freezedetect** (soft; `freeze_ok_soft` / findings kind=`freeze`)
  - Contact sheet + stream probe + soft **duration_drift** (`{run}.contact_sheet.jpg`)
  - Edge word cues: `caption_timing.annotate_edge_words` → `tts_declared` | `audio_window_ok`
    (never claims forced-align `audio_verified`)
  - `bgm --ensure-cc0` → procedural CC0 soft bed + `.license.json` under `assets/music`
- Not virality / not CapCut / not AI-video zoo.

## 0.1.62 — 2026-12-14

- **Wave 3** (DeepSeek + Qwen4-Max + principal) — maximize evidence path:
  - `captions-asr` — opt-in Whisper words labeled `asr_estimated` (`pip install '.[whisper]'`)
  - Media QA denser: ebur128 **LUFS / LRA / true-peak** soft warnings
  - `verify-bundle` offline SHA256SUMS check; ship kits write `SHA256SUMS`
  - `bgm` local music inventory (soft; no auto-vibe / no scrape)
- Deliberation: `docs/deliberation/*_content_engine_wave3_2026-12-14.md`
- Refuse: CapCut UI, AI-video zoo, auto-post, hard-fail unlicensed.

## 0.1.61 — 2026-12-14

- **Wave 2** (real DeepSeek + Qwen4-Max Token Plan + principal):
  - **Media QA** silence/black probes (`media-qa` CLI, soft gate checks, `{run}.media_qa.json`)
  - **Edge word-boundary captions** → ASS cues when online TTS (honesty: provider-declared, not CapCut/Whisper)
  - **`assets` inventory** + optional `.license.json` sidecars (unknown stays unknown — no hard refuse)
  - policy `[media_qa]`; refuse AI-video zoo / CapCut clone / hard unlicensed brick
- Deliberation: `docs/deliberation/*_content_engine_wave2_2026-12-14.md`
- Not virality/PASS.

## 0.1.60 — 2026-12-14

- **Product audit P0/P1 follow-up** (DeepSeek + Ollama Qwen + principal triple):
  - `quickstart` → `out/quickstart/` mp4 + `manifest.json` + honest `README.txt`
  - Gate honesty: `scope=structural_only`, `not_a_verdict_on`, CLI check= lines
  - `plan --horizon day|week|series|calendar`; batch/day/series/calendar/teaser deprecated aliases
  - `clip --mode teaser|excerpt`; `score` + packs mark **uncalibrated**
  - `serve` alias of `console`; `/api/openapi.json`; avatar/MCP labeled experimental
  - `run --rewrite-if-score-below N`; `doctor --fix-hints`; pack `visuals.source_chain`
  - `docs/GAP_SCAN.md` honest status table (no “largely shipped”)
- Deliberation: `docs/deliberation/*_content_engine_product_audit_2026-12-14.md`
- Not a virality/PASS claim.

## 0.1.59 — 2026-12-14

- **Pollinations Classic** visuals (`visuals.provider=pollinations` or scene `visual_type`)
  → still download + FFmpeg Ken Burns; no API key; rate-limit/offline → GATE REFUSE.
- **`auto` chain**: pexels → pixabay → pollinations → synthetic (stock keys optional).
- **Optional Manim** (`pip install 'dup-content-engine[manim]'`); explicit
  `visual_type=manim` without install → GATE REFUSE (no silent substitute).
- Doctor reports `visuals_provider`, Pollinations reachability, Manim status.
- Tests: `tests/test_visuals_pollinations_manim.py` (mocked HTTP + Manim refuse).
- Not a quality/PASS claim; Classic endpoint may cap resolution / show wordmark.

## 0.1.58 — 2026-12-13

- **MCP TDQS Presenter-style** docstrings (Call first / Not X sibling routing) on
  `doctor` / `score_fixture` / `write_offline_script` / `list_out_packs`. Not PASS.

## 0.1.57 — 2026-11-18

Dense batch (~10):
- Clip: presence, limiter, solarize, cross-process, zoom punch
- Timeline: probe durations, mute all · silent mp4 export
- Check script `scripts/check_batch_057.ps1`

## 0.1.56 — 2026-11-18

Dense batch (~14):
- xfade: smooth L/R/U/D
- Clip: vibrance, film contrast, deflicker, widen, pitch, cartoon, emboss, mono, peak_norm, reverb
- Timeline: swap, rename · export MP3 + contact sheet
- Check script `scripts/check_batch_056.ps1`

## 0.1.55 — 2026-11-18

Dense batch (~12):
- xfade: horz/vert close + H/V slices
- Clip: trails, chromakey, bass, gate, softlight, colorhold
- Prefs **FPS** 24/25/30/60 · Wave PNG · reverse timeline server
- Check script `scripts/check_batch_055.ps1`

## 0.1.54 — 2026-11-18

Dense batch (~15):
- xfade pack: diagbl/br, zoomin/out, fadefast/slow, wipe corners
- Clip: pixelate, negate, edges, cover blur, echo, hue, boxblur, compress, watermark
- Timeline: duplicate/sort/copy FX/random xfade/+gap/GIF/strip audio
- Check script `scripts/check_batch_054.ps1`

## 0.1.53 — 2026-11-18

Batch (one ship):
- More xfade: **slideup/down, rect/circle crop, squeeze H/V**
- Clip **speed ramp**, **tint/sepia**, **HP/LP/pan**
- Timeline **move to top** API
- Check script `scripts/check_batch_053.ps1`

## 0.1.52 — 2026-11-18

Batch (one ship):
- More xfade: **diag / horzopen / vertopen / fadegrays / distance / radial**
- Clip **flash**, **posterize**, **RGB shift**, **edge fade**
- Timeline **Clear FX** + **Extract audio**
- Check script `scripts/check_batch_052.ps1`

## 0.1.51 — 2026-11-18

Batch (one ship):
- Clip **grain**, **letterbox**, **glow**, **SRT burn-in**
- Music bed **sidechain duck** + stitch **export presets** (draft/social/hq)
- Check script `scripts/check_batch_051.ps1`

## 0.1.50 — 2026-11-18

Batch (one ship):
- More **xfade transitions** (fadewhite/black, wipe up/down, slide right, circle close, …)
- Clip **loudnorm** + corner **PIP** overlay on stitch
- Timeline **shuffle** + **duration stats**
- Check script `scripts/check_batch_050.ps1`

## 0.1.49 — 2026-11-18

Batch (one ship):
- **Multi-aspect zip** (9:16 / 1:1 / 16:9 re-canvas)
- Ken Burns **zoom in/out** + **warm/cool/teal** grade presets
- Timeline **markers** + **+ smoke clip** one-click
- Check script `scripts/check_montage_batch.ps1` (for you)

## 0.1.48 — 2026-11-18

Batch (one ship):
- Clip **inset %**, **denoise**, **deshake**, **opacity**
- Timeline **reverse order** + **zip pack** (mp4+thumb+timeline)
- Honesty: not CapCut auto-reframe / warp stabilizer / Space cloud

## 0.1.47 — 2026-11-18

Batch (one ship):
- Clip **look**: blur / sharpen / B&W / vignette
- Clip **loops** (hard concat repeat)
- Timeline **Split** (UI) + **Thumb** frame API
- Montage **music bed** on stitch (prefs) — procedural/assets, not CapCut stock
- Auto thumb after stitch

## 0.1.46 — 2026-11-18

- Montage **audio fade** in/out (afade) per clip — not CapCut envelope keyframes
- Console Timeline: A-fade in / out

## 0.1.45 — 2026-11-18

- Montage **rotate** 90/180/270 on stitch — not CapCut free-angle / 3D
- Console Timeline: Rotate select

## 0.1.44 — 2026-11-18

- Montage **grade**: brightness / contrast / saturation (ffmpeg eq) — not CapCut curves/LUT
- Console Timeline: Bright / Contrast / Sat

## 0.1.43 — 2026-11-18

- Montage **mirror** (h / v / hv) on stitch — not CapCut 3D flip
- Console Timeline: Flip H / Flip V

## 0.1.42 — 2026-11-18

- Montage **freeze** hold (`freeze_sec`) appends still frame on stitch — not CapCut freeze+ramp
- Console Timeline: Freeze (s) field

## 0.1.41 — 2026-11-18

- Montage **aspect presets** (9:16 / 1:1 / 16:9) wired to stitch + prefs — not CapCut auto-reframe AI
- Console aspect pills now drive canvas size on trim/image/stitch

## 0.1.40 — 2026-11-18

- Montage **overlay text** burn-in per clip (Pillow) — not CapCut animated titles
- Console Timeline: Overlay text field

## 0.1.39 — 2026-11-18

- Montage **volume / mute** per clip on stitch (constant gain) — not CapCut audio envelopes
- Console Timeline: Volume + Mute

## 0.1.38 — 2026-11-18

- Montage **reverse** clip flag on stitch (with speed) — not CapCut freeze/curve craft
- Console Timeline: Reverse checkbox

## 0.1.37 — 2026-11-18

- Montage **clip speed** 0.5×–2× (constant setpts/atempo on stitch) — not CapCut ramps
- Console Timeline: Speed select + Apply KF

## 0.1.36 — 2026-11-18

- Character **blink idle**: procedural eye blink frames on talking/idle clips (prefs `blink_idle`)
- Not face-track / TalkingHead / ARKit — Pillow lids only

## 0.1.35 — 2026-11-18

- Local **n8n-compatible webhook**: `POST /api/webhook/inbox` → inbox (+ optional approve)
- Optional `CONTENT_ENGINE_WEBHOOK_TOKEN` (`X-Webhook-Token` / Bearer) — not hosted n8n

## 0.1.34 — 2026-11-18

- Montage **basic keyframes**: per-clip fade in/out + zoom punch-in on stitch
- Console Timeline: Apply KF to selected clip (not CapCut multi-track bezier)

## 0.1.33 — 2026-11-18

- Studio **text-edit cut**: keep/drop scenes by dialogue (`/api/cut`) — not Descript word-level
- Inbox **local approve gate**: `inbox/approved/<stem>.ok` before process (Telegram-style, not Bot API)
- Console: Cut desk + Require approve / Approve selected

## 0.1.32 — 2026-11-18

- **Multi-schedule**: local `SCHEDULE.json` across tiktok/youtube/instagram (plan only, not auto-post)
- Console Publish: build/reload schedule + open `out/calendar/`; overview local calendar chip
- Keys UI: YouTube secrets/token + Instagram presence (booleans only, never secret values)
- CLI `calendar --schedule --platforms tiktok,youtube,instagram`

## 0.1.31 — 2026-11-18

- Library **collections**: local named lists (`out/console/collections.json`) — not Opus cloud
- Library **thumbnails grid** + ensure-thumb action; overview recent thumbs show JPG when present
- `/api/collections` create/add/remove; snapshot library includes collections

## 0.1.30 — 2026-11-18

- **Hook/CTA packs**: offline templates (curiosity / refuse / howto / list / tension / soft_cta)
- Console Studio → Ideas pack picker; CLI `hook-packs`; `/api/hook-packs`
- Apply pack → rewrite first/last script beats (not a virality claim)
- Hook score lexicon: basic RU tokens

## 0.1.29 — 2026-11-18

- Montage **transitions pack**: cut / fade / dissolve / wipe / slide / circle / pixelize (ffmpeg xfade)
- Console timeline picker + duration; prefs in `out/montage/montage_prefs.json`
- Stitch / project save pass `transition` into render

## 0.1.28 — 2026-11-18

- **Talking clip**: lip-animate mp4 + optional TTS mux (`character-preview --talk`, console button, `/api/characters` `talking_clip`)
- Cast reel uses mouth frames (not still plates) before audio mux
- Plate preview respects layout prefs (pip/full)

## 0.1.27 — 2026-11-18

- Character clips: **lip-animate** rule-based mouth frames from dialogue visemes (not ARKit)
- Console prefs: **layout** pip/full + **lip_animate** toggle; prefs feed pipeline render
- `make_scene_clip` passes `dialogue_text` into character kit

## 0.1.26 — 2026-11-18

- Character **PIP layout**: bust over query-colored bed (CapCut-ish), `brand.toml` `layout=pip|full`
- Library lists character mp4s; open **cast sheet** / `characters/` from console
- Snapshot includes `characters` artifact index

## 0.1.25 — 2026-11-18

- **Cast reel**: roster plates + short TTS lines → `cast_reel.mp4` + `CAST_SHEET.html`
- CLI `character-preview --reel` (offline TTS default; `--online-tts` optional)
- Console **Cast reel** button; open `out/characters/` via `/api/open`

## 0.1.24 — 2026-11-18

- GLB **emotion morphs** (joy/sad/fear/…) layered under lip visemes when ARKit names exist
- **Export cast plates** — full roster PNG sheet (`character-preview --cast`)
- Console: emotion morph readout + cast plates button

## 0.1.23 — 2026-11-18

- GLB **morph-target lip preview**: Oculus/ARKit name matching when present on mesh
- Speak drives morph influences (fallback: procedural mouth / slight scale)
- Characters: **Render cast demo** → cartoon emotion fixture pipeline
- `assets/avatars/README.md` — how to export Mixamo+viseme GLB

## 0.1.22 — 2026-11-18

- Character **roster** (Лиса / Зайка / Hero / Narrator) → default style in pipeline
- Console **Speak preview**: rule-based visemes + mouth open on procedural bust
- Optional Web Speech for local line playback (not a quality claim)
- `/api/characters` action `visemes`; honesty: not ARKit / TalkingHead accuracy

## 0.1.21 — 2026-11-18

- Characters: **GLB mesh preview** when `assets/avatars/*.glb` present (Three.js GLTFLoader)
- Prefs `selected_glb`; console model picker + **Plate PNG** action
- CLI `character-preview` — local stylized plate (not HeyGen)
- Cartoon fixture scenes carry per-character `character_style`
- Honesty: GLB preview ≠ TalkingHead lip-sync yet; no photoreal DiT claim

## 0.1.20 — 2026-11-18

- **Character Kit** (local): styles `cartoon` · `anime` · `mascot` · `clay` · `realistic_stylized`
- Pillow bust plates → ffmpeg clips when speaker/style enabled (not HeyGen photoreal)
- Ops Console Studio → **Characters**: procedural Three.js preview + prefs (`/api/characters`)
- Scene/script fields: `character_style`, `visual_style`, `look`, `avatar_id`
- Slot: `assets/avatars/*.glb` for future TalkingHead; docs `CHARACTER_3D_SCAN.md`
- Honesty: optional HeyGen stays in `avatar.py` — demo green without GPU/keys

## 0.1.19 — 2026-11-18

- Ops Console visual upgrade: colorful nav accents, glow cards, gradient wash
- Per-tab gap scan vs CapCut / Descript / Opus / Clipflow / Habr factories (honest have/miss chips)
- Overview quick-start + recent thumbs; Library search; Publish ship bar + TikTok send
- `/api/open` opens package folders; Settings path pills + network toggle
- Studio aspect pills (9:16 / 1:1 / 16:9)

## 0.1.18 — 2026-11-18

- Montage **ship bar** (CapCut/OpenReel/Habr-workflow): Сохранить · Экспорт · Отправить
- Project file `out/montage/project.json`; export → `out/export`; Send = folder or TikTok inbox API
- Gap scan: GitHub OpenReel/Cutia/OpenShorts + Habr CapCut/Descript — save/export/send were the missing core

## 0.1.17 — 2026-11-18

- Montage micro-controls (CapCut/Premiere-class): Undo/Redo, Save, Clear
- Delete clip from timeline · delete file from library · Duplicate · Move ↑↓
- Dirty badge, Deselect, Ctrl+Z / Ctrl+Y / Ctrl+S / Delete shortcuts

## 0.1.16 — 2026-11-18

- **Montage**: upload videos/images, trim, image→clip, stitch timeline into one mp4
- Optional **URL import** when Online is on (httpx); offline-safe when off
- Console tab «Монтаж / Montage» — library + timeline + preview

## 0.1.15 — 2026-11-18

- Pro **Studio kit** (CapCut / Descript / DaVinci / Opus-inspired, local ffmpeg):
  templates, music moods, color grades, motion push, transition SFX
- Console Studio workbench: Compose · Look · Music & SFX · Ideas (ordered, not cluttered)
- Tools grouped Create / Polish / Ship; prefs persist under `out/console/studio_prefs.json`
- Honesty: procedural polish ≠ Runway Gen / licensed stock / growth claims

## 0.1.14 — 2026-11-18

- Ops Console polish: ←/→ history, Light/Dark theme, RU/EN i18n
- Expanded Tools pad: score, styles, chapters, loudnorm, icon, status, jobs
- Breadcrumbs + keyboard Alt+← / Alt+→

## 0.1.13 — 2026-11-18

- Local **Ops Console** (`dup-content console`) — browser control room:
  overview / studio / library+uploads / inbox queue / publish ready / tools / doctor
- Pattern aligned with OpusClip · TikTok Studio · AI planner dashboards (idea→script→render→ship)
- Honesty banner: ALLOW ≠ growth; keys shown as present/missing only

## 0.1.12 — 2026-11-18

- Emotion prosody: scene `emotion` / keywords → TTS rate·volume·pitch (edge + SAPI)
- Character dialogue: `speaker` / `gender` / `voice` + optional `lines[]` (one beat = voice + caption)
- Captions stay aligned with spoken dialogue; optional `speaker_labels` («Лиса: …»)
- Fixture `fixtures/cartoon_emotion_script.json` (мульт-демо)

## 0.1.11 — 2026-11-18

- Fix `day` AB_REPORT crash on relative mp4 paths (`as_uri`)
- `tiktok-refresh` + auto refresh on expired access token (official API)
- `ideas` — topic suggestions (offline seeds + optional Google Trends RSS; not virality)
- `ready` searches nested `out/series/**` packs
- Captions: TikTok safe-zone (centered wrap, boxed mid-frame, default `boxed`)

## 0.1.10 — 2026-11-18

Engine finish pass (TikTok keys optional / later):

- Auto RU edge voice (`voice_ru`) when `script.language=ru`
- RU A/B hooks + `topics.ru.example.txt`
- `ready` checklist + `finish` (copy+bundle, no auto-post)
- `day`/`series`/`inbox` auto-finish on ALLOW; `--language ru`; optional `media.loudnorm`

## 0.1.9 — 2026-11-18

Offline queue + locale (still no API keys):

- `write-script --language ru` offline RU scene templates
- `chapters` — paste-ready YouTube chapter marks from script/SRT
- `inbox` — drop `inbox/*.json`, render offline → `done/` / `refuse/`

## 0.1.8 — 2026-11-18

Offline polish (still no API keys):

- Caption presets `clean` / `boxed` / `bold` via `configs/brand.toml` `[captions].style`
- `styles` / `normalize` (loudnorm) / `status` (audit+jobs digest)
- Ship kit `SHIP.html` card inside `bundle`

## 0.1.7 — 2026-11-18

Offline ship kit (still no API keys):

- `copy` — paste-ready title / caption / hashtags from script or pack
- `bundle` — ALLOW-only folder + zip (mp4, pack, optional srt/thumb/copy)
- `icon` — local brand PNG (default 1024×1024) for portal uploads

## 0.1.6 — 2026-11-18

Ops runner (still no keys):

- `day` / `series` — score A/B, render best offline, write `AB_REPORT.html`
- `ab-report` / `jobs` — compare HTML + local job journal
- Scene edge fades + soft audio loudness gate check
- Agent skill `.agents/skills/content-engine-ops`

## 0.1.5 — 2026-11-18

Offline channel kit (no API keys required):

- SRT sidecar + branded thumbnail on every run
- `calendar` — local content plan from topics
- `aspects` — reframe master to 9:16 / 1:1 / 16:9
- Gate: portrait orientation (+ optional hard resolution)
- Optional MCP server: `dup-content-mcp` / `pip install '.[mcp]'`
- Stronger `scripts/verify.*` (score, analytics, calendar, srt, thumb, preview)

## 0.1.4 — 2026-11-18

P2 extensions:

- `dup-content tiktok` — official Content Posting API (inbox draft default; direct opt-in)
- `dup-content analytics` — ingest real CSV/JSON metrics only (no invented views)
- `dup-content clip` — long→Shorts candidates (loudness windows; optional faster-whisper)
- `dup-content avatar` — optional HeyGen-class adapter (never required for demo green)

## 0.1.3 — 2026-11-18

P1 channel ops:

- Brand kit (`configs/brand.toml`) — watermark + endcard
- Music bed under voice (assets/music or generated sine) with volume duck
- `dup-content batch topics.txt` — A/B hooks + ranking by heuristic
- `dup-content score script.json` — hook heuristic (not a virality claim)
- `dup-content preview` — local HTML preview of latest run
- `dup-content instagram` — official Graph Reels path (dry-run + HTTPS video_url)

## 0.1.2 — 2026-11-18

P0 production gaps:

- Windows-safe caption burn (`drawtext` / Pillow overlay) — no sidecar-only fallback as primary path
- Pluggable TTS: `edge` | `elevenlabs` | `azure` | `offline` (`DUP_TTS_PROVIDER` / policy)
- B-roll: local `assets/` + Pexels/Pixabay + `licenses[]` in verified pack
- `dup-content write-script "topic"` — offline template + optional LLM
- `dup-content youtube` — official Data API upload (dry-run + `publish_allow` audit)

## 0.1.1 — 2026-11-18

- `dup-content teaser README.md` — auto ~30s vertical script from a project README
- Sized for TikTok/Reels export; ALLOW still ≠ audience growth

## 0.1.0 — 2026-11-18

- First public cut: fail-closed laptop pipeline (script → TTS → visuals → FFmpeg → gate → pack)
- Offline demo via `--offline-tts` + bundled `imageio-ffmpeg`
- Policy TOML, ASS captions, verified pack schema, audit.jsonl
- CLI: `doctor` / `demo` / `run` / `gate` / `export`
- CI: pytest + offline demo ALLOW
- Explicit non-goals: TikTok cookie bots, donor scrape, growth claims from fixtures

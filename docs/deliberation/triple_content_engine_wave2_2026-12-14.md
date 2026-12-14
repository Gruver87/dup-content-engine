# Triple — Content Engine wave 2 (principal)

Date: 2026-12-14

| Runner | Status |
|--------|--------|
| DeepSeek `deepseek-chat` | OK |
| Qwen4-Max Token Plan | OK (`OPENAI_BASE_URL` token-plan; classic DashScope 401 not used) |
| Principal | Composer — decisions below |

## Pattern from your finishes (Presenter / BlackBox)

Evidence on disk · fail-closed but usable on a laptop · honesty labels · refuse fake PASS · don’t clone CapCut/Turbo zoo · sibling Presenter owns Remotion.

## Principal decisions (vs models)

| Proposal | Verdict |
|----------|---------|
| Edge word captions + honesty | **Ship** |
| Media QA silence/black denser than Turbo | **Ship** (soft by default; hard opt-in in policy) |
| Local assets inventory + license sidecars | **Ship** (unknown stays unknown — **not** hard-refuse unlicensed locals; DeepSeek hard gate rejected as unusable) |
| Full Whisper mandatory / license hard-fail / LUFS hard EBU | **Defer** — optional later; don’t brick offline demos |
| WebUI CapCut / AI-video zoo / auto-post | **Refuse** |
| verify-bundle mega evidence tree | **Partial** — media_qa.json + pack fields now; full SHA256SUMS bundle = next if needed |

## Shipped in code → v0.1.61

- `media_qa` / CLI `media-qa` + gate soft checks + `{run}.media_qa.json` in out
- Edge `WordBoundary` → `caption_words` ASS cues when online TTS
- `assets` CLI inventory + `.license.json` sidecars
- policy `[media_qa]` section
- deliberation packs on disk

## Next (not this commit unless asked)

Whisper-labeled caption path · denser LUFS/true-peak · `verify-bundle` · soft BGM inventory.

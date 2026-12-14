# Publish path

## TikTok / Reels / Shorts (default)

1. Run pipeline until `verified_pack_*.json` exists.
2. Optional offline ship kit (still no keys):
   ```bash
   python -m content_engine copy --pack path/to/verified_pack_….json
   python -m content_engine bundle path/to/video.mp4 --pack path/to/verified_pack_….json --with-copy
   ```
3. Or classic drop: `python -m content_engine export path/to/video.mp4 --pack path/to/verified_pack_….json`
4. Upload the mp4 from `out/ship/` or `out/export/` in the official app/site. Paste caption from `COPY.txt`.

No Playwright. No session cookies. No “auto-post every hour” bots in this repo.

## YouTube (official Data API)

```bash
pip install -e ".[youtube]"
# validate without calling Google:
python -m content_engine youtube out/demo/VIDEO.mp4 --pack out/demo/verified_pack_….json --dry-run
# private upload (default):
python -m content_engine youtube out/demo/VIDEO.mp4 --pack out/demo/verified_pack_….json --privacy private
```

Requires `client_secrets.json` (Google Cloud OAuth desktop client) and writes `token.json` locally — both gitignored.  
Successful upload appends `publish_allow` to `audit.jsonl` (counts toward daily cap).  
Refuse upload if pack gate is not ALLOW. There is no Shorts-specific endpoint — vertical ≤3 min becomes a Short.

## TikTok inbox product path (входящие, не лента)

```bash
# OAuth → Credential Manager (DUP-Presenter/TIKTOK_*), shared with Presenter:
python scripts/tiktok_oauth_helper.py
# Portal redirect URI: https://github.com
# Scopes: user.info.basic,video.upload
python -m content_engine publish probe          # scope / inbox_ready (no upload)
python -m content_engine publish preflight      # daily_cap + min_gap + inbox_ready
python -m content_engine publish next           # hours until --live allowed
python -m content_engine publish inbox          # dry-run (does not clobber last_publish)
python -m content_engine publish inbox --live   # only when preflight ok + you said «залей»
python -m content_engine publish last           # local evidence
python -m content_engine publish fetch          # poll TikTok by publish_id
```

Classic aliases still work (`tiktok … --mode inbox`). Prefer inbox until the TikTok app is audited for feed.
`min_gap_hours` / `max_posts_per_day` in `configs/policy.toml` block `--live` until ok.
Dry-run writes `out/publish/last_dry_run.json` — never overwrites live `last_publish.json`.

## Instagram Reels (official Graph API)

```bash
python -m content_engine instagram out/demo/VIDEO.mp4 --pack out/demo/verified_pack_….json --dry-run
# Live: host mp4 on HTTPS, then:
# set IG_USER_ID / IG_ACCESS_TOKEN
python -m content_engine instagram out/demo/VIDEO.mp4 --pack … --video-url https://example.com/v.mp4 --caption "…"
```

Meta requires a **public HTTPS `video_url`** (local paths refused). Successful publish appends `publish_allow`.

## Local templates (not CapCut)

```bash
python -m content_engine templates              # fixtures/*.json inventory
python -m content_engine templates --to-inbox demo_script
```

Honesty: local JSON scripts only — not CapCut cloud packs / stock beauty.

## Rate limits

`configs/policy.toml`:

- `max_posts_per_day`
- `min_gap_hours` — enforced by `publish preflight` / `publish next` before `--live`

Gate daily cap counts `publish_allow` events only — not every local demo / dry-run.

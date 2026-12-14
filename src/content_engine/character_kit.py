"""Local character style bank + Pillow bust plates (not HeyGen / SadTalker).

Honesty: procedural stylized plates for cartoon/anime/mascot/clay/realistic_stylized.
Optional HeyGen stays in avatar.py. Future GLB/TalkingHead: assets/avatars/*.glb only.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from content_engine.ffmpeg_util import run_ffmpeg
from content_engine.pipeline import PACKAGE_ROOT
from content_engine.visuals import AssetLicense

PREFS_PATH = PACKAGE_ROOT / "out" / "console" / "character_prefs.json"
AVATARS_DIR = PACKAGE_ROOT / "assets" / "avatars"

STYLES: dict[str, dict[str, Any]] = {
    "off": {
        "label": "Off",
        "label_ru": "Выкл",
        "note": "synthetic color bed only",
        "skin": (180, 180, 190),
        "outline": (40, 40, 50),
        "eye_scale": 1.0,
        "cheek": False,
        "soft": False,
        "three": {"mat": "matte", "eyeScale": 1.0, "cheek": False},
    },
    "cartoon": {
        "label": "Cartoon",
        "label_ru": "Мульт",
        "note": "big eyes, bold outline — CapCut cartoon plate class",
        "skin": (255, 214, 170),
        "outline": (30, 30, 40),
        "eye_scale": 1.45,
        "cheek": True,
        "soft": False,
        "three": {"mat": "toon", "eyeScale": 1.45, "cheek": True},
    },
    "anime": {
        "label": "Anime",
        "label_ru": "Аниме",
        "note": "VRoid-inspired proportions (flat color, large iris)",
        "skin": (255, 224, 200),
        "outline": (50, 40, 60),
        "eye_scale": 1.7,
        "cheek": True,
        "soft": False,
        "three": {"mat": "anime", "eyeScale": 1.7, "cheek": True},
    },
    "mascot": {
        "label": "Mascot",
        "label_ru": "Маскот",
        "note": "round animal-ish bust for brand shorts",
        "skin": (255, 160, 80),
        "outline": (80, 40, 10),
        "eye_scale": 1.55,
        "cheek": True,
        "soft": False,
        "three": {"mat": "mascot", "eyeScale": 1.55, "cheek": True},
    },
    "clay": {
        "label": "Clay",
        "label_ru": "Пластилин",
        "note": "soft claymation look",
        "skin": (232, 190, 160),
        "outline": (120, 90, 70),
        "eye_scale": 1.15,
        "cheek": True,
        "soft": True,
        "three": {"mat": "clay", "eyeScale": 1.15, "cheek": True},
    },
    "realistic_stylized": {
        "label": "Realistic stylized",
        "label_ru": "Реализм (стилиз.)",
        "note": "semi-real proportions — NOT HeyGen photoreal DiT",
        "skin": (220, 180, 150),
        "outline": (90, 70, 60),
        "eye_scale": 1.05,
        "cheek": False,
        "soft": True,
        "three": {"mat": "skin", "eyeScale": 1.05, "cheek": False},
    },
}

_EMOTION_MOUTH = {
    "joy": "smile",
    "happy": "smile",
    "fun": "smile",
    "tension": "line",
    "fear": "o",
    "whisper": "small",
    "sad": "frown",
    "anger": "line",
    "neutral": "line",
}

# Named cast for cartoon fixtures / console (local roster, not cloud avatars)
ROSTER: dict[str, dict[str, Any]] = {
    "narrator": {
        "label": "Narrator",
        "label_ru": "Рассказчик",
        "style": "cartoon",
        "gender": None,
        "default_emotion": "calm",
        "line_ru": "В тихом лесу начинается история.",
        "line_en": "A quiet forest story begins.",
    },
    "лиса": {
        "label": "Fox",
        "label_ru": "Лиса",
        "style": "mascot",
        "gender": "female",
        "default_emotion": "joy",
        "aliases": ["fox", "lisa"],
        "line_ru": "Ты слышишь? Кажется, рядом кто-то есть.",
        "line_en": "Do you hear that? Someone is nearby.",
    },
    "зайка": {
        "label": "Bunny",
        "label_ru": "Зайка",
        "style": "anime",
        "gender": "child",
        "default_emotion": "fear",
        "aliases": ["bunny", "rabbit", "zaika"],
        "line_ru": "Мне страшно. Давай лучше спрячемся!",
        "line_en": "I'm scared. Let's hide!",
    },
    "колян": {
        "label": "Kolyan",
        "label_ru": "Колян",
        "style": "realistic_stylized",
        "gender": "male",
        "default_emotion": "joy",
        "aliases": ["kolyan", "коля"],
        "line_ru": "Слушай, вот это было дело…",
        "line_en": "Listen, here's what happened…",
    },
    "серёга": {
        "label": "Seryoga",
        "label_ru": "Серёга",
        "style": "realistic_stylized",
        "gender": "male",
        "default_emotion": "fun",
        "aliases": ["серега", "seryoga", "serge"],
        "line_ru": "Да брось ты, каждый раз одно и то же!",
        "line_en": "Come on, it's the same story every time!",
    },
    "димка": {
        "label": "Dimka",
        "label_ru": "Димка",
        "style": "realistic_stylized",
        "gender": "male",
        "default_emotion": "warm",
        "aliases": ["дима", "dimka", "dima"],
        "line_ru": "Честное слово — я сам видел.",
        "line_en": "Honestly — I saw it myself.",
    },
    "hero": {
        "label": "Hero",
        "label_ru": "Герой",
        "style": "realistic_stylized",
        "gender": "male",
        "default_emotion": "neutral",
        "aliases": ["герой"],
        "line_ru": "Fail-closed: сначала доказательства, потом слова.",
        "line_en": "Fail-closed: evidence first, claims later.",
    },
}

# Rough phoneme→viseme for preview only (not Azure/ARKit accuracy)
_VISEME_MAP = {
    " ": "sil",
    ".": "sil",
    ",": "sil",
    "!": "sil",
    "?": "sil",
    "а": "aa",
    "о": "oh",
    "у": "ou",
    "ы": "ih",
    "э": "E",
    "е": "E",
    "и": "ih",
    "ю": "ou",
    "я": "aa",
    "ё": "oh",
    "м": "PP",
    "п": "PP",
    "б": "PP",
    "ф": "FF",
    "в": "FF",
    "с": "SS",
    "з": "SS",
    "ш": "CH",
    "щ": "CH",
    "ж": "CH",
    "ч": "CH",
    "т": "DD",
    "д": "DD",
    "н": "nn",
    "л": "nn",
    "р": "RR",
    "к": "kk",
    "г": "kk",
    "х": "kk",
    "a": "aa",
    "e": "E",
    "i": "ih",
    "o": "oh",
    "u": "ou",
    "y": "ih",
    "m": "PP",
    "p": "PP",
    "b": "PP",
    "f": "FF",
    "v": "FF",
    "s": "SS",
    "z": "SS",
    "t": "DD",
    "d": "DD",
    "n": "nn",
    "l": "nn",
    "r": "RR",
    "k": "kk",
    "g": "kk",
}


def normalize_speaker_key(speaker: str | None) -> str | None:
    if not speaker:
        return None
    raw = speaker.strip().lower()
    if raw in ROSTER:
        return raw
    for key, meta in ROSTER.items():
        aliases = [a.lower() for a in (meta.get("aliases") or [])]
        if raw == meta.get("label", "").lower() or raw == meta.get("label_ru", "").lower():
            return key
        if raw in aliases:
            return key
    return None


def resolve_roster(speaker: str | None) -> dict[str, Any] | None:
    key = normalize_speaker_key(speaker)
    if not key:
        return None
    row = dict(ROSTER[key])
    row["id"] = key
    return row


def text_to_visemes(text: str, *, ms_per_char: int = 70) -> list[dict[str, Any]]:
    """Cheap local viseme timeline for console Speak preview — not production ARKit."""
    t = 0
    out: list[dict[str, Any]] = []
    for ch in (text or ""):
        vis = _VISEME_MAP.get(ch.lower(), "DD")
        dur = max(40, ms_per_char)
        if vis == "sil":
            dur = max(80, ms_per_char)
        out.append({"viseme": vis, "t_ms": t, "dur_ms": dur, "char": ch})
        t += dur
    if not out:
        out.append({"viseme": "sil", "t_ms": 0, "dur_ms": 200, "char": ""})
    return out


def viseme_open_amount(viseme: str) -> float:
    """0..1 mouth open for procedural preview."""
    table = {
        "sil": 0.0,
        "PP": 0.05,
        "FF": 0.15,
        "TH": 0.2,
        "DD": 0.25,
        "kk": 0.3,
        "CH": 0.35,
        "SS": 0.2,
        "nn": 0.15,
        "RR": 0.25,
        "aa": 0.85,
        "E": 0.55,
        "ih": 0.4,
        "oh": 0.7,
        "ou": 0.65,
    }
    return float(table.get(viseme, 0.3))


# Pillow mouth shapes for lip-animate mp4 frames (coarse — not ARKit)
_VISEME_TO_MOUTH: dict[str, str] = {
    "sil": "line",
    "PP": "small",
    "FF": "small",
    "TH": "small",
    "DD": "line",
    "kk": "o",
    "CH": "smile",
    "SS": "small",
    "nn": "line",
    "RR": "line",
    "aa": "o",
    "E": "smile",
    "ih": "smile",
    "oh": "o",
    "ou": "o",
}


def viseme_to_mouth(viseme: str) -> str:
    """Map rule-based viseme id → Pillow mouth shape for plate frames."""
    return _VISEME_TO_MOUTH.get((viseme or "sil").strip(), "line")


def eye_open_at_ms(
    t_ms: int,
    *,
    period_ms: int = 2600,
    blink_ms: int = 140,
) -> float:
    """Procedural idle blink: 1.0 open → ~0.05 closed. Not ARKit / face-track."""
    if period_ms <= 0 or blink_ms <= 0:
        return 1.0
    phase = int(t_ms) % int(period_ms)
    start = int(period_ms) - int(blink_ms)
    if phase < start:
        return 1.0
    half = max(1, int(blink_ms) // 2)
    mid = start + half
    if phase <= mid:
        return max(0.05, 1.0 - (phase - start) / half)
    return max(0.05, (phase - mid) / max(int(blink_ms) - half, 1))


def _mouth_at_ms(visemes: list[dict[str, Any]], t_ms: int) -> str:
    if not visemes:
        return "line"
    cur = visemes[0]
    for v in visemes:
        if int(v.get("t_ms", 0)) <= t_ms:
            cur = v
        else:
            break
    return viseme_to_mouth(str(cur.get("viseme") or "sil"))


# Candidate morph target names (Oculus visemes + common ARKit) — first match wins per role
_MORPH_CANDIDATES: dict[str, list[str]] = {
    "sil": ["viseme_sil", "mouthClose", "Mouth_Close"],
    "PP": ["viseme_PP", "mouthPucker", "Mouth_Pucker"],
    "FF": ["viseme_FF", "mouthFunnel", "Mouth_Funnel"],
    "TH": ["viseme_TH", "tongueOut"],
    "DD": ["viseme_DD", "mouthShrugLower"],
    "kk": ["viseme_kk", "jawOpen"],
    "CH": ["viseme_CH", "mouthShrugUpper"],
    "SS": ["viseme_SS", "mouthSmile"],
    "nn": ["viseme_nn", "mouthLowerDownLeft", "mouthLowerDownRight"],
    "RR": ["viseme_RR", "mouthRollLower"],
    "aa": ["viseme_aa", "jawOpen", "mouthOpen", "Mouth_Open", "A"],
    "E": ["viseme_E", "mouthSmileLeft", "mouthSmileRight", "E"],
    "ih": ["viseme_I", "mouthSmile", "I"],
    "oh": ["viseme_O", "mouthFunnel", "O", "jawForward"],
    "ou": ["viseme_U", "mouthPucker", "U"],
}


def resolve_morph_targets(available: list[str] | set[str]) -> dict[str, str | None]:
    """Map our viseme ids → actual morph name present on a GLB (or None)."""
    avail = {a: a for a in available}
    lower = {a.lower(): a for a in available}
    out: dict[str, str | None] = {}
    for vis, cands in _MORPH_CANDIDATES.items():
        hit = None
        for c in cands:
            if c in avail:
                hit = c
                break
            if c.lower() in lower:
                hit = lower[c.lower()]
                break
        out[vis] = hit
    return out


def morph_weights_for_viseme(
    viseme: str,
    morph_map: dict[str, str | None],
    *,
    amount: float | None = None,
) -> dict[str, float]:
    """Sparse weights to apply on morph targets for one viseme frame."""
    open_amt = viseme_open_amount(viseme) if amount is None else float(amount)
    # reset all mapped morphs to 0, then set active
    weights = {name: 0.0 for name in morph_map.values() if name}
    active = morph_map.get(viseme)
    if active:
        weights[active] = open_amt
    # always try jawOpen companion for open vowels
    if viseme in {"aa", "oh", "ou", "E"} and morph_map.get("aa"):
        jaw = morph_map.get("aa")
        if jaw and jaw != active:
            weights[jaw] = max(weights.get(jaw, 0.0), open_amt * 0.6)
    return weights


# ARKit-ish expression morphs layered under lip visemes
_EMOTION_MORPH_CANDIDATES: dict[str, list[tuple[str, float]]] = {
    "joy": [
        ("mouthSmile", 0.55),
        ("mouthSmileLeft", 0.45),
        ("mouthSmileRight", 0.45),
        ("cheekSquintLeft", 0.25),
        ("cheekSquintRight", 0.25),
        ("eyeSquintLeft", 0.2),
        ("eyeSquintRight", 0.2),
    ],
    "happy": [("mouthSmile", 0.55), ("mouthSmileLeft", 0.45), ("mouthSmileRight", 0.45)],
    "fun": [("mouthSmile", 0.5), ("mouthSmileLeft", 0.4), ("mouthSmileRight", 0.4)],
    "sad": [
        ("mouthFrown", 0.5),
        ("mouthFrownLeft", 0.45),
        ("mouthFrownRight", 0.45),
        ("browInnerUp", 0.35),
        ("browDownLeft", 0.2),
        ("browDownRight", 0.2),
    ],
    "fear": [
        ("eyeWideLeft", 0.55),
        ("eyeWideRight", 0.55),
        ("browInnerUp", 0.45),
        ("mouthOpen", 0.25),
        ("jawOpen", 0.2),
    ],
    "tension": [("browDownLeft", 0.4), ("browDownRight", 0.4), ("mouthPressLeft", 0.3), ("mouthPressRight", 0.3)],
    "anger": [("browDownLeft", 0.55), ("browDownRight", 0.55), ("mouthPressLeft", 0.35), ("mouthPressRight", 0.35)],
    "whisper": [("mouthClose", 0.35), ("eyeSquintLeft", 0.15), ("eyeSquintRight", 0.15)],
    "warm": [("mouthSmile", 0.25), ("mouthSmileLeft", 0.2), ("mouthSmileRight", 0.2)],
    "calm": [],
    "neutral": [],
}


def resolve_emotion_morphs(available: list[str] | set[str]) -> dict[str, list[tuple[str, float]]]:
    """For each emotion, list (morph_name, weight) that exist on the GLB."""
    lower = {a.lower(): a for a in available}
    out: dict[str, list[tuple[str, float]]] = {}
    for emo, pairs in _EMOTION_MORPH_CANDIDATES.items():
        hits: list[tuple[str, float]] = []
        for name, w in pairs:
            real = lower.get(name.lower())
            if real:
                hits.append((real, w))
        out[emo] = hits
    return out


def morph_weights_for_emotion(
    emotion: str | None,
    emotion_map: dict[str, list[tuple[str, float]]],
) -> dict[str, float]:
    emo = (emotion or "neutral").strip().lower()
    weights: dict[str, float] = {}
    for name, w in emotion_map.get(emo) or emotion_map.get("neutral") or []:
        weights[name] = max(weights.get(name, 0.0), float(w))
    return weights


def merge_morph_weights(*layers: dict[str, float]) -> dict[str, float]:
    merged: dict[str, float] = {}
    for layer in layers:
        for k, v in (layer or {}).items():
            merged[k] = max(merged.get(k, 0.0), float(v))
    return merged


def default_prefs() -> dict[str, Any]:
    return {
        "default_style": "cartoon",
        "enabled": True,
        "selected_glb": None,
        "layout": "pip",
        "lip_animate": True,
        "blink_idle": True,
        "honesty": (
            "Local Character Kit = Pillow plates + procedural 3D preview. "
            "Not HeyGen Avatar V / Synthesia / SadTalker GPU. "
            "Optional cloud: avatar.py + HEYGEN_API_KEY. "
            "GLB: drop Mixamo-compatible .glb into assets/avatars/ for Three.js preview. "
            "lip_animate = rule-based mouth frames in mp4 — not ARKit accuracy. "
            "blink_idle = procedural eye blink — not face-track / TalkingHead."
        ),
    }


def load_prefs() -> dict[str, Any]:
    base = default_prefs()
    if PREFS_PATH.is_file():
        try:
            data = json.loads(PREFS_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("default_style") in STYLES:
                    base["default_style"] = data["default_style"]
                if "enabled" in data:
                    base["enabled"] = bool(data["enabled"])
                if data.get("selected_glb"):
                    base["selected_glb"] = str(data["selected_glb"])
                if data.get("layout") in {"pip", "full"}:
                    base["layout"] = str(data["layout"])
                if "lip_animate" in data:
                    base["lip_animate"] = bool(data["lip_animate"])
                if "blink_idle" in data:
                    base["blink_idle"] = bool(data["blink_idle"])
        except (OSError, json.JSONDecodeError):
            pass
    # drop stale glb selection
    if base.get("selected_glb"):
        cand = PACKAGE_ROOT / str(base["selected_glb"]).replace("\\", "/")
        if not cand.is_file():
            base["selected_glb"] = None
    return base


def save_prefs(patch: dict[str, Any]) -> dict[str, Any]:
    cur = load_prefs()
    if patch.get("default_style") in STYLES:
        cur["default_style"] = str(patch["default_style"])
    if "enabled" in patch:
        cur["enabled"] = bool(patch["enabled"])
    if patch.get("layout") in {"pip", "full"}:
        cur["layout"] = str(patch["layout"])
    if "lip_animate" in patch:
        cur["lip_animate"] = bool(patch["lip_animate"])
    if "blink_idle" in patch:
        cur["blink_idle"] = bool(patch["blink_idle"])
    if "selected_glb" in patch:
        rel = patch.get("selected_glb")
        if rel in (None, "", "none", "procedural"):
            cur["selected_glb"] = None
        else:
            rel_s = str(rel).replace("\\", "/").lstrip("/")
            cand = (PACKAGE_ROOT / rel_s).resolve()
            try:
                if AVATARS_DIR.resolve() in cand.parents and cand.is_file() and cand.suffix.lower() == ".glb":
                    cur["selected_glb"] = str(cand.relative_to(PACKAGE_ROOT)).replace("\\", "/")
                else:
                    return {"ok": False, "error": "selected_glb must be under assets/avatars/*.glb", "prefs": cur}
            except OSError:
                return {"ok": False, "error": "invalid selected_glb path", "prefs": cur}
    PREFS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PREFS_PATH.write_text(json.dumps(cur, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "prefs": cur}


def list_glb_avatars() -> list[dict[str, str]]:
    AVATARS_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, str]] = []
    for p in sorted(AVATARS_DIR.glob("*.glb")):
        rows.append(
            {
                "name": p.name,
                "rel": str(p.relative_to(PACKAGE_ROOT)).replace("\\", "/"),
            }
        )
    return rows


def catalog() -> dict[str, Any]:
    prefs = load_prefs()
    return {
        "ok": True,
        "honesty": prefs["honesty"],
        "inspired_by": [
            "CapCut Dreamina — style identity bank (plates, not Gen claim)",
            "VRoid / TalkingHead — anime 3D path when .glb present",
            "Ready Player Me — semi-real GLB (future slot)",
            "HeyGen / Synthesia — optional cloud DiT via avatar.py only",
        ],
        "styles": {
            k: {
                "label": v["label"],
                "label_ru": v["label_ru"],
                "note": v["note"],
                "three": v["three"],
            }
            for k, v in STYLES.items()
        },
        "roster": {
            k: {
                "label": v["label"],
                "label_ru": v["label_ru"],
                "style": v["style"],
                "gender": v.get("gender"),
                "default_emotion": v.get("default_emotion"),
                "line_ru": v.get("line_ru"),
                "line_en": v.get("line_en"),
            }
            for k, v in ROSTER.items()
        },
        "prefs": prefs,
        "glb_avatars": list_glb_avatars(),
        "glb_hint": "Drop Mixamo-compatible GLB with ARKit/Oculus visemes into assets/avatars/ for mesh preview; lip-sync is local approx visemes for now.",
        "viseme_note": "text_to_visemes = rule-based preview only — not Azure/ARKit/TalkingHead accuracy",
    }


def resolve_style(
    *,
    scene_style: str | None = None,
    script_style: str | None = None,
    brand_style: str | None = None,
    prefs_style: str | None = None,
    speaker: str | None = None,
) -> str:
    roster = resolve_roster(speaker)
    roster_style = roster.get("style") if roster else None
    for cand in (scene_style, roster_style, script_style, brand_style, prefs_style, "cartoon"):
        if cand and str(cand).strip().lower() in STYLES:
            return str(cand).strip().lower()
    return "cartoon"


def _speaker_palette(speaker: str | None) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    seed = hashlib.sha256((speaker or "narrator").encode("utf-8")).hexdigest()
    h = int(seed[:8], 16)
    hair = ((h >> 16) & 0x7F) + 40, ((h >> 8) & 0x5F) + 30, (h & 0x4F) + 20
    shirt = ((h >> 12) & 0x7F) + 50, ((h >> 4) & 0x9F) + 60, (h & 0xFF)
    return hair, shirt


def _bg_rgb_from_query(visual_query: str | None, speaker: str | None, style: str) -> tuple[int, int, int]:
    q = (visual_query or "").lower()
    # Warm kitchen / feast interiors for застолье plates
    if any(
        k in q
        for k in (
            "feast",
            "table",
            "застоль",
            "стол",
            "выпив",
            "kitchen",
            "toast",
            "bottle",
            "друз",
        )
    ):
        return (48, 32, 28)
    if visual_query:
        try:
            from content_engine.visuals import _color_for

            hx = _color_for(visual_query).replace("0x", "").replace("#", "")
            if len(hx) >= 6:
                return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
        except Exception:  # noqa: BLE001
            pass
    digest = hashlib.sha256(f"{speaker}-{style}".encode()).hexdigest()
    return (
        20 + (int(digest[0:2], 16) % 40),
        24 + (int(digest[2:4], 16) % 50),
        40 + (int(digest[4:6], 16) % 80),
    )


def _is_feast_query(visual_query: str | None) -> bool:
    q = (visual_query or "").lower()
    return any(
        k in q
        for k in (
            "feast",
            "table",
            "застоль",
            "стол",
            "выпив",
            "toast",
            "bottle",
            "kitchen",
            "друз",
            "ensemble",
            "group",
            "трое",
            "southpark",
            "cast_table",
        )
    )


def _is_anime_pool_query(visual_query: str | None) -> bool:
    q = (visual_query or "").lower()
    return any(
        k in q
        for k in (
            "anime_pool",
            "anime pool",
            "аниме бассейн",
            "anime summer",
            "anime friends pool",
        )
    )


def _is_ensemble_query(visual_query: str | None) -> bool:
    """Wide table shot with several characters (South-Park-class group plate)."""
    q = (visual_query or "").lower()
    if _is_anime_pool_query(visual_query) or _is_cinematic_drama_query(visual_query):
        return False
    return any(
        k in q
        for k in (
            "ensemble",
            "group",
            "трое",
            "southpark",
            "cast_table",
            "wide table",
            "за столом втроём",
            "за столом втроем",
            "друзья за столом",
        )
    )


def _is_cinematic_drama_query(visual_query: str | None) -> bool:
    """Vertical micro-drama / short-drama cinematic plate (best-effort local)."""
    q = (visual_query or "").lower()
    return any(
        k in q
        for k in (
            "shortdrama",
            "short_drama",
            "cinematic_drama",
            "microdrama",
            "кинодрама",
            "short drama",
            "guards",
            "master hall",
            "dramatic hall",
        )
    )


def _sp_mouth(
    draw: Any,
    *,
    cx: int,
    cy: int,
    face_r: int,
    mouth: str,
    outline: tuple[int, int, int],
    open_wide: bool,
) -> None:
    my = cy + int(face_r * 0.42)
    mw = int(face_r * (0.42 if open_wide else 0.32))
    if mouth == "smile":
        draw.arc(
            [cx - mw, my - mw // 2, cx + mw, my + mw],
            start=15,
            end=165,
            fill=outline,
            width=max(4, face_r // 12),
        )
    elif mouth == "o" or open_wide:
        or_ = int(face_r * (0.22 if open_wide else 0.14))
        draw.ellipse(
            [cx - or_, my - or_ // 2, cx + or_, my + or_],
            fill=(40, 20, 20),
            outline=outline,
            width=max(2, face_r // 16),
        )
    elif mouth == "frown":
        draw.arc(
            [cx - mw, my, cx + mw, my + mw],
            start=200,
            end=340,
            fill=outline,
            width=max(4, face_r // 12),
        )
    else:
        draw.line(
            [cx - mw // 2, my, cx + mw // 2, my],
            fill=outline,
            width=max(4, face_r // 12),
        )


def _draw_sp_bust(
    draw: Any,
    *,
    cx: int,
    cy: int,
    face_r: int,
    skin: tuple[int, int, int],
    hair: tuple[int, int, int],
    shirt: tuple[int, int, int],
    outline: tuple[int, int, int],
    mouth: str,
    eye_open: float,
    speaking: bool,
    hat: str | None = None,
) -> None:
    """South-Park-class construction-paper bust (local homage, not Comedy Central IP)."""
    # torso
    torso_top = cy + int(face_r * 0.85)
    draw.polygon(
        [
            (cx - int(face_r * 1.15), torso_top),
            (cx + int(face_r * 1.15), torso_top),
            (cx + int(face_r * 1.45), cy + int(face_r * 2.6)),
            (cx - int(face_r * 1.45), cy + int(face_r * 2.6)),
        ],
        fill=shirt,
        outline=outline,
        width=max(3, face_r // 14),
    )
    # round head
    ow = max(4, face_r // 10)
    draw.ellipse(
        [cx - face_r, cy - face_r, cx + face_r, cy + face_r],
        fill=skin,
        outline=outline,
        width=ow,
    )
    # hair / hat
    if hat == "beanie":
        draw.ellipse(
            [cx - int(face_r * 0.95), cy - int(face_r * 1.25), cx + int(face_r * 0.95), cy - int(face_r * 0.15)],
            fill=hair,
            outline=outline,
            width=ow,
        )
        draw.rectangle(
            [cx - int(face_r * 0.92), cy - int(face_r * 0.55), cx + int(face_r * 0.92), cy - int(face_r * 0.2)],
            fill=hair,
        )
    else:
        draw.ellipse(
            [cx - int(face_r * 0.92), cy - int(face_r * 1.15), cx + int(face_r * 0.92), cy - int(face_r * 0.25)],
            fill=hair,
            outline=outline,
            width=max(2, face_r // 16),
        )
    # eyes — big SP whites
    eye_w = int(face_r * 0.34)
    eye_h = int(face_r * 0.30)
    ey = cy - int(face_r * 0.05)
    open_amt = max(0.05, min(1.0, float(eye_open)))
    for side in (-1, 1):
        ex = cx + side * int(face_r * 0.36)
        if open_amt < 0.35:
            draw.line([ex - eye_w, ey, ex + eye_w, ey], fill=outline, width=max(3, face_r // 12))
        else:
            eh = max(2, int(eye_h * open_amt))
            draw.ellipse(
                [ex - eye_w, ey - eh, ex + eye_w, ey + eh],
                fill=(255, 255, 255),
                outline=outline,
                width=max(2, face_r // 18),
            )
            pr = max(3, int(eh * 0.35))
            draw.ellipse([ex - pr // 2, ey - pr // 2, ex + pr // 2, ey + pr // 2], fill=(20, 20, 20))
    _sp_mouth(
        draw,
        cx=cx,
        cy=cy,
        face_r=face_r,
        mouth=mouth,
        outline=outline,
        open_wide=speaking and mouth in {"o", "smile", "line", "small"},
    )
    if speaking:
        # soft spotlight ring
        draw.ellipse(
            [cx - face_r - 8, cy - face_r - 8, cx + face_r + 8, cy + face_r + 8],
            outline=(255, 220, 120),
            width=max(3, face_r // 16),
        )


def render_table_ensemble_plate(
    out_png: Path,
    *,
    width: int,
    height: int,
    speaker: str | None = None,
    emotion: str | None = None,
    mouth_override: str | None = None,
    eye_open: float = 1.0,
    visual_query: str | None = None,
) -> Path:
    """Cinematic wide plate: 3 friends at one table (South-Park-class group shot)."""
    from PIL import Image, ImageDraw, ImageFont

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # night kitchen / feast room
    img = Image.new("RGB", (width, height), (28, 22, 36))
    draw = ImageDraw.Draw(img)
    # back wall panels
    draw.rectangle([0, 0, width, int(height * 0.62)], fill=(54, 38, 48))
    for i in range(6):
        x = int(width * (0.08 + i * 0.15))
        draw.line([x, 40, x, int(height * 0.55)], fill=(42, 28, 36), width=6)
    # ceiling lamp
    draw.ellipse(
        [width // 2 - 70, 40, width // 2 + 70, 120],
        fill=(255, 210, 120),
        outline=(180, 140, 60),
        width=4,
    )
    draw.rectangle([width // 2 - 8, 0, width // 2 + 8, 50], fill=(90, 70, 50))
    # floor
    draw.rectangle([0, int(height * 0.62), width, height], fill=(36, 28, 24))

    cast = [
        {
            "id": "колян",
            "aliases": {"колян", "kolyan", "коля"},
            "label": "Колян",
            "skin": (255, 214, 170),
            "hair": (60, 40, 30),
            "shirt": (70, 120, 200),
            "hat": None,
            "x": 0.22,
        },
        {
            "id": "серёга",
            "aliases": {"серёга", "серега", "seryoga", "serge"},
            "label": "Серёга",
            "skin": (240, 200, 160),
            "hair": (30, 30, 35),
            "shirt": (200, 70, 60),
            "hat": "beanie",
            "x": 0.50,
        },
        {
            "id": "димка",
            "aliases": {"димка", "дима", "dimka", "dima"},
            "label": "Димка",
            "skin": (255, 224, 190),
            "hair": (120, 70, 40),
            "shirt": (60, 150, 90),
            "hat": None,
            "x": 0.78,
        },
    ]
    who = (speaker or "").strip().lower()
    active = None
    for c in cast:
        if who in c["aliases"] or who == c["id"]:
            active = c["id"]
            break
    if active is None and who in {"narrator", "рассказчик", "голос", ""}:
        active = None  # all quiet / ambient
    emo = (emotion or "neutral").strip().lower()
    mouth = mouth_override or _EMOTION_MOUTH.get(emo, "line")
    outline = (25, 20, 30)
    face_r = int(min(width, height) * 0.125)
    cy = int(height * 0.48)

    for c in cast:
        speaking = active == c["id"]
        cx = int(width * float(c["x"]))
        # slight lean toward camera when speaking
        cy_i = cy - (18 if speaking else 0)
        r = int(face_r * (1.08 if speaking else 1.0))
        _draw_sp_bust(
            draw,
            cx=cx,
            cy=cy_i,
            face_r=r,
            skin=c["skin"],
            hair=c["hair"],
            shirt=c["shirt"],
            outline=outline,
            mouth=mouth if speaking else "line",
            eye_open=eye_open if speaking else min(1.0, float(eye_open) + 0.15),
            speaking=speaking,
            hat=c.get("hat"),
        )
        # name tags under faces (above table)
        try:
            font = ImageFont.truetype("arial.ttf", max(16, width // 36))
        except OSError:
            font = ImageFont.load_default()
        label = c["label"]
        tb = draw.textbbox((0, 0), label, font=font)
        tw = tb[2] - tb[0]
        tx = cx - tw // 2
        ty = cy + int(face_r * 1.55)
        pad = 6
        draw.rounded_rectangle(
            [tx - pad, ty - 2, tx + tw + pad, ty + (tb[3] - tb[1]) + 6],
            radius=8,
            fill=(0, 0, 0) if speaking else (20, 20, 28),
        )
        draw.text((tx, ty), label, fill=(255, 230, 120) if speaking else (230, 230, 235), font=font)

    # table in front of everyone
    ty = int(height * 0.68)
    draw.polygon(
        [(0, ty + 50), (width, ty + 50), (width, height), (0, height)],
        fill=(96, 58, 36),
    )
    draw.rectangle([0, ty, width, ty + 56], fill=(138, 90, 58))
    for i in range(7):
        y = ty + 8 + i * 7
        draw.line([12, y, width - 12, y + (i % 2)], fill=(100, 62, 40), width=2)
    # bottle center + three glasses
    bx, by = width // 2, ty - 4
    draw.rounded_rectangle(
        [bx - 28, by - 150, bx + 28, by],
        radius=10,
        fill=(40, 110, 60),
        outline=outline,
        width=3,
    )
    draw.rectangle([bx - 12, by - 190, bx + 12, by - 150], fill=(40, 110, 60), outline=outline, width=2)
    draw.ellipse([bx - 14, by - 200, bx + 14, by - 178], fill=(30, 80, 45), outline=outline, width=2)
    for gx in (int(width * 0.28), int(width * 0.50), int(width * 0.72)):
        draw.polygon(
            [(gx - 22, by), (gx + 22, by), (gx + 15, by - 70), (gx - 15, by - 70)],
            fill=(210, 230, 235),
            outline=outline,
            width=2,
        )
        draw.rectangle([gx - 12, by - 48, gx + 12, by - 8], fill=(210, 170, 70))

    # title strip for cinematic feel
    title = "ЗАСТОЛЬЕ"
    try:
        tfont = ImageFont.truetype("arial.ttf", max(22, width // 22))
    except OSError:
        tfont = ImageFont.load_default()
    tb = draw.textbbox((0, 0), title, font=tfont)
    tw = tb[2] - tb[0]
    draw.rounded_rectangle(
        [width // 2 - tw // 2 - 18, 28, width // 2 + tw // 2 + 18, 28 + (tb[3] - tb[1]) + 16],
        radius=12,
        fill=(0, 0, 0),
    )
    draw.text((width // 2 - tw // 2, 36), title, fill=(255, 240, 200), font=tfont)

    # honesty micro-note baked lightly into query unused; keep plate clean
    _ = visual_query
    img.save(out_png, format="PNG")
    return out_png


def _paint_feast_wall(img: Any, *, width: int, height: int) -> Any:
    """Warm kitchen wall + lamp glow behind the cast."""
    from PIL import Image, ImageDraw

    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, height], fill=(62, 42, 36))
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i, a in enumerate((55, 32, 18)):
        r = int(width * (0.55 - i * 0.1))
        gd.ellipse(
            [
                width // 2 - r,
                int(height * 0.06) - r // 4,
                width // 2 + r,
                int(height * 0.42) + r // 5,
            ],
            fill=(255, 170, 80, a),
        )
    return Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")


def _paint_feast_table(img: Any, *, width: int, height: int, speaker: str | None) -> Any:
    """Wood table + glasses/bottle drawn in front of the torso."""
    from PIL import ImageDraw

    draw = ImageDraw.Draw(img)
    ty = int(height * 0.72)
    draw.polygon(
        [(0, ty + 36), (width, ty + 36), (width, height), (0, height)],
        fill=(86, 52, 34),
    )
    draw.rectangle([0, ty, width, ty + 42], fill=(124, 82, 54))
    for i in range(5):
        y = ty + 6 + i * 7
        draw.line([16, y, width - 16, y + (i % 2)], fill=(72, 44, 28), width=2)
    who = (speaker or "").strip().lower()
    bx = int(width * (0.82 if who in {"серёга", "серега", "seryoga"} else 0.14))
    by = ty - 4
    draw.rounded_rectangle(
        [bx - 24, by - 130, bx + 24, by],
        radius=8,
        fill=(36, 88, 52),
        outline=(18, 40, 24),
        width=2,
    )
    draw.rectangle([bx - 10, by - 168, bx + 10, by - 130], fill=(36, 88, 52))
    draw.ellipse([bx - 12, by - 178, bx + 12, by - 158], fill=(28, 68, 42))
    # glasses left/right of speaker so face stays clear
    for gx in (int(width * 0.30), int(width * 0.70)):
        draw.polygon(
            [(gx - 18, by), (gx + 18, by), (gx + 12, by - 58), (gx - 12, by - 58)],
            fill=(200, 218, 228),
            outline=(80, 100, 110),
        )
        draw.rectangle([gx - 10, by - 38, gx + 10, by - 4], fill=(188, 148, 72))
    return img


def render_anime_pool_plate(
    out_png: Path,
    *,
    width: int,
    height: int,
    speaker: str | None = None,
    emotion: str | None = None,
    mouth_override: str | None = None,
    eye_open: float = 1.0,
    visual_query: str | None = None,
) -> Path:
    """Anime-class summer pool trio — local Pillow homage, not studio anime."""
    from PIL import Image, ImageDraw, ImageFont

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (width, height), (120, 190, 255))
    draw = ImageDraw.Draw(img)
    # sky gradient bands
    for i in range(10):
        y0 = int(height * i / 20)
        y1 = int(height * (i + 1) / 20)
        draw.rectangle([0, y0, width, y1], fill=(110 + i * 8, 180 + i * 4, 255))
    # sun
    draw.ellipse([width - 220, 40, width - 40, 220], fill=(255, 230, 120))
    # water
    wy = int(height * 0.58)
    draw.rectangle([0, wy, width, height], fill=(40, 150, 210))
    for i in range(8):
        y = wy + 20 + i * 28
        draw.arc([20, y, width - 20, y + 40], start=0, end=180, fill=(90, 200, 240), width=3)
    # pool edge
    draw.rectangle([0, wy - 18, width, wy + 8], fill=(230, 220, 200))
    # palms (simple)
    for px in (80, width - 100):
        draw.line([px, wy - 10, px, 180], fill=(90, 60, 40), width=10)
        for a in (-40, -10, 20, 50):
            draw.line([px, 190, px + a, 120], fill=(40, 140, 70), width=8)

    cast = [
        {
            "id": "колян",
            "aliases": {"колян", "kolyan"},
            "label": "Колян",
            "skin": (255, 224, 200),
            "hair": (40, 30, 50),
            "shirt": (70, 140, 255),
            "x": 0.22,
        },
        {
            "id": "серёга",
            "aliases": {"серёга", "серега", "seryoga"},
            "label": "Серёга",
            "skin": (255, 214, 190),
            "hair": (20, 20, 25),
            "shirt": (255, 90, 90),
            "x": 0.50,
        },
        {
            "id": "димка",
            "aliases": {"димка", "дима", "dimka"},
            "label": "Димка",
            "skin": (255, 230, 210),
            "hair": (90, 55, 40),
            "shirt": (80, 200, 120),
            "x": 0.78,
        },
    ]
    who = (speaker or "").strip().lower()
    active = None
    for c in cast:
        if who in c["aliases"] or who == c["id"]:
            active = c["id"]
            break
    emo = (emotion or "neutral").strip().lower()
    mouth = mouth_override or _EMOTION_MOUTH.get(emo, "smile")
    outline = (40, 30, 50)
    face_r = int(min(width, height) * 0.12)
    cy = int(height * 0.42)

    for c in cast:
        speaking = active == c["id"]
        cx = int(width * float(c["x"]))
        cy_i = cy - (14 if speaking else 0)
        r = int(face_r * (1.06 if speaking else 1.0))
        # torso in water
        draw.polygon(
            [
                (cx - int(r * 1.2), cy_i + int(r * 0.9)),
                (cx + int(r * 1.2), cy_i + int(r * 0.9)),
                (cx + int(r * 1.4), wy + 40),
                (cx - int(r * 1.4), wy + 40),
            ],
            fill=c["shirt"],
            outline=outline,
            width=3,
        )
        # head
        draw.ellipse([cx - r, cy_i - r, cx + r, cy_i + r], fill=c["skin"], outline=outline, width=4)
        # anime hair
        draw.ellipse(
            [cx - int(r * 1.05), cy_i - int(r * 1.25), cx + int(r * 1.05), cy_i - int(r * 0.1)],
            fill=c["hair"],
            outline=outline,
            width=3,
        )
        draw.ellipse(
            [cx - int(r * 1.15), cy_i - int(r * 0.3), cx - int(r * 0.45), cy_i + int(r * 0.7)],
            fill=c["hair"],
        )
        draw.ellipse(
            [cx + int(r * 0.45), cy_i - int(r * 0.3), cx + int(r * 1.15), cy_i + int(r * 0.7)],
            fill=c["hair"],
        )
        # big anime eyes
        open_amt = max(0.05, min(1.0, float(eye_open)))
        for side in (-1, 1):
            ex = cx + side * int(r * 0.38)
            ey = cy_i - int(r * 0.05)
            ew, eh = int(r * 0.36), max(2, int(r * 0.42 * open_amt))
            if open_amt < 0.35:
                draw.line([ex - ew, ey, ex + ew, ey], fill=outline, width=4)
            else:
                draw.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=(255, 255, 255), outline=outline, width=3)
                ir = max(4, int(eh * 0.55))
                draw.ellipse([ex - ir, ey - ir // 2, ex + ir, ey + ir], fill=(60, 100, 200))
                draw.ellipse([ex - ir // 3, ey - ir // 2, ex + ir // 4, ey], fill=(255, 255, 255))
        # blush
        for side in (-1, 1):
            bx = cx + side * int(r * 0.55)
            by = cy_i + int(r * 0.28)
            draw.ellipse([bx - 10, by - 6, bx + 10, by + 6], fill=(255, 160, 160))
        # mouth
        m = mouth if speaking else "smile"
        my = cy_i + int(r * 0.45)
        if speaking:
            or_ = int(r * 0.18)
            draw.ellipse([cx - or_, my - or_ // 2, cx + or_, my + or_], fill=(40, 20, 30), outline=outline, width=2)
        else:
            draw.arc([cx - int(r * 0.35), my - 8, cx + int(r * 0.35), my + 18], start=20, end=160, fill=outline, width=4)
        if speaking:
            draw.ellipse([cx - r - 8, cy_i - r - 8, cx + r + 8, cy_i + r + 8], outline=(255, 220, 80), width=4)
        try:
            font = ImageFont.truetype("arial.ttf", max(16, width // 34))
        except OSError:
            font = ImageFont.load_default()
        tb = draw.textbbox((0, 0), c["label"], font=font)
        tw = tb[2] - tb[0]
        tx = cx - tw // 2
        ty = wy + 50
        draw.rounded_rectangle([tx - 6, ty, tx + tw + 6, ty + (tb[3] - tb[1]) + 8], radius=8, fill=(0, 0, 0))
        draw.text((tx, ty + 2), c["label"], fill=(255, 240, 150) if speaking else (255, 255, 255), font=font)

    title = "АНИМЕ · БАССЕЙН"
    try:
        tfont = ImageFont.truetype("arial.ttf", max(20, width // 26))
    except OSError:
        tfont = ImageFont.load_default()
    tb = draw.textbbox((0, 0), title, font=tfont)
    tw = tb[2] - tb[0]
    draw.rounded_rectangle(
        [width // 2 - tw // 2 - 14, 28, width // 2 + tw // 2 + 14, 28 + (tb[3] - tb[1]) + 14],
        radius=12,
        fill=(0, 0, 0),
    )
    draw.text((width // 2 - tw // 2, 34), title, fill=(255, 240, 200), font=tfont)
    _ = visual_query
    img.save(out_png, format="PNG")
    return out_png


def render_cinematic_drama_plate(
    out_png: Path,
    *,
    width: int,
    height: int,
    speaker: str | None = None,
    emotion: str | None = None,
    mouth_override: str | None = None,
    eye_open: float = 1.0,
    visual_query: str | None = None,
) -> Path:
    """Best-effort vertical micro-drama plate — NOT Seedance/HeyGen photoreal.

    Tall stylized figures, dramatic hall, multi-cast + action lean.
    """
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (width, height), (12, 10, 18))
    draw = ImageDraw.Draw(img)
    q = (visual_query or "").lower()
    # deep hall gradient via stacked rects
    for i in range(14):
        y0 = int(height * i / 14)
        y1 = int(height * (i + 1) / 14)
        shade = 14 + i * 3
        draw.rectangle([0, y0, width, y1], fill=(shade, shade - 2, shade + 8))
    # pillars
    for px in (int(width * 0.12), int(width * 0.88)):
        draw.rectangle([px - 28, 0, px + 28, int(height * 0.78)], fill=(38, 32, 48))
        draw.rectangle([px - 36, int(height * 0.78), px + 36, int(height * 0.82)], fill=(55, 45, 40))
    # torch glows
    for tx in (int(width * 0.22), int(width * 0.78)):
        for r, a in ((120, 50), (70, 70), (40, 100)):
            glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            gd.ellipse([tx - r, 80 - r // 2, tx + r, 80 + r], fill=(255, 140, 40, a))
            img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
        draw = ImageDraw.Draw(img)
        draw.polygon([(tx - 8, 40), (tx + 8, 40), (tx + 4, 95), (tx - 4, 95)], fill=(255, 160, 60))
    # floor
    fy = int(height * 0.78)
    draw.polygon([(0, fy), (width, fy), (width, height), (0, height)], fill=(28, 22, 30))
    draw.line([0, fy, width, fy], fill=(70, 55, 45), width=4)

    cast = [
        {
            "id": "страж1",
            "aliases": {"страж1", "guard1", "страж", "guard"},
            "label": "Страж",
            "skin": (210, 175, 145),
            "hair": (35, 30, 28),
            "shirt": (70, 75, 90),
            "x": 0.22,
            "role": "guard",
        },
        {
            "id": "мастер",
            "aliases": {"мастер", "master", "финн", "гостя", "гость"},
            "label": "Мастер",
            "skin": (225, 190, 160),
            "hair": (25, 22, 30),
            "shirt": (45, 55, 95),
            "x": 0.50,
            "role": "master",
        },
        {
            "id": "страж2",
            "aliases": {"страж2", "guard2"},
            "label": "Страж",
            "skin": (200, 165, 140),
            "hair": (50, 40, 35),
            "shirt": (65, 70, 85),
            "x": 0.78,
            "role": "guard",
        },
    ]
    who = (speaker or "").strip().lower()
    active = None
    for c in cast:
        if who in c["aliases"] or who == c["id"]:
            active = c["id"]
            break
    if "guard" in who or who == "страж":
        active = "страж1"
    emo = (emotion or "neutral").strip().lower()
    mouth = mouth_override or _EMOTION_MOUTH.get(emo, "line")
    action = any(k in q for k in ("fight", "удар", "action", "decimat", "блок", "confrontation"))

    def _figure(c: dict[str, Any], speaking: bool) -> None:
        cx = int(width * float(c["x"]))
        # camera push on speaker
        scale = 1.12 if speaking else 1.0
        head_r = int(min(width, height) * 0.095 * scale)
        # feet on floor
        foot_y = fy - 8
        body_h = int(height * 0.42 * scale)
        hip_y = foot_y - int(body_h * 0.35)
        head_cy = foot_y - body_h + head_r
        lean = 0
        if action and c["role"] == "guard" and not speaking:
            lean = -18 if c["x"] < 0.5 else 18
        if action and c["role"] == "master":
            lean = 0
            # raised arm / seal gesture
            ax = cx + 55
            ay = head_cy + 20
            draw.line([cx + 20, head_cy + 80, ax, ay], fill=c["shirt"], width=14)
            draw.ellipse([ax - 16, ay - 16, ax + 16, ay + 16], fill=(220, 180, 80), outline=(40, 30, 20), width=3)
        outline = (20, 16, 22)
        # legs
        for side in (-1, 1):
            lx = cx + side * int(head_r * 0.55) + lean // 2
            draw.line([lx, hip_y, lx + side * 8 + lean // 3, foot_y], fill=(40, 35, 50), width=max(10, head_r // 3))
        # torso
        draw.polygon(
            [
                (cx - int(head_r * 1.1) + lean, head_cy + head_r),
                (cx + int(head_r * 1.1) + lean, head_cy + head_r),
                (cx + int(head_r * 1.25) + lean // 2, hip_y),
                (cx - int(head_r * 1.25) + lean // 2, hip_y),
            ],
            fill=c["shirt"],
            outline=outline,
            width=3,
        )
        # cloak for master
        if c["role"] == "master":
            draw.polygon(
                [
                    (cx - int(head_r * 1.3), head_cy + head_r // 2),
                    (cx + int(head_r * 0.2), head_cy + head_r),
                    (cx - int(head_r * 1.6), hip_y + 20),
                ],
                fill=(30, 35, 70),
            )
        # head oval (taller = more "drama", less SP ball)
        rx, ry = int(head_r * 0.85), int(head_r * 1.05)
        hx, hy = cx + lean // 3, head_cy
        draw.ellipse([hx - rx, hy - ry, hx + rx, hy + ry], fill=c["skin"], outline=outline, width=3)
        # hair
        draw.ellipse(
            [hx - rx, hy - int(ry * 1.15), hx + rx, hy - int(ry * 0.2)],
            fill=c["hair"],
            outline=outline,
            width=2,
        )
        # eyes
        open_amt = max(0.05, min(1.0, float(eye_open)))
        for side in (-1, 1):
            ex = hx + side * int(rx * 0.38)
            ey = hy - int(ry * 0.08)
            ew, eh = int(rx * 0.28), max(2, int(ry * 0.18 * open_amt))
            if open_amt < 0.35:
                draw.line([ex - ew, ey, ex + ew, ey], fill=outline, width=3)
            else:
                draw.ellipse([ex - ew, ey - eh, ex + ew, ey + eh], fill=(245, 245, 248), outline=outline, width=2)
                pr = max(2, eh // 2)
                draw.ellipse([ex - pr, ey - pr // 2, ex + pr, ey + pr // 2], fill=(40, 50, 70))
        # brows
        for side in (-1, 1):
            ex = hx + side * int(rx * 0.38)
            by0 = hy - int(ry * 0.28)
            draw.line([ex - 12, by0 + (2 if emo in {"anger", "tension"} else 0), ex + 12, by0 - 2], fill=c["hair"], width=3)
        # mouth
        m = mouth if speaking else "line"
        my = hy + int(ry * 0.42)
        mw = int(rx * 0.45)
        if speaking and m in {"o", "smile", "line", "small"}:
            or_ = int(rx * 0.22)
            draw.ellipse([hx - or_, my - or_ // 2, hx + or_, my + or_], fill=(50, 25, 25), outline=outline, width=2)
        elif m == "smile":
            draw.arc([hx - mw, my - 8, hx + mw, my + 18], start=20, end=160, fill=outline, width=3)
        else:
            draw.line([hx - mw // 2, my, hx + mw // 2, my], fill=outline, width=3)
        if speaking:
            draw.ellipse(
                [hx - rx - 10, hy - ry - 10, hx + rx + 10, hy + ry + 10],
                outline=(255, 200, 90),
                width=4,
            )
        # label
        try:
            font = ImageFont.truetype("arial.ttf", max(16, width // 34))
        except OSError:
            font = ImageFont.load_default()
        label = c["label"]
        tb = draw.textbbox((0, 0), label, font=font)
        tw = tb[2] - tb[0]
        tx = hx - tw // 2
        ty = foot_y + 10
        draw.rounded_rectangle([tx - 6, ty, tx + tw + 6, ty + (tb[3] - tb[1]) + 8], radius=8, fill=(0, 0, 0))
        draw.text((tx, ty + 2), label, fill=(255, 230, 140) if speaking else (220, 220, 230), font=font)

    # draw guards first, master on top
    for c in cast:
        if c["role"] == "guard":
            _figure(c, speaking=(active == c["id"]))
    for c in cast:
        if c["role"] == "master":
            _figure(c, speaking=(active == c["id"] or (active is None and "master" in q)))

    # title
    title = "SHORT DRAMA"
    try:
        tfont = ImageFont.truetype("arial.ttf", max(20, width // 24))
    except OSError:
        tfont = ImageFont.load_default()
    tb = draw.textbbox((0, 0), title, font=tfont)
    tw = tb[2] - tb[0]
    draw.rounded_rectangle(
        [width // 2 - tw // 2 - 16, 24, width // 2 + tw // 2 + 16, 24 + (tb[3] - tb[1]) + 14],
        radius=10,
        fill=(0, 0, 0),
    )
    draw.text((width // 2 - tw // 2, 30), title, fill=(255, 220, 160), font=tfont)

    img = img.filter(ImageFilter.GaussianBlur(radius=0.45))
    img.save(out_png, format="PNG")
    return out_png


def render_character_plate(
    out_png: Path,
    *,
    width: int,
    height: int,
    style: str,
    speaker: str | None = None,
    emotion: str | None = None,
    gender: str | None = None,
    visual_query: str | None = None,
    layout: str = "full",
    mouth_override: str | None = None,
    eye_open: float = 1.0,
) -> Path:
    """Draw a stylized bust plate (Pillow). Not photoreal.

    layout:
      full — character-centric plate
      pip  — CapCut-ish bust over query-colored bed (lower third)
    mouth_override: smile|frown|o|small|line — lip-animate frames (not ARKit).
    eye_open: 1.0 fully open … ~0.05 blink closed (procedural idle).
    """
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    key = resolve_style(scene_style=style)
    meta = STYLES[key]
    out_png.parent.mkdir(parents=True, exist_ok=True)
    layout = (layout or "full").lower()
    if layout not in {"full", "pip"}:
        layout = "full"

    # Anime summer pool ensemble
    if _is_anime_pool_query(visual_query):
        return render_anime_pool_plate(
            out_png,
            width=width,
            height=height,
            speaker=speaker,
            emotion=emotion,
            mouth_override=mouth_override,
            eye_open=eye_open,
            visual_query=visual_query,
        )

    # Vertical micro-drama / short-drama cinematic plate
    if _is_cinematic_drama_query(visual_query):
        return render_cinematic_drama_plate(
            out_png,
            width=width,
            height=height,
            speaker=speaker,
            emotion=emotion,
            mouth_override=mouth_override,
            eye_open=eye_open,
            visual_query=visual_query,
        )

    # Wide cinematic table cast (many characters in one frame)
    if _is_ensemble_query(visual_query):
        return render_table_ensemble_plate(
            out_png,
            width=width,
            height=height,
            speaker=speaker,
            emotion=emotion,
            mouth_override=mouth_override,
            eye_open=eye_open,
            visual_query=visual_query,
        )

    bg = _bg_rgb_from_query(visual_query, speaker, key)
    img = Image.new("RGB", (width, height), bg)
    feast = key == "realistic_stylized" and _is_feast_query(visual_query)
    if feast:
        img = _paint_feast_wall(img, width=width, height=height)
    draw = ImageDraw.Draw(img)

    # soft vignette / atmosphere for pip beds
    if layout == "pip" and not feast:
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        for i in range(6):
            a = 18 + i * 10
            od.ellipse(
                [-width // 4, -height // 5 + i * 40, width + width // 4, height // 2 + i * 60],
                fill=(0, 0, 0, a),
            )
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)

    male = (gender or "").lower() in {"male", "man", "m"} or (
        (speaker or "").strip().lower()
        in {"колян", "серёга", "серега", "димка", "дима", "hero", "герой", "kolyan", "seryoga", "dimka"}
    )
    realistic = key == "realistic_stylized"

    if layout == "pip":
        cx, cy = width // 2, int(height * (0.52 if feast else 0.58))
        face_r = int(min(width, height) * (0.24 if realistic else (0.26 if key != "mascot" else 0.30)))
    else:
        cx, cy = width // 2, int(height * (0.38 if feast else 0.42))
        face_r = int(min(width, height) * (0.20 if realistic else (0.22 if key != "mascot" else 0.26)))
    hair, shirt = _speaker_palette(speaker)
    if realistic and male:
        # muted adult shirts for feast cast
        shirt = (
            max(30, shirt[0] // 2 + 20),
            max(30, shirt[1] // 2 + 25),
            max(30, shirt[2] // 2 + 30),
        )
        hair = (min(70, hair[0]), min(55, hair[1]), min(45, hair[2]))
    skin = tuple(meta["skin"])
    if realistic and male:
        skin = (204, 168, 138)
    outline = tuple(meta["outline"])
    eye_s = float(meta["eye_scale"])
    if realistic:
        eye_s = min(eye_s, 1.02)

    # neck (realistic adults)
    if realistic:
        nw = int(face_r * 0.55)
        draw.rectangle(
            [cx - nw, cy + int(face_r * 0.75), cx + nw, cy + int(face_r * 1.35)],
            fill=skin,
            outline=outline,
            width=1,
        )

    # torso — stop above feast table so bottles stay visible
    torso_bottom = int(height * 0.72) if feast else height
    torso = [
        (cx - face_r * 1.25, cy + face_r * 0.9),
        (cx + face_r * 1.25, cy + face_r * 0.9),
        (cx + face_r * 1.55, torso_bottom),
        (cx - face_r * 1.55, torso_bottom),
    ]
    draw.polygon(torso, fill=shirt, outline=outline)

    # head — oval for realistic, circle otherwise
    if realistic:
        rx, ry = int(face_r * 0.92), int(face_r * 1.08)
        bbox = [cx - rx, cy - ry, cx + rx, cy + ry]
        # soft cheek shadow
        draw.ellipse(
            [cx - rx + 6, cy - ry + 10, cx + rx - 2, cy + ry],
            fill=(max(0, skin[0] - 18), max(0, skin[1] - 22), max(0, skin[2] - 24)),
        )
        draw.ellipse(bbox, fill=skin, outline=outline, width=max(2, face_r // 22))
        # jaw hint
        draw.arc(
            [cx - int(rx * 0.95), cy + int(ry * 0.15), cx + int(rx * 0.95), cy + int(ry * 1.05)],
            start=20,
            end=160,
            fill=outline,
            width=max(2, face_r // 28),
        )
    else:
        bbox = [cx - face_r, cy - face_r, cx + face_r, cy + face_r]
        draw.ellipse(bbox, fill=skin, outline=outline, width=max(2, face_r // 18))

    # hair (for realistic male: short cap drawn *before* face so forehead stays clear)
    if realistic and male:
        rx_h, ry_h = int(face_r * 0.94), int(face_r * 1.05)
        # top crop + slight temples only
        draw.ellipse(
            [cx - rx_h, cy - int(ry_h * 1.22), cx + rx_h, cy - int(ry_h * 0.15)],
            fill=hair,
            outline=outline,
            width=1,
        )
        draw.pieslice(
            [cx - rx_h - 4, cy - int(ry_h * 0.55), cx - rx_h + int(face_r * 0.35), cy + int(ry_h * 0.35)],
            start=90,
            end=270,
            fill=hair,
        )
        draw.pieslice(
            [cx + rx_h - int(face_r * 0.35), cy - int(ry_h * 0.55), cx + rx_h + 4, cy + int(ry_h * 0.35)],
            start=270,
            end=90,
            fill=hair,
        )
        # re-cover face oval so hair doesn't swallow the forehead
        rx, ry = int(face_r * 0.92), int(face_r * 1.08)
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=skin, outline=outline, width=max(2, face_r // 22))
        draw.arc(
            [cx - int(rx * 0.98), cy - int(ry * 1.05), cx + int(rx * 0.98), cy - int(ry * 0.2)],
            start=200,
            end=340,
            fill=hair,
            width=max(7, face_r // 9),
        )
        draw.arc(
            [cx - int(rx * 0.95), cy + int(ry * 0.15), cx + int(rx * 0.95), cy + int(ry * 1.05)],
            start=20,
            end=160,
            fill=outline,
            width=max(2, face_r // 28),
        )
    elif not realistic:
        hair_bbox = [cx - face_r, cy - face_r * 1.15, cx + face_r, cy - face_r * 0.15]
        draw.ellipse(hair_bbox, fill=hair, outline=outline, width=max(2, face_r // 20))
    else:
        hair_bbox = [cx - face_r, cy - face_r * 1.15, cx + face_r, cy - face_r * 0.15]
        draw.ellipse(hair_bbox, fill=hair, outline=outline, width=max(2, face_r // 20))
    if key == "anime":
        draw.ellipse(
            [cx - face_r * 1.15, cy - face_r * 0.4, cx - face_r * 0.55, cy + face_r * 0.6],
            fill=hair,
            outline=outline,
        )
        draw.ellipse(
            [cx + face_r * 0.55, cy - face_r * 0.4, cx + face_r * 1.15, cy + face_r * 0.6],
            fill=hair,
            outline=outline,
        )
    if key == "mascot":
        er = int(face_r * 0.35)
        draw.ellipse(
            [cx - face_r - er // 2, cy - face_r - er // 3, cx - face_r + er, cy - face_r + er],
            fill=skin,
            outline=outline,
        )
        draw.ellipse(
            [cx + face_r - er, cy - face_r - er // 3, cx + face_r + er // 2, cy - face_r + er],
            fill=skin,
            outline=outline,
        )

    # eyes
    eye_w = int(face_r * (0.22 if realistic else 0.28) * eye_s)
    eye_h = int(face_r * (0.14 if realistic else 0.22) * eye_s)
    ey = cy - int(face_r * (0.12 if realistic else 0.08))
    open_amt = max(0.05, min(1.0, float(eye_open)))
    eh_ref = max(2, int(eye_h * open_amt))
    for side in (-1, 1):
        ex = cx + side * int(face_r * (0.34 if realistic else 0.38))
        if open_amt < 0.35:
            draw.line(
                [ex - eye_w, ey, ex + eye_w, ey],
                fill=outline,
                width=max(3, face_r // 14),
            )
        else:
            eh = eh_ref
            draw.ellipse(
                [ex - eye_w, ey - eh, ex + eye_w, ey + eh],
                fill=(245, 245, 248),
                outline=outline,
                width=2,
            )
            iris_r = max(3, int(eh * (0.7 if realistic else 0.55)))
            iris = (
                (55, 70, 55)
                if realistic and male
                else ((40, 80, 140) if key != "mascot" else (40, 40, 40))
            )
            draw.ellipse(
                [ex - iris_r, ey - iris_r // 2, ex + iris_r, ey + iris_r // 2],
                fill=iris,
            )
            draw.ellipse(
                [ex - iris_r // 3, ey - iris_r // 3, ex + iris_r // 5, ey],
                fill=(255, 255, 255),
            )
        if realistic and male:
            by0 = ey - eh_ref - int(face_r * 0.12)
            draw.line(
                [ex - eye_w - 4, by0 + 2, ex + eye_w + 2, by0 - 2],
                fill=hair,
                width=max(3, face_r // 18),
            )

    emo = (emotion or "neutral").strip().lower()
    mouth = mouth_override or _EMOTION_MOUTH.get(emo, "line")
    if meta.get("cheek") and not realistic:
        cr = int(face_r * 0.12)
        for side in (-1, 1):
            draw.ellipse(
                [
                    cx + side * int(face_r * 0.55) - cr,
                    cy + int(face_r * 0.25) - cr // 2,
                    cx + side * int(face_r * 0.55) + cr,
                    cy + int(face_r * 0.25) + cr,
                ],
                fill=(255, 140, 140),
            )

    # light stubble for adult male realistic
    if realistic and male:
        stub = (150, 120, 100)
        for i in range(18):
            sx = cx - int(face_r * 0.45) + (i * 17) % int(face_r * 0.9)
            sy = cy + int(face_r * 0.28) + (i * 11) % int(face_r * 0.35)
            draw.point((sx, sy), fill=stub)
            draw.point((sx + 1, sy + 1), fill=stub)

    my = cy + int(face_r * (0.48 if realistic else 0.42))
    mw = int(face_r * 0.32)
    if mouth == "smile":
        draw.arc(
            [cx - mw, my - mw // 2, cx + mw, my + mw],
            start=20,
            end=160,
            fill=outline,
            width=max(3, face_r // 16),
        )
    elif mouth == "frown":
        draw.arc(
            [cx - mw, my, cx + mw, my + mw],
            start=200,
            end=340,
            fill=outline,
            width=max(3, face_r // 16),
        )
    elif mouth == "o":
        or_ = int(face_r * 0.12)
        draw.ellipse(
            [cx - or_, my - or_, cx + or_, my + or_],
            outline=outline,
            width=max(2, face_r // 18),
        )
    elif mouth == "small":
        draw.ellipse(
            [cx - mw // 3, my, cx + mw // 3, my + max(2, face_r // 20)],
            fill=outline,
        )
    else:
        draw.line(
            [cx - mw // 2, my, cx + mw // 2, my],
            fill=outline,
            width=max(3, face_r // 16),
        )

    if feast:
        img = _paint_feast_table(img, width=width, height=height, speaker=speaker)
        draw = ImageDraw.Draw(img)

    # name label
    name = (speaker or "Narrator").strip()[:24]
    try:
        font = ImageFont.truetype("arial.ttf", max(18, width // 28))
    except OSError:
        font = ImageFont.load_default()
    tw = draw.textbbox((0, 0), name, font=font)
    tx = (width - (tw[2] - tw[0])) // 2
    label_y = int(height * (0.90 if feast else 0.88))
    pad = 8
    draw.rounded_rectangle(
        [
            tx - pad,
            label_y - pad // 2,
            tx + (tw[2] - tw[0]) + pad,
            label_y + (tw[3] - tw[1]) + pad,
        ],
        radius=10,
        fill=(0, 0, 0),
    )
    draw.text((tx, label_y), name, fill=(255, 255, 255), font=font)

    if meta.get("soft"):
        img = img.filter(ImageFilter.GaussianBlur(radius=0.65 if realistic else 0.8))

    img.save(out_png, format="PNG")
    return out_png


def _rel_or_abs(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(PACKAGE_ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(path.resolve())


def make_character_clip(
    out_mp4: Path,
    *,
    duration_sec: float,
    width: int,
    height: int,
    fps: int,
    style: str,
    speaker: str | None = None,
    emotion: str | None = None,
    gender: str | None = None,
    visual_query: str = "character",
    layout: str | None = None,
    text: str | None = None,
    lip_animate: bool | None = None,
    blink_idle: bool | None = None,
) -> tuple[Path, AssetLicense]:
    """PNG plate → short H.264 clip for the pipeline (default PIP over query bed).

    When ``text`` + ``lip_animate``, render a short mouth-shape frame sequence from
    rule-based visemes (not ARKit / HeyGen lip accuracy).
    ``blink_idle`` adds procedural eye blink frames (not face-track / TalkingHead).
    """
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    plate = out_mp4.with_suffix(".png")
    key = resolve_style(scene_style=style)
    prefs = load_prefs()
    layout_key = (layout or prefs.get("layout") or "pip").lower()
    if layout_key not in {"full", "pip"}:
        layout_key = "pip"
    do_lips = bool(prefs.get("lip_animate", True) if lip_animate is None else lip_animate)
    do_blink = bool(prefs.get("blink_idle", True) if blink_idle is None else blink_idle)
    dialogue = (text or "").strip()
    use_lips = do_lips and bool(dialogue)

    dur = max(0.5, duration_sec)
    fade_out = max(0.0, dur - 0.28)
    anim_tag = "still"
    # blink alone only worth frames if clip long enough to show ≥1 blink
    use_blink_frames = do_blink and (use_lips or dur >= 1.2)
    use_anim_frames = use_lips or use_blink_frames

    if use_anim_frames:
        visemes = text_to_visemes(dialogue) if use_lips else []
        frames_dir = out_mp4.parent / f"{out_mp4.stem}_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        anim_fps = 8
        n_frames = max(2, min(48, int(dur * anim_fps)))
        frame_paths: list[Path] = []
        last_key: tuple[str, float] | None = None
        last_path: Path | None = None
        default_mouth = _EMOTION_MOUTH.get((emotion or "neutral").strip().lower(), "line")
        for i in range(n_frames):
            t_ms = int((i / max(n_frames, 1)) * dur * 1000)
            mouth = _mouth_at_ms(visemes, t_ms) if use_lips else default_mouth
            eye = eye_open_at_ms(t_ms) if do_blink else 1.0
            eye_q = round(eye, 1)
            cache_key = (mouth, eye_q)
            if cache_key == last_key and last_path is not None:
                frame_paths.append(last_path)
                continue
            fp = frames_dir / f"f_{i:03d}.png"
            render_character_plate(
                fp,
                width=width,
                height=height,
                style=key,
                speaker=speaker,
                emotion=emotion,
                gender=gender,
                visual_query=visual_query,
                layout=layout_key,
                mouth_override=mouth if use_lips else None,
                eye_open=eye_q,
            )
            frame_paths.append(fp)
            last_key = cache_key
            last_path = fp
        mid = frame_paths[min(len(frame_paths) // 2, len(frame_paths) - 1)]
        plate.write_bytes(mid.read_bytes())
        slice_dur = dur / max(len(frame_paths), 1)
        lst = frames_dir / "concat.txt"
        lines: list[str] = []
        for fp in frame_paths:
            lines.append(f"file '{fp.resolve().as_posix()}'")
            lines.append(f"duration {slice_dur:.4f}")
        lines.append(f"file '{frame_paths[-1].resolve().as_posix()}'")
        lst.write_text("\n".join(lines), encoding="utf-8")
        run_ffmpeg(
            [
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-t",
                f"{dur:.3f}",
                "-vf",
                (
                    f"fade=t=in:st=0:d=0.15,"
                    f"fade=t=out:st={fade_out:.3f}:d=0.25,"
                    f"fps={fps}"
                ),
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                str(out_mp4),
            ]
        )
        unique = len({p.name for p in frame_paths})
        parts = []
        if use_lips:
            parts.append(f"lips:{unique}")
        if do_blink:
            parts.append("blink")
        anim_tag = "+".join(parts) if parts else f"frames:{unique}"
    else:
        render_character_plate(
            plate,
            width=width,
            height=height,
            style=key,
            speaker=speaker,
            emotion=emotion,
            gender=gender,
            visual_query=visual_query,
            layout=layout_key,
        )
        # subtle Ken Burns on plate
        zoom = 1.05 if layout_key == "pip" else 1.06
        run_ffmpeg(
            [
                "-loop",
                "1",
                "-i",
                str(plate),
                "-t",
                f"{dur:.3f}",
                "-vf",
                (
                    f"scale={int(width * zoom)}:{int(height * zoom)},"
                    f"crop={width}:{height},"
                    f"fade=t=in:st=0:d=0.2,"
                    f"fade=t=out:st={fade_out:.3f}:d=0.28"
                ),
                "-r",
                str(fps),
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-pix_fmt",
                "yuv420p",
                str(out_mp4),
            ]
        )

    lic = AssetLicense(
        provider="character_kit",
        query=f"{visual_query}|{key}|{speaker or 'narrator'}|{layout_key}|{anim_tag}",
        license="generated-in-pipeline",
        attribution=(
            f"DUP Character Kit ({key}/{layout_key}/{anim_tag}) — "
            "stylized plate, not photoreal DiT / ARKit lips"
        ),
        local_path=str(plate),
    )
    return out_mp4, lic


def list_character_artifacts(*, limit: int = 20) -> dict[str, Any]:
    """Local character outputs under out/characters/ (plates, reel, sheet)."""
    root = PACKAGE_ROOT / "out" / "characters"
    root.mkdir(parents=True, exist_ok=True)
    mp4s: list[dict[str, Any]] = []
    pngs: list[dict[str, Any]] = []
    if root.is_dir():
        for p in sorted(root.rglob("*.mp4"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
            mp4s.append(
                {
                    "name": p.name,
                    "rel": str(p.relative_to(PACKAGE_ROOT)).replace("\\", "/"),
                    "size": p.stat().st_size,
                }
            )
        for p in sorted(root.rglob("*.png"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
            pngs.append(
                {
                    "name": p.name,
                    "rel": str(p.relative_to(PACKAGE_ROOT)).replace("\\", "/"),
                    "size": p.stat().st_size,
                }
            )
    sheet = root / "cast" / "CAST_SHEET.html"
    return {
        "ok": True,
        "dir": str(root),
        "mp4s": mp4s,
        "pngs": pngs,
        "sheet_rel": (
            str(sheet.relative_to(PACKAGE_ROOT)).replace("\\", "/") if sheet.is_file() else None
        ),
    }


def preview_plate(
    *,
    style: str = "cartoon",
    speaker: str | None = "Hero",
    emotion: str | None = "neutral",
    width: int = 540,
    height: int = 960,
    out_dir: Path | None = None,
    layout: str | None = None,
) -> dict[str, Any]:
    """Write one character plate PNG under out/ for CLI / console."""
    dest_dir = out_dir or (PACKAGE_ROOT / "out" / "characters")
    dest_dir.mkdir(parents=True, exist_ok=True)
    key = resolve_style(scene_style=style, speaker=speaker)
    prefs = load_prefs()
    layout_key = (layout or prefs.get("layout") or "pip").lower()
    if layout_key not in {"full", "pip"}:
        layout_key = "pip"
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in (speaker or "narrator"))[:32]
    out = dest_dir / f"plate_{key}_{safe}.png"
    render_character_plate(
        out,
        width=width,
        height=height,
        style=key,
        speaker=speaker,
        emotion=emotion,
        layout=layout_key,
    )
    return {
        "ok": True,
        "style": key,
        "layout": layout_key,
        "path": str(out),
        "rel": _rel_or_abs(out),
        "honesty": "Stylized Pillow plate — not photoreal DiT",
    }


def preview_talking_clip(
    *,
    text: str,
    style: str = "cartoon",
    speaker: str | None = "Hero",
    emotion: str | None = "neutral",
    gender: str | None = None,
    width: int = 540,
    height: int = 960,
    fps: int = 24,
    layout: str | None = None,
    language: str = "ru",
    out_dir: Path | None = None,
    allow_network_tts: bool = False,
    with_audio: bool = True,
) -> dict[str, Any]:
    """Lip-animate character mp4 (+ optional offline TTS mux). Not ARKit / HeyGen."""
    from content_engine.prosody import resolve_character_voice
    from content_engine.voice import resolve_voice, synthesize_scene

    line = (text or "").strip()
    if not line:
        return {"ok": False, "error": "text required for talking clip"}

    dest_dir = out_dir or (PACKAGE_ROOT / "out" / "characters")
    dest_dir.mkdir(parents=True, exist_ok=True)
    key = resolve_style(scene_style=style, speaker=speaker)
    prefs = load_prefs()
    layout_key = (layout or prefs.get("layout") or "pip").lower()
    if layout_key not in {"full", "pip"}:
        layout_key = "pip"
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in (speaker or "narrator"))[:32]
    stem = f"talk_{key}_{safe}"
    silent = dest_dir / f"{stem}_silent.mp4"
    out_mp4 = dest_dir / f"{stem}.mp4"
    audio = dest_dir / f"{stem}.mp3"

    dur = max(1.0, min(12.0, 0.08 * len(line) + 0.6))
    tts_mode = "none"
    if with_audio:
        lang = (language or "ru").lower()
        voice_cfg: dict[str, Any] = {}
        default_voice = resolve_voice(lang, voice_cfg)
        scene_voice, _reason = resolve_character_voice(
            language=lang,
            voice_cfg=voice_cfg,
            speaker=speaker,
            gender=gender,
            voice_override=None,
            default_voice=default_voice,
        )
        dur, tts_mode, _words = synthesize_scene(
            line,
            audio,
            voice=scene_voice,
            rate="+0%",
            allow_network=allow_network_tts,
            provider=None if allow_network_tts else "offline",
            language=lang,
        )
        dur = max(1.0, float(dur) + 0.2)

    make_character_clip(
        silent,
        duration_sec=dur,
        width=width,
        height=height,
        fps=fps,
        style=key,
        speaker=speaker,
        emotion=emotion,
        gender=gender,
        visual_query=f"talking {speaker or 'character'}",
        layout=layout_key,
        text=line,
        lip_animate=True,
    )

    if with_audio and audio.is_file():
        run_ffmpeg(
            [
                "-i",
                str(silent),
                "-i",
                str(audio),
                "-t",
                f"{dur:.3f}",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-shortest",
                str(out_mp4),
            ]
        )
    else:
        if out_mp4.exists():
            out_mp4.unlink()
        silent.replace(out_mp4)

    return {
        "ok": out_mp4.is_file(),
        "style": key,
        "layout": layout_key,
        "path": str(out_mp4),
        "rel": _rel_or_abs(out_mp4),
        "duration_sec": round(dur, 3),
        "tts_mode": tts_mode,
        "text": line[:200],
        "honesty": (
            "Talking clip = rule-based mouth frames + optional TTS mux. "
            "Not ARKit / TalkingHead / HeyGen lip accuracy."
        ),
    }


def export_cast_plates(
    *,
    out_dir: Path | None = None,
    width: int = 540,
    height: int = 960,
) -> dict[str, Any]:
    """Render one plate per roster character (local cast sheet)."""
    dest = out_dir or (PACKAGE_ROOT / "out" / "characters" / "cast")
    dest.mkdir(parents=True, exist_ok=True)
    plates: list[dict[str, Any]] = []
    for key, meta in ROSTER.items():
        speaker = str(meta.get("label_ru") or meta.get("label") or key)
        row = preview_plate(
            style=str(meta.get("style") or "cartoon"),
            speaker=speaker,
            emotion=str(meta.get("default_emotion") or "neutral"),
            width=width,
            height=height,
            out_dir=dest,
        )
        plates.append({"id": key, **row})
    return {
        "ok": True,
        "count": len(plates),
        "dir": str(dest),
        "plates": plates,
        "honesty": "Cast plates = local Pillow stylized sheets — not Dreamina Gen / HeyGen",
    }


def build_cast_sheet(
    *,
    plates: list[dict[str, Any]] | None = None,
    out_dir: Path | None = None,
    language: str = "ru",
) -> dict[str, Any]:
    """Write a local HTML contact sheet for cast plates (opens in browser)."""
    dest = out_dir or (PACKAGE_ROOT / "out" / "characters" / "cast")
    dest.mkdir(parents=True, exist_ok=True)
    if not plates:
        exported = export_cast_plates(out_dir=dest)
        plates = exported["plates"]
    lang = (language or "ru").lower()
    cards: list[str] = []
    for p in plates:
        rid = p.get("id") or ""
        meta = ROSTER.get(str(rid), {})
        title = meta.get("label_ru") if lang.startswith("ru") else meta.get("label")
        title = title or p.get("style") or rid
        line = meta.get("line_ru") if lang.startswith("ru") else meta.get("line_en")
        rel = Path(str(p.get("path") or "")).name
        cards.append(
            "<figure>"
            f'<img src="{rel}" alt="{title}"/>'
            f"<figcaption><strong>{title}</strong>"
            f"<span>{p.get('style')}</span>"
            f"<em>{line or ''}</em></figcaption></figure>"
        )
    html = (
        "<!doctype html>\n"
        f'<html lang="{lang}"><head><meta charset="utf-8"/>\n'
        "<title>DUP Cast Sheet</title>\n<style>\n"
        "body{font-family:Segoe UI,system-ui,sans-serif;margin:24px;background:#0f172a;color:#e2e8f0}\n"
        "h1{font-size:1.4rem;margin:0 0 8px}\n"
        ".sub{color:#94a3b8;margin:0 0 20px;font-size:.9rem}\n"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}\n"
        "figure{margin:0;background:#1e293b;border-radius:16px;overflow:hidden;border:1px solid #334155}\n"
        "img{width:100%;display:block;aspect-ratio:9/16;object-fit:cover}\n"
        "figcaption{padding:10px 12px;display:flex;flex-direction:column;gap:4px}\n"
        "figcaption span{color:#38bdf8;font-size:.75rem}\n"
        "figcaption em{color:#cbd5e1;font-size:.8rem;font-style:normal}\n"
        "</style></head><body>\n"
        "<h1>DUP Character Cast</h1>\n"
        '<p class="sub">Local Pillow plates — not HeyGen / Dreamina Gen. ALLOW ≠ growth.</p>\n'
        f'<div class="grid">\n{"".join(cards)}\n</div>\n'
        "</body></html>\n"
    )
    out = dest / "CAST_SHEET.html"
    out.write_text(html, encoding="utf-8")
    return {
        "ok": True,
        "path": str(out),
        "rel": _rel_or_abs(out),
        "count": len(plates),
        "honesty": "HTML contact sheet over local plates only",
    }


def build_cast_reel(
    *,
    out_dir: Path | None = None,
    language: str = "ru",
    width: int = 540,
    height: int = 960,
    fps: int = 24,
    allow_network_tts: bool = False,
) -> dict[str, Any]:
    """Plates + short TTS lines → one vertical cast reel mp4 (offline TTS OK)."""
    from content_engine.montage import concat_clips
    from content_engine.prosody import resolve_character_voice
    from content_engine.voice import resolve_voice, synthesize_scene

    dest = out_dir or (PACKAGE_ROOT / "out" / "characters" / "cast")
    dest.mkdir(parents=True, exist_ok=True)
    work = dest / "reel_work"
    if work.exists():
        import shutil

        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)

    cast = export_cast_plates(out_dir=dest, width=width, height=height)
    sheet = build_cast_sheet(plates=cast["plates"], out_dir=dest, language=language)
    lang = (language or "ru").lower()
    voice_cfg: dict[str, Any] = {}
    default_voice = resolve_voice(lang, voice_cfg)
    parts: list[Path] = []
    notes: list[str] = []

    for plate in cast["plates"]:
        rid = str(plate.get("id") or "")
        meta = ROSTER.get(rid, {})
        speaker = str(meta.get("label_ru") if lang.startswith("ru") else meta.get("label") or rid)
        line = str(
            (meta.get("line_ru") if lang.startswith("ru") else meta.get("line_en"))
            or speaker
        )
        emotion = str(meta.get("default_emotion") or "neutral")
        gender = meta.get("gender")
        style = str(meta.get("style") or plate.get("style") or "cartoon")
        audio = work / f"{rid}.mp3"
        scene_voice, reason = resolve_character_voice(
            language=lang,
            voice_cfg=voice_cfg,
            speaker=speaker,
            gender=gender if isinstance(gender, str) else None,
            voice_override=None,
            default_voice=default_voice,
        )
        dur, mode, _words = synthesize_scene(
            line,
            audio,
            voice=scene_voice,
            rate="+0%",
            allow_network=allow_network_tts,
            provider=None if allow_network_tts else "offline",
            language=lang,
        )
        notes.append(f"{rid}:{mode}:{reason}")
        dur = max(1.2, float(dur) + 0.25)
        silent = work / f"{rid}_silent.mp4"
        make_character_clip(
            silent,
            duration_sec=dur,
            width=width,
            height=height,
            fps=fps,
            style=style,
            speaker=speaker,
            emotion=emotion,
            gender=gender if isinstance(gender, str) else None,
            visual_query=f"cast {speaker}",
            layout="pip",
            text=line,
            lip_animate=True,
        )
        clip = work / f"{rid}.mp4"
        run_ffmpeg(
            [
                "-i",
                str(silent),
                "-i",
                str(audio),
                "-t",
                f"{dur:.3f}",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-shortest",
                str(clip),
            ]
        )
        parts.append(clip)

    out_mp4 = dest / "cast_reel.mp4"
    concat = concat_clips(
        parts, out_mp4, width=width, height=height, fps=fps, transition="cut"
    )
    return {
        "ok": bool(concat.get("ok", True)) and out_mp4.is_file(),
        "mp4": str(out_mp4),
        "rel": _rel_or_abs(out_mp4),
        "sheet": sheet,
        "plates": cast,
        "notes": notes,
        "honesty": (
            "Cast reel = lip-animate Pillow plates + TTS (offline tone if no network). "
            "Not HeyGen Avatar V / photoreal DiT / ARKit lips."
        ),
    }


def should_use_characters(
    *,
    enabled: bool,
    style: str,
    speaker: str | None,
    visual_style: str | None,
    tags: list[str] | None = None,
) -> bool:
    if not enabled:
        return False
    key = resolve_style(scene_style=style, script_style=visual_style)
    if key == "off":
        return False
    tags_l = [t.lower() for t in (tags or [])]
    if any(t in {"cartoon", "character", "avatar", "anime", "mascot"} for t in tags_l):
        return True
    if speaker:
        return True
    if visual_style and visual_style.lower() in STYLES and visual_style.lower() != "off":
        return True
    # default when kit enabled + non-off style: use for all scenes
    return key != "off"

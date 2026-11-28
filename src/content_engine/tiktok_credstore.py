"""TikTok credentials in Windows Credential Manager (shared with DUP Presenter).

Single source of truth for the rotating TikTok refresh token: both DUP Presenter and dup-content-engine
read and write the same generic credentials ``DUP-Presenter/<NAME>``. TikTok rotates the refresh token on
every refresh, so two independent copies would invalidate each other.

Only the TIKTOK_* names below are handled here. Values are never logged or returned by listing.
On non-Windows systems the store is unavailable and callers keep the legacy ``.env`` behaviour.
"""

from __future__ import annotations

import ctypes
import os
import re
from ctypes import wintypes
from pathlib import Path

TARGET_PREFIX = "DUP-Presenter/"
NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
MAX_BLOB_BYTES = 5 * 512  # CRED_MAX_CREDENTIAL_BLOB_SIZE

TIKTOK_KEY_NAMES: tuple[str, ...] = (
    "TIKTOK_CLIENT_KEY",
    "TIKTOK_CLIENT_SECRET",
    "TIKTOK_ACCESS_TOKEN",
    "TIKTOK_REFRESH_TOKEN",
    "TIKTOK_PRIVACY_LEVEL",
)

_CRED_TYPE_GENERIC = 1
_CRED_PERSIST_LOCAL_MACHINE = 2
_ERROR_NOT_FOUND = 1168


class CredStoreError(RuntimeError):
    """Credential Manager call failed; the caller must stop instead of guessing a value."""


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class _CREDENTIALW(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", _FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


_PCRED = ctypes.POINTER(_CREDENTIALW)
_api = None


def available() -> bool:
    """True when Windows Credential Manager can be used on this system."""
    return os.name == "nt"


def _advapi():
    global _api
    if not available():
        raise CredStoreError("Windows Credential Manager is only available on Windows.")
    if _api is None:
        lib = ctypes.WinDLL("advapi32", use_last_error=True)
        lib.CredReadW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(_PCRED)]
        lib.CredReadW.restype = wintypes.BOOL
        lib.CredWriteW.argtypes = [_PCRED, wintypes.DWORD]
        lib.CredWriteW.restype = wintypes.BOOL
        lib.CredFree.argtypes = [ctypes.c_void_p]
        lib.CredFree.restype = None
        _api = lib
    return _api


def _target(name: str) -> str:
    if name not in TIKTOK_KEY_NAMES:
        raise CredStoreError(f"{name!r} is not a TikTok credential handled by content-engine.")
    if not NAME_RE.match(name):
        raise CredStoreError(f"Invalid secret name {name!r}.")
    return TARGET_PREFIX + name


def get_secret(name: str) -> str | None:
    """Return the stored value for a TIKTOK_* name, or None when it is not stored."""
    target = _target(name)
    api = _advapi()
    pcred = _PCRED()
    if not api.CredReadW(target, _CRED_TYPE_GENERIC, 0, ctypes.byref(pcred)):
        err = ctypes.get_last_error()
        if err == _ERROR_NOT_FOUND:
            return None
        raise CredStoreError(f"CredReadW failed for {target} (Windows error {err}).")
    try:
        cred = pcred.contents
        raw = ctypes.string_at(cred.CredentialBlob, cred.CredentialBlobSize) if cred.CredentialBlobSize else b""
    finally:
        api.CredFree(pcred)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CredStoreError(f"Stored value for {target} is not UTF-8; refusing to use it.") from exc


def set_secret(name: str, value: str) -> None:
    """Store a TIKTOK_* value for the current Windows user (overwrites an existing value)."""
    target = _target(name)
    if not isinstance(value, str) or not value:
        raise CredStoreError(f"Refusing to store an empty value for {target}.")
    blob = value.encode("utf-8")
    if len(blob) > MAX_BLOB_BYTES:
        raise CredStoreError(f"Value for {target} is {len(blob)} bytes; limit is {MAX_BLOB_BYTES}.")
    api = _advapi()
    buf = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
    cred = _CREDENTIALW()
    cred.Type = _CRED_TYPE_GENERIC
    cred.TargetName = target
    cred.CredentialBlobSize = len(blob)
    cred.CredentialBlob = ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte))
    cred.Persist = _CRED_PERSIST_LOCAL_MACHINE
    cred.UserName = name
    if not api.CredWriteW(ctypes.byref(cred), 0):
        raise CredStoreError(f"CredWriteW failed for {target} (Windows error {ctypes.get_last_error()}).")


def read_all() -> dict[str, str]:
    """Return every TIKTOK_* value currently stored (missing names are omitted)."""
    out: dict[str, str] = {}
    if not available():
        return out
    for name in TIKTOK_KEY_NAMES:
        value = get_secret(name)
        if value:
            out[name] = value
    return out


def persist_tokens(values: dict[str, str], *, env_path: Path) -> list[str]:
    """Persist rotated TikTok values. Credential Manager when available, else the legacy .env file.

    Returns the list of places written, e.g. ``["credential_manager"]``.
    """
    for key in values:
        if key not in TIKTOK_KEY_NAMES:
            raise CredStoreError(f"{key!r} is not a TikTok credential handled by content-engine.")
    if available():
        for key, value in values.items():
            set_secret(key, value)
            os.environ[key] = value
        return ["credential_manager"]
    for key, value in values.items():
        _upsert_env_file(env_path, key, value)
        os.environ[key] = value
    return [str(env_path)]


def _upsert_env_file(path: Path, key: str, value: str) -> None:
    """Legacy non-Windows fallback: update KEY=VALUE in a .env file (same behaviour as before)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    out: list[str] = []
    found = False
    prefix = f"{key}="
    for line in lines:
        if line.startswith(prefix) or line.startswith(f"#{prefix}"):
            out.append(f"{key}={value}")
            found = True
        else:
            out.append(line)
    if not found:
        if out and out[-1].strip():
            out.append("")
        out.append(f"{key}={value}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def migrate_env_file(env_path: Path, *, remove_file_lines: bool = False) -> dict:
    """One-time move of TIKTOK_* lines from a .env file into Credential Manager.

    Every .env value is written, then read back and compared. Lines are removed only when every value
    verified; on any mismatch nothing is removed.
    """
    if not available():
        raise CredStoreError("Migration requires Windows Credential Manager.")
    if not env_path.is_file():
        return {"ok": True, "migrated": [], "removed_lines": 0, "note": "env file not present"}
    lines = env_path.read_text(encoding="utf-8").splitlines()
    file_values: dict[str, str] = {}
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        key, _, val = s.partition("=")
        key = key.strip()
        if key in TIKTOK_KEY_NAMES:
            file_values[key] = val.strip().strip('"').strip("'")
    file_values = {k: v for k, v in file_values.items() if v}
    if not file_values:
        return {"ok": True, "migrated": [], "removed_lines": 0, "note": "no TIKTOK_* values in file"}
    for key, value in file_values.items():
        set_secret(key, value)
    mismatched = [k for k, v in file_values.items() if get_secret(k) != v]
    if mismatched:
        return {"ok": False, "mismatched": mismatched, "removed_lines": 0}
    removed = 0
    if remove_file_lines:
        kept = []
        for raw in lines:
            s = raw.strip()
            key = s.partition("=")[0].strip() if "=" in s and not s.startswith("#") else ""
            if key in TIKTOK_KEY_NAMES:
                removed += 1
                continue
            kept.append(raw)
        env_path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    return {"ok": True, "migrated": sorted(file_values), "removed_lines": removed}

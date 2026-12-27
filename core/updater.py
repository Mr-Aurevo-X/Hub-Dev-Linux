# SPDX-License-Identifier: GPL-3.0-or-later
"""GitHub release check + copy-paste install commands."""

from __future__ import annotations

import json
import re
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

FLATPAK_ID = "org.mraurevox.HubDev"
# Owners of the public repository, before and after its transfer. GitHub answers the old
# API address with a redirect, so the first one stays the address we query.
GITHUB_OWNERS = ("Mr-Aurevo-X", "MrAurevo")
REPO_NAME = "Hub-Dev-Linux"
RELEASE_REPO = f"{GITHUB_OWNERS[0]}/{REPO_NAME}"
RELEASES_API = f"https://api.github.com/repos/{RELEASE_REPO}/releases"
RELEASES_LATEST_API = f"{RELEASES_API}/latest"
RELEASES_LIST_API = f"{RELEASES_API}?per_page=5"
ASSET_NAME = f"{FLATPAK_ID}.flatpak"
_TRANSIENT_HTTP = frozenset({502, 503, 504})
_DOWNLOAD_RE = re.compile(
    r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+)/releases/download/"
    r"[A-Za-z0-9][A-Za-z0-9._+-]*/([A-Za-z0-9._-]+)"
)


def local_version() -> str:
    for candidate in (
        Path(__file__).resolve().parents[1] / "VERSION",
        Path(f"/app/share/hub-dev/VERSION"),
    ):
        try:
            if candidate.is_file():
                text = candidate.read_text(encoding="utf-8").strip()
                if text:
                    return text
        except OSError:
            continue
    return "1.0.0"


def app_display_name() -> str:
    return "Hub Dev"


def _http_json(url: str, timeout: float = 12.0) -> object:
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "Hub Dev"},
    )
    last_error: BaseException | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code in _TRANSIENT_HTTP and attempt < 2:
                time.sleep(0.4 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError):
            raise
    if last_error is None:
        raise urllib.error.URLError("GitHub release unavailable")
    raise last_error


def _fetch_latest() -> dict | None:
    last_error: BaseException | None = None
    for url in (RELEASES_LATEST_API, RELEASES_LIST_API):
        try:
            data = _http_json(url)
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code in _TRANSIENT_HTTP:
                continue
            return None
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError):
            return None
        parsed = parse_latest_release(data)
        if parsed is not None:
            return parsed
    _ = last_error
    return None


def _is_our_download(url: str) -> bool:
    """True for our Flatpak in our repository, under one of its two owners.

    The address ends up in commands to copy and paste, so nothing else is accepted.
    """
    match = _DOWNLOAD_RE.fullmatch(url)
    if match is None:
        return False
    owner, repo, asset = match.groups()
    return (
        owner.lower() in {name.lower() for name in GITHUB_OWNERS}
        and repo == REPO_NAME
        and asset == ASSET_NAME
    )


def parse_latest_release(data: object) -> dict | None:
    if isinstance(data, dict):
        release = data
    elif isinstance(data, list) and data:
        first = data[0]
        if not isinstance(first, dict):
            return None
        release = first
    else:
        return None
    tag = str(release.get("tag_name") or "").lstrip("vV")
    url = ""
    for asset in release.get("assets") or []:
        if not isinstance(asset, dict):
            continue
        if asset.get("name") == ASSET_NAME:
            url = str(asset.get("browser_download_url") or "")
            break
    if not tag or not _is_our_download(url):
        return None
    return {"version": tag, "flatpak_url": url, "html_url": str(release.get("html_url") or "")}


def check_for_update(*, raise_on_error: bool = False) -> dict | None:
    info = _fetch_latest()
    if info is None:
        if raise_on_error:
            raise RuntimeError("GitHub release unavailable")
        return None
    remote = str(info["version"])
    local = local_version()
    if _semver_gt(remote, local):
        return info
    return None


def _semver_gt(a: str, b: str) -> bool:
    """True if version *a* is strictly newer than *b* (major.minor.patch only).

    Missing parts count as 0 and a pre-release suffix ("1.3.0-beta") is ignored,
    so short or decorated tags never crash the startup check.
    """

    def parts(v: str) -> tuple[int, int, int]:
        out: list[int] = []
        for chunk in v.strip().lstrip("vV").split(".")[:3]:
            digits = re.match(r"\d+", chunk)
            if digits is None:
                break
            out.append(int(digits.group(0)))
        out += [0] * (3 - len(out))
        return out[0], out[1], out[2]

    return parts(a) > parts(b)


def format_update_dialog_commands(info: dict) -> str:
    url = str(info.get("flatpak_url") or "")
    return (
        f"rm -f {ASSET_NAME}\n"
        f"wget --no-continue -O {ASSET_NAME} \\\n  {url}\n"
        f"flatpak install --user -y --reinstall ./{ASSET_NAME}\n"
        f"flatpak run {FLATPAK_ID}"
    )


def format_update_dialog_body(info: dict) -> str:
    return f"{app_display_name()} {local_version()} → {info.get('version', '?')}"

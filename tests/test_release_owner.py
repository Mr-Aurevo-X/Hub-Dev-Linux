# SPDX-License-Identifier: GPL-3.0-or-later
"""Updates work before and after the repository moves from Mr-Aurevo-X to MrAurevo (no network)."""
from __future__ import annotations

import email
import io
import json
import urllib.request
import urllib.response

import pytest

from core import updater

REPO = "Hub-Dev-Linux"
ASSET = f"v99.0.0/{updater.ASSET_NAME}"
ASKED = f"https://api.github.com/repos/Mr-Aurevo-X/{REPO}/releases/latest"
MOVED = "https://api.github.com/repositories/123456/releases/latest"


def _asset(owner: str) -> str:
    return f"https://github.com/{owner}/{REPO}/releases/download/{ASSET}"


def _release(url: str) -> dict:
    return {
        "tag_name": "v99.0.0",
        "html_url": f"https://github.com/MrAurevo/{REPO}/releases/tag/v99.0.0",
        "assets": [{"name": updater.ASSET_NAME, "browser_download_url": url}],
    }


@pytest.mark.parametrize("owner", ["Mr-Aurevo-X", "MrAurevo", "mraurevo", "mr-aurevo-x"])
def test_both_owners_are_accepted(owner: str) -> None:
    info = updater.parse_latest_release(_release(_asset(owner)))
    assert info is not None
    assert info["flatpak_url"] == _asset(owner)


@pytest.mark.parametrize(
    "url",
    [
        _asset("mr-aurevo"),
        _asset("mraurevox"),
        _asset("evil/MrAurevo"),
        _asset("MrAurevo").replace("github.com", "github.com.evil.example"),
        _asset("MrAurevo").replace("github.com", "github.com@evil.example"),
        _asset("MrAurevo").replace("github.com", "github.com:8443"),
        _asset("MrAurevo").replace("https://", "http://"),
        _asset("MrAurevo").replace(REPO, f"{REPO}-evil"),
        _asset("MrAurevo").replace(REPO, "linux-releases"),
        f"https://github.com/MrAurevo/{REPO}/releases/download/../../../../evil/repo/x.flatpak",
        f"https://github.com/MrAurevo/{REPO}/releases/download/%2e%2e/%2E./x.flatpak",
        _asset("MrAurevo") + "\nrm -rf ~",
        _asset("MrAurevo") + "\n",
        _asset("MrAurevo") + ";id",
        MOVED,
    ],
)
def test_everything_else_is_refused(url: str) -> None:
    assert updater.parse_latest_release(_release(url)) is None


def test_redirect_after_the_move_is_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []

    class MovedRepository(urllib.request.HTTPSHandler):
        """api.github.com after a transfer: 301 to /repositories/<id>, then the release."""

        def https_open(self, req: urllib.request.Request) -> urllib.response.addinfourl:
            asked.append(req.full_url)
            if req.full_url == MOVED:
                code, headers, body = 200, "", _release(_asset("MrAurevo"))
            else:
                code, headers, body = 301, f"Location: {MOVED}\n\n", {"message": "Moved Permanently"}
            answer = urllib.response.addinfourl(
                io.BytesIO(json.dumps(body).encode()), email.message_from_string(headers), req.full_url, code
            )
            answer.msg = "stub"
            return answer

    # The real urlopen and its redirect handling run; only the HTTPS connection is replaced.
    monkeypatch.setattr(urllib.request, "HTTPSHandler", MovedRepository)
    found = updater.check_for_update(raise_on_error=True)
    assert asked == [ASKED, MOVED]
    assert found is not None
    assert found["version"] == "99.0.0"
    assert _asset("MrAurevo") in updater.format_update_dialog_commands(found)

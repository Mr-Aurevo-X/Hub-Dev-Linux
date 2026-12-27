# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_legal_named_and_not_stub() -> None:
    for name in ("cgu.md", "rgpd.md", "licenses.md"):
        text = (ROOT / "ui_kit" / "legal" / name).read_text(encoding="utf-8")
        assert "À compléter après copie" not in text
        assert "MyApp" not in text
        assert "Hub Dev" in text
        assert "belge" in text.lower() or "belgian" in text.lower() or "Belgique" in text
    cgu = (ROOT / "ui_kit" / "legal" / "cgu.md").read_text(encoding="utf-8")
    rgpd = (ROOT / "ui_kit" / "legal" / "rgpd.md").read_text(encoding="utf-8")
    assert "100 % en local" not in cgu
    assert "installation automatique" in cgu.lower()
    assert "GitHub" in rgpd
    assert "désactivée par défaut" in rgpd
    assert "Pas de toggle" not in rgpd
    assert "si vous le demandez" not in rgpd
    assert "Gest_Linux_Pro" not in rgpd


def test_license_files_agree_on_gpl() -> None:
    for name in ("LICENSE.fr.md", "NOTICE", "PRIVACY.md", "SECURITY.md", "TERMS.md",
                 "THIRD_PARTY_NOTICES.md", "TRADEMARK.md", "README.md", "LEGAL.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "Hub Dev" in text, name
        assert "LocalDock_" not in text and "Windows 10" not in text, name
        assert "PolyForm" not in text, name
    assert "GNU GENERAL PUBLIC LICENSE" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    meta = (ROOT / "packaging" / "flatpak" / "org.mraurevox.HubDev.metainfo.xml").read_text(encoding="utf-8")
    assert "<project_license>GPL-3.0-or-later</project_license>" in meta
    for path in ROOT.glob("**/*.py"):
        if ".venv" in path.parts or "dist" in path.parts or ".flatpak-builder" in path.parts:
            continue
        assert "SPDX-License-Identifier: GPL-3.0-or-later" in path.read_text(encoding="utf-8"), path


def test_privacy_matches_update_check_default() -> None:
    from core import settings, updater

    privacy = (ROOT / "PRIVACY.md").read_text(encoding="utf-8")
    assert settings.DEFAULTS["check_updates_on_startup"] is False
    assert "off** by default" in privacy
    assert updater.RELEASES_LATEST_API.split("api.github.com")[1] in privacy


def test_version_is_the_same_everywhere() -> None:
    import re

    from core import updater

    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert updater.local_version() == version
    meta = (ROOT / "packaging" / "flatpak" / "org.mraurevox.HubDev.metainfo.xml").read_text(encoding="utf-8")
    assert re.search(r'<release version="([^"]+)"', meta).group(1) == version
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## (?!Unreleased)(\S+)", changelog, re.M).group(1) == version
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "releases/latest/download/org.mraurevox.HubDev.flatpak" in readme
    assert updater.RELEASE_REPO == "Mr-Aurevo-X/Hub-Dev-Linux"
    assert updater.RELEASES_LATEST_API.endswith("/repos/Mr-Aurevo-X/Hub-Dev-Linux/releases/latest")

# SPDX-License-Identifier: GPL-3.0-or-later
"""Sidebar fold/unfold repaint fix (ported from Hub Utilitaires)."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_sidebar_css_forces_repaint_of_folded_groups() -> None:
    """Transparent sidebar rows leave dotted trails after a fold/unfold on GTK 4.24.

    The theme must give idle headers/rows a near-invisible background, the CSS
    classes it targets must be the ones the sidebar uses, and GTK must parse the
    whole stylesheet without errors.
    """
    from ui_kit import theme

    css = theme.build_css(theme.merge_colors(theme.load_preset(theme.default_preset_id()), {}))
    assert ".nav-sidebar-root .nav-group-header:not(:hover):not(:active)" in css
    assert ".nav-sidebar-root .nav-subitem row:not(:hover)" in css
    assert "rgba(0, 0, 0, 0.01)" in css

    nav = (ROOT / "ui" / "nav.py").read_text(encoding="utf-8")
    for css_class in ("nav-sidebar-root", "nav-group-header", "nav-subitem"):
        assert f'add_css_class("{css_class}")' in nav

    gi = pytest.importorskip("gi")
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk

    errors: list[str] = []
    provider = Gtk.CssProvider()
    provider.connect("parsing-error", lambda _p, _s, err: errors.append(err.message))
    provider.load_from_string(css)
    assert errors == []

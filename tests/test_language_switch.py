# SPDX-License-Identifier: GPL-3.0-or-later
"""Switching FR/EN relabels the open pages and keeps what the user typed."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

gi = pytest.importorskip("gi")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, Gtk  # noqa: E402

from core import i18n  # noqa: E402

if not Gtk.init_check():
    pytest.skip("no display", allow_module_level=True)

from ui.main_window import MainWindow  # noqa: E402
from ui.nav import PAGE_KEYS  # noqa: E402


@pytest.fixture(scope="module")
def application() -> Adw.Application:
    app = Adw.Application(application_id="org.mraurevox.HubDevTest", flags=Gio.ApplicationFlags.NON_UNIQUE)
    app.register(None)
    return app


@pytest.fixture
def window(monkeypatch, application) -> Iterator[MainWindow]:
    monkeypatch.setattr("core.loopback.ports.list_loopback_ports", list)
    win = MainWindow(application)
    win._apply_language("fr")
    yield win
    win.destroy()
    i18n.set_language("fr")


def _texts(widget: Gtk.Widget) -> set[str]:
    found: set[str] = set()
    if isinstance(widget, (Gtk.Label, Gtk.Button)) and widget.get_label():
        found.add(widget.get_label())
    child = widget.get_first_child()
    while child is not None:
        found |= _texts(child)
        child = child.get_next_sibling()
    return found


def _set(view: Gtk.TextView, text: str) -> None:
    view.get_buffer().set_text(text)


def _get(view: Gtk.TextView) -> str:
    buf = view.get_buffer()
    return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)


def test_open_pages_are_relabelled(window: MainWindow) -> None:
    for key in PAGE_KEYS:
        window._ensure_page(key)
    window._show_page("loopback")
    assert "Effacer le scan" in _texts(window._pages["loopback"])
    window._apply_language("en")
    texts = _texts(window._pages["loopback"])
    assert "Clear scan" in texts
    assert "Effacer le scan" not in texts
    assert window._stack.get_visible_child_name() == "loopback"
    assert set(window._pages) == set(PAGE_KEYS)
    french = {i18n._STRINGS[k]["fr"] for k in i18n._STRINGS if i18n._STRINGS[k]["fr"] != i18n._STRINGS[k]["en"]}
    for key in PAGE_KEYS:
        assert not _texts(window._stack.get_child_by_name(key)) & french, key


def test_typed_text_survives(window: MainWindow, tmp_path) -> None:
    left, right = tmp_path / "a.txt", tmp_path / "b.txt"
    left.write_text("one\n", encoding="utf-8")
    right.write_text("two\n", encoding="utf-8")
    for key in PAGE_KEYS:
        window._ensure_page(key)
    _set(window._pages["json"]._view, '{"mine": 1}')
    _set(window._pages["env"]._view, "")
    _set(window._pages["lua"]._view, "print(1)")
    window._pages["loopback"]._path_entry.set_text("/tmp/project")
    window._pages["loopback"]._selected_id = "abc"
    snippets = window._pages["snippets"]
    snippets._name.set_text("name")
    snippets._tags.set_text("tag")
    _set(snippets._body, "body")
    diff = window._pages["textdiff"]
    diff.receive_paths([left, right])
    diff._ignore_ws.set_active(True)

    window._apply_language("en")

    assert _get(window._pages["json"]._view) == '{"mine": 1}'
    assert _get(window._pages["env"]._view) == ""
    assert _get(window._pages["lua"]._view) == "print(1)"
    assert window._pages["loopback"]._path_entry.get_text() == "/tmp/project"
    assert window._pages["loopback"]._selected_id == "abc"
    snippets = window._pages["snippets"]
    assert (snippets._name.get_text(), snippets._tags.get_text(), _get(snippets._body)) == ("name", "tag", "body")
    new_diff = window._pages["textdiff"]
    assert new_diff is not diff
    assert (new_diff._path_a, new_diff._path_b) == (left, right)
    assert new_diff._ignore_ws.get_active()
    assert "one" in _get(new_diff._left)


def test_running_disk_scan_is_not_interrupted(window: MainWindow) -> None:
    class Running:
        def is_alive(self) -> bool:
            return True

    page = window._pages["loopback"]
    page._disk_thread = Running()
    window._apply_language("en")
    assert window._pages["loopback"] is page
    page._on_disk_scan_done(0, None)
    assert window._pages["loopback"] is not page
    assert "Clear scan" in _texts(window._pages["loopback"])


def test_language_slider_follows(window: MainWindow) -> None:
    window._layout._lang_scale.set_value(1)
    assert i18n.language() == "en"
    window._layout._lang_scale.set_value(0)
    assert i18n.language() == "fr"
    assert "Effacer le scan" in _texts(window._pages["loopback"])

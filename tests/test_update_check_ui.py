# SPDX-License-Identifier: GPL-3.0-or-later
"""Update check runs off the GTK main loop and always gives manual feedback."""

from __future__ import annotations

import threading

import pytest

gi = pytest.importorskip("gi")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from ui import main_window  # noqa: E402


class _Fake:
    _on_update_checked = main_window.MainWindow._on_update_checked
    _run_update_check = main_window.MainWindow._run_update_check

    def __init__(self) -> None:
        self._toast = object()
        self.done = threading.Event()
        self.calls: list[tuple] = []


@pytest.mark.parametrize(
    ("behaviour", "manual", "expected_key"),
    [
        ("none", True, "update_up_to_date"),
        ("raise", True, "update_unavailable"),
        ("none", False, None),
    ],
)
def test_update_check_feedback(monkeypatch, behaviour, manual, expected_key) -> None:
    toasts: list[str] = []
    main_thread = threading.get_ident()
    worker_threads: list[int] = []

    def fake_check(*, raise_on_error: bool = False):
        worker_threads.append(threading.get_ident())
        if behaviour == "raise":
            raise RuntimeError("GitHub release unavailable")
        return None

    monkeypatch.setattr(main_window.updater, "check_for_update", fake_check)
    monkeypatch.setattr(main_window, "show_toast", lambda overlay, text, secs: toasts.append(text))
    fake = _Fake()

    def idle_add(fn, *args):
        fn(*args)
        fake.done.set()

    monkeypatch.setattr(main_window.GLib, "idle_add", idle_add)
    fake._run_update_check(manual=manual)
    assert fake.done.wait(5)
    assert worker_threads and worker_threads[0] != main_thread
    if expected_key is None:
        assert toasts == []
    else:
        assert toasts == [main_window.i18n.t(expected_key, version=main_window.updater.local_version())]


def test_update_check_is_off_by_default_for_new_and_existing_prefs(tmp_path) -> None:
    from core import settings as app_settings

    assert app_settings.load_settings()["check_updates_on_startup"] is False
    # Existing prefs written before the key existed stay opt-out.
    app_settings.settings_path().write_text('{"language": "en", "language_chosen": true}', encoding="utf-8")
    loaded = app_settings.load_settings()
    assert loaded["language"] == "en"
    assert loaded["check_updates_on_startup"] is False


@pytest.mark.parametrize(("enabled", "expected_calls"), [(False, 0), (True, 1)])
def test_startup_check_makes_no_network_call_unless_opted_in(monkeypatch, enabled, expected_calls) -> None:
    runs: list[bool] = []

    class Win:
        _maybe_check_updates = main_window.MainWindow._maybe_check_updates

        def __init__(self) -> None:
            self._settings = {"check_updates_on_startup": enabled}

        def _run_update_check(self, *, manual: bool) -> None:
            runs.append(manual)

    def no_network(*args, **kwargs):
        raise AssertionError("network call at startup while opted out")

    monkeypatch.setattr(main_window.updater.urllib.request, "urlopen", no_network)
    assert Win()._maybe_check_updates() is False
    assert runs == [False] * expected_calls

# SPDX-License-Identifier: GPL-3.0-or-later
"""Critical paths: ss parsing, port ownership, real start/stop of a local server."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time

import pytest

from core.loopback import history, hostcmd, ports, spawn
from core.loopback.registry import AppEntry, Registry

SS_SAMPLE = """\
State  Recv-Q Send-Q Local Address:Port  Peer Address:PortProcess
LISTEN 0      511        127.0.0.1:5173       0.0.0.0:*    users:(("node",pid=4101,fd=22))
LISTEN 0      4096       127.0.0.1:631        0.0.0.0:*
LISTEN 0      4096   127.0.0.53%lo:53         0.0.0.0:*    users:(("systemd-resolve",pid=600,fd=17))
LISTEN 0      511          0.0.0.0:8080       0.0.0.0:*    users:(("python3",pid=4202,fd=3))
LISTEN 0      511            [::1]:4321          [::]:*    users:(("node",pid=4303,fd=19))
LISTEN 0      511                *:3000             *:*    users:(("next-server",pid=4404,fd=20))
LISTEN 0      511        127.0.0.1:8000       0.0.0.0:*    users:(("python",pid=4505,fd=5),("python",pid=4506,fd=5))
"""


def _fake_ss(monkeypatch, text: str) -> None:
    monkeypatch.setattr(ports.hostcmd, "which", lambda cmd: "/usr/bin/ss")
    monkeypatch.setattr(
        ports.hostcmd,
        "run",
        lambda args, **kw: subprocess.CompletedProcess(args, 0, stdout=text, stderr=""),
    )


def test_list_loopback_ports_parses_ipv4_ipv6_and_skips_public(monkeypatch) -> None:
    _fake_ss(monkeypatch, SS_SAMPLE)
    rows = ports.list_loopback_ports()
    by_port = {row.port: row for row in rows}
    assert by_port[5173].pid == 4101 and by_port[5173].process_name == "node"
    assert by_port[4321].addr == "[::1]"
    assert by_port[53].pid == 600
    # Rows without a visible owner (other user / root) cannot be stopped: skipped.
    assert 631 not in by_port
    # Non-loopback listeners are never offered for stop.
    assert 8080 not in by_port and 3000 not in by_port
    assert [row.port for row in rows] == sorted(row.port for row in rows)


def test_list_loopback_ports_without_ss_is_empty(monkeypatch) -> None:
    monkeypatch.setattr(ports.hostcmd, "which", lambda cmd: None)
    assert ports.list_loopback_ports() == []


def test_list_loopback_ports_survives_ss_failure(monkeypatch) -> None:
    monkeypatch.setattr(ports.hostcmd, "which", lambda cmd: "/usr/bin/ss")

    def boom(args, **kw):
        raise subprocess.TimeoutExpired(args, 8)

    monkeypatch.setattr(ports.hostcmd, "run", boom)
    assert ports.list_loopback_ports() == []


def test_is_loopback_port_open_and_pids(monkeypatch) -> None:
    _fake_ss(monkeypatch, SS_SAMPLE)
    assert ports.is_loopback_port_open(5173)
    assert not ports.is_loopback_port_open(9999)
    assert ports.pids_on_port(8000) == [4505]


def test_kill_pid_goes_through_host_inside_flatpak(monkeypatch) -> None:
    monkeypatch.setenv("FLATPAK_ID", "org.mraurevox.HubDev")
    calls: list[list[str]] = []
    monkeypatch.setattr(
        hostcmd.subprocess,
        "run",
        lambda argv, **kw: calls.append(list(argv)) or subprocess.CompletedProcess(argv, 0),
    )
    ports.kill_pid(4242, force=True)
    assert calls == [["flatpak-spawn", "--host", "--", "kill", "-KILL", "4242"]]


def test_kill_port_listeners_escalates_to_sigkill(monkeypatch) -> None:
    sent: list[tuple[int, bool]] = []
    monkeypatch.setattr(spawn.ports, "pids_on_port", lambda port: [77])
    monkeypatch.setattr(spawn.ports, "kill_pid", lambda pid, force=False: sent.append((pid, force)))
    monkeypatch.setattr(spawn.time, "sleep", lambda s: None)
    spawn._kill_port_listeners(5173)
    assert sent == [(77, False), (77, True)]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_port(port: int, *, open_: bool, timeout: float = 8.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket() as sock:
            sock.settimeout(0.2)
            is_open = sock.connect_ex(("127.0.0.1", port)) == 0
        if is_open == open_:
            return True
        time.sleep(0.1)
    return False


@pytest.fixture
def isolated_registry(monkeypatch, tmp_path):
    entries: list[AppEntry] = []
    monkeypatch.setattr(Registry, "load", classmethod(lambda cls: Registry(apps=list(entries))))
    monkeypatch.setattr(spawn.toolchain, "ensure_pnpm_shim", lambda version="9": None)
    spawn._running.clear()
    yield entries
    for app_id in list(spawn._running):
        proc = spawn._running.pop(app_id)
        proc.kill()
        proc.wait(timeout=5)


@pytest.mark.skipif(shutil.which("ss") is None, reason="ss (iproute2) required")
def test_real_start_then_stop_frees_the_port(isolated_registry, tmp_path) -> None:
    port = _free_port()
    entry = AppEntry(
        id="http",
        name="HTTP",
        cwd=str(tmp_path),
        command=sys.executable,
        args=["-m", "http.server", str(port), "--bind", "127.0.0.1"],
        preferred_port=port,
    )
    isolated_registry.append(entry)

    spawn.start(entry)
    assert spawn.is_running("http")
    pid = spawn.running_pid("http")
    assert pid is not None
    assert _wait_port(port, open_=True), "server never listened"
    assert pid in ports.pids_on_port(port)

    spawn.stop("http")
    assert not spawn.is_running("http")
    assert _wait_port(port, open_=False), "port still open after stop"
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)
    events = [item["event"] for item in history.load()]
    assert events[-2:] == ["start", "stop"]


@pytest.mark.skipif(shutil.which("ss") is None, reason="ss (iproute2) required")
def test_start_skips_when_port_already_listening(isolated_registry, tmp_path) -> None:
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]
        entry = AppEntry(id="dup", name="Dup", cwd=str(tmp_path), command="python3", preferred_port=port)
        spawn.start(entry)
        assert not spawn.is_running("dup")
        assert history.load()[-1]["event"] == "already"


def test_start_reports_immediate_exit(isolated_registry, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(spawn.ports, "is_loopback_port_open", lambda port: False)
    entry = AppEntry(
        id="dies",
        name="Dies",
        cwd=str(tmp_path),
        command=sys.executable,
        args=["-c", "import sys; print('boom-from-child'); sys.exit(3)"],
        preferred_port=None,
    )
    with pytest.raises(RuntimeError, match="boom-from-child"):
        spawn.start(entry)
    assert not spawn.is_running("dies")


def test_start_refuses_missing_cwd_and_bad_command(isolated_registry, tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        spawn.start(AppEntry(id="a", name="a", cwd=str(tmp_path / "nope"), command="npm"))
    with pytest.raises(ValueError):
        spawn.start(AppEntry(id="b", name="b", cwd=str(tmp_path), command="npm;rm"))


def test_start_twice_is_refused(isolated_registry, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(spawn.ports, "is_loopback_port_open", lambda port: False)
    entry = AppEntry(
        id="sleep",
        name="Sleep",
        cwd=str(tmp_path),
        command=sys.executable,
        args=["-c", "import time; time.sleep(30)"],
    )
    isolated_registry.append(entry)
    spawn.start(entry)
    with pytest.raises(RuntimeError, match="déjà en cours"):
        spawn.start(entry)
    spawn.stop("sleep")
    assert not spawn.is_running("sleep")


def test_flatpak_start_forwards_host_path_not_sandbox_path(isolated_registry, monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("FLATPAK_ID", "org.mraurevox.HubDev")
    monkeypatch.setenv("PATH", "/app/bin:/usr/bin")
    monkeypatch.setattr(spawn.hostcmd, "host_path", lambda: "/usr/local/bin:/usr/bin:/bin")
    monkeypatch.setattr(spawn.toolchain, "extra_bin_dirs", lambda: [])
    monkeypatch.setattr(spawn.ports, "is_loopback_port_open", lambda port: False)
    seen: list[list[str]] = []

    class FakeProc:
        pid = 1

        def poll(self):
            return None

    def fake_popen(argv, **kwargs):
        seen.append(list(argv))
        return FakeProc()

    monkeypatch.setattr(spawn.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(spawn.time, "sleep", lambda s: None)
    spawn.start(AppEntry(id="fp", name="fp", cwd=str(tmp_path), command="npm", args=["run", "dev"]))
    spawn._running.pop("fp", None)
    path_flags = [arg for arg in seen[0] if arg.startswith("--env=PATH=")]
    assert path_flags == ["--env=PATH=/usr/local/bin:/usr/bin:/bin"]

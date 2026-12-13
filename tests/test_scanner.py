# SPDX-License-Identifier: GPL-3.0-or-later
from __future__ import annotations

import json
from pathlib import Path

from core.loopback import hostcmd, scanner
from core.loopback.registry import AppEntry, Registry


def _no_pnpm_which(cmd: str, path: str | None = None) -> str | None:
    if path:
        return None
    if cmd in {"npm", "npx"}:
        return f"/usr/bin/{cmd}"
    return None


def _write_pkg(path, scripts: dict[str, str], *, pnpm: bool = False) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / "package.json").write_text(
        json.dumps({"name": path.name, "scripts": scripts}),
        encoding="utf-8",
    )
    if pnpm:
        (path / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")


def test_scan_finds_dev_local_and_nested_game(tmp_path) -> None:
    _write_pkg(tmp_path, {"dev:local": "node scripts/dev-local.mjs"}, pnpm=True)
    game = tmp_path / "games" / "battler-x"
    _write_pkg(game, {"dev": "vite"}, pnpm=True)
    hits = scanner.scan_root(tmp_path)
    names = {item.name for item in hits}
    assert tmp_path.name in names
    assert "battler-x" not in names
    root = next(item for item in hits if item.cwd == str(tmp_path))
    assert root.command in {"pnpm", "npm"}
    assert root.args == ["run", "dev:local"]


def test_scan_skips_test_fixtures(tmp_path) -> None:
    fixture = tmp_path / "tests" / "fixtures" / "vite-app"
    _write_pkg(fixture, {"dev": "vite --port 3001"})
    (fixture / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    assert scanner.scan_root(tmp_path) == []


def test_should_skip_docker_netns() -> None:
    assert scanner.should_skip_path("/run/host/root/run/docker/netns/9e97edfa1727")
    assert scanner.should_skip_path("/run/host")
    assert scanner.should_skip_path("/run/docker/netns/abc")
    assert scanner.should_skip_path(Path("/var/lib/docker/overlay2")) is True
    assert scanner.should_skip_path("/.snapshots/1")
    assert scanner.should_skip_path("/run/media/u/Win/Windows")
    assert scanner.should_skip_path("/run/media/u/Win/Users/aurel/AppData")
    assert scanner.should_skip_path("/run/media/u/Win/Users/aurel/.vscode")


def test_extra_mount_roots_keep_user_disks_only() -> None:
    text = "\n".join(
        [
            "x /usr btrfs rw 0 0",
            "x /app btrfs rw 0 0",
            "x /.snapshots btrfs rw 0 0",
            "x /run/flatpak/doc fuse.portal rw 0 0",
            "x /home btrfs rw 0 0",
            "x /run/media/u/Game\\040Base ntfs3 rw 0 0",
            "x /mnt/data ext4 rw 0 0",
            "x /dev/pts devpts rw 0 0",
        ]
    )
    got = {str(path) for path in scanner.extra_mount_roots(text)}
    assert got == {"/run/media/u/Game Base", "/mnt/data"}


def test_collapse_nested_roots(tmp_path) -> None:
    child = tmp_path / "user"
    child.mkdir()
    assert scanner.collapse_nested_roots([child, tmp_path]) == [tmp_path]


def test_detect_python_does_not_spawn_which_on_empty_dirs(tmp_path, monkeypatch) -> None:
    for index in range(8):
        (tmp_path / f"empty-{index}").mkdir()

    def boom(cmd: str) -> str | None:
        raise AssertionError(f"which should not run on empty dirs: {cmd}")

    monkeypatch.setattr(hostcmd, "which", boom)
    assert scanner.scan_root(tmp_path) == []


def test_scan_disk_skips_forbidden_root_and_keeps_ok(tmp_path, monkeypatch) -> None:
    _write_pkg(tmp_path / "ok", {"dev": "vite --port 3001"})
    (tmp_path / "ok" / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    forbidden = Path("/run/host/root/run/docker/netns/9e97edfa1727")
    monkeypatch.setattr(hostcmd, "which", lambda cmd: f"/usr/bin/{cmd}" if cmd in {"pnpm", "npm"} else None)
    hits = scanner.scan_disk(roots=[forbidden, tmp_path], require_launchable=True)
    assert {item.name for item in hits} == {"ok"}


def test_is_dir_swallows_permission_error(tmp_path, monkeypatch) -> None:
    blocked = tmp_path / "blocked"

    def boom(self: Path) -> bool:
        raise PermissionError(13, "Permission non accordée", str(self))

    monkeypatch.setattr(Path, "is_dir", boom)
    assert scanner._is_dir(blocked) is False
    assert scanner.scan_root(blocked) == []


def test_scan_skips_node_modules(tmp_path) -> None:
    nested = tmp_path / "node_modules" / "vite"
    _write_pkg(nested, {"dev": "echo"})
    assert scanner.scan_root(tmp_path) == []


def test_normalize_root_resolves_symlink(tmp_path) -> None:
    real = tmp_path / "Users" / "proj"
    real.mkdir(parents=True)
    alias = tmp_path / "Documents and Settings"
    alias.symlink_to(tmp_path / "Users")
    linked = alias / "proj"
    assert scanner.normalize_root(linked) == real.resolve()


def test_add_allowed_root_dedupes_and_rejects_skip(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Registry, "path", classmethod(lambda cls: tmp_path / "apps.json"))
    real = tmp_path / "Users" / "proj"
    real.mkdir(parents=True)
    alias = tmp_path / "Documents and Settings"
    alias.symlink_to(tmp_path / "Users")
    reg = Registry.default_empty()
    reg.allowed_roots = []
    assert reg.add_allowed_root(str(alias / "proj")) is True
    assert reg.add_allowed_root(str(real)) is False
    assert len(reg.allowed_roots) == 1
    junk = tmp_path / "node_modules"
    junk.mkdir()
    assert reg.add_allowed_root(str(junk)) is False


def test_empty_linked_roots(tmp_path) -> None:
    root = tmp_path / "lounge"
    root.mkdir()
    from core.loopback.registry import AppEntry

    apps = [AppEntry(id="other", name="other", cwd=str(tmp_path / "elsewhere"), command="npm")]
    assert scanner.empty_linked_roots([str(root)], apps) == [str(root.resolve())]


def test_apps_grouped_by_root(tmp_path) -> None:
    root = tmp_path / "lounge"
    game = root / "games" / "factory-x"
    game.mkdir(parents=True)
    from core.loopback.registry import AppEntry

    apps = [
        AppEntry(id="factory-x", name="factory-x", cwd=str(game), command="pnpm"),
        AppEntry(id="other", name="other", cwd=str(tmp_path / "elsewhere"), command="npm"),
    ]
    groups = scanner.apps_grouped_by_root([str(root)], apps)
    assert groups[0][0] == str(root.resolve())
    assert [a.id for a in groups[0][1]] == ["factory-x"]
    assert groups[1][1][0].id == "other"


def test_apps_grouped_by_root_prefers_nested_root(tmp_path) -> None:
    parent = tmp_path / "Documents"
    lounge = parent / "Dev Game Be Like Vercel"
    lounge.mkdir(parents=True)
    from core.loopback.registry import AppEntry

    apps = [AppEntry(id="lounge", name="lounge", cwd=str(lounge), command="npm")]
    groups = scanner.apps_grouped_by_root([str(parent), str(lounge)], apps)
    by_root = {root: [item.id for item in items] for root, items in groups}
    assert by_root[str(lounge.resolve())] == ["lounge"]
    assert by_root[str(parent.resolve())] == []


def test_scan_skips_lint_only_package(tmp_path) -> None:
    _write_pkg(tmp_path, {"lint": "eslint .", "test": "vitest"})
    assert scanner.scan_root(tmp_path) == []


def test_scan_finds_preview_and_reads_port(tmp_path) -> None:
    _write_pkg(tmp_path, {"preview": "vite preview --port 4173"})
    hits = scanner.scan_root(tmp_path)
    assert len(hits) == 1
    assert hits[0].args == ["run", "preview"]
    assert hits[0].preferred_port == 4173


def test_scan_finds_flask_and_fastapi(tmp_path) -> None:
    flask_dir = tmp_path / "flask-app"
    flask_dir.mkdir()
    (flask_dir / "app.py").write_text("from flask import Flask\napp = Flask(__name__)\n", encoding="utf-8")
    api = tmp_path / "api"
    api.mkdir()
    (api / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n", encoding="utf-8")
    hits = {item.name: item for item in scanner.scan_root(tmp_path)}
    assert hits["flask-app"].command in {"python", "python3"}
    assert hits["flask-app"].preferred_port == 5000
    assert "flask" in " ".join(hits["flask-app"].args).lower() or hits["flask-app"].args[0] == "-m"
    assert hits["api"].preferred_port == 8000
    assert "uvicorn" in " ".join([hits["api"].command, *hits["api"].args])


def test_scan_prefers_node_hub_over_compose(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(hostcmd, "which", _no_pnpm_which)
    (tmp_path / "pnpm-workspace.yaml").write_text("packages:\n  - 'apps/*'\n", encoding="utf-8")
    (tmp_path / "package.json").write_text(
        json.dumps(
            {
                "name": "mr-x-sentinel",
                "packageManager": "pnpm@9.15.0",
                "scripts": {"dev": "pnpm run docker:up && pnpm --filter @sentinel/dashboard dev"},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "compose.yaml").write_text(
        "services:\n  db:\n    ports:\n      - '127.0.0.1:5433:5432'\n",
        encoding="utf-8",
    )
    dash = tmp_path / "apps" / "dashboard"
    _write_pkg(dash, {"dev": "next dev -p 3000"})
    hits = scanner.scan_root(tmp_path)
    assert len(hits) == 1
    assert hits[0].command == "npx"
    assert hits[0].preferred_port == 3000


def test_scan_finds_artisan_and_compose(tmp_path) -> None:
    artisan = tmp_path / "laravel"
    artisan.mkdir()
    (artisan / "artisan").write_text("#!/usr/bin/env php\n", encoding="utf-8")
    compose = tmp_path / "stack"
    compose.mkdir()
    (compose / "compose.yaml").write_text(
        "services:\n  web:\n    ports:\n      - '127.0.0.1:8088:80'\n",
        encoding="utf-8",
    )
    hits = {item.name: item for item in scanner.scan_root(tmp_path)}
    assert hits["laravel"].command == "php"
    assert hits["laravel"].args[:2] == ["artisan", "serve"]
    assert hits["laravel"].preferred_port == 8000
    assert hits["stack"].preferred_port == 8088
    assert hits["stack"].command in {"docker", "docker-compose"}


def test_is_launchable_requires_command_and_port(tmp_path, monkeypatch) -> None:
    from core.loopback.scanner import ProposedApp

    monkeypatch.setattr(scanner.hostcmd, "which", lambda cmd: None)
    known = ProposedApp("demo", str(tmp_path), "pnpm", ["run", "dev"], 5173)
    assert scanner.is_launchable(known) is True
    unknown = ProposedApp("demo", str(tmp_path), "not-a-real-bin", ["run", "dev"], 5173)
    assert scanner.is_launchable(unknown) is False
    no_port = ProposedApp("demo", str(tmp_path), "pnpm", ["run", "dev"], None)
    assert scanner.is_launchable(no_port) is False


def test_scan_finds_node_app_when_which_is_empty(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(hostcmd, "which", lambda cmd: None)
    monkeypatch.setattr(scanner.toolchain, "which_pnpm", lambda: None)
    _write_pkg(tmp_path, {"dev": "vite --port 3001"})
    (tmp_path / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    hits = scanner.scan_root(tmp_path)
    assert len(hits) == 1
    assert hits[0].command == "npm"
    assert hits[0].preferred_port == 3001
    assert scanner.is_launchable(hits[0]) is True


def test_scan_reads_port_from_dev_local_script(tmp_path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "dev-local.mjs").write_text(
        "const port = Number(process.env.PORT || 4180)\n",
        encoding="utf-8",
    )
    _write_pkg(tmp_path, {"dev:local": "node scripts/dev-local.mjs"}, pnpm=True)
    (tmp_path / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    hits = scanner.scan_root(tmp_path)
    assert len(hits) == 1
    assert hits[0].args == ["run", "dev:local"]
    assert hits[0].preferred_port == 4180
    assert hits[0].command in {"pnpm", "npm", "yarn", "bun"}


def test_scan_skips_workspace_games_when_hub_exists(tmp_path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "dev-local.mjs").write_text(
        "const port = Number(process.env.PORT || 4180)\n",
        encoding="utf-8",
    )
    _write_pkg(tmp_path, {"dev:local": "node scripts/dev-local.mjs"}, pnpm=True)
    (tmp_path / "pnpm-workspace.yaml").write_text("packages:\n  - 'games/*'\n", encoding="utf-8")
    game = tmp_path / "games" / "battler-x"
    _write_pkg(game, {"dev": "vite"}, pnpm=True)
    (game / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    hits = scanner.scan_root(tmp_path)
    names = {item.name for item in hits}
    assert tmp_path.name in names
    assert "battler-x" not in names
    assert hits[0].preferred_port == 4180


def test_scan_skips_games_when_parent_has_dev_local_without_workspace(tmp_path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "dev-local.mjs").write_text(
        "const port = Number(process.env.PORT || 4180)\n",
        encoding="utf-8",
    )
    _write_pkg(tmp_path, {"dev:local": "node scripts/dev-local.mjs"})
    game = tmp_path / "games" / "battler-x"
    _write_pkg(game, {"dev": "vite"})
    (game / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    hits = scanner.scan_root(tmp_path)
    assert {item.name for item in hits} == {tmp_path.name}
    assert hits[0].preferred_port == 4180


def test_scan_apps_replaces_stale_games_under_root(tmp_path, monkeypatch) -> None:
    from core.loopback.registry import AppEntry, Registry

    monkeypatch.setattr(Registry, "path", classmethod(lambda cls: tmp_path / "apps.json"))
    lounge = tmp_path / "lounge"
    keep_dir = tmp_path / "keep-app"
    (lounge / "scripts").mkdir(parents=True)
    (lounge / "scripts" / "dev-local.mjs").write_text(
        "const port = Number(process.env.PORT || 4180)\n",
        encoding="utf-8",
    )
    _write_pkg(lounge, {"dev:local": "node scripts/dev-local.mjs"})
    game = lounge / "games" / "battler-x"
    _write_pkg(game, {"dev": "vite"})
    (game / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    keep_dir.mkdir()
    reg = Registry.default_empty()
    reg.allowed_roots = [str(lounge)]
    reg.apps = [
        AppEntry(id="hub", name="old-hub", cwd=str(lounge), command="npm", args=["run", "dev"], preferred_port=5173),
        AppEntry(id="battler-x", name="battler-x", cwd=str(game), command="npm", args=["run", "dev"], preferred_port=5173),
        AppEntry(id="keep", name="keep", cwd=str(keep_dir), command="npm", args=["run", "dev"]),
    ]
    reg.save()
    loaded = Registry.load()
    loaded.scan_apps()
    apps = Registry.load().apps
    names = {app.name for app in apps}
    assert "battler-x" not in names
    hub = next(app for app in apps if Path(app.cwd).resolve() == lounge.resolve())
    assert hub.args == ["run", "dev:local"]
    assert hub.preferred_port == 4180
    assert "keep" in names


def test_scan_uses_npx_when_scripts_need_pnpm(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(hostcmd, "which", _no_pnpm_which)
    (tmp_path / "pnpm-workspace.yaml").write_text("packages:\n  - 'apps/*'\n", encoding="utf-8")
    (tmp_path / "package.json").write_text(
        json.dumps(
            {
                "name": "mr-x-sentinel",
                "packageManager": "pnpm@9.15.0",
                "scripts": {
                    "dev": 'pnpm run docker:up && pnpm --filter @sentinel/dashboard dev',
                    "docker:up": "docker compose up -d",
                },
            }
        ),
        encoding="utf-8",
    )
    dash = tmp_path / "apps" / "dashboard"
    _write_pkg(dash, {"dev": "next dev -p 3000"})
    hits = scanner.scan_root(tmp_path)
    assert len(hits) == 1
    assert hits[0].command == "npx"
    assert hits[0].args[:3] == ["--yes", "pnpm@9.15.0", "run"]
    assert hits[0].args[-1] == "dev"
    assert hits[0].preferred_port == 3000
    assert "dashboard" not in {item.name for item in hits}


def test_scan_apps_refreshes_existing_outside_roots(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Registry, "path", classmethod(lambda cls: tmp_path / "apps.json"))
    monkeypatch.setattr(hostcmd, "which", _no_pnpm_which)
    lounge = tmp_path / "lounge"
    (lounge / "scripts").mkdir(parents=True)
    (lounge / "scripts" / "dev-local.mjs").write_text(
        "const port = Number(process.env.PORT || 4180)\n",
        encoding="utf-8",
    )
    _write_pkg(lounge, {"dev:local": "node scripts/dev-local.mjs"})
    sentinel = tmp_path / "Discord Bot" / "Sentinel"
    dash = sentinel / "apps" / "dashboard"
    sentinel.mkdir(parents=True)
    (sentinel / "pnpm-workspace.yaml").write_text("packages:\n  - 'apps/*'\n", encoding="utf-8")
    (sentinel / "package.json").write_text(
        json.dumps(
            {
                "name": "mr-x-sentinel",
                "packageManager": "pnpm@9.15.0",
                "scripts": {
                    "dev": "pnpm run docker:up && pnpm --filter @sentinel/dashboard dev",
                    "docker:up": "docker compose up -d",
                },
            }
        ),
        encoding="utf-8",
    )
    _write_pkg(dash, {"dev": "next dev -p 3000"})
    reg = Registry.default_empty()
    reg.allowed_roots = [str(lounge)]
    reg.apps = [
        AppEntry(
            id="sentinel",
            name="Sentinel",
            cwd=str(sentinel),
            command="npm",
            args=["run", "dev"],
            preferred_port=None,
        ),
        AppEntry(
            id="dashboard",
            name="dashboard",
            cwd=str(dash),
            command="npm",
            args=["run", "dev"],
            preferred_port=3000,
        ),
    ]
    reg.save()
    Registry.load().scan_apps()
    apps = Registry.load().apps
    names = {app.name for app in apps}
    assert "dashboard" not in names
    sent = next(app for app in apps if Path(app.cwd).resolve() == sentinel.resolve())
    assert sent.command == "npx"
    assert sent.args[:3] == ["--yes", "pnpm@9.15.0", "run"]
    assert sent.preferred_port == 3000


def test_scan_disk_only_keeps_launchable(tmp_path, monkeypatch) -> None:
    _write_pkg(tmp_path / "ok", {"dev": "vite"}, pnpm=True)
    (tmp_path / "ok" / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    _write_pkg(tmp_path / "lint-only", {"lint": "eslint ."})
    monkeypatch.setattr(hostcmd, "which", lambda cmd: f"/usr/bin/{cmd}" if cmd in {"pnpm", "npm"} else None)
    hits = scanner.scan_disk(roots=[tmp_path], require_launchable=True)
    names = {item.name for item in hits}
    assert "ok" in names
    assert "lint-only" not in names
    assert all(item.preferred_port for item in hits)
    assert all(item.command and item.args for item in hits)


def test_scan_disk_replaces_stale_without_roots(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(Registry, "path", classmethod(lambda cls: tmp_path / "apps.json"))
    monkeypatch.setattr(hostcmd, "which", lambda cmd: f"/usr/bin/{cmd}" if cmd in {"pnpm", "npm"} else None)
    keep = tmp_path / "ok"
    _write_pkg(keep, {"dev": "vite"}, pnpm=True)
    (keep / "vite.config.ts").write_text("export default {}\n", encoding="utf-8")
    stale = tmp_path / "gone"
    stale.mkdir()
    reg = Registry.default_empty()
    reg.allowed_roots = []
    reg.apps = [
        AppEntry(
            id="stale",
            name="stale",
            cwd=str(stale),
            command="npm",
            args=["run", "dev"],
            preferred_port=5173,
        )
    ]
    reg.save()
    monkeypatch.setattr(scanner, "disk_scan_roots", lambda: [tmp_path])
    Registry.load().scan_disk()
    apps = Registry.load().apps
    names = {app.name for app in apps}
    assert "stale" not in names
    assert "ok" in names
    assert Registry.load().allowed_roots == []


def test_detects_django_with_local_venv(tmp_path) -> None:
    proj = tmp_path / "shop"
    (proj / ".venv" / "bin").mkdir(parents=True)
    py = proj / ".venv" / "bin" / "python"
    py.write_text("#!/bin/sh\n", encoding="utf-8")
    py.chmod(0o755)
    (proj / "manage.py").write_text("import django\n", encoding="utf-8")
    hit = scanner._detect_python(proj)
    assert hit is not None
    assert hit.command == str(py)
    assert hit.args == ["manage.py", "runserver", "127.0.0.1:8000"]
    assert hit.preferred_port == 8000
    assert scanner.is_launchable(hit)
    Registry.default_empty().validate_command(hit.command)


def test_detects_rails_binstub_and_gemfile(tmp_path, monkeypatch) -> None:
    binstub = tmp_path / "blog"
    (binstub / "bin").mkdir(parents=True)
    (binstub / "bin" / "rails").write_text("#!/usr/bin/env ruby\n", encoding="utf-8")
    (binstub / "bin" / "rails").chmod(0o755)
    hit = scanner._detect_rails(binstub)
    assert hit is not None and hit.command == "bin/rails"
    assert hit.args == ["server", "-b", "127.0.0.1", "-p", "3000"]
    assert scanner.is_launchable(hit)

    gem = tmp_path / "api"
    gem.mkdir()
    (gem / "Gemfile").write_text("source 'https://rubygems.org'\ngem 'rails', '~> 8.0'\n", encoding="utf-8")
    (gem / ".env").write_text("PORT=4567\n", encoding="utf-8")
    hit = scanner._detect_rails(gem)
    assert hit is not None and hit.command == "rails" and hit.preferred_port == 4567

    plain = tmp_path / "gem-only"
    plain.mkdir()
    (plain / "Gemfile").write_text("gem 'sinatra'\n", encoding="utf-8")
    assert scanner._detect_rails(plain) is None

# Changelog — Hub Dev

## 1.2.11 — 2026-12-27

- Switching language updates the open pages at once and keeps the text you typed.
- The title bar shows the app name and its version. The author is displayed as Mr-Aurevo.
- The update button uses an icon that every theme has.
- Update check: keeps working after the repository moves from `Mr-Aurevo-X` to `MrAurevo`. Links under these two owners only are accepted; a release that links its Flatpak anywhere else is ignored.

## 1.2.10 — 2026-12-13

Audit release (Linux, Flatpak only).

### Fixed
- Flatpak: dev servers started through `flatpak-spawn --host` now get the host session `PATH` instead of the sandbox one, so tools in `/usr/local/bin`, rustup, `/opt`… no longer fail with "command not found".
- A truncated or invalid `apps.json` no longer leaves the app running without a window: the file is kept aside as `apps.json.corrupt-<time>` and Hub Dev starts empty. The registry is now written atomically.
- Shell injection through the `packageManager` field of a `package.json` in the generated pnpm launcher.
- The update check no longer crashes on short or pre-release versions (`1.3` vs `1.3.0`).
- The update check runs off the GTK main loop; the manual button now says when you are up to date or GitHub is unreachable.
- Sidebar: dotted trails after folding/unfolding a group on GTK 4.24 GPU renderers.
- Invalid CSS property warning at startup.

### Changed
- **The GitHub update check is opt-in and off by default** (Preferences → Updates). With it off, Hub Dev makes no network request of its own.
- Flatpak runtime: GNOME 51 (GNOME 49 reached end of life). The unused `org.freedesktop.Notifications` permission was removed.
- Licence files aligned with the other Mr-Aurevo-X apps: `LICENSE.fr.md`, `NOTICE`, `PRIVACY.md`, `SECURITY.md`, `TERMS.md`, `THIRD_PARTY_NOTICES.md`, `TRADEMARK.md` (GPL-3.0-or-later).
- README in English.

### Tests
- The test suite no longer writes to the real `~/.config`.
- New tests for `ss` parsing, real start/stop of a local server, port kill escalation, host `PATH`, corrupt registry, Django/Rails detection, update-check default.

## 1.2.9 — 2026-09-20

Support: Discord and crypto (Support tab). PayPal/Revolut removed.

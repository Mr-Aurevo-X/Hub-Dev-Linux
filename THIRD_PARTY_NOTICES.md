# Third-party notices — Hub Dev

Hub Dev is licensed under GPL-3.0-or-later (see `LICENSE`). It uses third-party components
that keep their own licenses. All of them are compatible with the GPL.

## What the Flatpak bundle ships

The bundle `org.mraurevox.HubDev.flatpak` contains only Hub Dev's own files: its Python sources
(`main.py`, `core/`, `ui/`, `ui_kit/`), the Uni-UI theme tokens and presets (`ui_kit/tokens/`,
Mr-Aurevo-X, GPL-3.0-or-later), the legal texts, the desktop file, the AppStream metadata and the
app icons (Mr-Aurevo-X, see `TRADEMARK.md`). No third-party code, library or font is bundled.

## Provided by the GNOME runtime (Flathub, not shipped in the bundle)

Flatpak installs the `org.gnome.Platform` runtime from Flathub; the version is set by
`runtime-version` in `packaging/flatpak/org.mraurevox.HubDev.yml`. Hub Dev uses from it:

| Component | Used for | License |
|---|---|---|
| Python 3 | Runs Hub Dev | PSF-2.0 |
| PyGObject | Python bindings for GLib/GTK | LGPL-2.1-or-later |
| GTK 4 | User interface | LGPL-2.1-or-later |
| libadwaita | GNOME widgets and style | LGPL-2.1-or-later |
| GLib / GIO | Main loop, files, app launching | LGPL-2.1-or-later |
| flatpak-spawn (flatpak-xdg-utils) | Runs commands on the host from the Flatpak | LGPL-2.1-or-later |

The full list of the runtime's components and licenses is published with the GNOME runtime
on Flathub.

## Used on the host, never shipped

| Component | Used for | License |
|---|---|---|
| `ss` (iproute2) | Lists listening loopback ports | GPL-2.0-or-later |
| `kill`, `which`, `printenv` (procps-ng / coreutils / which) | Stop processes, find tools, read the host `PATH` | GPL-2.0-or-later / GPL-3.0-or-later |
| `luac` (Lua), if installed | Lua syntax check (a built-in checker is used otherwise) | MIT |
| npm, pnpm, corepack, yarn, bun, Python, PHP, Ruby, Docker… | Your own dev servers, started on request | Their own licenses |

## Running from source

`requirements.txt` installs PyGObject (LGPL-2.1-or-later) from PyPI; GTK 4 and libadwaita come
from your distribution. Tests use pytest (MIT).

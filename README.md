# Hub Dev

> **Work in progress.** Hub Dev works, but expect rough edges. Please report problems in the [issues](https://github.com/MrAurevo/Hub-Dev-Linux/issues).

A local-first developer hub for Linux (GTK 4): find the dev servers on your disks, start and stop them, see every port open on loopback, plus small text, JSON, `.env` and Lua tools.

[![Latest release](https://img.shields.io/github/v/release/MrAurevo/Hub-Dev-Linux?style=flat-square&label=&color=e53935)](https://github.com/MrAurevo/Hub-Dev-Linux/releases/latest)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue?style=flat-square)](LICENSE)
![Platform: Linux (Flatpak)](https://img.shields.io/badge/platform-Linux%20(Flatpak)-informational?style=flat-square)

On Windows, use [LocalDock](https://github.com/MrAurevo/LocalDock) instead.

![Hub Dev: loopback page](docs/screenshots/loopback.png)

*Loopback page. Example screenshot: all the data shown is made up, nothing in it is real.*

![Hub Dev: text diff page](docs/screenshots/text-diff.png)

*Text diff page. Example screenshot: all the data shown is made up, nothing in it is real.*

## Features

- **Loopback**: scans your disks (or a folder you link) for launchable dev servers — npm, pnpm, yarn, bun, Vite, Next.js, Flask, FastAPI, Django, Laravel `artisan`, Docker Compose, Rails, Makefiles — and shows them as tiles with their port and command.
- **Start / Stop**: runs the app's dev server and asks it to listen on `127.0.0.1`. From the Flatpak, servers run on your system through `flatpak-spawn --host`. **Stop** ends the process listening on the app's port, not only the helper process.
- **Loopback ports**: every listening loopback port with process name and PID; open it in the browser or kill the process.
- **History**: a local log of scans, starts and stops.
- **Tools**: text diff, snippets (with tags, JSON import/export), JSON pretty/minify, `.env` sort and check, Lua pretty-print and syntax check.
- French and English interface, chosen in the app.
- Hub Dev itself listens on no port and has no account.

## Install (Flatpak)

Releases are Flatpak bundles only. You need [Flatpak](https://flatpak.org/setup/) with the Flathub remote; the GNOME runtime is installed from Flathub on first install.

```bash
rm -f org.mraurevox.HubDev.flatpak
wget --no-continue -O org.mraurevox.HubDev.flatpak \
  https://github.com/MrAurevo/Hub-Dev-Linux/releases/latest/download/org.mraurevox.HubDev.flatpak
flatpak install --user -y --reinstall ./org.mraurevox.HubDev.flatpak
wget --no-continue -O INSTALLER-RACCOURCI-FLATPAK.sh \
  https://github.com/MrAurevo/Hub-Dev-Linux/releases/latest/download/INSTALLER-RACCOURCI-FLATPAK.sh
bash ./INSTALLER-RACCOURCI-FLATPAK.sh   # optional: menu shortcut
flatpak run org.mraurevox.HubDev
```

To update, run the same commands with the newer release: your apps and settings are kept. Uninstall with `flatpak uninstall --user org.mraurevox.HubDev`.

The Flatpak has access to your files and runs commands on your system: it needs this to scan your projects and start your servers, so it does not sandbox the app.

## Privacy

- No telemetry, no account, no analytics.
- The only network request Hub Dev makes on its own is the optional version check, which reads the latest release from `api.github.com`. It is **off by default**: turn it on in **Preferences → Updates**, or click **Check for updates** when you want. Hub Dev never downloads or installs an update; it shows the commands to copy. (Version 1.2.9 and earlier ran this check at every startup.)
- Everything stays on this computer: registered apps, history and settings in `~/.config/Mr-Aurevo-X/hubs/dev/`, snippets and server logs in `~/.local/share/hub-dev/` (Flatpak: `~/.var/app/org.mraurevox.HubDev/data/hub-dev/`).

Details: [PRIVACY.md](PRIVACY.md).

## Build from source

You need Python 3 with GTK 4 and libadwaita from your distribution; building PyGObject also needs gobject-introspection and cairo development files. For the Flatpak, you need `flatpak-builder`.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest
.venv/bin/pytest -q
.venv/bin/python main.py                # or: bash LANCER.sh (system python3)
bash packaging/build-flatpak.sh         # → dist/org.mraurevox.HubDev.flatpak
```

## Support the project

If Hub Dev saves you time, you can support the author: https://mraurevo.com/#support (in the app: **Support** tab). Donations are voluntary, not a license fee, and buy no support, update or right; see [TERMS.md](TERMS.md).

## Security

Please report vulnerabilities privately: see [SECURITY.md](SECURITY.md).

## Contributing

Issues are welcome (bugs, ideas); pull requests are not accepted.

## Disclaimer

> [!IMPORTANT]
> **Provided as is, without warranty of any kind.** You use it at your own risk. To the extent permitted by law, the author is not liable for any damage or loss of data.
>
> **The only official downloads are the [releases of this repository](https://github.com/MrAurevo/Hub-Dev-Linux/releases).** The author is not responsible for copies, modified versions or downloads offered anywhere else.

## License

Hub Dev is free software under the GNU General Public License, version 3 or later: GPL-3.0-or-later, see [LICENSE](LICENSE) (unofficial French summary: [LICENSE.fr.md](LICENSE.fr.md)). Third-party components are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); name and logo in [TRADEMARK.md](TRADEMARK.md); terms in [TERMS.md](TERMS.md).

---

Copyright © 2026 Mr-Aurevo-X · https://mraurevo.com

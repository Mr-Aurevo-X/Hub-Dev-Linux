# Privacy — Hub Dev

Publisher: Mr-Aurevo-X · Product: Hub Dev (Linux, Flatpak `org.mraurevox.HubDev`)

Hub Dev runs on your computer. It has no account, no analytics, no telemetry and no crash
reporting. The publisher (Mr-Aurevo-X) runs no server and receives no data from the app.

## 1. Network connections made by Hub Dev

Hub Dev itself listens on no port. On its own it makes one kind of outbound connection, and only
if you allow it:

| When | Host | What is sent |
|---|---|---|
| At startup, **only if** Preferences → Updates → "Check for updates at startup" is on (it is **off** by default), and each time you click the "Check for updates" button | `api.github.com` | One HTTPS `GET /repos/Mr-Aurevo-X/Hub-Dev-Linux/releases/latest` (and, only if GitHub answers 502/503/504, `GET /repos/Mr-Aurevo-X/Hub-Dev-Linux/releases?per_page=5`). GitHub sees your IP address, the `User-Agent: Hub Dev` header and standard HTTPS headers. Nothing about your projects, paths or settings is sent. [GitHub's privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement) applies. |

With the startup check off and the button not clicked, Hub Dev makes no outbound connection of its
own. A newer version is never downloaded or installed by the app: it only shows commands to copy.

Version 1.2.9 and earlier ran this check at every startup, without a switch.

## 2. Links you choose to open

These open in your default browser, only when you click them. The site you open sees what any
browser visit sends (at least your IP address) under its own privacy policy:

- `http://127.0.0.1:<port>` — your own local dev servers ("Open", or activating a running tile);
- `discord.com` — the optional Discord button (Support tab).

The crypto donation panel only copies an address to your clipboard. Nothing is sent.

## 3. Things Hub Dev does not control

- **Apps you start.** The dev servers you register run as normal programs on your computer (from
  the Flatpak, through `flatpak-spawn --host`). Hub Dev asks them to listen on `127.0.0.1`
  (`HOST`/`HOSTNAME`), but whatever network traffic they make (package managers, APIs) is theirs.
- **pnpm on demand.** If a project uses pnpm and neither `pnpm` nor `corepack` is installed, Hub Dev
  starts it through `npx --yes pnpm@<version>`, so npm downloads pnpm from the npm registry
  (`registry.npmjs.org`) when you click Start.
- **Flatpak and Flathub.** Installing the bundle makes Flatpak fetch the GNOME runtime from Flathub,
  under Flathub's own terms.

## 4. Data stored on your computer

| Path | Content |
|---|---|
| `~/.config/Mr-Aurevo-X/hubs/dev/apps.json` | Linked root folders and registered apps (name, folder, command, arguments, preferred port) |
| `~/.config/Mr-Aurevo-X/hubs/dev/history.json` | The last 200 local actions (scan, start, stop, remove, clear) with time and app name |
| `~/.config/Mr-Aurevo-X/hubs/dev/settings.json` | Language, last page, sidebar state, update-check choice |
| `~/.config/Mr-Aurevo-X/hubs/dev/apps.json.corrupt-<time>` | Only if `apps.json` ever fails to load: the unreadable file, kept aside |
| `~/.config/Mr-Aurevo-X/cross-hub/pending-textdiff.json` | Files handed over by another Mr-Aurevo-X hub for the text diff (deleted once read) |
| `~/.config/hub-dev/theme.json` | Theme preset and colour overrides |
| `<data>/hub-dev/snippets.json` | Your snippets |
| `<data>/hub-dev/logs/<app>.log` | Output of the last run of each app you started |
| `<cache>/hub-dev/bin/pnpm` | The small pnpm launcher described in §3, if needed |

`<data>` and `<cache>` are `~/.local/share` and `~/.cache` when run from source, and
`~/.var/app/org.mraurevox.HubDev/data` and `~/.var/app/org.mraurevox.HubDev/cache` in the Flatpak.
The Flatpak shares `~/.config/Mr-Aurevo-X` with the host so all Mr-Aurevo-X hubs see the same
settings folder.

On first launch Hub Dev copies `~/.config/LocalDock/apps.json` (legacy LocalDock registry) if it
exists and no registry is present yet. It reads it; it never changes or deletes it.

## 5. Deleting everything

1. `flatpak uninstall --user --delete-data org.mraurevox.HubDev` (or delete your source checkout).
2. Delete `~/.config/Mr-Aurevo-X/hubs/dev/`, `~/.config/hub-dev/`, `~/.local/share/hub-dev/` and
   `~/.cache/hub-dev/`.
3. Delete `~/.config/Mr-Aurevo-X/` if no other Mr-Aurevo-X app uses it.

Because the publisher holds no data about you, there is nothing to request or erase on the
publisher's side.

## 6. Contact

Questions: open an issue on <https://github.com/Mr-Aurevo-X/Hub-Dev-Linux/issues>.
Security problems: see [`SECURITY.md`](SECURITY.md) (private reporting).

# Terms of use — Hub Dev

Publisher: Mr-Aurevo-X · Product: Hub Dev

These terms describe how Hub Dev is provided. They do not restrict the rights the license
gives you.

## 1. License

Hub Dev is free software under the GNU General Public License, version 3 or (at your option)
any later version (`GPL-3.0-or-later`, file `LICENSE`). You may use it for any purpose, study
and change it, and share it, changed or not, under the conditions of that license. Nothing in
these terms limits those rights.

Source code: <https://github.com/Mr-Aurevo-X/Hub-Dev-Linux>.
Official builds: the Flatpak bundles in the GitHub Releases of that repository.

The names "Mr-Aurevo-X" and "Hub Dev" and the app icons are covered by `TRADEMARK.md`.

## 2. No warranty

Hub Dev is provided **as is, without warranty** of any kind, to the extent permitted by
applicable law (sections 15 and 16 of the GPL). You are responsible for how you run, configure
and isolate it, and for the apps you start with it. Mr-Aurevo-X is not responsible for modified
versions distributed by others.

## 3. No updates guaranteed

There is no obligation to publish future versions, fixes or compatibility updates. Hub Dev has
no automatic updater: when the optional version check finds a newer release, it only shows the
commands to download and install it. You install a newer build yourself.

## 4. Your responsibility

Hub Dev starts the commands registered for your apps on your computer and can stop processes:
**Stop** ends the process listening on the app's port, even if Hub Dev did not start it, and
**Kill** in the port list ends the selected process. Neither asks for confirmation.

The Flatpak has access to your files and runs commands on the host (`flatpak-spawn --host`): it is
not a sandbox. The Flatpak bundle is not GPG-signed: download it only from the official GitHub
Releases page.

## 5. Donations

Donations are **voluntary**. They are **not** a license fee and do not buy support, updates or
any right. They cannot be refunded: crypto transactions are irreversible. Check the address
**and** the network before you send anything. Copy addresses from the app or the official page
<https://github.com/Mr-Aurevo-X#user-content-support>, never from a screenshot.

## 6. Issues and contributions

Issues are welcome (bugs, ideas). Pull requests are not accepted. Security problems: see
`SECURITY.md` (private reporting).

## 7. Governing law

Belgian law, subject to the mandatory consumer protection rules of your country.

# Security policy — Hub Dev

## Supported versions

Only the latest release on <https://github.com/Mr-Aurevo-X/Hub-Dev-Linux/releases/latest> receives
security fixes. Please check that a problem still exists there before reporting it.

## Reporting a vulnerability

Please report security problems **privately**, never in a public issue, pull request or Discord
message:

1. Open <https://github.com/Mr-Aurevo-X/Hub-Dev-Linux/security/advisories/new>
   (repository → **Security** tab → **Report a vulnerability**).
2. Describe the problem, the Hub Dev version, your distribution, whether you use the Flatpak or a
   source checkout, and the steps to reproduce. A proof of concept helps, but please do not include
   other people's data.

What to expect: Hub Dev is a free project maintained by one person in their spare time. You
will get an answer as soon as possible, usually within a few days. Fixes ship as a new release,
credited to you in the release notes if you wish. There is no bug bounty.

## Scope

In scope, for example:

- anything that lets a web page, another machine or another user start, stop or change apps in
  Hub Dev;
- Hub Dev running a command other than the one registered for an app, for example through a
  crafted `package.json`, `.env` or project file read during a scan;
- Hub Dev opening a network port or sending data other than what [`PRIVACY.md`](PRIVACY.md)
  describes;
- a tampered `apps.json` leading to code execution beyond the commands it lists.

Out of scope: the dev servers you register (they are your own programs), problems that need an
attacker who already runs code as your user, and the Flatpak sandbox itself: by design the Hub Dev
Flatpak has host file access and runs commands on the host (`flatpak-spawn --host`), so it does
**not** isolate the app from your session.

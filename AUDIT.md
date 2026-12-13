# Audit Linux — Hub Dev (branche `verif/linux-audit`)

Date : 2026-12-13 · Base : `main` @ `037e96a` (VERSION 1.2.9) · Machine : CachyOS, Python 3.14, GTK 4.24, libadwaita 1.10.

Tout ce qui est marqué **vérifié** a été lancé, pas seulement lu.

## 1. Build depuis zéro

| Étape | Résultat |
| --- | --- |
| `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` | OK (PyGObject compilé ; il faut gobject-introspection + cairo, désormais indiqué dans le README) |
| `.venv/bin/pytest -q` | OK : 74 tests avant, **107 après** cet audit |
| `bash packaging/build-flatpak.sh` (GNOME 49, état de `main`) | OK. `appstreamcli` : 2 infos (voir §6) |
| `bash packaging/build-flatpak.sh` (GNOME 51, cette branche) | OK (Python 3.14 dans le runtime). Mêmes 2 infos appstream. Tous les scénarios du §2 repassés dans ce Flatpak, plus le PATH hôte via `spawn.start` réel |

Aucun échec de build. Le README ne décrivait pas l'installation dev (venv/requirements) : section « Build from source » ajoutée.

## 2. Fonctions vérifiées en lançant l'app

L'app a été pilotée par script, avec une config XDG jetable (jamais `~/.config`), en deux modes :
(a) venv + Python de l'hôte ; (b) **le Flatpak construit** (`flatpak build` avec les mêmes finish-args que le manifest, donc via `flatpak-spawn --host`).

| Écran / fonction | (a) venv | (b) Flatpak |
| --- | --- | --- |
| Loopback : tuile, bouton Démarrer → le port s'ouvre | OK | OK |
| Loopback : état « En cours », Arrêter actif | OK | OK |
| Loopback : Arrêter → port libéré, process hôte tué | OK | OK |
| Historique start/stop | OK | OK |
| Liste des ports loopback (ss) | OK | OK |
| Diff texte (2 fichiers, +/−) | OK | OK |
| Snippets (écran) | OK | OK |
| JSON pretty / minify | OK | OK |
| .env tri | OK | OK |
| Lua pretty | OK | OK |
| Bascule FR/EN (sidebar + titre) | OK | OK |
| Vérif. MAJ GitHub (API réelle) | OK : 1.2.9 = dernière release, aucune proposition | — |
| Paramètres : interrupteur « vérifier au démarrage » décoché par défaut, enregistré ; 0 appel réseau au démarrage | OK | OK |

Pas vérifié en interactif : sélecteurs de fichiers (portail), « Scanner » sur tous les disques (lent, parcourt tout l'hôte), import/export snippets, dialogues Soutien/Légal/Paramètres (rendus, non cliqués).

## 3. Corrigé sur cette branche

| Commit | Problème | Gravité |
| --- | --- | --- |
| `test: isolate XDG/HOME…` | **La suite de tests écrivait dans le vrai `~/.config/Mr-Aurevo-X/hubs/dev/history.json`** (entrées « clear », « Demo App »). `tests/conftest.py` isole XDG_* et HOME. | Haute (données utilisateur) |
| `fix(toolchain)…` | **Injection shell** : `packageManager` d'un `package.json` copié sans contrôle dans le script `/bin/sh` du shim pnpm (`"pnpm@9; cmd"`). Version validée, valeurs passées par `shlex.quote`. | Moyenne (seulement si ni pnpm ni corepack sur l'hôte) |
| `fix(updater)…` | `_semver_gt` levait `IndexError` sur une version courte ou décorée (`1.3` contre `1.3.0`). | Moyenne |
| `fix(registry)…` | Un `apps.json` corrompu ou tronqué faisait planter `do_activate` : **process vivant sans fenêtre**. Copie `apps.json.corrupt-*` (sans doublon), démarrage à vide, écriture atomique (tmp + `os.replace`). | Haute (app inutilisable) |
| `fix(flatpak)…` | Sous Flatpak, les serveurs lancés recevaient le PATH de la sandbox (`/app/bin:/usr/bin`) au lieu de celui de l'hôte. Les outils trouvés par le scan (`/usr/local/bin`, rustup, `/opt`…) échouaient avec « command not found ». Le PATH de session hôte est lu une fois via `flatpak-spawn --host printenv PATH`. | Haute (fonction principale) |
| `fix(ui)…update check…` | La vérif. MAJ faisait des requêtes HTTP bloquantes sur le thread GTK (3 essais × 2 URL, timeout 12 s). Le bouton manuel levait une exception non gérée en cas d'échec et ne disait rien quand l'app était à jour. Passage en thread + toasts. **Le comportement par défaut (vérif. au démarrage) est inchangé.** | Moyenne |
| `feat(settings)…opt-in` | **Décision utilisateur** : la vérif. MAJ GitHub est désormais **désactivée par défaut** (opt-in). Nouvel interrupteur Paramètres → Mises à jour ; décochée pour les nouvelles installs et pour les prefs existantes sans la clé. Testé en lançant l'app : 0 appel réseau au démarrage, interrupteur enregistré. Le bouton manuel fonctionne toujours. | — |
| `docs(legal)…` | **Décision utilisateur** : même jeu légal que les apps Windows (référence LocalDock), adapté à Linux/Flatpak : LICENSE.fr.md, NOTICE, PRIVACY.md, SECURITY.md, TERMS.md, THIRD_PARTY_NOTICES.md, TRADEMARK.md. LEGAL.md, CGU/RGPD dans l'app et metainfo mis à jour (vérif. opt-in, pnpm via npx, Stop/Kill sans confirmation). En-têtes SPDX sur les scripts shell ; un test vérifie que tout reste en GPL-3.0-or-later. README réécrit en anglais. | — |
| `fix(ui)…max-width` | Propriété CSS invalide → avertissement GTK à chaque lancement. | Basse |
| (manifest) | Runtime **GNOME 49 en fin de vie (EOL 18/10/2026)** → **GNOME 51**. Permission `--talk-name=org.freedesktop.Notifications` retirée (jamais utilisée). Nettoyage des `__pycache__` de `ui_kit` au build. | Moyenne |
| `test:` | Nouveaux tests : parsing `ss`, escalade SIGTERM→SIGKILL, start/stop réel d'un serveur HTTP (port libéré, PID mort), port déjà occupé, sortie immédiate, double start, kill hôte sous Flatpak, PATH hôte, détection Django/Rails, feedback MAJ. | — |

## 4. Reste à décider / à faire (non modifié)

### Décisions produit (question ouverte)

1. **Arrêter tue tout ce qui écoute sur le port de la tuile**, même un process qui n'a pas été lancé par Hub Dev (annoncé dans le README). Avec un port deviné (3000, 5173, 8000…), on peut tuer un autre service.
2. **Panneau « Ports loopback » : bouton Kill sur tout listener de l'utilisateur** (Discord, IDE, Claude…), sans confirmation.
3. **Les listeners non-loopback sont ignorés** (`0.0.0.0`, `*`, `[::]`). Exemple : Next.js écoute par défaut sur `*:3000`. La tuile n'apparaît alors pas « En cours », Arrêter ne tue pas le serveur et Démarrer peut relancer en conflit. Les inclure élargit aussi ce que Kill/Arrêter peuvent tuer (lié aux points 1 et 2).
4. **Téléchargement automatique de pnpm** : sans pnpm ni corepack, le shim exécute `npx --yes pnpm@X`. C'est un appel réseau (registre npm) et une installation implicite, en tension avec « pas d'install automatique ».
5. ~~Vérif. MAJ GitHub activée par défaut~~ → **réglé** : opt-in, désactivée par défaut (§3). Les versions ≤ 1.2.9 déjà installées gardent l'ancien comportement jusqu'à leur mise à jour.

### Sécurité / sandbox

6. `--filesystem=host` + `--talk-name=org.freedesktop.Flatpak` (= `flatpak-spawn --host`) : **le Flatpak n'isole rien**. C'est inhérent au produit (lancer les serveurs de l'hôte) et documenté dans LEGAL.md. Incompatible avec Flathub (pas visé).
7. `--share=network` ne sert qu'à la vérif. MAJ. `--filesystem=xdg-config/Mr-Aurevo-X:create` est nécessaire : la config est partagée avec l'hôte et entre les hubs (cross-hub).
8. Aucun secret dans l'historique : gitleaks sur les 41 commits, plus recherche manuelle. Aucun `shell=True`, `os.system`, `sudo` ni `pkexec`. Toutes les commandes passent par des listes d'arguments, et `validate_command` filtre le nom de l'exécutable. Seuls appels réseau : la vérif. MAJ, plus l'ouverture du navigateur sur `127.0.0.1:<port>` et sur le lien Discord, au clic.

### Cohérence

9. **Licence** : le code est GPL-3.0-or-later partout (LICENSE identique à celui de LocalDock, NOTICE, metainfo, SPDX de tous les `.py` et scripts, badge README). Hub Dev n'a jamais été sous PolyForm : le fichier LICENSE n'a qu'un commit et le mot n'apparaît nulle part dans l'historique, donc pas de clause « versions antérieures ». **Côté GitHub (non modifié ici, à faire par l'utilisateur)** : retirer le topic `polyform-noncommercial`. Le champ « homepage » pointe vers `mr-aurevo-x.github.io` : OK.
10. **Versions** : VERSION, metainfo, README et la release GitHub `v1.2.9` (Latest) concordent tous à 1.2.9. `main` n'a que 2 commits doc/chore après le tag, sans changement de code. **À la prochaine release** : bumper VERSION et metainfo, puis publier un bundle construit sur GNOME 51 (le bundle v1.2.9 dépend de GNOME 49, en fin de vie).
11. **Canal de release** : Hub Dev publie sur `Mr-Aurevo-X/Hub-Dev-Linux/releases`, en Flatpak uniquement, ce qui correspond à l'updater. Il **n'apparaît pas** dans `Mr-Aurevo-X/linux-flatpak-releases` : le README de ce dépôt ne liste que Crypto Tracker. C'est cohérent, rien à corriger. Aucun chemin de release non-Flatpak (AppImage, deb, rpm, tarball, PyInstaller) n'existe. `LANCER.sh` et `INSTALLER-RACCOURCI.sh` sont des lanceurs dev locaux.
12. metainfo : `developer_name` est déprécié, et `appstreamcli` demande `<developer id="…"><name>…</name></developer>`. L'identifiant est à choisir (non inventé ici).

### Qualité (mineur)

13. Changer de langue ne renomme que la sidebar et le titre. Les boutons des pages restent dans l'ancienne langue jusqu'au redémarrage.
14. « Clear scan » n'est pas traduit en FR.
15. `Gtk.MessageDialog` est déprécié depuis GTK 4.10 (pages JSON/.env/Lua/Loopback) → `Adw.AlertDialog`.
16. Historique : horodatage ISO UTC brut.
17. Sous Flatpak, `_pid_cwd` lit `/proc/<pid>` dans la sandbox, alors que les PID hôte n'y sont pas visibles. Le rapprochement par dossier dans `resolve_open_port` y est donc inopérant (on retombe sur la devinette du port).
18. `ss` : seul le premier PID d'un listener multi-process est retenu (ex. workers gunicorn).
19. `INSTALLER-RACCOURCI.sh` (dev) : `Icon=org.mraurevox.HubDev` n'est pas installé en mode dev, donc l'icône manque.
20. Le manifest copie tout le dépôt comme source (`path: ../..`, `.venv` compris) avant de n'en garder qu'une partie : build plus lent, sans effet sur le bundle.

## 5. Branche et PR

Installé pour test : `flatpak install --user --reinstall dist/org.mraurevox.HubDev.flatpak` (GNOME 51), raccourci `~/Bureau/org.mraurevox.HubDev-test.desktop`.

La branche `verif/linux-audit` a été poussée et la PR draft [#1](https://github.com/Mr-Aurevo-X/Hub-Dev-Linux/pull/1) ouverte **avant** la consigne « aucun push sans accord ». Rien n'a été supprimé. Les commits suivants (vérif. MAJ opt-in, jeu légal, README anglais, runtime GNOME 51, cet AUDIT.md) sont **seulement en local** jusqu'au feu vert de l'utilisateur.

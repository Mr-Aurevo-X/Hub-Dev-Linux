# Vie privée / RGPD — Hub Dev

Éditeur : Mr-Aurevo-X  
Produit : Hub Dev

## Collecte par l'éditeur

Aucune. Pas de télémétrie, pas de compte, pas de tracker. Mr-Aurevo-X ne reçoit aucune donnée personnelle via cette application.

## Données locales

Préférences, registre et historique : `~/.config/Mr-Aurevo-X/hubs/dev/`. Snippets et journaux : `~/.local/share/hub-dev/` (Flatpak : `~/.var/app/org.mraurevox.HubDev/data/hub-dev/`). Détail complet : PRIVACY.md du dépôt.

Le Flatpak lit les projets sur le disque hôte et y démarre des processus locaux. Aucune de ces données n'est transmise à Mr-Aurevo-X.

Vous pouvez supprimer le dossier de config à tout moment.

## Réseau

- **Vérif. des versions — optionnelle, désactivée par défaut** : GET `api.github.com/repos/Mr-Aurevo-X/Hub-Dev-Linux/releases/latest` (lecture seule). Au démarrage **uniquement si vous l’activez** (Paramètres → Mises à jour), et quand vous cliquez « Vérifier les mises à jour ». Sinon, aucun appel réseau de l’app. GitHub peut voir IP / User-Agent selon sa politique.
- **pnpm à la demande** : si un projet utilise pnpm sans pnpm ni corepack installés, Démarrer passe par `npx --yes pnpm@…`, qui télécharge pnpm depuis le registre npm.
- **Ouvrir un projet** : `http://127.0.0.1:<port>` (loopback). Le serveur enfant que vous lancez peut ensuite sortir du poste.
- **Dons / liens externes** : uniquement sur clic (Discord, crypto (in-app), pages GitHub).

Pas de cookies posés par l'éditeur.

## Droit applicable

RGPD et droit belge.

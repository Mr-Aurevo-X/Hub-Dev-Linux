# Conditions d'utilisation — Hub Dev

Éditeur : Mr-Aurevo-X  
Produit : **Hub Dev**  
Licence : GNU GPL-3.0-or-later

## 1. Objet

Hub Dev est une application de bureau Linux (GTK 4 / libadwaita). **Local-first** : pas de télémétrie. La lecture GitHub (versions) est optionnelle et désactivée par défaut — voir RGPD.

## 2. Licence

Logiciel libre sous GNU GPL-3.0-or-later. Conservez les mentions de copyright et le texte de licence.

## 3. Aucune installation automatique

Le logiciel est livré autonome. L'éditeur n'a aucune obligation de versions futures. La vérif. GitHub et le bouton « Vérifier les mises à jour » n'installent rien : uniquement des commandes à copier-coller.

## 4. Responsabilité

Logiciel fourni **en l'état**. Vous assumez les actions système que vous déclenchez (processus, réseau, fichiers). Les serveurs de développement que vous ouvrez peuvent sortir du poste. **Arrêter** termine le processus qui écoute sur le port de l'app, même s'il n'a pas été lancé par Hub Dev, et **Kill** termine le processus choisi, sans confirmation.

Le bundle Flatpak accède au disque hôte et lance npm/pnpm/docker **sur la machine** (`flatpak-spawn --host`) pour scanner et démarrer vos serveurs localhost. Rien n'est envoyé à l'éditeur.

## 5. Soutien facultatif

Liens Discord et adresses crypto : volontaires. Un don n'est pas un prix de licence et n'achète ni support ni mises à jour.

## 6. Droit applicable

Droit belge. Litiges : tribunaux compétents en Belgique, sous réserve des règles d'ordre public.

# MachinCast — Spécification fonctionnelle

Version révisée du 14 octobre 2026, issue de la revue de la spécification initiale.

MachinCast est un système automatisé de diffusion sonore pour radio.
Il fournit un fil antenne diffusable en dehors des émissions en direct, à partir de banques de sonores et d'événements horaires.
Il fonctionne sous Linux (Ubuntu LTS).

Cette page est le sommaire de la spécification ([#987](https://github.com/dascritch/machincast/issues/987)) : chaque chapitre a sa page, et chaque sous-section des chapitres 8 et 14, les plus longs, a la sienne.
Le numéro d'un renvoi mène à la page : « § 8.3 » commence le nom du fichier `spec/8-interface-graphique/8.3-ecran-sonore.md` ; « § 4.7 » est une section du chapitre 4, `spec/4-ordonnancement.md`.

## 1. Vocabulaire

[Les mots du métier](spec/1-vocabulaire.md) : sonore, banque, événement, séquence, fil musical, airplay, playlist, feed, silence, blanc.

## 2. Composants

[Les exécutables et leur rôle](spec/2-composants.md), la communication entre eux, les rapports de crash et la langue des messages.

## 3. Base de données

[Le modèle de données](spec/3-base-de-donnees.md) : les tables, colonne par colonne (§ 3.1), les rôles de PostgreSQL et leurs droits (§ 3.2).

## 4. Règles d'ordonnancement

[Ce qui passe à l'antenne, et quand](spec/4-ordonnancement.md) : l'événement actif (§ 4.1), les transitions (§ 4.2), la liste de lecture d'un événement (§ 4.3), le choix d'un sonore dans une banque (§ 4.4), le sonore jouable (§ 4.5) et « sain » (§ 4.6), les streams (§ 4.7), les métadonnées publiques et leur masquage (§ 4.8), l'interruption manuelle (§ 4.9), la playlist immédiate (§ 4.10).

## 5. Binaire lecture

[`Machin_player`](spec/5-binaire-lecture.md) : la lecture audio (§ 5.1), les écritures en base (§ 5.2), les modules de sortie (§ 5.3), la socket d'état (§ 5.4), le mode simulation (§ 5.5).

## 6. Binaire indexation

[`Machin_indexer`](spec/6-binaire-indexation.md) : ses modes (§ 6.0), la vérification des sonores (§ 6.1), l'indexation des répertoires de banques et la lecture des tags (§ 6.2), ses sorties (§ 6.3).

## 7. Wrapper Machin

[La commande `Machin`](spec/7-wrapper.md) : ses options, ses sous-commandes, ses codes de sortie, et les programmes de maintenance de la base.

## 8. Interface graphique

[`Machin_interface`](spec/8-interface-graphique/README.md) : les règles communes à tous les écrans, puis la liste des pages, une par écran ou par fonction.

## 9. Configuration

[Le fichier `machincast.toml`](spec/9-configuration.md), clé par clé.

## 10. Installation et déploiement

[`install.sh`](spec/10-installation.md), la liste des fichiers créés par MachinCast et le service de diffusion.

## 11. Développements ultérieurs

[Ce qui est reporté, et pourquoi](spec/11-developpements-ulterieurs.md).

## 12. Points à confirmer

[Les points en attente, et ceux qui sont tranchés](spec/12-points-a-confirmer.md).

## 13. Intranet et API

[`Machin_webserver`](spec/13-intranet-et-api.md) : le serveur HTTPS (§ 13.1), la connexion validée au pupitre (§ 13.2), l'API REST v1 (§ 13.3), le gabarit et l'accueil en direct (§ 13.4), le calendrier et la documentation (§ 13.5).

## 14. Plugins

[Les plugins](spec/14-plugins/README.md) : la liste des pages, le socle et les points d'extension, puis une par plugin.

# Guide de l'antenne

*[English version](../../en/utilisateur/README.md)*

Ce guide s'adresse à l'équipe de l'antenne : programmateurs, animateurs, responsables d'antenne. Il explique ce que MachinCast fait passer à l'antenne, et comment s'en servir depuis son interface graphique, **Machin interface**. Il ne demande ni terminal ni connaissance technique.

L'installation du poste, les commandes et la configuration sont dans le [guide d'administration](../administration/README.md).

![L'onglet Antenne de MachinCast : l'heure, le sonore en cours, le prochain, le VU-mètre de l'antenne et l'historique des dernières heures](../captures/accueil.png)

## L'antenne en quelques mots

MachinCast fait tourner l'antenne tout seul, en dehors des émissions en direct, à partir de quatre sortes d'éléments :

- un **sonore** est un fichier son (un titre, un jingle, un spot) ou un **stream**, un flux audio reçu par Internet, comme un direct extérieur ;
- une **banque** est une réserve de sonores, par exemple « Musique rotation lourde » : chaque fois qu'on l'appelle, elle en fournit **un seul**, dans l'ordre ou au hasard ;
- une **séquence** est une suite de sonores et de banques jouée d'un bloc, comme un passage publicitaire ;
- un **événement** est un créneau de la grille, avec sa liste de lecture : un **fil musical**, qui tient l'antenne quand rien d'autre n'est prévu, une **émission** ou un **spécial**, qui prennent la main à leur heure.

À tout instant, un seul événement est à l'antenne ; il joue sa liste, élément après élément. Le détail est dans [Ce qui passe à l'antenne](antenne.md).

## Sommaire

1. [Prendre en main l'interface](prise-en-main.md) : la fenêtre, l'onglet Antenne, les onglets, les menus, les préférences, la recherche.
2. [Ce qui passe à l'antenne](antenne.md) : quel événement, quel sonore, les enchaînements, les streams, piloter et interrompre la diffusion, l'historique et les incidents.
3. [Programmer la grille](grille.md) : les événements, les séquences, le calendrier et la simulation.
4. [Sonores, banques et feeds](sonores.md) : ajouter des sonores, leurs états, leurs fiches, la pré-écoute, les banques et leur indexation.
5. [Listes et actions](listes.md) : les listes, agir sur plusieurs éléments, dupliquer, supprimer.
6. [Suivre l'antenne depuis un autre poste](intranet.md) : l'intranet, sur un ordinateur, une tablette ou un téléphone.
7. [Les plugins](#les-plugins) : ce qu'ils ajoutent, et leurs guides.
8. Aide de chaque onglet, que donne **Aide → Aide sur …** : [Antenne](aide/antenne.md), listes des [sonores](aide/liste-sonores.md), [banques](aide/liste-banques.md), [séquences](aide/liste-sequences.md), [événements](aide/liste-evenements.md) et [feeds](aide/liste-feeds.md), fiches d'un [sonore](aide/fiche-sonore.md), d'une [banque](aide/fiche-banque.md), d'une [séquence](aide/fiche-sequence.md), d'un [événement](aide/fiche-evenement.md) et d'un [feed](aide/fiche-feed.md), [grille horaire](aide/grille.md), [simulation](aide/simulation.md), [enchaînements](aide/enchainements.md), [Airplay](aide/airplay.md), [API](aide/api.md), [recherche](aide/recherche.md) et [Incidents](aide/incidents.md).

## Les plugins

Un plugin ajoute une fonction à MachinCast ; l'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ([les cocher](prise-en-main.md#page-plugins)).
Une fois activé, il a souvent sa fenêtre, dans le menu **Plugins**, et ajoute ses réglages aux fiches ou ses entrées aux menus.
Chacun a son guide :

| Plugin | Ce qu'il fait |
| --- | --- |
| [Émissions en alternance](../../../plugins/alternation/doc/alternance.md) | Des émissions qui se partagent le même créneau, une par semaine du mois. |
| [Rediffusions](../../../plugins/rerun/doc/rediffusion.md) | Rejouer la session précédente d'une émission ou d'un spécial, ses mêmes sonores ou sa liste. |
| [Imprévu vers un feed](../../../plugins/breaking_feed/doc/imprevu.md) | Couper aussitôt l'antenne vers un feed, depuis le sous-menu « Couper ». |
| [Diffusion en stream](../../../plugins/streaming/doc/stream.md) | Envoyer l'antenne à des relais Icecast. |
| [Calendrier](../../../plugins/calendar/doc/calendrier.md) | Le planning des semaines à venir, à imprimer. |
| [Tableurs LibreOffice et Excel](../../../plugins/spreadsheets/doc/tableurs.md) | Exporter un tableau, l'historique de diffusion ou une simulation en `.ods` ou en `.xlsx`. |
| [Couleurs des émissions](../../../plugins/color_the_shows/doc/couleurs.md) | Les couleurs des émissions, par genre ou par priorité. |
| [Banques colorées](../../../plugins/color_the_banks/doc/couleurs-des-banques.md) | Une couleur par banque, dans les tableaux et sur la frise de l'antenne. |
| [Métadonnées](../../../plugins/metadata/doc/metadonnees.md) | Liens, textes, adresses e-mail et images des émissions et de la radio. |
| [Push](../../../plugins/push/doc/push.md) | Les informations de l'antenne, poussées vers les partenaires de la radio. |
| [Implant PHP pour Push](../../../plugins/php_implant/doc/implant-php.md) | Un mode d'envoi de Push : un petit script PHP dépose les documents sur un site. |
| [Bluesky pour Push](../../../plugins/push_bluesky/doc/bluesky.md) | Un mode d'envoi de Push : un message public sur Bluesky. |
| [E-mail pour Push](../../../plugins/push_email/doc/e-mail.md) | Un mode d'envoi de Push : par e-mail. |
| [Répertoire pour Push](../../../plugins/push_filesystem/doc/repertoire.md) | Un mode d'envoi de Push : dans un répertoire du poste, ou d'un partage NFS. |
| [Mastodon pour Push](../../../plugins/push_mastodon/doc/mastodon.md) | Un mode d'envoi de Push : un message sur Mastodon. |
| [Stockage S3 pour Push](../../../plugins/push_s3/doc/s3.md) | Un mode d'envoi de Push : dans un espace de stockage S3, d'AWS ou compatible. |
| [Partage Windows pour Push](../../../plugins/push_samba/doc/samba.md) | Un mode d'envoi de Push : sur un partage Windows ou Samba. |
| [SFTP pour Push](../../../plugins/push_sftp/doc/sftp.md) | Un mode d'envoi de Push : sur un serveur, par SFTP. |
| [Signal pour Push](../../../plugins/push_signal/doc/signal.md) | Un mode d'envoi de Push : un message Signal, par une passerelle. |
| [Slack pour Push](../../../plugins/push_slack/doc/slack.md) | Un mode d'envoi de Push : un message dans un canal Slack. |
| [Cartouchier](../../../plugins/cartwall/doc/cartouchier.md) | Des boutons tactiles, dans l'intranet, qui agissent sur l'antenne. |
| [Normalisation du niveau](../../../plugins/loudness_normalization/doc/normalisation.md) | Le niveau des sonores ramené à une même sonie. |
| [Enregistrement du direct](../../../plugins/live_recording/doc/enregistrement-du-direct.md) | Garder une trace d'un feed ou d'une entrée audio, pour le remonter ou le rediffuser. |
| [Étiquettes](../../../plugins/tags/doc/etiquettes.md) | Décrire les sonores avec ses propres mots : genre, ambiance, tempo. |
| [Station ID régulier](../../../plugins/timely_station_id/doc/station-id.md) | Un station ID environ tous les quarts d'heure. |
| [Audit des rotations](../../../plugins/rotation_audit/doc/rotations.md) | Le temps entre deux passages d'un même titre de chaque banque, comparé à la rotation visée. |
| [Rappel P.R.A.](../../../plugins/backup_reminder/doc/rappel-pra.md) | Un bandeau qui rappelle de refaire les exports de la base et des paramètres. |
| [Un emoji pour une banque](../../../plugins/bank_as_an_emoji/doc/banque-emoji.md) | Un emoji au début du nom d'une banque. |
| [Spectre coloré](../../../plugins/spectrum_wave/doc/arc-en-ciel.md) | La forme d'onde colorée par les fréquences du sonore. |

D'autres plugins n'ajoutent rien de nouveau : ils montrent, ou cachent, une fonction de MachinCast, pour garder une interface simple.
**Si un onglet ou un champ dont parle ce guide n'apparaît pas**, c'est le plus souvent que le sien n'est pas activé :

| Plugin | Ce qu'il montre |
| --- | --- |
| [Feeds](../../../plugins/feed/doc/feed.md) | L'onglet **Feeds** et les fiches des feeds. Ils restent montrés si un feed existe déjà. |
| [Simulations](../../../plugins/simulation/doc/simulation.md) | L'onglet **Simulation**. |
| [Ajustements du mixage](../../../plugins/crossfades/doc/enchainements.md) | L'onglet **Enchaînements**, pour voir, entendre et régler comment un sonore en suit un autre. |
| [Titrage public](../../../plugins/public_title/doc/titrage-public.md) | Les champs **Nom public** et **Artiste et titre** des fiches. |
| [API](../../../plugins/api/doc/api.md) | L'onglet **API**, et la page **Intranet** des paramètres du service. |
| [Espace web](../../../plugins/web_space/doc/web-space.md) | Les pages de l'[intranet](intranet.md). |

## Une règle à retenir : les fichiers ne sont jamais touchés

MachinCast ne fait que **lire** les fichiers sonores. Il ne les supprime, ne les renomme, ne les déplace, ne les remplace et n'y écrit jamais, quoi qu'on fasse dans l'interface :

- désactiver un sonore, le supprimer de la base, le retirer d'une banque laisse son fichier à sa place, intact ;
- supprimer une banque laisse ses répertoires et leurs fichiers ;
- un fichier déposé dans l'interface est seulement référencé, là où il se trouve, sans copie.

Supprimer ou déplacer un fichier reste une décision humaine, prise hors de MachinCast, par exemple dans le navigateur de fichiers du poste.

## Une idée, un problème ?

Ce guide est celui de MachinCast 0.9.4, avant la 1.0 ; **Aide → Version** en donne les nouveautés.

**Aide → Signaler un problème…** ouvre les [tickets de MachinCast](https://github.com/dascritch/machincast/issues).

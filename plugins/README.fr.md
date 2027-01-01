# Plugins

Chaque répertoire d'ici est un plugin de MachinCast, activé dans `machincast.toml`, section `[plugins]`
([#348](https://github.com/dascritch/machincast/issues/348)).
Pour en écrire un : [doc/fr/developpement/plugins.md](../doc/fr/developpement/plugins.md).

## Plugins

- [alternation](alternation/README.md) : les émissions en alternance, qui se partagent le même créneau, une par semaine du mois ([#609](https://github.com/dascritch/machincast/issues/609)).
- [api](api/README.md) : l'intranet et son API, l'onglet « API » des comptes et la page « Intranet » des paramètres du service ; sans lui, Machin webserver ne démarre pas ([#374](https://github.com/dascritch/machincast/issues/374)).
- [backup_reminder](backup_reminder/README.md) : « Rappel P.R.A. », un bandeau qui rappelle de refaire les exports de la base et des paramètres, et de copier les sonores hors de l'ordinateur ([#828](https://github.com/dascritch/machincast/issues/828)).
- [bank_as_an_emoji](bank_as_an_emoji/README.md) : un emoji au début du nom interne d'une banque, choisi dans sa fiche ([#505](https://github.com/dascritch/machincast/issues/505)).
- [breaking_feed](breaking_feed/README.md) : couper aussitôt l'antenne vers un feed, en imprévu, jusqu'à la prochaine émission, pendant quelques heures, ou jusqu'à la coupure du feed ([#473](https://github.com/dascritch/machincast/issues/473)).
- [calendar](calendar/README.md) : le planning des semaines à venir, exporté pour l'imprimer, par semaine ou par jour, en PDF, HTML ou CSV ([#662](https://github.com/dascritch/machincast/issues/662)).
- [cartwall](cartwall/README.md) : le cartouchier, des boutons tactiles dans Machin webserver qui agissent sur l'antenne ([#512](https://github.com/dascritch/machincast/issues/512)).
- [color_the_banks](color_the_banks/README.md) : « Banques colorées », une couleur par banque, dans les tableaux de l'interface et sur la frise de l'onglet Antenne ([#1312](https://github.com/dascritch/machincast/issues/1312)).
- [color_the_shows](color_the_shows/README.md) : les couleurs des émissions par genre, ou par priorité, dans les calendriers et les tableaux d'airplay ([#628](https://github.com/dascritch/machincast/issues/628)).
- [crossfades](crossfades/README.md) : « Ajustements du mixage », l'onglet « Enchaînements », pour voir, entendre et régler comment un sonore en suit un autre à l'antenne ([#1006](https://github.com/dascritch/machincast/issues/1006)).
- [feed](feed/README.md) : l'onglet « Feeds » et leur fiche, pour utiliser des flux externes comme source sonore ([#374](https://github.com/dascritch/machincast/issues/374)).
- [live_recording](live_recording/README.md) : « Enregistrement du direct », les feeds et les entrées audio enregistrés pendant leur diffusion, à leur source, sans les traitements de l'antenne ([#733](https://github.com/dascritch/machincast/issues/733)).
- [loudness_normalization](loudness_normalization/README.md) : la normalisation logicielle du niveau des sonores, EBU R128, sous un plafond de crête ([#43](https://github.com/dascritch/machincast/issues/43)).
- [metadata](metadata/README.md) : les métadonnées des émissions et de la radio, liens, textes, adresses e-mail et images, publiées par le push et dans les calendriers exportés ([#649](https://github.com/dascritch/machincast/issues/649)).
- [php_implant](php_implant/README.md) : un mode d'envoi de plus pour push, un petit script PHP posé sur un site, qui y dépose les documents ([#665](https://github.com/dascritch/machincast/issues/665), [#1138](https://github.com/dascritch/machincast/issues/1138)).
- [public_title](public_title/README.md) : le masquage de l'artiste et du titre et le nom public, sur les fiches ([#374](https://github.com/dascritch/machincast/issues/374)).
- [push](push/README.md) : les informations de l'antenne, événement et titre, poussées vers les partenaires de la station à chaque changement, d'après un template Jinja2, en HTTP ([#123](https://github.com/dascritch/machincast/issues/123)).
- [push_bluesky](push_bluesky/README.md) : un mode d'envoi de plus pour push, un message public sur Bluesky ([#684](https://github.com/dascritch/machincast/issues/684)).
- [push_email](push_email/README.md) : un mode d'envoi de plus pour push, par e-mail, les documents dans le texte ou en pièces jointes ([#683](https://github.com/dascritch/machincast/issues/683)).
- [push_filesystem](push_filesystem/README.md) : un mode d'envoi de plus pour push, dans un répertoire du poste ou d'un partage NFS qui y est monté ([#681](https://github.com/dascritch/machincast/issues/681)).
- [push_mastodon](push_mastodon/README.md) : un mode d'envoi de plus pour push, un message sur Mastodon ([#685](https://github.com/dascritch/machincast/issues/685)).
- [push_s3](push_s3/README.md) : un mode d'envoi de plus pour push, dans un espace de stockage S3, celui d'AWS ou un compatible ([#682](https://github.com/dascritch/machincast/issues/682)).
- [push_samba](push_samba/README.md) : un mode d'envoi de plus pour push, sur un partage Windows ou Samba, sans le monter ([#680](https://github.com/dascritch/machincast/issues/680)).
- [push_sftp](push_sftp/README.md) : un mode d'envoi de plus pour push, sur un serveur, par SFTP ([#679](https://github.com/dascritch/machincast/issues/679)).
- [push_signal](push_signal/README.md) : un mode d'envoi de plus pour push, un message Signal à des personnes ou à un groupe, par une passerelle ([#686](https://github.com/dascritch/machincast/issues/686)).
- [push_slack](push_slack/README.md) : un mode d'envoi de plus pour push, un message dans un canal Slack, par un webhook ([#395](https://github.com/dascritch/machincast/issues/395)).
- [simulation](simulation/README.md) : l'onglet « Simulation », pour simuler l'antenne et la programmation ([#374](https://github.com/dascritch/machincast/issues/374)).
- [spectrum_wave](spectrum_wave/README.md) : la forme d'onde des sonores colorée par leurs fréquences, graves en rouge, médiums en vert, aigus en bleu ([#807](https://github.com/dascritch/machincast/issues/807)).
- [rerun](rerun/README.md) : les rediffusions, qui rejouent la session précédente d'une émission ou d'un spécial, ses mêmes sonores ou sa liste ([#664](https://github.com/dascritch/machincast/issues/664)).
- [rotation_audit](rotation_audit/README.md) : l'audit des rotations, le temps estimé entre deux passages d'un même titre de chaque banque, comparé à la rotation visée, signalé dans la fiche de la banque ([#433](https://github.com/dascritch/machincast/issues/433)).
- [spreadsheets](spreadsheets/README.md) : les exports de tableau en classeurs LibreOffice et Excel, avec les colonnes et les couleurs des autres plugins ([#391](https://github.com/dascritch/machincast/issues/391)).
- [streaming](streaming/README.md) : la diffusion de l'antenne en stream vers des relais Icecast, en MP3, Ogg Vorbis ou AAC, avec le texte public de chaque sonore pour titre ([#386](https://github.com/dascritch/machincast/issues/386)).
- [tags](tags/README.md) : des étiquettes sur les sonores, avec ses propres mots, par type : ambiance, genre, tempo ([#385](https://github.com/dascritch/machincast/issues/385)).
- [timely_station_id](timely_station_id/README.md) : un station ID environ tous les quarts d'heure, quelle que soit la durée des morceaux ([#460](https://github.com/dascritch/machincast/issues/460)).
- [web_space](web_space/README.md) : les pages de l'espace web privatif (accueil, calendrier, documentation) ([#374](https://github.com/dascritch/machincast/issues/374)).

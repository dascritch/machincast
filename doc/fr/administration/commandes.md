# Commandes et messages

[Guide d'administration](README.md) › Commandes et messages

- [Lancer les programmes : Machin](#lancer-les-programmes--machin)
- [Interface graphique : Machin interface](#interface-graphique--machin-interface)
- [Maintenance de la base : Machin maintenance-db](#maintenance-de-la-base--machin-maintenance-db)
- [Export et réimportation de la base : Machin backup-db, Machin restore-db](#export-et-réimportation-de-la-base--machin-backup-db-machin-restore-db)
- [Purge de la base : Machin purge](#purge-de-la-base--machin-purge)
- [Tâches régulières : Machin tasks](#tâches-régulières--machin-tasks)
- [Lecture par le service de diffusion : Machin grant-read](#lecture-par-le-service-de-diffusion--machin-grant-read)
- [État de la station : Machin status](#état-de-la-station--machin-status)
- [Serveur intranet : Machin webserver](#serveur-intranet--machin-webserver)
- [Essayer sans le service : Machin demo](#essayer-sans-le-service--machin-demo)
- [Prise en main d'une installation : Machin prepare](#prise-en-main-dune-installation--machin-prepare)
- [Bannière : Machin banner](#bannière--machin-banner)
- [Suivre le journal : Machin logs](#suivre-le-journal--machin-logs)
- [Messages et codes de sortie](#messages-et-codes-de-sortie)
- [Démarrages et fins dans le log](#démarrages-et-fins-dans-le-log)
- [Rapports de crash](#rapports-de-crash)

## Lancer les programmes : Machin

Tous les programmes de MachinCast se lancent par une seule commande, `Machin`, installée par `install.sh` pour tout le système. Elle s'utilise depuis n'importe quel répertoire, sans activer d'environnement Python.

```bash
Machin indexer                     # lance Machin_indexer
Machin indexer --full-audit     # les options qui suivent le programme lui sont transmises
Machin --help                         # aide complète
```

| Commande | Rôle |
| --- | --- |
| `Machin player` | Diffusion de l'antenne, normalement lancée comme service ([Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion)). |
| `Machin cast` | Suit l'antenne de `Machin player`, pour les plugins qui l'envoient ailleurs : le stream et les publications vers les partenaires ([#1124](https://github.com/dascritch/machincast/issues/1124)). `Machin player` seul n'envoie rien. Il écoute aussi l'antenne, et note un blanc au log ([#1133](https://github.com/dascritch/machincast/issues/1133)). Le service, `Machin trial` et `Machin demo` le lancent ([#1122](https://github.com/dascritch/machincast/issues/1122)). |
| `Machin indexer` | Enregistrement des fichiers déposés dans les répertoires des banques, vérification des fichiers sonores et mise à jour de la base. |
| `Machin interface` | [Interface graphique](#interface-graphique--machin-interface) de supervision et de programmation : l'antenne, la grille, les [listes](../utilisateur/listes.md#listes) et les fiches, la simulation, l'airplay et les incidents ([guide de l'antenne](../utilisateur/README.md)). |
| `Machin maintenance-db` | [Maintenance de la base de production](#maintenance-de-la-base--machin-maintenance-db) : sauvegarde, vérification du schéma et des rôles, optimisation. |
| `Machin backup-db` | [Export de la base de production](#export-et-réimportation-de-la-base--machin-backup-db-machin-restore-db) : une sauvegarde datée, sans rien modifier. |
| `Machin restore-db FICHIER` | [Réimportation d'une sauvegarde](#export-et-réimportation-de-la-base--machin-backup-db-machin-restore-db) dans une base neuve, vide. |
| `Machin purge` | [Purge de la base de production](#purge-de-la-base--machin-purge) : efface ce qui dépasse la durée de péremption, jamais un fichier. |
| `Machin grant-read` | [Lecture des sonores par le service de diffusion](#lecture-par-le-service-de-diffusion--machin-grant-read), qui tourne sous son propre compte. |
| `Machin status` | [État de la station](#état-de-la-station--machin-status) en une ligne, pour un script : Machin player, serveur, radio, événement actuel et suivant. |
| `Machin webserver` | [Serveur intranet](#serveur-intranet--machin-webserver) et son API : pour les autres postes de la radio, en HTTPS, avec le service ; pour ce poste seulement sans lui. Éteint par défaut. |
| `Machin prepare` | [Prise en main](#prise-en-main-dune-installation--machin-prepare) : les premiers réglages d'une installation neuve, en fenêtres graphiques. |
| `Machin demo` | [Démonstration](#essayer-sans-le-service--machin-demo) : la diffusion, ses envois, le serveur intranet et l'interface ensemble, dans un seul terminal, sur un poste sans le service. |
| `Machin trial` | [Diffusion d'essai](#essayer-sans-le-service--machin-demo) : la diffusion et ses envois seulement, comme la lance l'interface. |
| `Machin banner` | [Bannière de MachinCast](#bannière--machin-banner), avec à sa droite la version et l'état de la station. |
| `Machin logs` | Suivi en direct du journal du service de diffusion. |
| `Machin tasks` | [Tâches régulières](#tâches-régulières--machin-tasks) : ce qui est dû, lancé tous les quarts d'heure par le minuteur du service. |

**Options de `Machin`**, placées avant le nom du programme :

| Option | Effet |
| --- | --- |
| `--config FICHIER` ou `--config=FICHIER` | Fichier de configuration à transmettre au programme, au lieu de `machincast.toml` (voir [Configuration](configuration.md#configuration)). Placée après le nom du programme, l'option lui est transmise telle quelle, avec le même effet. |
| `-h` | Aide minimale, en deux lignes. |
| `--help` | Aide complète : programmes, options, exemples et codes de sortie. Elle affiche aussi le chemin du `machincast.toml` lu par défaut. |
| `--binaries` | Liste des programmes, un par ligne. L'autocomplétion s'en sert. |

**Options communes à chaque programme**, placées après son nom :

| Option | Effet |
| --- | --- |
| `-h`, `--help` | Aide du programme, par exemple `Machin indexer --help`. |
| `--version` | Version de MachinCast, par exemple `Machin_indexer (MachinCast) 0.9.4`. |
| `--config FICHIER` | Fichier de configuration à lire. |

**Autocomplétion.** Dans un terminal bash, la touche Tab complète les noms des programmes, `demo`, `trial` et `logs`, les options de `Machin`, les fichiers après `--config`, les options de chaque programme (lues dans son aide) et les options courantes de `journalctl` après `logs`. Elle demande le paquet `bash-completion`, qu'installe `install.sh`. Sans installation, `source bash-completion/Machin` la charge dans le terminal courant.

## Interface graphique : Machin interface

`Machin interface` ouvre l'interface graphique de l'équipe de l'antenne ; son usage est décrit dans le [guide de l'antenne](../utilisateur/README.md), que son menu **Aide → Documentation** ouvre dans le navigateur web.

- **Une seule à la fois** ([#1111](https://github.com/dascritch/machincast/issues/1111)), par compte, par écran et par fichier de configuration : un second lancement ramène la première au premier plan et se termine avec le code 0. Si la première ne répond pas en 15 secondes, une autre s'ouvre, et le journal le dit. Avec un autre `--config`, ou depuis un autre poste par `ssh -X`, elle s'ouvre à côté. `interface.single_instance = false`, ou la case **Instance unique de l'interface** des préférences, laisse en ouvrir plusieurs.
- **Arrêt** ([#1117](https://github.com/dascritch/machincast/issues/1117)) : `Ctrl-C` dans son terminal, ou `SIGTERM`, la ferme comme sa croix, avec le code 0 : une fiche modifiée demande d'abord quoi faire de ses modifications. Si une boîte de dialogue est ouverte, y répondre d'abord ; le message `arrêt demandé : l'interface attend la réponse à la boîte de dialogue ouverte` le rappelle.
- **Base** : elle se connecte à la base de production (`database.production`), avec le rôle `machincast_interface` ([Droits de chaque programme dans la base](configuration.md#droits-de-chaque-programme-dans-la-base)). Sans base, elle ouvre une fenêtre d'erreur, « MachinCast : base de données injoignable », qui renvoie à [En cas de problème](../../../INSTALL.fr.md#en-cas-de-problème) et donne l'erreur de PostgreSQL dans ses détails ; à sa fermeture, `Machin interface` s'arrête avec le code 1. Le message `base de données injoignable` (ou `erreur de base de données`, pour un compte sans droit) s'affiche aussi sur la sortie d'erreur. Sans affichage graphique, dans une session SSH par exemple, seul ce message s'affiche.
- **Même compte et même configuration que la diffusion** : l'onglet Antenne suit la diffusion par sa socket d'état, que n'ouvrent, avec le service de diffusion, que les comptes du groupe `machincast`, et, sans lui, que le compte qui diffuse ([État de la diffusion pour l'interface](diffusion.md#état-de-la-diffusion-pour-linterface)). Le menu **Diffusion** pilote le service de diffusion, avec l'authentification de la règle polkit du service ([Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion)), ou, sans service, une diffusion d'essai lancée dans un terminal.
- **Réglages** : **Fichier → Préférences de l'interface…** et **Fichier → Paramètres du service…** écrivent dans `machincast.toml` ([qui règle quoi](configuration.md#sections-et-pages-de-linterface)), qui garde ses commentaires et ses autres réglages ; Machin prepare écrit `service.language`, `metadata.public_text`, `plugins.enabled`, `audio.output`, `audio.device` et `audio.preview`. Un fichier qui ne peut pas être écrit laisse les réglages tels quels, et la barre d'état dit pourquoi. Une nouvelle icône de l'application (`interface.icon`, [#111](https://github.com/dascritch/machincast/issues/111)) réécrit aussi les raccourcis `machincast.desktop` déjà installés, dans `~/.local/share/applications` et sur le bureau, sans en créer ; l'image elle-même n'est ni copiée ni modifiée.
- **Votre installation** : **Aide → Votre installation…** ouvre le document de l'équipe ([#451](https://github.com/dascritch/machincast/issues/451)) dans le premier éditeur de texte présent de `kate`, `kwrite`, `gnome-text-editor`, `gedit`, `mousepad`, `xed`, `pluma` et `featherpad` ; sinon dans l'application que le bureau associe aux fichiers texte (`xdg-mime query default text/plain`), lancée par `gio launch` (paquet `libglib2.0-bin`), jamais dans celle des `.md`, souvent une visionneuse ([#491](https://github.com/dascritch/machincast/issues/491)). Pour en imposer un autre, l'associer aux fichiers texte : `xdg-mime default org.kde.kate.desktop text/plain`.
- **Indexation** : le menu **Maintenance** lance `Machin indexer --window`, avec la configuration de l'interface, dans son propre programme ([Indexation : Machin indexer](indexation.md)).
- **Simulation** : l'onglet Simulation lance `Machin player --simulation`, avec la configuration de l'interface, ses fichiers dans un répertoire temporaire (`--directory`, `--temporary`) effacé à la fermeture de l'onglet, et sa progression sur la sortie standard (`--progress`) ([Simuler la diffusion](diffusion.md#simuler-la-diffusion)). Son export en son ([#107](https://github.com/dascritch/machincast/issues/107)) est un autre processus, en tâche de fond : `python -m machincast.player.simulation_audio`.

## Maintenance de la base : Machin maintenance-db

`Machin maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127)) entretient la base de production (`database.production`), en trois étapes, dans l'ordre :

1. **Sauvegarde** : `pg_dump` copie la base dans un nouveau fichier daté, `<base>-<AAAA-MM-JJTHH-MM-SS>.sql`, en SQL texte ([#922](https://github.com/dascritch/machincast/issues/922)) : `psql` le rejoue, et un humain peut l'éditer avant de le réimporter. Il s'écrit dans le répertoire des sauvegardes, `backup.directory`, le répertoire personnel du compte par défaut ([#347](https://github.com/dascritch/machincast/issues/347)), ou dans celui de `--backups`, créé au besoin. Aucune sauvegarde n'est effacée : les anciennes se suppriment à la main. **Une sauvegarde qui échoue arrête la maintenance**, sans rien modifier.
2. **Schéma** : les migrations manquantes sont appliquées, comme le fait `install.sh`. Une base qui ne peut les recevoir est laissée telle quelle, avec `schéma impossible à mettre à jour : …`, après sa sauvegarde ([#314](https://github.com/dascritch/machincast/issues/314), [Mettre à jour](../../../INSTALL.fr.md#mettre-à-jour)). Puis chacun des quatre rôles de MachinCast doit pouvoir être endossé par le compte. Un rôle absent ou non autorisé est signalé, avec les deux commandes qu'un administrateur lance pour l'autoriser.
3. **Optimisation** : `VACUUM (ANALYZE)` récupère la place des lignes effacées et met à jour les statistiques qui guident PostgreSQL. La diffusion peut continuer pendant ce temps.

Le compte qui la lance doit être celui de MachinCast, propriétaire de la base : il n'a besoin d'aucun droit particulier sur le serveur. Elle se lance aussi depuis l'interface, menu **Maintenance → Maintenance de la base de données…**. L'interface demande d'abord confirmation, en donnant le répertoire où la sauvegarde sera enregistrée (le répertoire des sauvegardes de sa configuration), que le bouton « Choisir l'emplacement… » permet de changer. Elle l'ouvre ensuite dans une fenêtre de terminal, avec la configuration de l'interface et ce répertoire (`--backups`) ; la fenêtre reste ouverte à la fin, jusqu'à ce qu'on la ferme.

```bash
Machin maintenance-db
Machin maintenance-db --backups /srv/sauvegardes/machincast
```

| Option | Effet |
| --- | --- |
| `--backups REPERTOIRE` | Répertoire des sauvegardes, au lieu de `backup.directory`. |
| `--keep-open` | Une fois la maintenance finie, garde le terminal ouvert jusqu'à sa fermeture (ou `Ctrl-D`, `Ctrl-C`) ; Entrée n'y fait rien. L'interface s'en sert, pour que le compte rendu reste lisible. |

Elle se termine par `maintenance terminée` (code 0), ou par `maintenance terminée, avec des anomalies` (code 1) quand un rôle manque. Une base injoignable, une sauvegarde impossible ou un schéma impossible à mettre à jour donnent aussi le code 1.

**Restaurer une sauvegarde.** Elle est faite par le `pg_dump` de la version du serveur, `/usr/lib/postgresql/<version>/bin/pg_dump` ([#384](https://github.com/dascritch/machincast/issues/384)), sinon par celui du `PATH` : le `pg_dump` du `PATH` est le plus récent installé, et sa sauvegarde ne se rejouerait pas sur un serveur plus ancien. Sur un poste neuf, `./install.sh` propose de la réimporter dans la base qu'il crée ; à la main, `Machin restore-db` ([Export et réimportation](#export-et-réimportation-de-la-base--machin-backup-db-machin-restore-db)). Pour seulement la consulter, elle se rejoue avec `psql`, dans une base neuve, pour comparer avant de remplacer quoi que ce soit :

```bash
sudo -u postgres createdb --owner="$(id -un)" machincast_restauree
psql --dbname=machincast_restauree --single-transaction --set=ON_ERROR_STOP=1 --file=$HOME/machincast-2026-10-22T08-30-00.sql
```

## Export et réimportation de la base : Machin backup-db, Machin restore-db

Pour repartir vite après une panne, sur ce poste ou sur un autre ([#347](https://github.com/dascritch/machincast/issues/347)) :

1. **Exporter** : `Machin backup-db` sauvegarde la base de production, comme la première étape de la maintenance, sans rien modifier d'autre : `pg_dump` de la version du serveur, en SQL texte, dans un nouveau fichier daté, `<base>-<AAAA-MM-JJTHH-MM-SS>.sql`, du répertoire des sauvegardes (`backup.directory`, le répertoire personnel du compte par défaut ; `--backups REPERTOIRE` pour un autre). L'interface le lance aussi, sans terminal, menu **Maintenance → Exporter la base…** ; la barre d'état dit où la sauvegarde est enregistrée, ou pourquoi elle n'a pas pu l'être. Le répertoire se règle dans **Fichier → Paramètres du service…**, page **Sauvegarde**, qui copie aussi `machincast.toml`, sous un nom daté, là où on le choisit, comme une clé USB.
2. **Sauvegarder sur un support externe** : `Machin backup-db --external SUPPORT` écrit dans un nouveau dossier d'une clé USB ou d'un disque, `sauvegarde machincast <AAAA-MM-JJTHH-MM-SS>`, cette même sauvegarde de la base, le fichier de paramètres et le document « Votre installation » ([#828](https://github.com/dascritch/machincast/issues/828)). Le dossier s'appelle `… (en cours)` jusqu'à ce que tout soit écrit sur le support : un dossier qui garde ce nom est incomplet, à effacer. L'interface le lance aussi, menu **Maintenance → Sauvegarder sur un support externe…**
3. **Réimporter** : sur le poste neuf, `./install.sh` crée la base de production, puis propose de réimporter une sauvegarde ([Réimporter une sauvegarde](../../../INSTALL.fr.md#réimporter-une-sauvegarde)). À la main, sur une base vide :

```bash
Machin backup-db
Machin backup-db --backups /media/cle/radio
Machin backup-db --external /media/radio/CLE
Machin restore-db /media/cle/radio/machincast-2026-11-17T10-00-00.sql
```

`Machin restore-db FICHIER` vérifie d'abord la sauvegarde, et refuse :

- un fichier introuvable, ou qui n'est pas une sauvegarde de MachinCast : les tables de MachinCast et le registre de ses migrations manquent à son script ;
- une sauvegarde d'une version plus récente de MachinCast, dont des migrations sont inconnues de celle installée : `… vient d'une version plus récente de MachinCast (migrations inconnues : …) : mettre d'abord MachinCast à jour` ;
- une base de production qui n'est pas vide : **une base n'est jamais écrasée**. Pour repartir d'une sauvegarde sur un poste déjà installé, la base se supprime d'abord, après une dernière sauvegarde (`sudo -u postgres dropdb machincast`, du nom de `database.production`) ; `./install.sh` la recrée, puis propose la réimportation.

Puis `psql` la rejoue en une seule transaction : un échec laisse la base vide. Ses tables reviennent au compte qui la réimporte, avec les droits des rôles de MachinCast, que `./install.sh` a créés sur le serveur. Une sauvegarde d'une version plus ancienne reçoit enfin les migrations qui lui manquent. Code 0 si tout est fait, 1 sinon ; `Machin backup-db` de même. Ses fichiers sonores ne sont pas dans la sauvegarde, même externe : MachinCast n'en écrit jamais, ils se recopient à part, aux mêmes chemins.

**Un support externe se garde en lieu sûr.** Le fichier de paramètres contient la clé qui déchiffre les mots de passe enregistrés dans la base ([Secrets des plugins](securite.md#secrets-des-plugins)) : qui trouve les deux peut les lire.

## Purge de la base : Machin purge

`Machin purge` ([#268](https://github.com/dascritch/machincast/issues/268)) efface de la base de production (`database.production`) ce qui dépasse la **durée de péremption**, `database.retention`, 60 jours par défaut, comptée depuis l'heure du lancement :

- les passages de l'airplay finis avant cette limite ; un passage commencé avant et fini après reste entier. Le nombre de diffusions de chaque sonore, lui, ne change pas : son [maximum de lectures](../utilisateur/antenne.md#expiration-des-sonores) les compte toutes ([#1301](https://github.com/dascritch/machincast/issues/1301)) ;
- les lignes du log d'avant cette limite ;
- les sonores, banques, séquences et événements [supprimés depuis l'interface](../utilisateur/listes.md#supprimer-un-élément) depuis plus longtemps : ils ne peuvent plus se restaurer ;
- les sonores dont l'indexation a constaté la disparition du fichier (état `introuvable`) depuis plus longtemps ;
- les [sessions sautées](../utilisateur/grille.md#calendrier) d'avant cette limite ([#273](https://github.com/dascritch/machincast/issues/273)), qui ne servent plus à rien ; le bilan ne les compte pas.

Les passages plus récents d'un sonore effacé gardent son emplacement, son artiste et son titre, recopiés lors du passage. **Seules des lignes de la base sont effacées** : aucun fichier sonore, aucun répertoire ([Les fichiers sonores ne sont jamais modifiés](configuration.md#les-fichiers-sonores-ne-sont-jamais-modifiés)). Un fichier toujours présent dans le répertoire d'une banque est de nouveau indexé, comme un nouveau sonore. Tout s'efface en une seule fois, ou rien : une erreur laisse la base telle quelle.

```bash
Machin purge
```

Elle dit, et écrit dans le log de la base, ligne `purge`, ce qu'elle a effacé, par exemple :

```text
2026-12-20T12:00:03+01:00 purge de la base machincast, au-delà de 60 jours (avant le 21/10/2026 12:00) : 412 passages de l'airplay, 37 lignes du log, 2 sonores, 1 banque, 0 séquence, 1 événement effacés
```

Code 0 quand la purge est faite ; 1 si la base est injoignable, ou sur une erreur de la base : rien n'est alors effacé. Comme la maintenance, elle se lance avec le compte de MachinCast, propriétaire de la base, qui efface sans endosser de rôle.

**La durée** se règle dans `machincast.toml` ([Configuration](configuration.md#durée-de-péremption)), ou dans l'interface, **Fichier → Paramètres du service…**, page **Tâches**. **Avec le service de diffusion** (`./install.sh --service`), un minuteur systemd la lance chaque jour à l'heure de `schedule.daily`, 10:00 par défaut, réglable sur la même page, puis l'audit complet ([Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion), [#455](https://github.com/dascritch/machincast/issues/455)) ; ses messages se lisent par `journalctl --unit=machincast-tasks.service`. Sans service, ou avec `--no-timers`, elle se lance à la main.

## Tâches régulières : Machin tasks

`Machin tasks` ([#455](https://github.com/dascritch/machincast/issues/455)) lance les tâches régulières qui sont dues, et rien d'autre. **Avec le service de diffusion** (`./install.sh --service`, sauf avec `--no-timers`), le minuteur systemd `machincast-tasks.timer` le lance tous les quarts d'heure, sous le compte de MachinCast ([Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion)). Aujourd'hui, une tâche :

- **la tâche quotidienne**, une fois par jour à partir de l'heure de `schedule.daily`, 10:00 par défaut, réglable dans **Fichier → Paramètres du service…**, page **Tâches** : `Machin purge`, puis `Machin indexer --full-audit`. Elle remplace la purge de midi. `python -m machincast.schedule claim` dit si elle est due, et note son passage dans le répertoire d'état du service, `/var/lib/machincast-tasks` : une tâche manquée, poste éteint, passe au quart d'heure qui suit son démarrage ; une tâche en échec n'est pas relancée avant le lendemain.

Ce que fait chaque passage est dans le wrapper, pas dans l'unité systemd : une tâche peut s'y ajouter, ou le minuteur changer de périodicité, sans toucher à l'autre. `Machin tasks` ne prend pas d'argument, sauf `--config FICHIER` avant `tasks`, transmis à chaque tâche. Il se lance d'ordinaire par son unité, qui lui donne son répertoire d'état ; à la main, sans elle, il sort avec le code 2.

Code 0 quand rien n'était dû, ou que tout ce qui l'était a réussi : un audit complet déjà en cours, lancé depuis l'interface, n'est pas un échec ; sinon, celui de la première tâche en échec, qui arrête la tâche quotidienne (une purge en échec n'est pas suivie de l'audit) ; 127 sans le venv de MachinCast. Ses messages se lisent par `journalctl --unit=machincast-tasks.service`.

## Lecture par le service de diffusion : Machin grant-read

Le service de diffusion tourne sous son propre compte, `machincast` ([#381](https://github.com/dascritch/machincast/issues/381), [Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion)) : il ne lit les sonores que si les droits du poste le lui permettent. Il ne lit **jamais** un répertoire personnel, et MachinCast ne change jamais les droits d'un répertoire personnel, ni d'une arborescence du système (`/etc`, `/bin`, `/sbin`, `/usr`, `/boot`, `/media`, `/mnt`…) : les sonores se déposent dans `/home/machincast`, qu'il lit déjà. Une discothèque peut aussi être sous `/home/machincast`, `/opt`, `/srv` ou `/var`, à condition que leur racine se traverse déjà : `Machin grant-read` ne la change jamais, ni les répertoires du système de `/var` (`lib`, `log`, `cache`, `spool`…). Pour ces répertoires, et tout autre hors des arborescences sensibles, `Machin grant-read` lui en donne la lecture :

```bash
Machin grant-read                          # les répertoires des banques et les fichiers ajoutés de la base de production
Machin grant-read /data/sonores/jingles    # seulement ces chemins
```

Pour chaque chemin, il donne au compte `machincast`, par des ACL (`setfacl`, paquet `acl`) :

- la **traversée** (`x`) des répertoires parents qui en manquent, sans le droit d'en lister le contenu ;
- la **lecture** (`r`, et `x` des répertoires) du chemin, de tout ce qu'il contient, et, par l'ACL par défaut d'un répertoire, des fichiers qui s'y ajouteront.

Rien d'autre ne change : ni le propriétaire, ni les droits de son groupe ou des autres, ni le contenu ou la date d'aucun fichier ([Les fichiers sonores ne sont jamais modifiés](configuration.md#les-fichiers-sonores-ne-sont-jamais-modifiés)). `ls -l` montre alors un `+` après les droits, et `getfacl` les détaille. Un chemin déjà lisible est seulement annoncé. Un changement qui toucherait une arborescence sensible est **refusé**, et rien n'est changé :

```text
/home/radio/sons : refusé, il est dans /home/radio, où MachinCast ne change jamais aucun droit
déposer les sonores dans /home/machincast, que le service de diffusion lit
```

`setfacl` ne change que ce qui appartient au compte qui le lance. Un répertoire d'un autre compte est signalé, avec la commande qu'un administrateur lance, par exemple :

```text
/data/partage : machincast ne peut pas le traverser, et il appartient à un autre compte
un administrateur peut lancer : sudo setfacl --modify=u:machincast:x /data/partage
```

Code 0 quand le service lit tout ; 1 sinon, ou sans compte `machincast` : le service n'est pas installé, et `Machin player` lit avec le compte qui le lance. Depuis l'interface, **Maintenance → Donner les droits de lecture des fichiers sonores au service de diffusion…** le lance dans un terminal, sur la base de l'interface ; l'ajout d'un répertoire à une banque, ou de fichiers, accepte toujours ce que le service lit déjà, refuse ce qu'il ne lit pas dans un répertoire personnel, vérifie que le service lit les autres, et propose sinon de les lui faire lire. Pendant la diffusion, un fichier que le service ne lit pas n'est pas joué : le log de la base le dit en alerte, `fichier illisible`, avec son chemin.

## État de la station : Machin status

`Machin status` ([#518](https://github.com/dascritch/machincast/issues/518)) répond par une ligne sur la sortie standard, pour un script, une barre d'état ou une supervision. Il ne fait que lire : la configuration, les programmes en cours et la grille de la base de production.

| Commande | Réponse | Code |
| --- | --- | --- |
| `Machin status`, ou `Machin status player` | `running` quand Machin player diffuse, sous n'importe quel compte, service de diffusion ou lancement à la main ; `stopped` sinon. Une simulation n'est pas une diffusion. | 0 s'il diffuse, 1 sinon |
| `Machin status server` | `service` quand le service de diffusion est installé, `test` sinon. | 0 |
| `Machin status radio` | Le nom de la radio, `metadata.public_text` de la configuration. | 0 |
| `Machin status event`, ou `Machin status event --now` | L'événement actuel, `09:00 → 11:00 : Matinale` : ses heures, à celles du poste, et son nom privé. | 0 ; 1 sans événement, sans rien écrire ; 3 si la base est injoignable |
| `Machin status event --next` | L'événement suivant, dans le même format. | De même |
| `Machin status antenna` | Tout le dernier état que publie Machin player, en JSON, [pour le dépannage](diffusion.md#état-de-la-diffusion-pour-linterface). | 0 ; 1 si aucun état ne se lit, avec la raison sur la sortie d'erreur |
| `Machin status summary` | Toutes les réponses d'une ligne, une ligne `clé`, tabulation, `valeur` chacune : `server`, `radio`, `player` et, quand Machin player diffuse, `now` et `next`. C'est ce que lit [`Machin banner`](#bannière--machin-banner). Une base injoignable n'enlève que `now` et `next`. | 0 |

Un fil musical permanent n'a ni début ni fin : `Machin status event` donne l'heure où il a pris l'antenne, à la fin de l'événement d'avant, et celle où il sera interrompu, au début du suivant, par exemple `10:00 → 12:00 : Fil musical`. Ces heures se cherchent dans la semaine d'avant et la semaine d'après ; `--:--` dit celle qui n'y est pas. Les événements sont ceux de la grille : une session sautée l'est aussi ici, mais un événement avancé ou terminé à la main depuis l'antenne, que seul Machin player connaît, ne l'est pas. Un appel incorrect, comme `Machin status event --soon`, rend le code 2.

```bash
Machin status && echo "à l'antenne : $(Machin status event)"
```

## Serveur intranet : Machin webserver

`Machin webserver` ([#538](https://github.com/dascritch/machincast/issues/538)) sert l'intranet et son API. Avec le service de diffusion, il répond aux autres postes du réseau, **en HTTPS seulement** ; sans lui, **à ce poste seulement**. Il est **éteint par défaut** : tant que la section `[intranet]` de `machincast.toml` n'a pas `enabled = true`, il refuse de démarrer et le dit, code 4. Il lui faut aussi ses plugins, à cocher dans la page **Plugins** des paramètres du service ([#999](https://github.com/dascritch/machincast/issues/999)) : **API**, sans lequel ni lui ni nginx ne démarrent, code 4 aussi, et **Espace web**, sans lequel il n'ouvre que la connexion et l'API, sans aucune page. Le plus simple est de l'allumer dans l'interface, **Fichier → Paramètres du service…**, page **Intranet**, qui donne aussi le port, le délai pour valider une connexion au pupitre, et l'adresse à ouvrir.

- **Avec le service de diffusion** (`./install.sh --service`), l'unité `machincast-webserver.service` démarre avec le poste, sous son propre compte, `machincast-webserver`, hors du groupe du service : il ne lit ni les sonores, ni le PipeWire du service, ni ses logs, et n'écrit que dans `/var/lib/machincast-webserver` ([#549](https://github.com/dascritch/machincast/issues/549)). Un nginx propre à MachinCast, `machincast-nginx.service`, répond au réseau devant lui ([#1183](https://github.com/dascritch/machincast/issues/1183)) : il démarre, redémarre et s'arrête avec lui ; la page **Intranet** la redémarre ou l'arrête, ce qui demande le mot de passe d'un administrateur, le sien pour un administrateur, et dit sous la case si le serveur tourne vraiment ; si systemctl refuse, ou si Machin webserver ou nginx s'arrête aussitôt, une alerte le dit, avec son code de sortie et la fin de son journal ([#558](https://github.com/dascritch/machincast/issues/558)) : `Address already in use`, par exemple, quand un autre programme a déjà le port. Leurs journaux : `journalctl -u machincast-webserver -u machincast-nginx`.
- **Sans le service**, en mode test, la page **Intranet** lance `Machin webserver` dans un terminal, sous votre compte et sans le cloisonnement du service ([Sécurité](securite.md#mode-test-sans-le-service)), sur la configuration de l'interface, et l'arrête quand on l'éteint ; un nouveau réglage le relance ([#544](https://github.com/dascritch/machincast/issues/544)), un de ses plugins coché ou décoché aussi ([#999](https://github.com/dascritch/machincast/issues/999)). S'il s'arrête sur une erreur, son terminal reste ouvert sur la raison. On peut aussi le lancer à la main, dans un terminal, et l'arrêter par <kbd>Ctrl</kbd>+<kbd>C</kbd>.
- **Sans le service, il ne répond qu'à ce poste** ([#1183](https://github.com/dascritch/machincast/issues/1183)), en HTTP et sans certificat, sur `http://localhost:8443/`, `http://127.0.0.1:8443/` ou `http://[::1]:8443/` ; `intranet.address` ne compte pas. Un autre poste n'y accède pas, et une requête qui nomme un autre hôte est refusée, 403. Pour l'ouvrir au réseau de la radio, installer le service.
- **Certificat**, avec le service : sans certificat donné (`intranet.certificate` et `intranet.key`, par exemple ceux de l'autorité de certification de la radio, que le compte `machincast-nginx` doit pouvoir lire), MachinCast en génère un auto-signé, au nom du poste et de chacune de ses adresses IP, et le refait quand une adresse change. Le navigateur d'un autre poste avertit à la première connexion : l'empreinte du certificat, que `journalctl -u machincast-nginx` donne au démarrage (`intranet sur https://10.0.0.12:8443/, certificat 9B:21:…`), doit être celle qu'il affiche.
- **Adresse**, avec le service : sans nom de domaine interne, même en DHCP, l'intranet se joint par l'adresse IP du poste sur le réseau local, comme `https://10.0.0.12:8443/`. Une adresse fixe, réservée dans le DHCP, évite d'avoir à la redonner.
- **Connexion** ([#539](https://github.com/dascritch/machincast/issues/539)) : depuis un autre poste, ouvrir l'adresse de l'intranet, puis saisir le nom et le mot de passe d'un compte de l'onglet **API**. Le studio voit alors, au-dessus des onglets de l'interface, un bandeau orange qui nomme le compte, l'adresse et le navigateur du poste distant. **Accepter** montre un **code à 6 chiffres** à lui donner, par téléphone par exemple ; ce code se saisit sur le poste distant, dans le délai réglé (30 minutes par défaut), et aucun code n'est essayé avant ([#547](https://github.com/dascritch/machincast/issues/547)). **Refuser**, dans le bandeau, ferme la porte. Le bandeau dit aussi les codes faux déjà saisis : plusieurs, c'est peut-être quelqu'un qui essaie de deviner le code. Cinq codes faux d'un compte, ou d'une adresse, font attendre un quart d'heure, et un compte n'a que deux connexions à valider à la fois ([#547](https://github.com/dascritch/machincast/issues/547)). Une session validée dure `intranet.session` heures, 12 par défaut ; **Se déconnecter** la ferme plus tôt. La page **Intranet** des paramètres du service règle la **Première connexion** d'un navigateur ([#600](https://github.com/dascritch/machincast/issues/600)) : avec un code, comme ci-dessus, par défaut ; au pupitre seulement, **Accepter** suffit ; ou sans validation, impossible en production. Un navigateur validé est retenu, et ne passe ensuite que le **Second facteur** ([#601](https://github.com/dascritch/machincast/issues/601)) : aucun, par défaut ; le code de l'application d'authentification du compte, réglée dans l'onglet **API** ; ou le pupitre, à chaque connexion.
- **Sessions** : l'onglet **API** montre, sous les comptes, les sessions du compte choisi, et en invalide une. **➕ Nouvelle session API…** en génère une pour un outil qui lit l'API : son jeton se donne dans l'en-tête `Authorization: Bearer …`, et n'est montré qu'une fois.
- **Accueil** ([#541](https://github.com/dascritch/machincast/issues/541)) : une fois connecté, l'intranet montre, sous un bandeau au nom de la radio et à l'état de la diffusion, l'antenne en direct : l'heure, le texte public, l'événement en cours et le suivant, le sonore en cours et le suivant, côte à côte, avec leurs durées et leurs décomptes en `HH:MM:SS` ([#579](https://github.com/dascritch/machincast/issues/579)), et les derniers sonores diffusés. La page se relit toute seule toutes les 5 secondes.
- **Calendrier et documentation** ([#542](https://github.com/dascritch/machincast/issues/542)) : la page **Calendrier** montre une semaine en grille horaire, comme le calendrier de l'interface ([#580](https://github.com/dascritch/machincast/issues/580)), ses jours commençant à l'heure de `grid.day_start`, minuit par défaut ([#787](https://github.com/dascritch/machincast/issues/787)), avec la précédente et la suivante, un seul jour sur un écran étroit, avec « Jour précédent » et « Jour suivant », « Toute la semaine » les empilant, et à toute largeur en cliquant le nom d'un jour ([#758](https://github.com/dascritch/machincast/issues/758), [#887](https://github.com/dascritch/machincast/issues/887)), même les émissions couvertes par un spécial, estompées et barrées ; chaque bloc ne dit que le nom de l'émission, et **Montrer les heures et les priorités** y ajoute ses heures et sa priorité ([#717](https://github.com/dascritch/machincast/issues/717)) ; **Documentation** mène au guide de l'antenne et à la spécification de l'intranet, à la version installée.
- **API** ([#540](https://github.com/dascritch/machincast/issues/540)) : les mêmes sessions lisent l'API, sous `/api/v1`, en JSON : `live` (l'antenne : sonore en cours, 5 suivants, 5 derniers, événements précédent, en cours et suivant), `calendar` (le calendrier, en JSON ou en HTML hCalendar avec `?format=html`), `incidents`, et les listes et fiches `events`, `sequences`, `banks` et `sounds`. Par exemple, avec le jeton d'une session générée dans l'onglet **API** : `curl --cacert certificate.pem -H "Authorization: Bearer <jeton>" https://10.0.0.12:8443/api/v1/live`.
- **Essayer l'API par un script**, sans le service : voir [Essayer l'API sur ce poste](#essayer-lapi-sur-ce-poste).
- Le pare-feu du poste, s'il y en a un, doit laisser entrer le port choisi (8443 par défaut) depuis le réseau local seulement : l'intranet n'a pas à être joignable d'Internet.

### Quel nginx répond

Avec le service, l'intranet répond au réseau par un nginx ([#1183](https://github.com/dascritch/machincast/issues/1183)) :

| | Un nginx à lui, par défaut | Le nginx du poste |
| --- | --- | --- |
| Pour qui | Un poste dédié à l'antenne | Un poste qui sert déjà d'autres sites avec nginx |
| Qui le démarre | L'unité `machincast-nginx.service`, avec l'intranet | L'administrateur ; MachinCast ne fait que lui faire relire sa configuration |
| Port, certificat, adresse | Ceux de la page **Intranet** | Les mêmes : passer de l'un à l'autre ne change rien pour les navigateurs |
| Ce que MachinCast écrit dans `/etc/nginx` | `conf.d/machincast.conf`, sans effet | Le même fichier, qui inclut alors le site de l'intranet |

- **Le choisir** : **Fichier → Paramètres du service…**, page **Intranet**, **Passer par le nginx du poste** ; ou `./install.sh --system-nginx`, et `--own-nginx` pour revenir. À la première installation du service, `install.sh` pose la question si un nginx tourne déjà.
- **Son nginx doit être en marche** (`sudo systemctl enable --now nginx`) et lire `/etc/nginx/conf.d/*.conf`, comme celui d'Ubuntu.
- **S'il ne sert pas l'intranet**, à l'arrêt, le port déjà pris ou une configuration refusée, une alerte le dit, et le site de l'intranet est aussitôt retiré : ses autres sites continuent. La raison est dans `journalctl -u machincast-nginx -u nginx`. Une fois corrigée, rallumer l'intranet.
- L'intranet éteint, ou le service retiré, son site quitte ce nginx.

### Essayer l'API sur ce poste

Sans le service, `Machin webserver` ou `Machin demo` ouvrent l'intranet à ce poste seulement, sans certificat à accepter. Un script de test s'y connecte directement :

```bash
curl -c cookies.txt -d "name=regie" -d "password=tisane-au-micro" http://localhost:8443/login
curl -b cookies.txt http://localhost:8443/api/v1/live
```

- Le compte est un de ceux de l'onglet **API**.
- La connexion attend une validation au pupitre, sauf avec **Première connexion** réglée sur **Aucune validation**, page **Intranet**, ou `first_login = "none"` dans un fichier de configuration à part, donné par `--config`. Ce réglage est refusé sur un poste où le service est installé.
- `curl` garde le cookie de session, réservé au HTTPS ou au poste lui-même. Un outil qui ne le renvoie pas en HTTP, comme le module `requests` de Python, donne le jeton dans un en-tête : `Authorization: Bearer <jeton>`. Le jeton est la valeur du cookie `machincast_session`, ou celui d'une session générée dans l'onglet **API**.

## Essayer sans le service : Machin demo

`Machin demo` ([#1117](https://github.com/dascritch/machincast/issues/1117)) lance ensemble `Machin player`, `Machin cast`, `Machin webserver` et `Machin interface`, dans un seul terminal, pour essayer MachinCast sur un poste où le service de diffusion n'est pas installé.

```bash
Machin demo                          # avec machincast.toml
Machin --config essai.toml demo      # avec une autre configuration, pour tous
Machin trial                         # la diffusion et ses envois seulement
```

- **Base et son** : ce sont les vrais programmes, avec la base de production et la carte son de la configuration. L'antenne joue pour de bon, et ses passages entrent dans l'airplay. Pour un essai à part, donner un autre fichier de configuration.
- **Messages** : ceux de tous les programmes s'affichent dans le terminal, chacun après son nom, comme `player    │ diffusion sur la sortie pipewire…`.
- **Arrêt** : fermer l'interface, ou `Ctrl-C`, les arrête tous. Une fiche modifiée demande d'abord quoi faire de ses modifications ; **Continuer l'édition** garde tout en marche.
- **Un programme qui s'arrête seul** est annoncé avec son code, et les autres continuent. `webserver │ arrêté, code 4` : l'intranet est éteint, comme il l'est par défaut ([Serveur intranet](#serveur-intranet--machin-webserver)). `player    │ arrêté, code 2` : le plus souvent, la carte son de l'antenne n'est pas encore choisie.
- **Paramètres du service changés** depuis l'interface : **OK** relance `Machin player` et `Machin cast`, qui les prennent, plugins compris. L'antenne se coupe un instant ; l'interface et l'intranet restent ouverts. `Machin cast` ne se relance que pour un réglage qui le concerne, comme la carte de l'antenne ou les plugins activés : pour une entrée audio ou la pré-écoute, les streams restent ouverts, et envoient un silence ([#1254](https://github.com/dascritch/machincast/issues/1254)). Un `Machin player` en échec, faute de carte son choisie, est relancé aussi. Une diffusion arrêtée par le menu **Diffusion** reste arrêtée.
- **Interface déjà ouverte** avec cette configuration : sa fenêtre revient au premier plan, et `Machin demo` s'arrête, avec les programmes qu'il a lancés. La fermer d'abord.
- **Avec le service de diffusion installé**, `Machin demo` refuse, avec le code 1, et ne lance rien : une seconde diffusion jouerait à côté de celle du service.

Le code de sortie est celui de l'interface.

`Machin trial` se comporte de même, sans l'interface ni l'intranet : la fin de `Machin player` arrête ses envois. Des paramètres du service changés ne le relancent pas : `Ctrl-C`, puis la même commande.

## Prise en main d'une installation : Machin prepare

`Machin prepare` ([#372](https://github.com/dascritch/machincast/issues/372)) est une application graphique, indépendante de l'interface, qui pose les premiers réglages d'une installation neuve dans `machincast.toml` : la langue des services (`service.language`), le nom de la radio (`metadata.public_text`) et les plugins que le scénario d'usage présélectionne (`plugins.enabled`, qui garde ceux déjà activés).
- **Trois pages** : la langue, le nom de la radio, puis le scénario, avec sa description et ses plugins présélectionnés.
- **Plugins et sorties son** : pour tout scénario sauf « Sauter l'installation », `Machin prepare` propose les plugins que le scénario ne présélectionne pas, sauf ceux déjà activés, présentés comme l'onglet « Plugins » des paramètres du service (une case, le nom et la version, et, une fois le plugin déplié, sa description, un lien vers sa documentation, son icône et ses captures d'écran ; cocher un plugin coche ceux qu'il demande, en décocher un décoche ceux qui le demandent), puis les sorties son : le type de sortie, les cartes de l'antenne et de la pré-écoute, avec leur bouton « Tester ». L'antenne peut être sur la sortie virtuelle quand un plugin activé la permet, comme le streaming de la webradio.
- **Radio avec fil musical et Webradio** : une page d'options précède les répertoires. Le fil de nuit (22 h 30 à 6 h 30, tous les jours, avec sa propre banque « Musique rotation de nuit ») est décoché par défaut ; le station ID régulier est coché par défaut, et active le plugin `timely_station_id` sur la banque « Identifiant station ». Seuls l'identifiant station et la rotation lourde demandent un répertoire ; les rotations moyenne et basse se remplissent plus tard. Les banques sont normalisées à −5 LUFS, crête à −1 dBFS, silences retirés, de 1 à 15 minutes (2 secondes à 1 minute pour l'identifiant station). Pour la Webradio, aucune fiche n'est ouverte par `Machin prepare` : tant que le plugin `streaming` n'a aucune destination, l'interface ouvre la fiche d'une nouvelle destination à son lancement.
- **Être prévenu d'un incident** : la page d'options de ces deux scénarios et de la syndication propose d'être prévenu d'un incident de diffusion, par e-mail, par Signal ou dans un canal Slack. Les canaux cochés activent le plugin « Push » et le leur. Les adresses se donnent ensuite au lancement de l'interface, qui ouvre l'onglet « Alertes » de Push tant qu'aucune destination n'existe ([être prévenu d'un incident](../../../plugins/push/doc/push.md#être-prévenu-dun-incident)).
- **Syndication** : une page demande l'adresse de chaque feed, puis les répertoires. Le fil « Flux antenne » joue le premier feed ; s'il est perdu, l'événement de secours « Flux secours perte du premier flux » joue le second ; s'il est perdu à son tour, « Musiques secours perte du second flux » joue la banque « Musique », avec le station ID régulier. Les banques sont normalisées à −23 LUFS, crête à −1 dBFS, silences retirés.
- **Scénarios à banques** : « Configuration minimale » et « Sonorisation d'un espace » ajoutent une quatrième page, qui demande le répertoire de chaque banque, tous existants. `Machin prepare` crée alors les banques, aléatoires, chacune sur son répertoire, et un fil musical qui les enchaîne : « Fil musical » avec la banque « Musique » pour la configuration minimale ; « Ambiance » pour la sonorisation, avec les banques « Couleur musicale », « Musiques à essayer » et « Annonces » (sans répétition). Les répertoires ne sont que notés : aucun fichier n'y est lu, ni touché. Un répertoire choisi dans votre répertoire personnel est signalé : le service de diffusion ne le lira jamais. Placez-le ailleurs, par exemple dans `/home/machincast`, ou laissez `./install.sh --service` l'y déplacer, avec votre accord ; `Machin prepare` ne déplace aucun sonore. Si la base est injoignable, rien n'est écrit, y compris dans `machincast.toml` : relancez `Machin prepare` une fois la base prête.
- **Reprise d'une installation** : sur une installation neuve, sans aucune banque, événement, séquence ni sonore, une page suit la langue et demande le fichier `machincast.toml` et la sauvegarde de la base (`.sql`) d'une installation à reprendre ; vides tous les deux, l'installation se fait à neuf. `Machin prepare` remet le schéma de la base à neuf, y restaure la sauvegarde et installe le fichier en gardant la section `[database]` du poste. Si des sonores actifs manquent sur le disque, une page liste les répertoires de banques concernés et le nombre de sonores manquants : elle ne bloque pas et ne déplace rien (pour les replacer, modifiez le répertoire de la banque dans l'interface). Le nom de la radio, les scénarios et les banques ne sont alors pas redemandés ; les plugins en plus et les sorties son le sont. « Précédent » permet de reprendre d'une autre sauvegarde, « Annuler la préparation » d'interrompre.
- **`--reset`** : `Machin prepare --reset` vide la base et ne garde de `machincast.toml` que sa section `[database]`, avant les questions. Si le service est installé, le mot de passe de l'installateur est demandé (`sudo`) ; sans lui, rien n'est touché. Rien n'est conservé : à ne lancer que pour repartir de zéro.
- **`--test`** : `Machin prepare --test` déroule les questions sans rien changer : ni la base, ni `machincast.toml` ne sont écrits, et la fin de l'assistant dit seulement les banques et les événements qui seraient créés. La page de reprise est proposée même sur une installation déjà préparée, et lit le fichier choisi sans restaurer la sauvegarde. `--test` ne va pas avec `--reset`, qui change la base.
- **Scénarios** : « Sauter l'installation » (qui n'écrit rien), « Configuration minimale », « Radio avec fil musical », « Webradio », « Sonorisation d'un espace » et « Syndication de radio ou modulation d'émetteur ».
- **Après l'installation** : `./install.sh` lance `Machin prepare --if-new` dans la foulée de l'installation, quand un affichage graphique est disponible et hors simulation ; `--if-new` ne montre rien si l'installation a déjà été préparée (base qui contient des banques, événements, séquences ou sonores), si bien qu'une réinstallation ne le relance pas. Il annonce aussi `Machin prepare` (« Premiers pas ») dans sa conclusion, pour le lancer à la main.
- **Sans affichage graphique**, elle s'arrête avec le code 1.
- Les scénarios se décrivent dans `src/machincast/prepare/scenarios.py`, que l'on édite à la main.

## Bannière : Machin banner

`Machin banner` ([#517](https://github.com/dascritch/machincast/issues/517)) affiche le logo de MachinCast, son losange en orange. À sa droite : le numéro de version, puis, d'après [`Machin status summary`](#état-de-la-station--machin-status), la radio et le serveur (`Radio FMR · service`), `Machin player : en marche` ou `Machin player : arrêté` et, quand il diffuse, `En cours : …` et `Suivant : …`. Sans le venv de MachinCast, seule la version est à droite, et l'état du service de diffusion, s'il est installé, s'écrit sous le logo. Il ne prend aucun argument (code 2 sinon) et rend le code 0.

`./install.sh` commence par elle. **Avec le service de diffusion** (`./install.sh --service`), `/etc/profile.d/machincast.sh` la lance à chaque nouveau shell interactif, sur un terminal, pour tous les comptes du poste ; `./install.sh --remove-service` le retire ([Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion)). Les couleurs ne viennent que sur un terminal, jamais avec la variable `NO_COLOR`.

Ce même script commence aussi l'invite de bash par l'état de `Machin player` ([#707](https://github.com/dascritch/machincast/issues/707)) : `[ON AIR] ` quand il joue, `[stopped] ` quand il est arrêté, en blanc brillant gras sur fond rouge, crochets compris, pour ne pas se tromper de poste ou de commande. Il se relit à chaque invite, sans changer le reste de l'invite ; sans le service installé, rien n'est ajouté. Avec `NO_COLOR`, l'indicateur n'a pas de couleur.

## Suivre le journal : Machin logs

Chaque programme écrit aussi ses messages dans son fichier de `/var/log/machincast/`, `Machin_player.log`, `Machin_indexer.log`, `Machin_interface.log`…, chaque ligne précédée de son heure et de son niveau, `INFO`, `WARNING` ou `ERROR` ([#381](https://github.com/dascritch/machincast/issues/381)). Les messages des plugins qu'il charge y vont aussi ([#1076](https://github.com/dascritch/machincast/issues/1076)). Une erreur imprévue, comme une page de l'intranet qui répond 500, garde son traceback sous sa ligne, sur la sortie d'erreur comme dans ce fichier, et donc dans `journalctl` pour un service ([#574](https://github.com/dascritch/machincast/issues/574)). `install.sh` crée ce répertoire, au groupe `machincast`, que partagent le compte du service de diffusion et le vôtre : chacun lit ce que l'autre y écrit. `logrotate` fait tourner ces fichiers chaque semaine.

`Machin logs` suit en direct le journal du service de diffusion, `machincast.service`, et celui de ses envois, `machincast-cast.service`. Les options qui suivent sont transmises à `journalctl`, par exemple :

```bash
Machin logs --since "1 hour ago" --priority=warning
```

Lire ce journal demande d'appartenir au groupe `systemd-journal`, ce que fait `install.sh`, effectif après le redémarrage du poste. Tant que le service de diffusion n'est pas installé ([#22](https://github.com/dascritch/machincast/issues/22), [Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion)), le journal est vide : `Machin player`, lancé à la main, écrit dans son terminal. `Ctrl-C` arrête le suivi.

**Chercher une panne** ([#1000](https://github.com/dascritch/machincast/issues/1000)) : la variable d'environnement `MACHINCAST_LOG_LEVEL=DEBUG` ajoute les détails, de niveau `DEBUG`, comme chaque plugin chargé et sa version. Elle vaut pour le programme lancé, et pour ceux qu'il lance, comme l'indexeur de `Machin player` :

```bash
MACHINCAST_LOG_LEVEL=DEBUG Machin indexer
```

Pour le service de diffusion, `sudo systemctl edit machincast` ouvre un fichier où écrire ces deux lignes, et où les retirer ensuite ; elles valent au prochain démarrage de la diffusion.

```ini
[Service]
Environment=MACHINCAST_LOG_LEVEL=DEBUG
```

## Messages et codes de sortie

Chaque message commence par son heure, en ISO 8601, à la seconde, avec le décalage horaire du poste, par exemple `2026-10-23T07:55:19+02:00 à l'antenne : Frédéric Galliano – Multiples Un (Fil musical)` ([#253](https://github.com/dascritch/machincast/issues/253)). Le journal du service (`Machin logs`) ajoute sa propre heure devant. Les informations, comme le bilan d'une indexation, vont sur la sortie standard ; les anomalies et les erreurs, sur la sortie d'erreur. Un script peut ainsi garder les unes et les autres séparément.

| Code | Signification |
| --- | --- |
| 0 | Le programme est allé au bout. Pour l'indexation, même si des sonores ont changé d'état : ce sont des anomalies, pas des erreurs. |
| 1 | Base de données injoignable ou perdue (pour `Machin interface`, au lancement), décodeur GStreamer manquant, `Machin indexer --window` sans affichage graphique, sortie audio indisponible, autre `Machin player` déjà en diffusion, maintenance de la base inachevée ou avec un rôle manquant, purge de la base impossible, ou fonction pas encore écrite. |
| 2 | Configuration invalide, ou appel incorrect (option inconnue, `--config` sans fichier, option refusée avec une autre). |
| 3 | `Machin indexer` : une autre indexation du même mode est déjà en cours sur la base ; celle-ci s'arrête aussitôt, sans rien toucher. Pas un échec pour les minuteurs des tâches ([#455](https://github.com/dascritch/machincast/issues/455)). |
| 4 | `Machin webserver` : l'intranet est éteint, `intranet.enabled` n'est pas vrai. |
| 127 | Programme ou `journalctl` introuvable, signalé par `Machin`. |

Les messages d'erreur courants et leur solution sont dans le tableau [En cas de problème](../../../INSTALL.fr.md#en-cas-de-problème) d'`INSTALL.md`.

## Démarrages et fins dans le log

`Machin player`, `Machin indexer`, `Machin maintenance-db` et `Machin purge` notent chacun de leurs lancements dans leur journal et dans le log de la base, que l'interface montre ([#341](https://github.com/dascritch/machincast/issues/341), [#342](https://github.com/dascritch/machincast/issues/342) pour `Machin player`, hors simulation). Une fausse manœuvre ou un plantage s'y retrouve, avec l'heure :

```text
2026-11-04T03:00:02+01:00 démarrage : Machin_indexer 0.9.4, pid 4812 : --full-audit
2026-11-04T03:12:47+01:00 fin : Machin_indexer, pid 4812 : code de sortie 0
```

- **Le démarrage**, nature `démarrage`, au niveau information : le programme, sa version, son numéro de processus (pid) et ses options.
- **La fin**, nature `fin` : le même pid, et le [code de sortie](#messages-et-codes-de-sortie). Elle est au niveau information pour le code 0, en **incident** pour tout autre code, comme le 2 d'une option refusée, et se lit alors dans l'onglet **Incidents** de l'interface.
- **Un plantage probable**, nature `plantage probable`, en incident : au lancement suivant d'un programme, si son démarrage précédent n'a pas noté de fin et que son processus ne tourne plus. Le programme a été tué, arrêté par un signal, ou le poste s'est éteint en cours de route : `Machin_purge, pid 3920, démarré le 03/11/2026 à 12:00, n'a pas noté sa fin`. S'il a laissé un [rapport de crash](#rapports-de-crash), le message se termine par son chemin : `; rapport de crash /var/log/machincast/crash-dump/Machin_purge-2026-11-03T12-00-00-3920.txt`. Un lancement précédent encore en cours n'en est pas un. Le service de diffusion arrêté par `systemctl stop`, ou par le bouton de l'interface, note sa fin ; tué ou privé de courant, il note le plantage probable à son redémarrage.

`Machin indexer --sound N`, que `Machin player` lance avant chaque sonore qu'il va jouer, ne note ni démarrage ni fin. `Machin maintenance-db --keep-open`, lancé depuis l'interface, note sa fin avant que sa fenêtre reste ouverte : la fermer n'est pas un plantage. Une configuration invalide ne dit pas quelle base joindre : seul le journal en parle. Une base injoignable n'empêche pas le programme de tourner : le journal dit que son démarrage n'a pas été noté dans la base.

## Rapports de crash

Quand un programme de MachinCast plante, il laisse un **rapport de crash** dans `/var/log/machincast/crash-dump/`, avec les logs ([#381](https://github.com/dascritch/machincast/issues/381)), ou, sur un poste où ce répertoire n'existe pas, dans `crash-dump/` du répertoire de MachinCast ; s'il ne peut écrire dans aucun, dans `/tmp/machincast/crash-dump/`, vidé au redémarrage du poste ([#342](https://github.com/dascritch/machincast/issues/342)). Le journal le signale : `rapport de crash écrit : /var/log/machincast/crash-dump/Machin_player-2026-11-09T14-03-12-4242.txt`. Le nom donne le programme, l'heure de son démarrage et son numéro de processus, les mêmes que dans le log.

Ce rapport est fait pour les développeurs : **joignez-le au ticket** qui signale le problème. Il contient :

- le programme, sa version, ses options, l'heure de son démarrage et celle du plantage ;
- la pile Python ;
- ce qu'ont répondu PostgreSQL, GStreamer ou le système, s'ils sont en cause, et les versions des outils ;
- pour `Machin indexer`, le fichier qu'il examinait ;
- pour `Machin interface`, les cartes son de l'antenne et de la pré-écoute, la sortie de `wpctl status`, l'onglet affiché et le sonore en pré-écoute ;
- pour `Machin player`, la carte son de l'antenne, la sortie de `wpctl status`, et les sonores précédent, à l'antenne et les 5 suivants annoncés : événement, séquence, banque, artiste et titre, fichier.

Un programme qui s'arrête d'un coup, sur une erreur de GStreamer ou de Qt, ou tué par `kill -9`, ne peut pas écrire tout son rapport : il n'y laisse que la pile de ses fils. `Machin` l'achève aussitôt après ([#413](https://github.com/dascritch/machincast/issues/413)) ; privé de courant, c'est son **lancement suivant** qui l'achève. Sa fin dit alors `Fin : inconnue`, et il donne ce qu'on retrouve encore : les versions, les cartes son du fichier de configuration et la sortie de `wpctl status` pour la diffusion et l'interface, puis les dernières lignes du journal du programme et de son fichier de log, `/var/log/machincast/Machin_player.log` pour la diffusion, qui disent ce qui jouait, le fichier que l'indexation analysait, l'onglet affiché ou le sonore en pré-écoute. Le journal peut manquer : un programme lancé dans un terminal n'y écrit pas, et le compte du service de diffusion n'a pas le droit de le lire ([#1131](https://github.com/dascritch/machincast/issues/1131)). Le fichier de log donne alors les mêmes lignes. Les rapports s'accumulent : effacez-les quand le ticket est traité. Un fichier caché qui finit par `.en-cours` est le rapport d'un programme qui tourne encore ; ne l'effacez pas.


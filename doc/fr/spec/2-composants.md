# 2. Composants

| Composant | Exécutable | Rôle |
| --- | --- | --- |
| Wrapper | `Machin` | Point d'entrée unique en ligne de commande pour tous les binaires, et suivi des logs du service. |
| Binaire lecture | `Machin_player` | Joue les événements, écrit l'airplay et le log. Tourne comme service systemd. |
| Suivi de l'antenne | `Machin_cast` | Suit l'antenne et la raconte aux plugins qui l'envoient ailleurs ([#1120](https://github.com/dascritch/machincast/issues/1120), [§ 14.25](14-plugins/14.25-points-extension-cast.md)). Le stream et les publications vers les partenaires partent d'ici ([#1123](https://github.com/dascritch/machincast/issues/1123), [#1124](https://github.com/dascritch/machincast/issues/1124)). Il signale aussi un blanc entendu à l'antenne ([#1133](https://github.com/dascritch/machincast/issues/1133)). |
| Binaire indexation | `Machin_indexer` | Vérifie les sonores et indexe les répertoires des banques. |
| Interface graphique | `Machin_interface` | Supervision, édition, simulation, pilotage du service. |
| Maintenance de la base | `Machin_maintenance-db` | Sauvegarde, vérifie le schéma et les rôles, et optimise la base de production ([#127](https://github.com/dascritch/machincast/issues/127)). |
| Export et réimportation de la base | `Machin_backup-db`, `Machin_restore-db` | Sauvegarde la base de production ; réimporte une sauvegarde dans une base neuve, vide ([#347](https://github.com/dascritch/machincast/issues/347)). |
| Purge de la base | `Machin_purge` | Efface de la base de production ce qui dépasse la durée de péremption ([#268](https://github.com/dascritch/machincast/issues/268)) ; chaque jour à l'heure de `schedule.daily` avec le service ([#455](https://github.com/dascritch/machincast/issues/455)). |
| Serveur intranet | `Machin_webserver` | Sert l'intranet et son API, une fois allumé : derrière nginx, qui répond seul au réseau, en HTTPS, lancé par son service ; sinon au poste lui-même, en HTTP ([#524](https://github.com/dascritch/machincast/issues/524), [§ 13](13-intranet-et-api.md)). |
| État de la station | `Machin_status` | Dit en une ligne, pour un script, l'état du serveur, le nom de la radio, l'événement actuel et le suivant ([#518](https://github.com/dascritch/machincast/issues/518)). |

Tous les exécutables commencent par `Machin_`.
Les binaires sans interface graphique se lancent par convention via `Machin` (voir [§ 7](7-wrapper.md)) : ce n'est pas une contrainte technique, mais une façon de n'avoir qu'une commande à retenir.

## Communication entre composants

- **Base de données** : PostgreSQL, accédée par socket Unix locale.
- **État du binaire lecture** (en marche, sonore en cours, progression, prochain sonore) : socket Unix exposée par `Machin_player`, lue par l'interface.
	L'interface y envoie aussi ses demandes d'interruption manuelle ([#104](https://github.com/dascritch/machincast/issues/104), [§ 4.9](4-ordonnancement.md#49-interruption-manuelle)).
- **Niveaux du VU-mètre** : port de monitoring de la sortie audio (PulseAudio ou PipeWire).
	Avec la sortie ALSA, qui n'en expose pas, le VU-mètre ne fonctionne pas.
	C'est accepté.
- **Pilotage du service** : systemd, via une règle polkit (voir [§ 10](10-installation.md)).

## Rapports de crash

Le journal d'abord : les messages de chaque binaire vont à sa sortie d'erreur, que systemd recueille pour le service, et aussi, quand `/var/log/machincast` existe et s'écrit, dans `/var/log/machincast/<binaire>.log`, précédés de leur niveau ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.log`, `MACHINCAST_LOG_DIRECTORY` pour les scénarios), créé en 0660 : le groupe `machincast` les lit.
Les binaires écrivent à partir du niveau `INFO` ; la variable d'environnement `MACHINCAST_LOG_LEVEL=DEBUG`, dont héritent les binaires qu'un binaire lance, y ajoute les détails d'une recherche de panne, comme chaque plugin chargé ([#1000](https://github.com/dascritch/machincast/issues/1000), `log.level`).
Tout binaire lancé par `machincast.cli.launch` est surveillé ([#342](https://github.com/dascritch/machincast/issues/342), `machincast.crash.watch`).
Un plantage laisse un fichier horodaté dans `/var/log/machincast/crash-dump/` ([#381](https://github.com/dascritch/machincast/issues/381), `crash.DIRECTORY`), sinon dans `crash-dump/`, à la racine du dépôt du code (`crash.REPOSITORY`), `<binaire>-<démarrage>-<pid>.txt` (`Machin_player-2026-11-09T14-03-12-4242.txt`, démarrage en heure du poste) ; si aucun n'est accessible en écriture, dans `/tmp/machincast/crash-dump/` (`crash.FALLBACK`), vidé au redémarrage du poste, et la variable d'environnement `MACHINCAST_CRASH_DUMP` en désigne un autre, celui des scénarios.
`crash-dump/` n'est pas versionné.

- **Contenu** : le binaire, sa version, son pid, ses options, son démarrage et l'heure du plantage ; la pile Python, causes enchaînées comprises ; les erreurs venues d'ailleurs (`crash.external`) : PostgreSQL (classe, SQLSTATE, sévérité, message, détail, indice, contexte, schéma, table, colonne, contrainte, position), GLib et GStreamer (domaine, code, message), le système (errno, fichier), un programme lancé (commande, code, sortie d'erreur) ; les versions de Python, de MachinCast, du système, de psycopg et de libpq, de PyGObject et de GStreamer, de PySide6 et de Qt, pour celles qui sont chargées.
- **Ce qu'y ajoute chaque binaire** (`crash.note`, `crash.provide`) : `Machin_indexer`, le fichier en cours d'analyse, au parcours des répertoires et à la vérification de chaque sonore ; `Machin_interface`, ses cartes son (antenne et pré-écoute, relues dans le fichier de configuration), la sortie de `wpctl status`, l'onglet affiché et le sonore en pré-écoute ; `Machin_player`, sa carte son d'antenne, la sortie de `wpctl status`, et les sonores précédent, à l'antenne et les 5 suivants annoncés, chacun avec son événement (et celui qui lui prête son nom), sa séquence, sa banque, son artiste et son titre, son fichier (`Broadcast._note_for_crash`, à chaque début de sonore).
	Tout cela reste en mémoire, pour le rapport d'une exception : rien n'est écrit sur le disque avant le plantage ([#413](https://github.com/dascritch/machincast/issues/413)).
- **Trois sortes de plantage** : une exception qui remonte jusqu'à `cli.launch` : le rapport s'écrit aussitôt, et le journal le signale (`rapport de crash écrit : <chemin>`) ; une exception qui n'arrête pas le binaire, celle d'un fil ou celle qu'une fonction appelée par Qt laisse passer, n'est pas un plantage : le journal la montre, sans rapport ; un signal fatal (SIGSEGV, SIGABRT, SIGBUS, SIGFPE, SIGILL), souvent dans GStreamer ou Qt : `faulthandler` écrit la pile de chaque fil dans le rapport en cours, `.<binaire>-<démarrage>-<pid>.en-cours`, ouvert au démarrage avec son seul en-tête, jamais réécrit ; un arrêt sans un mot (`kill -9`, manque de mémoire, coupure de courant) : le rapport en cours reste seul.
	Un lancement qui se termine efface son rapport en cours.
	Ceux des processus qui ne tournent plus s'achèvent (`crash.finish_leftovers`) : par `bin/Machin`, qui n'appelle plus le binaire par `exec`, dès qu'il meurt d'un signal (code 129 à 159 : `python -m machincast.crash <binaire> [--config …]`, avec le Python du binaire), sinon au lancement suivant du même binaire ([#413](https://github.com/dascritch/machincast/issues/413)).
	L'achèvement (`crash.completion`) ajoute l'heure de dernière écriture, les versions, et, pour `Machin_player` et `Machin_interface`, leurs cartes son d'après le fichier de configuration et la sortie de `wpctl status` ; puis, pour tous, les 40 dernières lignes du journal systemd de ce pid (`journalctl _PID=…`), et celles du fichier de log du binaire (`crash.log_end`), seules lisibles par le compte du service ([#1131](https://github.com/dascritch/machincast/issues/1131)).
	Elles tiennent lieu de ce qui n'était qu'en mémoire : la diffusion y note chaque sonore à l'antenne, l'indexation chaque fichier dont elle commence l'analyse (`<chemin> : analyse…`), l'interface l'onglet affiché (`onglet affiché : …`) et chaque pré-écoute (`pré-écoute : …`).
	Un lancement dans un terminal n'écrit pas dans le journal : il ne reste alors que celles du fichier de log, s'il existe.
	Le module `signal` ne sert pas : il ne s'exécute qu'entre deux instructions Python.
- **Lien avec le log** : le pid et l'heure de démarrage sont ceux de la ligne `start` ; le plantage probable du lancement précédent donne le chemin de son rapport (`runs.CRASH_WITH_REPORT`, `crash.report_of`, à 5 minutes près).

## Langue des messages

Chaque composant parle la langue de la session qui le lance ([#360](https://github.com/dascritch/machincast/issues/360)) : celle de `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` puis `LANG`, la première renseignée, comme gettext.
MachinCast parle anglais et français ; une autre langue, ou `C`, donne l'anglais.
La langue vaut pour les messages du journal, l'aide des binaires et du wrapper, `install.sh`, les écrans de l'interface et les textes de Qt, les documents qu'ils produisent (document d'audit, exports, page publique, simulation).
Le service de diffusion prend celle du système, que montre `localectl status`.

Ne dépendent pas de la langue : la base, dont le log ([§ 3.1](3-base-de-donnees.md#log)) garde ses textes en anglais, traduits à l'affichage ; la configuration ; la socket d'état ; les CSV de l'airplay et de la simulation, aux en-têtes fixes ; les unités systemd et la règle polkit, en anglais.

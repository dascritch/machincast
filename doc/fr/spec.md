# MachinCast — Spécification fonctionnelle

Version révisée du 14 octobre 2026, issue de la revue de la spécification initiale.

MachinCast est un système automatisé de diffusion sonore pour radio.
Il fournit un fil antenne diffusable en dehors des émissions en direct, à partir de banques de sonores et d'événements horaires.
Il fonctionne sous Linux (Ubuntu LTS).

## Sommaire

1. [Vocabulaire](#1-vocabulaire)
2. [Composants](#2-composants)
3. [Base de données](#3-base-de-données)
4. [Règles d'ordonnancement](#4-règles-dordonnancement)
5. [Binaire lecture](#5-binaire-lecture)
6. [Binaire indexation](#6-binaire-indexation)
7. [Wrapper Machin](#7-wrapper-machin)
8. [Interface graphique](#8-interface-graphique)
9. [Configuration](#9-configuration)
10. [Installation et déploiement](#10-installation-et-déploiement)
11. [Développements ultérieurs](#11-développements-ultérieurs)
12. [Points à confirmer](#12-points-à-confirmer)
13. [Intranet et API](#13-intranet-et-api)
14. [Plugins](#14-plugins)

---

## 1. Vocabulaire

| Terme | Sens |
| --- | --- |
| **Sonore** | Un fichier audio ou un stream. Unité de base de la diffusion. |
| **Banque** | Un ensemble ordonné de sonores, alimenté par un ou plusieurs répertoires indexés et/ou à la main. Quand une banque est jouée, un seul de ses sonores est tiré. |
| **Événement** | Une plage horaire, éventuellement récurrente, avec une priorité et une liste de lecture de banques, de sonores et/ou de séquences. |
| **Séquence** | Une suite ordonnée de sonores et/ou de banques, réutilisable dans un ou plusieurs événements, par exemple un passage publicitaire ([#99](https://github.com/dascritch/machincast/issues/99)). Elle se joue en entier, dans l'ordre, comme un seul sonore. |
| **Fil musical** | Priorité la plus basse. Le fil musical tourne quand aucun événement de priorité supérieure n'est actif. |
| **Airplay** | L'historique de ce qui a effectivement été diffusé. |
| **Playlist** | Uniquement la liste générée à la volée par le binaire lecture et exportée en .pls, .csv ou .html. **La playlist n'existe pas en base.** Dans les écrans et les menus, on parle de « banque », jamais de « playlist ». |
| **Feed** | Une URL de stream enregistrée pour être réutilisée par plusieurs sonores. Appelé « marque-page de stream » jusqu'à [#252](https://github.com/dascritch/machincast/issues/252) (table `marques_pages_streams`). |
| **Silence** | Un passage d'un fichier sous le seuil de silence, à son début ou à sa fin : l'audit complet le mesure, la diffusion peut le retirer, et les fondus se placent autour ([#146](https://github.com/dascritch/machincast/issues/146)). Appelé « blanc » jusqu'à [#291](https://github.com/dascritch/machincast/issues/291) (section `[blancs]`, colonne `detection_blancs`). |
| **Blanc** | L'absence de tout son à l'antenne : rien à diffuser (alerte `blanc`, état `blanc` de la socket), un sonore qui ne donne plus de son pendant qu'il joue (incident `blanc dans un sonore`, section `[dead_air]`, [#122](https://github.com/dascritch/machincast/issues/122)), ou le voyant « Blanc » allumé par un son trop faible trop longtemps. Appelé « silence » jusqu'à [#291](https://github.com/dascritch/machincast/issues/291). |

## 2. Composants

| Composant | Exécutable | Rôle |
| --- | --- | --- |
| Wrapper | `Machin` | Point d'entrée unique en ligne de commande pour tous les binaires, et suivi des logs du service. |
| Binaire lecture | `Machin_player` | Joue les événements, écrit l'airplay et le log. Tourne comme service systemd. |
| Binaire indexation | `Machin_indexer` | Vérifie les sonores et indexe les répertoires des banques. |
| Interface graphique | `Machin_interface` | Supervision, édition, simulation, pilotage du service. |
| Maintenance de la base | `Machin_maintenance-db` | Sauvegarde, vérifie le schéma et les rôles, et optimise la base de production ([#127](https://github.com/dascritch/machincast/issues/127)). |
| Export et réimportation de la base | `Machin_backup-db`, `Machin_restore-db` | Sauvegarde la base de production ; réimporte une sauvegarde dans une base neuve, vide ([#347](https://github.com/dascritch/machincast/issues/347)). |
| Purge de la base | `Machin_purge` | Efface de la base de production ce qui dépasse la durée de péremption ([#268](https://github.com/dascritch/machincast/issues/268)) ; chaque jour à l'heure de `schedule.daily` avec le service ([#455](https://github.com/dascritch/machincast/issues/455)). |
| Serveur intranet | `Machin_webserver` | Sert l'intranet et son API, en HTTPS seulement, une fois allumé ([#524](https://github.com/dascritch/machincast/issues/524), [§ 13](#13-intranet-et-api)). |
| État de la station | `Machin_status` | Dit en une ligne, pour un script, l'état du serveur, le nom de la radio, l'événement actuel et le suivant ([#518](https://github.com/dascritch/machincast/issues/518)). |

Tous les exécutables commencent par `Machin_`.
Les binaires sans interface graphique se lancent par convention via `Machin` (voir [§ 7](#7-wrapper-machin)) : ce n'est pas une contrainte technique, mais une façon de n'avoir qu'une commande à retenir.

### Communication entre composants

- **Base de données** : PostgreSQL, accédée par socket Unix locale.
- **État du binaire lecture** (en marche, sonore en cours, progression, prochain sonore) : socket Unix exposée par `Machin_player`, lue par l'interface.
	L'interface y envoie aussi ses demandes d'interruption manuelle ([#104](https://github.com/dascritch/machincast/issues/104), [§ 4.9](#49-interruption-manuelle)).
- **Niveaux du VU-mètre** : port de monitoring de la sortie audio (PulseAudio ou PipeWire).
	Avec la sortie ALSA, qui n'en expose pas, le VU-mètre ne fonctionne pas.
	C'est accepté.
- **Pilotage du service** : systemd, via une règle polkit (voir [§ 10](#10-installation-et-déploiement)).

### Rapports de crash

Le journal d'abord : les messages de chaque binaire vont à sa sortie d'erreur, que systemd recueille pour le service, et aussi, quand `/var/log/machincast` existe et s'écrit, dans `/var/log/machincast/<binaire>.log`, précédés de leur niveau ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.log`, `MACHINCAST_LOG_DIRECTORY` pour les scénarios), créé en 0660 : le groupe `machincast` les lit.
Tout binaire lancé par `machincast.cli.launch` est surveillé ([#342](https://github.com/dascritch/machincast/issues/342), `machincast.crash.watch`).
Un plantage laisse un fichier horodaté dans `/var/log/machincast/crash-dump/` ([#381](https://github.com/dascritch/machincast/issues/381), `crash.DIRECTORY`), sinon dans `crash-dump/`, à la racine du dépôt du code (`crash.REPOSITORY`), `<binaire>-<démarrage>-<pid>.txt` (`Machin_player-2026-11-09T14-03-12-4242.txt`, démarrage en heure du poste) ; si aucun n'est accessible en écriture, dans `/tmp/machincast/crash-dump/` (`crash.FALLBACK`), vidé au redémarrage du poste, et la variable d'environnement `MACHINCAST_CRASH_DUMP` en désigne un autre, celui des scénarios.
`crash-dump/` n'est pas versionné.

- **Contenu** : le binaire, sa version, son pid, ses options, son démarrage et l'heure du plantage ; la pile Python, causes enchaînées comprises ; les erreurs venues d'ailleurs (`crash.external`) : PostgreSQL (classe, SQLSTATE, sévérité, message, détail, indice, contexte, schéma, table, colonne, contrainte, position), GLib et GStreamer (domaine, code, message), le système (errno, fichier), un programme lancé (commande, code, sortie d'erreur) ; les versions de Python, de MachinCast, du système, de psycopg et de libpq, de PyGObject et de GStreamer, de PySide6 et de Qt, pour celles qui sont chargées.
- **Ce qu'y ajoute chaque binaire** (`crash.note`, `crash.provide`) : `Machin_indexer`, le fichier en cours d'analyse, au parcours des répertoires et à la vérification de chaque sonore ; `Machin_interface`, ses cartes son (antenne et pré-écoute, relues dans le fichier de configuration), la sortie de `wpctl status`, l'onglet affiché et le sonore en pré-écoute ; `Machin_player`, sa carte son d'antenne, la sortie de `wpctl status`, et les sonores précédent, à l'antenne et les 5 suivants annoncés, chacun avec son événement (et celui qui lui prête son nom), sa séquence, sa banque, son artiste et son titre, son fichier (`Broadcast._note_for_crash`, à chaque début de sonore).
	Tout cela reste en mémoire, pour le rapport d'une exception : rien n'est écrit sur le disque avant le plantage ([#413](https://github.com/dascritch/machincast/issues/413)).
- **Trois sortes de plantage** : une exception qui remonte jusqu'à `cli.launch` : le rapport s'écrit aussitôt, et le journal le signale (`rapport de crash écrit : <chemin>`) ; une exception qui n'arrête pas le binaire, celle d'un fil ou celle qu'une fonction appelée par Qt laisse passer, n'est pas un plantage : le journal la montre, sans rapport ; un signal fatal (SIGSEGV, SIGABRT, SIGBUS, SIGFPE, SIGILL), souvent dans GStreamer ou Qt : `faulthandler` écrit la pile de chaque fil dans le rapport en cours, `.<binaire>-<démarrage>-<pid>.en-cours`, ouvert au démarrage avec son seul en-tête, jamais réécrit ; un arrêt sans un mot (`kill -9`, manque de mémoire, coupure de courant) : le rapport en cours reste seul.
	Un lancement qui se termine efface son rapport en cours.
	Ceux des processus qui ne tournent plus s'achèvent (`crash.finish_leftovers`) : par `bin/Machin`, qui n'appelle plus le binaire par `exec`, dès qu'il meurt d'un signal (code 129 à 159 : `python -m machincast.crash <binaire> [--config …]`, avec le Python du binaire), sinon au lancement suivant du même binaire ([#413](https://github.com/dascritch/machincast/issues/413)).
	L'achèvement (`crash.completion`) ajoute l'heure de dernière écriture, les versions, et, pour `Machin_player` et `Machin_interface`, leurs cartes son d'après le fichier de configuration et la sortie de `wpctl status` ; puis, pour tous, les 40 dernières lignes du journal systemd de ce pid (`journalctl _PID=…`), qui tiennent lieu de ce qui n'était qu'en mémoire : la diffusion y note chaque sonore à l'antenne, l'indexation chaque fichier dont elle commence l'analyse (`<chemin> : analyse…`), l'interface l'onglet affiché (`onglet affiché : …`) et chaque pré-écoute (`pré-écoute : …`).
	Un lancement dans un terminal n'écrit pas dans le journal : ces lignes manquent alors.
	Le module `signal` ne sert pas : il ne s'exécute qu'entre deux instructions Python.
- **Lien avec le log** : le pid et l'heure de démarrage sont ceux de la ligne `start` ; le plantage probable du lancement précédent donne le chemin de son rapport (`runs.CRASH_WITH_REPORT`, `crash.report_of`, à 5 minutes près).

### Langue des messages

Chaque composant parle la langue de la session qui le lance ([#360](https://github.com/dascritch/machincast/issues/360)) : celle de `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` puis `LANG`, la première renseignée, comme gettext.
MachinCast parle anglais et français ; une autre langue, ou `C`, donne l'anglais.
La langue vaut pour les messages du journal, l'aide des binaires et du wrapper, `install.sh`, les écrans de l'interface et les textes de Qt, les documents qu'ils produisent (document d'audit, exports, page publique, simulation).
Le service de diffusion prend celle du système, que montre `localectl status`.

Ne dépendent pas de la langue : la base, dont le log ([§ 3.1](#log)) garde ses textes en anglais, traduits à l'affichage ; la configuration ; la socket d'état ; les CSV de l'airplay et de la simulation, aux en-têtes fixes ; les unités systemd et la règle polkit, en anglais.

## 3. Base de données

Deux bases à la structure strictement identique : la base de production et la base de test, utilisée notamment pour le TDD.
Le schéma est géré par migrations **yoyo-migrations**, appliquées aux deux bases.

### 3.1 Tables

#### `sounds`

| Champ | Description |
| --- | --- |
| `id` | Identifiant. |
| `type` | `file` ou `stream`. |
| `location` | Chemin du fichier. Clé unique pour les fichiers qui ne sont pas supprimés. Vide pour un stream. |
| `deleted_at` | Demande de suppression depuis l'interface ; vide pour un sonore en service ([#267](https://github.com/dascritch/machincast/issues/267), [§ 8.9](#89-suppression)). Même colonne pour `banks`, `sequences` et `events`, dont le nom interne n'est unique que parmi ceux qui ne sont pas supprimés. |
| `missing_at` | Disparition du fichier, constatée par l'indexation (état `missing`) ; vide quand il n'a pas disparu ([#267](https://github.com/dascritch/machincast/issues/267)). |
| `stream_url` | URL directe d'un stream à usage unique (par exemple avec un SESSIONID dans l'URL). |
| `feed_id` | Référence à un feed de stream. |
| `fallback_event_id` | Stream seulement : événement de priorité `fallback` qui joue à la place du stream quand son flux tombe. Vide = l'événement de priorité inférieure (fil musical). Voir [§ 4.7](#47-streams). |
| `artist`, `title` | Métadonnées publiques, pré-remplies depuis les tags à l'indexation. Ce sont des colonnes, car elles servent au masquage, à la recherche et à l'airplay. |
| `music_metadata` | Objet JSON des métadonnées non critiques, pré-remplies depuis les tags ([#8](https://github.com/dascritch/machincast/issues/8)) : `year`, `album`, `album_artist`, `genre`, `composer`, `label`, `track`. Extensible sans migration : les autres clés ne sont jamais touchées par l'indexeur. |
| `crossfade_start`, `crossfade_end` | Temps de crossfade en début et en fin de sonore. Facultatifs ([#145](https://github.com/dascritch/machincast/issues/145)) : `NULL` n'est pas paramétré, et 0 seconde est un crossfade paramétré. |
| `max_plays` | Nombre maximum de lectures sur la totalité de l'historique. Vide = illimité. |
| `detected_start`, `detected_end` | Silences au début et à la fin du fichier, mesurés par l'audit complet au seuil `silences.threshold` ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](#61-vérification-des-sonores-existants-hors-streams)) ; la fin détectée se compte depuis la fin du fichier. Positifs ou nuls ; `NULL` = aucun silence détecté de ce côté. Le fichier n'est jamais modifié. |
| `silence_detection` | Le sonore est joué sans ses silences détectés, même placé directement dans un événement ou une séquence, ou fourni par une banque qui ne les retire pas ([§ 5.1](#51-lecture-audio)). Faux par défaut. |
| `state` | État du sonore ([#66](https://github.com/dascritch/machincast/issues/66), [#69](https://github.com/dascritch/machincast/issues/69)) : `preview`, `active`, `disabled`, `expired`, `corrupt`, `unsupported` ([#121](https://github.com/dascritch/machincast/issues/121)) ou `missing` (voir ci-dessous). Seul un sonore `active` peut être joué. |
| `mime_type` | Type MIME du fichier, lu par libmagic au dernier examen de l'indexeur ([#121](https://github.com/dascritch/machincast/issues/121)) ; NULL avant, et pour un stream. |
| `hide_metadata` | Masquage de l'artiste et du titre au niveau du sonore. Vide = hérite du niveau inférieur. |
| `properties` → `loudness` | La mesure du niveau du fichier par l'audit complet ([#642](https://github.com/dascritch/machincast/issues/642), [§ 6.1](#61-vérification-des-sonores-existants-hors-streams)) : `integrated`, la sonie intégrée EBU R128 en LUFS, et `peak`, la crête absolue en dBFS, au dixième près ; `null` sans mesure possible. S'y ajoutent, pour le seuil de crête des crossfades ([#823](https://github.com/dascritch/machincast/issues/823)), `start_peaks`, la crête de chacune des dix secondes qui suivent le silence du début, dans l'ordre, avec `start_from`, les secondes de ce silence, et `end_peaks`, celle des dix secondes qui précèdent le silence de la fin, de la dernière à la première, avec `end_from` ; moins de dix pour un sonore plus court. On ne cherche pas de pic plus loin : aucun fade n'est aussi long en radio. |
| `properties` → `applied_gain` | Le gain appliqué au sonore, en dB, que range le plugin de normalisation du niveau ([#823](https://github.com/dascritch/machincast/issues/823), `machincast.shared.crossfade_peak`) : la crête jouée est la crête mesurée plus ce gain, comparée au seuil de crête des crossfades. Absent sans plugin, ou sans gain. |
| `duration` | Calculée par l'indexeur. Vide pour un stream. |
| `broadcast_start`, `broadcast_end` | Période de diffusion facultative (annonces limitées dans le temps). |
| `file_modified_at`, `file_size` | Date de modification et taille du fichier au dernier passage de l'indexeur, pour détecter un changement de contenu. |
| `checked_at` | Date de la dernière vérification complète du fichier par l'indexeur, type lu puis décodage, en indexation rapide comme en audit complet ([#125](https://github.com/dascritch/machincast/issues/125)) ; NULL avant. Un fichier introuvable la garde. |
| `audited_at`, `audit_threshold` | Date du dernier audit complet du fichier, et seuil de silence, en dB, auquel il a eu lieu ([#206](https://github.com/dascritch/machincast/issues/206)) : tous deux `NULL` tant qu'il n'a jamais été audité, jamais l'un sans l'autre ; le seuil de -100 compris à 0 exclu. Posés par tout audit complet d'un fichier trouvé, quel que soit son verdict ; jamais par l'indexation rapide. |
| `audit_requested` | La prochaine indexation, même rapide, fait l'audit complet du sonore, silences compris, puis efface la marque ; posée depuis l'interface ([#114](https://github.com/dascritch/machincast/issues/114)). Faux par défaut. Un fichier introuvable garde la sienne. |
| `edited_fields` | Liste des champs saisis à la main dans l'interface : nom de colonne (`artist`, `title`, `duration`…), ou `music_metadata.<clé>` pour une clé des métadonnées musicales (`music_metadata.year`). L'indexeur ne les modifie plus jamais. |
| `indexed_at` | Date de la première indexation. |
| `modified_at` | Horodatage de la dernière modification en base. |

États d'un sonore ([#66](https://github.com/dascritch/machincast/issues/66)) :

| État | Affiché | Posé par | Sens | Retour à `active` |
| --- | --- | --- | --- | --- |
| `preview` | aperçu | indexeur, interface | nouveau fichier, enregistré sans être décodé ([#69](https://github.com/dascritch/machincast/issues/69)) ; pas jouable | par l'indexeur, au premier décodage d'un fichier sain |
| `active` | actif | interface, indexeur | jouable, sous réserve de sa période de diffusion et de son maximum de lectures | — |
| `disabled` | désactivé | interface | choix humain | par l'interface seulement |
| `expired` | expiré | binaire lecture | maximum de lectures atteint ou fin de la période de diffusion ([§ 4.5](#45-sonore-jouable)) | par l'interface seulement |
| `corrupt` | erroné | indexeur | fichier illisible ou endommagé | automatique, par l'indexeur, quand le fichier redevient sain |
| `missing` | introuvable | indexeur | fichier introuvable (supprimé ou déplacé) | automatique, par l'indexeur, quand le fichier revient sain ([#563](https://github.com/dascritch/machincast/issues/563)) ; un fichier déplacé est réindexé comme nouveau sonore |

**Le fichier d'un sonore n'est jamais supprimé, renommé, déplacé, remplacé ni écrit par MachinCast** ([#96](https://github.com/dascritch/machincast/issues/96)), quels que soient les changements de son entrée : état, emplacement, tags, ou suppression de la ligne.
L'état `missing` constate qu'un fichier a disparu, il ne le fait pas disparaître.
Aucune sortie (CSV, .pls, HTML, socket d'état, fichiers de simulation) ne peut être placée sur un chemin à l'extension d'un fichier sonore.

L'indexeur ne change l'état que d'un sonore `preview`, `active`, `corrupt`, `unsupported` ou `missing`.
Un fichier ajouté à la main depuis l'interface commence aussi à l'état `preview` ; un stream, jamais vérifié, commence à l'état `active`.
Un sonore `disabled` ou `expired` garde son état, même si son fichier est défectueux ; l'anomalie est quand même signalée.
Les sonores d'un répertoire de banque absent, comme un disque ou un partage pas encore monté, ne sont pas vérifiés : ils gardent leur état, et le journal le dit une fois par répertoire ([#563](https://github.com/dascritch/machincast/issues/563)).

Contraintes :

- `type = fichier` ⇒ `location` renseigné, `stream_url` et `feed_id` vides.
- `type = stream` ⇒ exactement un de `stream_url` ou `feed_id` renseigné.
- `fallback_event_id` ⇒ `type = stream`, et l'événement désigné est de priorité `fallback` (déclencheur en base, qui empêche aussi de changer la priorité d'un événement de secours désigné).
	Supprimer l'événement vide le champ.

Pas de champ format ni fréquence d'échantillonnage : l'échantillonnage peut varier dans un fichier lossy et n'a pas d'utilité en lossless.

#### `feeds`

| Champ | Description |
| --- | --- |
| `id`, `name`, `url` | Une URL de stream réutilisable, souvent fonctionnelle par intermittence. Un feed d'entrée audio ([#623](https://github.com/dascritch/machincast/issues/623)) a pour adresse `input:` suivi du périphérique d'une entrée de `audio.inputs` (`audio.INPUT_ADDRESS`), sans colonne ni migration de plus ; seuls les Paramètres du service donnent une telle adresse, que la fiche d'un feed refuse, et sa mémoire tampon ne sert pas. |
| `buffer_duration` | Mémoire tampon de ses streams, de 2 à 10 secondes, 2 par défaut ([#351](https://github.com/dascritch/machincast/issues/351), `feeds_buffer_duration`) : le stream attend qu'elle soit pleine pour jouer ([§ 4.7](#47-streams)). |
| `properties` → `authentication` | L'authentification de son flux ([#804](https://github.com/dascritch/machincast/issues/804), `machincast.shared.feed_access`) : `kind` (`basic`, un compte et son mot de passe, HTTP Basic ou Digest ; `header`, un en-tête HTTP à jeton), `user` ou `header`, et `secret`, le mot de passe ou la valeur de l'en-tête, chiffré par pgcrypto (`pgp_sym_encrypt`, AES-256) avec la clé `parameters.key` de `machincast.toml`, puis mis en texte ASCII (`armor`) ; la clé n'est jamais en base. Sans elle, aucune authentification. |
| `properties` → `fallback_urls` | Les adresses de secours de son flux, dans l'ordre ([#805](https://github.com/dascritch/machincast/issues/805), `machincast.shared.feed_access`) : une liste de textes, sans les vides. |

#### `banks`

| Champ | Description |
| --- | --- |
| `id`, `internal_name` | Identification. |
| `public_name` | Affiché à la place de l'artiste et du titre masqués, après ceux de l'événement et de la séquence ([§ 4.8](#48-métadonnées-publiques-et-masquage), [#99](https://github.com/dascritch/machincast/issues/99)). Vide = aucun. |
| `mode` | `sequential`, `sequential_ascending`, `random`, `filename_ascending` ou `filename_descending` ([#454](https://github.com/dascritch/machincast/issues/454), migration `0003.bank-filename-modes` ; [#535](https://github.com/dascritch/machincast/issues/535), migration `0004.bank-table-ascending`). |
| `hide_metadata` | Masquage au niveau de la banque. Vide = hérite. |
| `no_repeat` | La banque ne peut pas passer deux fois de suite, même d'un événement à l'autre (voir [§ 4.4](#44-choix-dun-sonore-dans-une-banque), [#63](https://github.com/dascritch/machincast/issues/63)). Faux par défaut. |
| `crossfade_start_rule`, `crossfade_start`, `crossfade_end_rule`, `crossfade_end` | Crossfades des sonores joués via la banque, chaque côté avec sa règle (type `crossfade_rule`) : `sonore` garde celui du sonore (par défaut), `default` donne celui de la banque au sonore qui n'en a pas (0 seconde), `forced` le donne à tout sonore ([#143](https://github.com/dascritch/machincast/issues/143)). |
| `properties` → `automatically_created_for` | Le nom canonique, en anglais, de la banque que Machin prepare a créée (`Station identifier`, `Music heavy rotation`…), pour qu'il ne la propose plus, même renommée ou créée dans une autre langue ([#825](https://github.com/dascritch/machincast/issues/825), `machincast.prepare`). Absent d'une banque faite à la main. |
| `min_duration`, `max_duration` | Durées minimale et maximale, facultatives (`NULL`), des sonores de la banque : strictement positives, la minimale au plus égale à la maximale. Un sonore qui en sort est signalé par l'interface, dans la fiche de cette banque et parmi les relations du sonore, jamais ailleurs ([#210](https://github.com/dascritch/machincast/issues/210)), et retiré de la banque par l'indexation ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](#62-indexation-des-répertoires-de-banques)) ; la diffusion n'en tient pas compte ([#147](https://github.com/dascritch/machincast/issues/147)). Elles se comparent à la durée complète du fichier, jamais à celle sans ses silences. |
| `silence_detection` | Les sonores joués via la banque le sont sans leurs silences détectés ([#146](https://github.com/dascritch/machincast/issues/146), [§ 5.1](#51-lecture-audio)). Faux par défaut. |
| `modified_at` | Horodatage de la dernière modification. |

#### `bank_directories`

| Champ | Description |
| --- | --- |
| `bank_id`, `directory` | Répertoires indexés d'une banque. Une banque peut en avoir plusieurs (par exemple « Habillages Noël » = répertoires hors saison, hiver et Noël), et un même répertoire peut alimenter plusieurs banques. |
| `scanned_at` | Fin du dernier parcours complet du répertoire par l'indexeur ([#392](https://github.com/dascritch/machincast/issues/392), migration `0002.bank-directories-scanned-at`) ; vide s'il n'a jamais été parcouru. Le statut des indexations compte les répertoires parcourus depuis le dernier démarrage de `Machin_indexer`. |

#### `bank_sounds` (many-to-many)

| Champ | Description |
| --- | --- |
| `bank_id`, `sound_id` | Liaison. Un sonore peut appartenir à plusieurs banques. |
| `position` | Ordre dans la banque, réordonnable par glisser-déposer. Un sonore ajouté par l'indexeur se place en fin de liste. |

Un sonore présent dans plusieurs banques est autorisé.
Il sera signalé ultérieurement comme anomalie non bloquante.

Un sonore situé hors des répertoires d'une banque peut y être ajouté à la main.

#### `events`

| Champ | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. Le nom interne est unique ([#32](https://github.com/dascritch/machincast/issues/32)). |
| `priority` | `fallback` < `background_programming` < `show` < `special` < `breaking` ; `breaking`, l'imprévu ([#402](https://github.com/dascritch/machincast/issues/402)), signale une situation qu'on ne programme pas, comme une alerte de la sécurité civile : il passe avant tout autre événement, a un début, et une seule occurrence (`events_breaking_once` : jamais de jours de récurrence) ; il choisit sa fin de liste comme un spécial. Il ne se choisit pas dans la fiche d'un événement. `fallback` est hors grille ([#16](https://github.com/dascritch/machincast/issues/16)) : un événement de secours ne passe jamais à l'antenne par la grille, seulement à la place d'un stream tombé ([§ 4.7](#47-streams)). |
| `starts_at`, `ends_at` | Date et heure de début et de fin de la première occurrence. Voir les règles ci-dessous. |
| `recurrence_days` | Jours de la semaine où l'événement se répète, nommés de `monday` à `sunday` (plusieurs jours possibles). Vide = pas de récurrence. Tous les jours cochés = quotidien. |
| `hide_metadata` | Masquage au niveau de l'événement. Vide = hérite. |
| `end_of_list` | Ce qui suit la fin de sa liste, avant la fin de son occurrence ([#350](https://github.com/dascritch/machincast/issues/350)) : `replay` (par défaut), la rejouer ; `background_programming`, laisser l'antenne à l'événement en dessous, le fil musical ; `fallback`, passer à son secours de fin de liste. `lend_name` ([#399](https://github.com/dascritch/machincast/issues/399)), prêter son nom à l'événement en dessous, le plus souvent le fil musical : il joue sa liste sous le nom, le nom public et le masquage de l'émission jusqu'à sa fin, dès son début si sa liste est vide. Autre que `replay` seulement pour une émission, un spécial ou un imprévu ([#402](https://github.com/dascritch/machincast/issues/402)) qui a une fin (`events_end_of_list`). |
| `properties` → `end_fallback_event` | Le secours de fin de liste, pour `fallback` ; un événement de priorité `fallback`. Effacé, la fin de liste laisse l'antenne au fil musical. Une colonne `end_fallback_event_id` jusqu'à la migration `0012.properties` ([#607](https://github.com/dascritch/machincast/issues/607)). |
| `properties` → `stream_fallback_event` | Le secours d'un stream de sa liste qui tombe ; un événement de priorité `fallback`, qui l'emporte sur celui du stream ([§ 4.7](#47-streams)). Vide : celui de chaque stream. Une colonne `stream_fallback_event_id` jusqu'à la migration `0012.properties`. |
| `properties` → `automatically_created_for` | Le nom canonique, en anglais, du fil musical que l'interface a créé (`Background programming`), garanti ou suggéré ([#825](https://github.com/dascritch/machincast/issues/825), `machincast.interface.background_programming`). Absent d'un événement fait à la main. |
| `modified_at` | Horodatage de la dernière modification, utilisé pour départager deux événements en conflit. |

Règles sur les dates :

- Seuls les événements de priorité `background_programming` peuvent avoir un `starts_at` vide.
	Un fil musical sans `starts_at` ni `ends_at` est permanent.
- Un événement de priorité `fallback` n'a ni `starts_at`, ni `ends_at`, ni `recurrence_days`.
	Sa liste boucle, comme celle d'un fil musical.
- Les priorités `show` et `special` peuvent avoir une `ends_at` vide.
	Leur liste de lecture ne boucle alors pas : l'événement se termine quand sa liste est épuisée.
- Un événement peut passer minuit.
- Pas de date de fin de récurrence.
	Une session se saute une à une, ou jusqu'à un jour choisi, depuis le calendrier : vacances, jour férié ([#273](https://github.com/dascritch/machincast/issues/273), table `event_skips`).

#### `event_items`

| Champ | Description |
| --- | --- |
| `event_id`, `position` | Liste ordonnée, réordonnable par glisser-déposer. |
| `bank_id`, `sound_id`, `sequence_id` | Exactement un des trois est renseigné. |

Un même élément peut apparaître plusieurs fois dans la liste (par exemple un jingle entre chaque titre).

#### `event_skips`

Sessions sautées d'un événement récurrent ([#273](https://github.com/dascritch/machincast/issues/273)).

| Champ | Description |
| --- | --- |
| `event_id` | L'événement ; ses sauts partent avec lui. |
| `day` | Le jour où commence la session sautée : un événement récurrent n'en commence qu'une par jour, et le saut tient même si l'heure de l'événement change. Une session ne se saute qu'une fois (clé primaire). |

#### `sequences`

Suites de sonores et de banques réutilisables dans les événements ([#99](https://github.com/dascritch/machincast/issues/99)).

| Champ | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. Le nom public s'affiche à la place de l'artiste et du titre masqués, après celui de l'événement ([§ 4.8](#48-métadonnées-publiques-et-masquage)). |
| `hide_metadata` | Masquage au niveau de la séquence. Vide = hérite. |
| `modified_at` | Horodatage de la dernière modification. |

#### `sequence_items`

| Champ | Description |
| --- | --- |
| `sequence_id`, `position` | Liste ordonnée, réordonnable par glisser-déposer, éventuellement vide : une séquence vide s'enregistre, pour être complétée plus tard, et la diffusion la saute ([#138](https://github.com/dascritch/machincast/issues/138)). |
| `bank_id`, `sound_id` | Exactement un des deux est renseigné. Une séquence ne contient jamais une autre séquence, pour écarter tout appel cyclique ; l'imbrication est un [développement ultérieur](#11-développements-ultérieurs). |

Comme dans un événement, un même élément peut apparaître plusieurs fois (par exemple deux appels à la banque de publicités).

#### `airplay`

L'historique de diffusion.
Ses lignes restent, même quand le sonore, la banque ou l'événement est supprimé ; seule la purge ([#268](https://github.com/dascritch/machincast/issues/268), [§ 7](#7-wrapper-machin)) efface les passages finis depuis plus longtemps que la durée de péremption (`database.retention`).

| Champ | Description |
| --- | --- |
| `id`, `play_id` | Une ligne par passage ([#674](https://github.com/dascritch/machincast/issues/674)), `play_id` unique. |
| `started_at` | Heure de début. |
| `ended_at` | Heure de fin ; vide tant que le passage joue. Au plus tôt son début. |
| `sound_id`, `bank_id`, `event_id` | Références facultatives. `bank_id` est indispensable au cycle aléatoire propre à chaque banque. |
| `event_item_id` | Élément de la liste de l'événement qui a fait jouer le passage ([#14](https://github.com/dascritch/machincast/issues/14)) : un même élément peut figurer plusieurs fois dans une liste, seul lui dit où la reprendre. Vide si l'élément est supprimé. |
| `lender_event_id` | L'événement qui prête son nom au passage ([#399](https://github.com/dascritch/machincast/issues/399)) : `event_id` reste l'événement dont la liste l'a fait jouer, qui la reprend où il l'a laissée. Vide sans prêt. Les sorties et l'interface montrent l'événement qui prête son nom à la place du sien. |
| `sequence_id`, `sequence_item_id` | Pour un sonore joué par une séquence : la séquence et son élément, qui dit où la reprendre ([#99](https://github.com/dascritch/machincast/issues/99)). Vides si la séquence ou l'élément est supprimé. |
| `location`, `artist`, `title` | Recopiés au moment du passage, pour garder l'historique après suppression. |
| `played_duration` | À la fin du passage : durée effectivement diffusée ; vide tant qu'il joue. |
| `without_incident` | À la fin du passage : la lecture s'est-elle déroulée sans incident ; vide tant qu'il joue. |

Une ligne et une fin entière, ou pas encore de fin : `ended_at`, `played_duration` et `without_incident` se remplissent ensemble (contrainte `airplay_end_fields`).
Avant la migration `0013.airplay-started-ended`, deux lignes par passage, de début et de fin, distinguées par `line_type` : la migration joint chaque fin à son début, et fait d'une fin sans début, son début purgé, un passage commencé à sa fin moins sa durée jouée ; son annulation rend à chaque passage fini sa ligne de fin.

#### `log`

Journal de toutes les opérations du binaire lecture, normales comme incidents.

| Champ | Description |
| --- | --- |
| `id`, `logged_at` | |
| `level` | `info`, `warning` ou `incident`. |
| `kind` | Nature de l'opération ou de l'incident, en anglais : `dropped stream`, `dead air`… |
| `message` | Détail, en anglais ; ses dates en ISO 8601, ses nombres décimaux avec un point, montrés à la façon de la langue de l'interface. |
| `sound_id`, `bank_id`, `event_id` | Références facultatives, renseignées quand elles sont disponibles. |
| `origin`, `api_user` | Pour une action d'antenne demandée par un client : la socket d'où vient la demande, `interface` ou `intranet` (type `request_origin`), et, de l'intranet, le compte de l'API qui l'a faite, dont le nom reste quand le compte est supprimé ([#549](https://github.com/dascritch/machincast/issues/549), migration `0009.log-request-origin`). |

`kind` et `message` s'écrivent en anglais, quelle que soit la langue du binaire lecture, et se traduisent à l'affichage, dans la langue de l'interface ([#360](https://github.com/dascritch/machincast/issues/360)) : un log écrit par un service anglais se lit en français.
L'indexeur n'écrit pas dans le log : ses incidents ne figurent donc pas dans l'écran des incidents.
La purge efface les lignes plus vieilles que la durée de péremption, et y écrit son bilan (`kind` `purge`, niveau `info`).

#### `api_users`

Les comptes de l'intranet et de l'API ([#537](https://github.com/dascritch/machincast/issues/537)), que gère l'onglet « API » de l'interface ([§ 8.15](#815-onglet-api)).

| Champ | Description |
| --- | --- |
| `id`, `created_at`, `modified_at` | |
| `name` | Unique ; lettres sans accent, chiffres, point, tiret et souligné, pour se taper dans une adresse, `https://nom@adresse` (`CHECK`). |
| `password_hash` | Empreinte scrypt salée du mot de passe, `scrypt$n$r$p$sel$empreinte` (`machincast.shared.passwords`) ; jamais le mot de passe lui-même. |
| `role` | `consult` (l'intranet et l'API en lecture) ou `actions` (de même, et les actions des plugins, [§ 13](#13-intranet-et-api)), type `api_role`. |
| `disabled_at` | Renseigné, le compte est désactivé : il ne se connecte plus. |
| `totp_secret` | La clé de son application d'authentification, en base32, 32 caractères (`CHECK`), réglée par l'onglet « API », lue par l'intranet ; vide sans application ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`). |

#### `api_browsers`

Les navigateurs connus de chaque compte ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`) : un navigateur dont une session est devenue valide ne repasse plus la première connexion du compte.

| Champ | Description |
| --- | --- |
| `id`, `user_id` | Le compte ; ses navigateurs disparaissent avec lui. |
| `token_hash` | Empreinte SHA-256 du cookie `machincast_browser`, unique ; jamais le cookie lui-même. |
| `user_agent` | Le navigateur de la session qui l'a fait connaître. |
| `created_at`, `used_at` | Sa première connexion validée, sa dernière connexion. |

L'intranet en ajoute et note leur dernière connexion ; seule l'interface en oublie, depuis l'onglet « API », et quand le mot de passe d'un compte change ou qu'il est désactivé.

#### `api_sessions`

Les sessions de l'intranet et de l'API ([#539](https://github.com/dascritch/machincast/issues/539), [§ 13.2](#132-connexion-validée-au-pupitre)).

| Champ | Description |
| --- | --- |
| `id`, `user_id` | Le compte ; ses sessions disparaissent avec lui. |
| `token_hash` | Empreinte SHA-256 du jeton du cookie, unique ; jamais le jeton lui-même. |
| `origin` | `intranet` (la mire de connexion) ou `interface` (générée au pupitre, pour l'API), type `api_session_origin`. |
| `state` | `pending` (à valider), `valid` ou `invalid`, type `api_session_state`. |
| `code`, `attempts` | Le code à 6 chiffres à donner au poste distant, tant que la session est à valider, aucun quand l'acceptation au pupitre suffit ([#600](https://github.com/dascritch/machincast/issues/600), migration `0010.api-sessions-without-code`) ; les codes faux saisis. |
| `accepted_at` | L'acceptation de la connexion au pupitre, avant laquelle son code n'est ni montré ni essayé ([#547](https://github.com/dascritch/machincast/issues/547), migration `0008.api-sessions-acceptance`). |
| `desk`, `totp` | Ce que la session à valider attend : l'acceptation au pupitre, avec ou sans code, puis le code de l'application d'authentification ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`). |
| `user_agent`, `source_ip` | Le navigateur et l'adresse du poste distant. |
| `created_at`, `validate_before`, `validated_at`, `expires_at`, `ended_at` | L'ouverture, la limite de validation, la validation, la limite de la session valide, sa fin. |

Une session à valider a sa limite de validation, une session valide sa limite et plus de code (`CHECK`).

#### `parameters`

Les paramètres des plugins ([#123](https://github.com/dascritch/machincast/issues/123), migration `0014.parameters`, `machincast.shared.parameters`) : une ligne par portée, le plugin, et par nom, ce qu'il règle, comme la destination « rds » du plugin « push », portée `push_destination`.

| Champ | Description |
| --- | --- |
| `scope`, `name` | La portée et le nom, la clé de la table, de lettres, de chiffres, de `_` et de `-` (`CHECK`). |
| `public` | Les réglages en clair, un objet JSON (`CHECK`). |
| `secret` | Les secrets, un objet JSON chiffré par pgcrypto (`pgp_sym_encrypt`, AES-256), dont la clé est `parameters.key` de `machincast.toml`, jamais en base ; vide sans secret. |
| `updated_at` | Le dernier enregistrement. |

La migration crée l'extension `pgcrypto`, de confiance : le propriétaire de la base la crée sans droit particulier sur le serveur ; son annulation la laisse.
Un enregistrement remplace les réglages en clair, et ne change que les secrets qu'il donne, un secret vide étant retiré.
À leur démarrage, Machin player et Machin interface relisent les paramètres de `machincast.toml` plus récents que leur ligne en base, comme l'installation ([§ 9](#9-configuration), `machincast.parameters_file.reread`).
Sans clé, les réglages en clair se lisent et s'écrivent, et un secret à écrire est refusé (`MissingSecretKey`) ; une clé qui ne déchiffre pas les secrets en base est refusée (`WrongSecretKey`), sans rien lire ni écrire.

#### Choix de modélisation

Le schéma, les rôles et les droits sont créés par une seule migration, `src/machincast/migrations/0001.initial-schema.sql`, fusion de toutes les migrations écrites avant que le projet serve réellement ([PR #70](https://github.com/dascritch/machincast/pull/70), [PR #90](https://github.com/dascritch/machincast/pull/90), [PR #100](https://github.com/dascritch/machincast/pull/100), puis [#314](https://github.com/dascritch/machincast/issues/314) pour les quatorze suivantes), réécrite avec des noms anglais ([#358](https://github.com/dascritch/machincast/issues/358)).
Une base de l'ancien schéma, aux noms français, n'est plus reconnue ([#384](https://github.com/dascritch/machincast/issues/384)) : elle se recrée.
Les migrations `0002` à `0007` l'ont rejointe, MachinCast étant encore en alpha ([#381](https://github.com/dascritch/machincast/issues/381)) : les démarrages et fins des programmes au log ([#341](https://github.com/dascritch/machincast/issues/341)), la fin de liste et ses secours ([#350](https://github.com/dascritch/machincast/issues/350)), la mémoire tampon des feeds ([#351](https://github.com/dascritch/machincast/issues/351)), le prêt de nom ([#399](https://github.com/dascritch/machincast/issues/399)), le démarrage précédent de la lecture ([#342](https://github.com/dascritch/machincast/issues/342)) et l'imprévu ([#402](https://github.com/dascritch/machincast/issues/402)).

- Durées (`duration`, crossfades, `played_duration`) : type `interval`.
	Dates : `timestamptz`.
- Textes saisis à la main (noms internes et publics, artiste, titre, nature d'une entrée du log) : `varchar(255)`, la même limite que l'interface.
	Chemins, URL et messages détaillés : `text`, sans limite fixée à l'avance.
- Valeurs énumérées : types `ENUM` PostgreSQL (`sound_type`, `bank_mode`, `event_priority`, `weekday`, `log_level`, `sound_state`, `crossfade_rule`).
	Ajouter une valeur se fait par `ALTER TYPE … ADD VALUE` dans une nouvelle migration ; en retirer une demande de recréer le type.
	Leur ordre de déclaration permet les comparaisons : `fallback < background_programming < show < special < breaking`, `monday < … < sunday`.
- `recurrence_days` : tableau de `weekday`.
	La récurrence est calculée en heure locale par le binaire lecture.
- `properties` ([#607](https://github.com/dascritch/machincast/issues/607), migration `0012.properties`) : une colonne `jsonb` de `events`, `banks`, `sounds`, `sequences`, `feeds`, `api_users` et `api_sessions`, toujours un objet, vide par défaut, pour les propriétés propres à un élément, sans étendre le schéma.
	Un plugin range les siennes sous la clé de son nom, jamais ailleurs.
	Les secours d'un événement y sont, `end_fallback_event` et `stream_fallback_event`, des identifiants d'événement : un déclencheur vérifie qu'ils désignent un événement de priorité `fallback`, un autre les efface quand cet événement est supprimé, comme le faisait leur clé étrangère, et un index sur chacun permet de retrouver les événements qui le désignent.
	La fiche d'un événement de l'API garde `end_fallback_event_id` et `stream_fallback_event_id`, et ajoute `properties`.
- `music_metadata` : objet JSON (`jsonb`), jamais un tableau ni une valeur nulle.
- Un événement ne peut pas avoir de fin sans début.
- Positions dans `bank_sounds`, `event_items` et `sequence_items` : uniques par banque, par événement ou par séquence, vérifiées en fin de transaction pour permettre de réordonner.
- Suppressions : un lien de banque, un élément d'événement ou un élément de séquence disparaît avec la banque, le sonore, la séquence ou l'événement qu'il référence, et quand l'interface le marque supprimé ([§ 8.9](#89-suppression)) ; `airplay` et `log` gardent leurs lignes, avec la référence passée à vide.
	Un feed utilisé par un sonore ne peut pas être supprimé.
	La validation préalable des suppressions est faite par l'interface ([§ 8.9](#89-suppression)).
- Pour un stream, la colonne `location` de `airplay` recopie l'URL diffusée.
- `modified_at` est mis à jour par un déclencheur à chaque modification de `sounds`, `banks`, `events` et `sequences`.

### 3.2 Rôles et droits

Un rôle PostgreSQL par binaire : `machincast_player`, `machincast_indexer`, `machincast_interface`, et `machincast_webserver` pour le serveur intranet ([#537](https://github.com/dascritch/machincast/issues/537)), qui lit la programmation, l'airplay et le log pour son API ([#540](https://github.com/dascritch/machincast/issues/540), migration `0007.intranet-reading`).
Des sessions, il ne modifie que les colonnes de la validation, jamais `accepted_at` : seule l'interface accepte une connexion, au pupitre ([#547](https://github.com/dascritch/machincast/issues/547), migration `0008.api-sessions-acceptance`).
Ils sont créés par la migration `0001.initial-schema` ([#4](https://github.com/dascritch/machincast/issues/4)), `machincast_webserver` par `0005.api-users`, et partagés par la base de production et la base de test.

- Ce sont des **rôles de groupe**, sans connexion.
	Un utilisateur système se connecte avec son propre rôle, par authentification **peer** sur la socket Unix.
- L'utilisateur est membre des rôles qu'il peut endosser, **sans en hériter les droits** : connecté, il n'a accès à rien.
	Chaque binaire endosse son rôle par `SET ROLE` dès la connexion (`machincast.database.open_connection`).
	L'indexation lancée depuis l'interface, sous l'utilisateur de bureau, agit donc avec les seuls droits de l'indexation.
- Un administrateur autorise un compte en tant qu'utilisateur `postgres` : `GRANT machincast_player, machincast_indexer, machincast_interface, machincast_webserver TO <compte> WITH INHERIT FALSE, SET TRUE` ; `install.sh` le fait pour le compte qui installe ([#40](https://github.com/dascritch/machincast/issues/40)).
- Le respect des droits est en plus vérifié dans le code source.
- PostgreSQL 16 ou plus récent est requis (options `INHERIT` et `SET` des appartenances).

| Table | Lecture (`Machin_player`) | Indexation (`Machin_indexer`) | Interface (`Machin_interface`) | Intranet |
| --- | --- | --- | --- | --- |
| `sounds` | lire ; modifier la seule colonne `state` | lire, insérer, modifier | lire, insérer, modifier, supprimer | lire |
| `feeds` | lire | — | lire, insérer, modifier, supprimer | lire |
| `banks` | lire | lire | lire, insérer, modifier, supprimer | lire |
| `bank_directories` | — | lire ; modifier `scanned_at` | lire, insérer, modifier, supprimer | lire |
| `bank_sounds` | lire | lire, insérer, supprimer ([#195](https://github.com/dascritch/machincast/issues/195)) | lire, insérer, modifier, supprimer | lire |
| `events` | lire | — | lire, insérer, modifier, supprimer | lire |
| `event_items` | lire | — | lire, insérer, modifier, supprimer | lire |
| `event_skips` | lire | — | lire, insérer, supprimer | lire |
| `sequences` | lire | — | lire, insérer, modifier, supprimer | lire |
| `sequence_items` | lire | — | lire, insérer, modifier, supprimer | lire |
| `airplay` | lire, insérer ; modifier les seules colonnes de la fin, `ended_at`, `played_duration` et `without_incident` ([#674](https://github.com/dascritch/machincast/issues/674)) | — | lire | lire |
| `log` | insérer (sans `RETURNING`) ; retrouver son démarrage précédent par `machincast_previous_start`, sans lire ([#342](https://github.com/dascritch/machincast/issues/342)) | insérer (sans `RETURNING`, [#341](https://github.com/dascritch/machincast/issues/341)) | lire | lire |
| `api_users` | — | — | lire, insérer, modifier, supprimer | lire |
| `api_sessions` | — | — | lire, insérer, modifier | lire, insérer, modifier |
| `api_browsers` | — | — | lire, supprimer | lire, insérer, modifier `used_at` |
| `parameters` | lire ; insérer, modifier, à son démarrage ([#123](https://github.com/dascritch/machincast/issues/123), migration `0015.parameters-player-import`) | — | lire, insérer, modifier, supprimer | — |
| `_yoyo_migration`, les migrations appliquées | lire, pour vérifier qu'un plugin est installé ([#759](https://github.com/dascritch/machincast/issues/759), migration `0016.migrations-read`) | lire | lire | lire |

L'indexation ne supprime aucun sonore : un fichier disparu fait passer son sonore à l'état `missing`.
Elle ne supprime que des lignes de `bank_sounds`, pour retirer d'une banque les sonores hors de ses durées ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](#62-indexation-des-répertoires-de-banques)).
L'indexation note au log ses démarrages et ses fins sans le lire : la fonction `machincast_previous_start(program)`, `SECURITY DEFINER`, exécutable par elle seule parmi les rôles, ne lui rend que l'heure, le pid et la fin du dernier démarrage noté d'un programme ([#341](https://github.com/dascritch/machincast/issues/341), [§ 5.2](#52-écritures)).
Quand l'interface supprime un élément, les références dans `airplay` et `log` passent à vide avec les droits du propriétaire des tables ; l'interface n'a pas besoin de droit d'écriture sur ces deux tables.

## 4. Règles d'ordonnancement

### 4.1 Choix de l'événement actif

1. À tout instant, l'événement actif est celui de plus haute priorité dont la plage couvre l'instant, sauf s'il s'est terminé plus tôt pour cette occurrence (liste épuisée d'un événement sans fin, ou banque « ne pas répéter » sans autre élément jouable, voir [§ 4.4](#44-choix-dun-sonore-dans-une-banque)).
2. Deux événements de même priorité ne doivent pas se chevaucher : l'interface l'interdit à la saisie (`machincast.shared.grid.overlap`, [#32](https://github.com/dascritch/machincast/issues/32)).
	Deux occurrences se chevauchent si elles ont un instant commun ; une occurrence sans fin ne compte que par son début ; un fil musical permanent, un événement de secours et une session sautée ne chevauchent rien.
	Seul compte ce qui chevauche à partir de l'heure de la saisie : la grille déjà diffusée ne bloque rien, et un chevauchement en cours compte à partir de cette heure ([#271](https://github.com/dascritch/machincast/issues/271)).
	Un événement qu'un plugin espace ne chevauche que les jours où il joue : deux émissions d'un même créneau, l'une les semaines paires, l'autre les impaires, ne se chevauchent pas ([#712](https://github.com/dascritch/machincast/issues/712)) ; leurs occurrences se comparent sur un an (`grid.SPACED_OVERLAP_DAYS`), celles des autres sur une semaine.
	À priorité égale, une occurrence sans fin, ou un fil musical permanent, laisse la place à toute occurrence qui a commencé après elle, et reprend ensuite : un fil permanent sert de fond.
	Si deux occurrences bornées se chevauchent quand même, le binaire joue le **dernier modifié en base**.
3. Plusieurs fils musicaux peuvent coexister selon l'heure (nuit, jour), régis par leur récurrence.
	- Un plugin peut faire jouer l'occurrence d'un événement par un autre ([#608](https://github.com/dascritch/machincast/issues/608), `machincast.shared.grid.Substitution`) : chaque lecture de la grille (`read_grid`) demande le point « grid.substitutions ».
	La réponse dit les événements qu'un événement fait jouer, hors grille, dont les propres dates ne jouent plus, et, pour chaque jour, celui qui joue son occurrence : sur son créneau, avec sa priorité, ses sessions sautées et sa suppression, mais sous son propre nom, avec sa liste, sa fin de liste et ses secours, et sa propre clé.
	Un événement supprimé ne fait plus jouer les siens après sa suppression ([#705](https://github.com/dascritch/machincast/issues/705), `Event.released`) : dans le calendrier, qui relit les événements supprimés, ils reprennent leurs propres dates à partir d'elle, sans doublon avant ; un événement en service qui les fait jouer l'emporte.
	Sans choix, l'événement joue lui-même.
	La réponse peut aussi dire, pour chaque jour, la session passée d'un autre événement que rejoue son occurrence, une rediffusion ([#691](https://github.com/dascritch/machincast/issues/691), `Substitution.replaying`, `Replay`) : l'événement, et le jour où cette session a commencé.
	Elle en rejoue la liste, ou, avec `sounds`, les mêmes sonores ([§ 4.3](#43-liste-de-lecture-dun-événement), [#692](https://github.com/dascritch/machincast/issues/692)) ; la grille y ajoute le début et la fin de la session, d'après le créneau de l'événement rejoué.
	Elle est jouée par ce qui l'a jouée : l'émission qu'un créneau en alternance y a fait jouer, ou, pour la session d'une autre rediffusion, celle que cette dernière rejouait, jusqu'à 8 de proche en proche (`REPLAYS_DEPTH`) ; sur le créneau de l'occurrence, comme un choix, et l'occurrence sait quelle session elle rejoue (`Event.replaying`).
	Une occurrence qui revient ne joue que si la session qu'elle rejoue a eu lieu : une session sautée, un jour que l'événement rejoué ne joue pas (espacé, [#661](https://github.com/dascritch/machincast/issues/661)), ou d'après sa suppression, ou un événement qui n'est plus en base, laisse son créneau à ce qui est en dessous (`Event.occurs`, `_holds_session`).
	Une occurrence qui ne revient pas, dont l'événement rejoué n'est plus en base, ou trop loin, se joue elle-même.
	La lecture, le calendrier, l'intranet, l'affichage public et l'état de la diffusion lisent la grille ainsi ; une réponse d'un autre type est consignée, et laissée.
4. Le changement d'heure ne fait l'objet d'aucune règle particulière : la diffusion est toujours en fil musical à cette heure de la nuit.
	Un événement garde son heure murale ([#566](https://github.com/dascritch/machincast/issues/566)).
	Pendant l'heure répétée du passage à l'heure d'hiver, il couvre chacune des deux occurrences de ses heures : une émission de 02:30 à 03:30 joue de 02:30 à 03:00 à l'heure d'été, laisse le fil musical de 02:00 à 02:30 à l'heure d'hiver, puis reprend jusqu'à 03:30 ; le recul de l'heure, lui, n'est pas annoncé comme une coupure.
	Pendant l'heure sautée du passage à l'heure d'été, un début qui n'existe pas prend effet à 03:00, quand l'heure murale le dépasse.
	Le prochain changement de la grille (`next_change`) n'est jamais un instant passé : à 02:10 de la seconde occurrence de l'heure, un début à 02:30 est celui de cette seconde occurrence.
5. Occurrences ([#12](https://github.com/dascritch/machincast/issues/12), `machincast.shared.grid`) : `starts_at` et `ends_at` sont ceux de la première occurrence.
	Sans récurrence, l'événement couvre `[debut, fin[`, ou `[debut, ∞[` sans fin.
	Avec récurrence, il revient chaque jour coché à partir du jour de `starts_at`, à l'heure murale de `starts_at`, jusqu'à l'heure murale de `ends_at` autant de jours plus tard que la première occurrence : un événement peut passer minuit, et c'est le jour de son début qui compte.
	Le poste travaille en heure locale, celle de Paris : le calcul se fait en heure murale, et un événement garde son heure au changement d'heure.
	Une occurrence sans fin couvre l'instant jusqu'à ce que sa liste soit épuisée ; le binaire la déclare alors terminée, et la suivante repart normalement.
6. Sessions sautées ([#273](https://github.com/dascritch/machincast/issues/273)) : une session dont le jour de début est dans `event_skips` n'existe pas pour la grille.
	Elle ne joue pas, ne coupe rien, ne compte pas dans les changements de la grille (`next_change`) ; l'antenne revient à ce qui joue sans elle, le fil musical ou un autre événement, par exemple une émission de remplacement posée sur son créneau.

### 4.2 Transitions

- **Début d'un événement** : il coupe **net** le sonore en cours, quel que soit le sonore.
	Un événement sans rien de jouable à son début (liste vide, ou rien de jouable dedans) ne coupe rien : il se termine aussitôt, et l'événement de priorité inférieure garde l'antenne, sous son nom s'il le prête ([#399](https://github.com/dascritch/machincast/issues/399), [§ 4.3](#43-liste-de-lecture-dun-événement)) ; si c'est celui du sonore en cours, ce sonore continue, et ni la socket d'état ni l'interface n'annoncent de coupure ([#253](https://github.com/dascritch/machincast/issues/253)).
- **Fin d'un événement** : si aucun autre événement ne suit, le dernier sonore est joué jusqu'au bout, puis le suivant est choisi selon les règles du fil musical actif.
	Si un autre événement suit immédiatement, son début coupe net le dernier sonore.
- **Retour au fil musical** : il reprend à l'élément qui suit le dernier joué, d'après la table `airplay` (`event_item_id`), d'une occurrence à l'autre.
- **Séquence** ([#99](https://github.com/dascritch/machincast/issues/99)) : pour les transitions, une séquence est traitée comme un seul sonore.
	À la fin d'un événement sans successeur immédiat, elle est jouée jusqu'au bout, au nom de son événement.
	Un événement qui commence coupe net le sonore en cours de la séquence, et la séquence avec lui : ses éléments restants ne sont pas joués.
	Après une séquence, jouée en entier ou coupée, la liste reprend à l'élément qui suit la séquence.
	Une séquence ne reprend que si le dernier passage de tout l'airplay vient d'elle, ce qui vaut aussi après un redémarrage.
	Pendant la suspension d'un stream tombé de la séquence, son secours joue comme ailleurs ([§ 4.7](#47-streams)).
- **Rien à diffuser** : un blanc, et une alerte `blanc` dans le log, une seule fois par blanc.
	Le blanc cesse dès qu'un sonore redevient jouable ou qu'un autre événement commence.
- L'ordonnanceur (`machincast.player.rundown`, [#14](https://github.com/dascritch/machincast/issues/14)) décide à chaque instant : continuer, couper net, jouer un sonore ou se taire.
	Un événement coupe le sonore en cours s'il a commencé après le début de ce sonore ; sinon le sonore va jusqu'au bout.

### 4.3 Liste de lecture d'un événement

- Les éléments sont joués dans l'ordre de `position`.
- Un élément banque fait jouer **un seul** sonore de cette banque.
- Un élément séquence ([#99](https://github.com/dascritch/machincast/issues/99)) joue les éléments de la séquence dans l'ordre de leur `position`, chaque banque faisant jouer un seul sonore.
	Un élément non jouable de la séquence est ignoré ; une séquence dont rien n'est jouable est sautée, comme une banque vide.
	Sa position se lit dans `airplay.sequence_item_id`.
- Si la liste est terminée avant la fin de l'événement, elle reprend au début (boucle), sauf si l'événement choisit autre chose ([#350](https://github.com/dascritch/machincast/issues/350), `events.end_of_list`, `rundown.loop`) : **Basculer vers le fil musical**, l'occurrence se termine, comme une émission sans fin, et l'événement en dessous reprend l'antenne jusqu'à sa fin prévue ; **Basculer vers un secours**, l'occurrence se termine, et son secours de fin de liste tient l'antenne au-dessus de la grille, sa liste en boucle, reprise à l'élément qui suit son dernier joué, jusqu'à la fin prévue de l'occurrence (`Scheduler._on_grid`).
	Un secours sans rien de jouable, ou effacé, laisse l'antenne à l'événement en dessous.
	**Prêter son nom au fil musical** ([#399](https://github.com/dascritch/machincast/issues/399), `rundown.END_LEND_NAME`) : l'occurrence se termine aussi, mais reste au-dessus de la grille jusqu'à sa fin prévue ; l'événement en dessous, le fil musical ou une émission de priorité inférieure, y joue sa liste, reprise où il l'avait laissée, sous son nom (`Choice.lender`, `Decision.lender`, `Scheduler._lender`).
	Une liste vide, ou sans rien de jouable, prête son nom dès le début de l'occurrence, sans couper le sonore en cours ([§ 4.2](#42-transitions)) ; une liste incomplète, un générique seul par exemple, le prête après son dernier élément.
	Le prêt se déduit de la grille et des occurrences terminées : il se retrouve après un redémarrage.
	Un événement plus prioritaire qui commence joue sa propre liste, puis le prêt reprend.
	Le secours d'un stream tombé reste celui de l'événement qui joue sa liste, ou du stream.
	Une coupure par le fil musical, par le secours ou par un feed met fin au prêt (`cut_list`).
	Une occurrence terminée à la main (couper par le fil musical, par le secours ou par un feed, [§ 4.9](#49-interruption-manuelle)) ne passe pas à son secours de fin de liste (`Scheduler.cut_list`).
	Un fil musical et un secours rejouent toujours leur liste.
- Un événement `show` ou `special` sans date de fin ne boucle pas : il se termine à la fin de sa liste.
	Un stream qui en est le dernier élément joue jusqu'à ce qu'il s'arrête, comme le dernier fichier jusqu'à sa fin, au lieu de s'éteindre dès que la liste est épuisée ([#725](https://github.com/dascritch/machincast/issues/725)) ; un événement qui commence le coupe toujours, et une coupure à la main l'éteint.
- Un élément qui ne donne rien (banque sans sonore jouable, sonore non jouable) est sauté.
	Une émission ou un spécial dont plus rien n'est jouable se termine pour cette occurrence ; pour un fil musical, un blanc et une alerte.
- Une émission ou un spécial reprend sa liste au début à chaque occurrence : seuls comptent les passages de l'occurrence en cours.
- Une occurrence qui rejoue les mêmes sonores d'une session passée ([#692](https://github.com/dascritch/machincast/issues/692), `Replay.sounds`, `rundown.REPLAYED`) n'a pas de liste : elle joue, dans l'ordre, les fichiers que l'airplay a notés pour l'événement qui a joué cette session, entre son début et sa fin, sans les streams, un direct ne se rejouant pas.
	Elle reprend après le dernier de ces sonores déjà passé dans l'occurrence, passages prévus et simulés compris (`replayed_position`) : un sonore qui n'est plus jouable est sauté, un sonore qui revient compte à sa place, et un redémarrage la retrouve.
	Ses passages n'ont pas d'élément de liste, ni de banque ; le point « player.before_choice » n'est pas demandé, la session ayant déjà ses sonores insérés.
	Tous passés, ou sans rien à rejouer, comme une émission faite en direct hors MachinCast, elle se termine comme une liste épuisée.

### 4.4 Choix d'un sonore dans une banque

- **Séquentiel**, l'ordre descendant du tableau des sonores : le sonore qui suit, dans l'ordre de `position`, le dernier joué via cette banque.
- **Ordre ascendant du tableau des sonores** ([#535](https://github.com/dascritch/machincast/issues/535), `sequential_ascending`) : comme le séquentiel, en remontant les positions, du dernier sonore au premier, puis de nouveau depuis le dernier.
- **A→Z** et **Z→A du nom de fichier** ([#454](https://github.com/dascritch/machincast/issues/454), `filename_ascending`, `filename_descending`) : comme le séquentiel, dans l'ordre croissant ou décroissant du nom de fichier des sonores, sans son répertoire (le stream, par son adresse), au lieu de l'ordre de `position` ; à nom égal, l'ordre de `position`.
	Les noms se comparent tels quels, caractère par caractère, sans tenir compte des accents ni d'un nombre : un préfixe numérique de même longueur (« 01- », « 02- »…) donne l'ordre de rotation.
	L'ordre se recalcule à chaque choix (`banks.by_file_name`) : un fichier ajouté ou renommé prend aussitôt sa place.
- **Aléatoire contrôlé** : un sonore joué via cette banque n'est plus rejouable tant que tous les autres sonores de la banque n'ont pas été joués.
	Chaque banque a son propre cycle.
	Au début d'un nouveau cycle, le dernier sonore joué est écarté, pour ne pas passer deux fois de suite (sauf s'il est seul jouable).
	Un sonore ajouté à la banque entre dans le cycle en cours.
- Le choix ne garde aucun état en mémoire : ordre séquentiel et cycles se déduisent des passages de l'`airplay` fournis par la banque (`bank_id`), seuls à compter ([#13](https://github.com/dascritch/machincast/issues/13), `machincast.player.banks`).
	Un redémarrage du binaire ne perturbe donc rien.
- Seuls les sonores **jouables** sont candidats (voir ci-dessous).
	Si aucun ne l'est, on passe à l'élément suivant de l'événement, comme si la banque était vide.
- **Ne pas répéter** ([#63](https://github.com/dascritch/machincast/issues/63)) : si le dernier passage de l'`airplay` a été joué via une banque marquée `no_repeat`, l'élément qui rappelle cette banque est sauté, et on passe à l'élément suivant, comme si la banque était vide.
	Un événement à l'autre, la règle s'applique de la même façon : la banque en fin d'un événement puis au début du suivant ne passe pas deux fois.
	Il en va de même dans une séquence, et de l'événement à la séquence ([#99](https://github.com/dascritch/machincast/issues/99)) : un appel à la banque qui vient de passer est sauté, et on passe au sonore suivant de la séquence.
	Seuls comptent les passages joués via la banque, comme pour le cycle aléatoire : un sonore de la banque placé directement comme élément d'un événement ne compte pas.
	- Si, une fois la banque sautée, plus rien n'est jouable dans la liste de l'événement, cet événement se termine pour cette occurrence : l'événement de priorité inférieure dont la plage couvre l'instant prend le relais.
		Pour un fil musical, un blanc et une alerte, comme quand rien n'est jouable.
	- Log : `info` `élément sauté` pour chaque élément sauté, une fois par élément et par passage ; `warning` `événement terminé plus tôt` pour un événement terminé à cause du saut.
		La décision se prend quand le sonore suivant est réservé, dès le début du sonore en cours ([§ 5.4](#54-socket-détat)).
	- Le mode simulation applique la même règle, à partir de l'airplay puis des passages simulés ([§ 5.5](#55-mode-simulation)).
	- Schéma : colonne `banks.no_repeat`, dans la migration `0001.initial-schema`.

### 4.5 Sonore jouable

Un sonore est jouable s'il est à l'état `active` (jamais en `preview`, tant que son fichier n'a pas été décodé), si l'instant est dans sa période de diffusion (quand elle est renseignée), et si son maximum de lectures n'est pas atteint.

Passages automatiques à l'état `expired` par le binaire lecture, chacun consigné dans le log (`sonore expiré`, info, avec la cause) ([#18](https://github.com/dascritch/machincast/issues/18), `machincast.player.expiry`) :

- maximum de lectures atteint (compté sur la totalité de l'historique `airplay`, un passage par ligne) : vérifié à chaque passage qui commence ;
- date de fin de diffusion atteinte (la période s'entend fin exclue) : tous les sonores sont vérifiés au démarrage du binaire, puis chaque minute.

Seul un sonore `active` expire, et seule sa colonne `state` change.
Un état unique couvre les deux causes : l'interface retrouve la cause en comparant `max_plays` au nombre de passages, ou `broadcast_end` à l'heure courante.

### 4.6 Sonore « sain »

Indicateur affiché pour le prochain sonore : fichier présent, actif, lisible, dernière lecture sans incident.
Un stream n'est pas testé automatiquement ; l'interface permet de le tester à la demande.

### 4.7 Streams

Décidé avec le ticket [#16](https://github.com/dascritch/machincast/issues/16) (`machincast.player.broadcast`, `machincast.player.rundown`) :

- Adresse : `stream_url`, ou l'`url` du feed, qui est, pour un feed d'entrée audio, `input:` suivi de son périphérique.
	L'airplay recopie cette adresse dans `location`.
- **Mémoire tampon** ([#351](https://github.com/dascritch/machincast/issues/351)) : le stream d'un feed joue avec la mémoire tampon du feed (`feeds.buffer_duration`, `Parameters.buffer`, `Track`) : playbin3 la tient (`buffer-duration`, drapeau `BUFFERING`) et en publie le remplissage (messages `BUFFERING`, en pour cent).
- **Authentification** ([#804](https://github.com/dascritch/machincast/issues/804), `machincast.stream_access.authenticate`) : le stream d'un feed authentifié donne à sa source HTTP, `souphttpsrc`, le compte et le mot de passe du feed (`user-id`, `user-pw`), ou son en-tête (`extra-headers`), son secret déchiffré par la clé `parameters.key` (`Broadcast.secrets_key`, `read_parameters`) ; la sonde de reconnexion et le préchargement de même.
- **Adresses de secours** ([#805](https://github.com/dascritch/machincast/issues/805), `Track._try_next`) : une adresse du feed qui ne donne aucun son, en erreur ou muette au bout du délai de garde, laisse la place à la suivante de ses adresses de secours, dans l'ordre.
La voie reste sur la première qui donne du son.
Chaque adresse laissée est notée dans le log, en alerte « adresse de flux sans son », avec sa raison, comme « HTTP 503 », et l'adresse essayée ensuite ; la sonde de reconnexion les réessaie toutes depuis la première, sans le répéter.
Quand aucune ne donne de son, le flux est tombé, comme sans adresse de secours.
	Une clé qui ne le déchiffre pas le laisse vide, avec un avertissement au journal : le serveur refuse le flux, qui tombe.
	La voie démarre en pause, et ne joue qu'une fois la mémoire tampon pleine, ou, un flux plus lent que le temps réel ne la remplissant jamais, au bout de sa durée fois 1,5 (`PREFILL_MARGIN`) ; le délai de garde d'une voie bloquée ou gelée s'allonge de sa durée jusqu'au premier son.
	Une reprise (sonde) attend de même.
	Courte, elle démarre et redémarre vite, mais tient mal un réseau irrégulier ; longue, l'inverse.
	**Préchargement** : 30 secondes avant son début estimé (`broadcast.PRELOAD`), le prochain stream d'un feed, prochain sonore ou l'un des sonores à venir, s'ouvre muet (`Broadcast._preload`, `Preload`) : sa mémoire tampon est pleine quand il prend l'antenne, sans blanc ; il la prend sur cette voie (`Track.take_air`, sa position repart de zéro, puis le fondu de son crossfade de début), sans nouvelle connexion.
	Une coupure nette de l'antenne l'épargne.
	Une voie préchargée qui tombe, ou dont le stream n'est plus prévu, est abandonnée : le stream démarrera comme un autre, après sa mémoire tampon.
- **Entrée audio** ([#623](https://github.com/dascritch/machincast/issues/623), ticket enfant de [#513](https://github.com/dascritch/machincast/issues/513)) : le stream d'un feed d'entrée audio se joue en captant l'entrée (`Track.capture`), par `pipewiresrc`, `pulsesrc` ou `alsasrc` selon `audio.output`, réglé sur son périphérique (`audio.CAPTURES`, `audio.create_capture`) ; la sortie factice capte un son de test (`audiotestsrc`).
	La voie est un pipeline, source, `audioconvert` et `audioresample`, puis le niveau, le volume et la sortie de l'antenne, au lieu de playbin3 ; sans mémoire tampon, sans préchargement, elle joue jusqu'à la fin de son événement, ou jusqu'à une coupure, comme un stream sans fin connue.
	Sous PipeWire, la capture est verrouillée sur son entrée (`node.dont-fallback`, `node.linger`, `node.dont-move`) : une entrée qui manque n'est jamais remplacée par le micro par défaut ; elle se présente comme le flux « Entrée audio » de « MachinCast lecteur ».
	Une entrée que le poste ne voit pas (`engine.present_input`, d'après `audio.input_devices`) met la voie en erreur dès son démarrage, « entrée audio … introuvable » : c'est un flux tombé, qui passe au secours, puis se retente comme un stream.
	Un stream à l'adresse directe joue dès son premier son, sans mémoire tampon réglée, comme avant.
- Début d'un événement de priorité égale ou supérieure : coupure nette, comme pour un fichier.
- Fin de l'événement du stream : le stream s'éteint pendant son `crossfade_end`, et s'arrête à la fin du fondu (aussitôt si `crossfade_end` vaut 0).
	Le sonore suivant démarre en même temps s'il a un `crossfade_start` (superposition, [§ 5.1](#51-lecture-audio)), sinon à la fin du fondu.
- Flux tombé : toute interruption avant la fin de son événement, erreur réseau, réponse en erreur, fin propre du flux, ou flux **gelé** : la connexion reste ouverte, mais plus rien n'arrive, et la position du stream n'avance plus pendant le délai de garde, 10 secondes (`engine.GUARD_DELAY`, le même que pour une lecture bloquée et pour la connexion d'un flux en HTTP/1.1, `Track.frozen`, `Broadcast._discard_frozen_stream`, [#278](https://github.com/dascritch/machincast/issues/278)), même sans erreur du lecteur.
	Le passage se termine en incident, et le log note l'incident `flux tombé`, avec l'adresse et l'erreur.
	L'occurrence du stream est suspendue : tant qu'elle reste active, la liste de l'événement de secours la remplace, celui que choisit l'événement du stream (`events.properties` → `stream_fallback_event`, [#350](https://github.com/dascritch/machincast/issues/350)), sinon celui du stream, en boucle, reprise à l'élément qui suit le dernier joué ; sans événement de secours, ou sans rien de jouable dans sa liste, l'événement de priorité inférieure.
- Lecture des flux en **HTTP/1.1** ([#278](https://github.com/dascritch/machincast/issues/278), `SOUP_FORCE_HTTP1`, posée par `machincast/__init__.py`) : en HTTP/2, libsoup 3, par qui GStreamer lit les streams, ne remonte pas l'expiration du délai d'une connexion qui ne donne plus rien ([ticket 256 de libsoup](https://gitlab.gnome.org/GNOME/libsoup/-/issues/256), [ticket 367 de libsoup](https://gitlab.gnome.org/GNOME/libsoup/-/issues/367)) ; un flux servi en HTTP/2, comme celui de France Inter, laissait un blanc à l'antenne quand il tombait.
	Vaut pour tous les programmes : diffusion, pré-écoute, test d'un flux.
	Vérifié avant chaque version par les scénarios `release` (`TROUBLESHOOTING.md`).
- Reconnexion en tâche de fond : une voie muette retente la connexion toutes les 5 secondes ; une tentative sans aucun son au bout du délai de garde est abandonnée, puis reprise.
	Dès que le son arrive, crossfade immédiat : le stream monte pendant son `crossfade_start`, et les sonores de remplacement s'éteignent pendant ce même temps (coupure nette à 0).
	Nouveau passage dans l'airplay, et l'incident `reprise du flux` dans le log, avec l'adresse et la durée de la panne : chaque panne a ses deux lignes d'incident, début et fin.
- L'occurrence du stream n'est plus active (fin de l'événement, ou un autre commence) : la reconnexion est abandonnée, `reconnexion abandonnée` (info) dans le log.
- Un autre stream tombe pendant la suspension, comme un secours qui est lui-même un stream quand le réseau tombe : sa suspension remplace la première, dont la sonde se ferme, avec la même ligne `reconnexion abandonnée` ([#565](https://github.com/dascritch/machincast/issues/565)).
- Blanc dans un stream ([#122](https://github.com/dascritch/machincast/issues/122), [§ 5.1](#51-lecture-audio)) : avec `dead_air.fallback`, un stream qui ne donne plus que du vide, sa connexion ouverte, laisse l'antenne comme un flux tombé, au secours ou à l'événement inférieur, avec l'incident `blanc dans un sonore` au lieu de `flux tombé`.
	Sa voie reste ouverte et muette : elle sert de sonde, sans nouvelle connexion, et le stream reprend l'antenne, de même, dès que son niveau repasse le seuil (`Track.heard`), avec l'incident `reprise du flux`.
	Une sonde qui tombe ou gèle entre-temps est reprise comme les autres, et ne reprend l'antenne qu'avec du son.
	Sans `dead_air.fallback`, le blanc est seulement noté, et le stream garde l'antenne.
- Les métadonnées ICY du flux ne sont pas relayées : l'artiste et le titre viennent de la base.
- Prolonger un stream dont le direct déborde : [#47](https://github.com/dascritch/machincast/issues/47).

### 4.8 Métadonnées publiques et masquage

Artiste et titre sont **masqués**, jamais remplacés.
Chaque niveau porte son indicateur de masquage.
La valeur retenue est celle du premier niveau renseigné, dans cet ordre de priorité :

**Événement > Séquence > Banque > Sonore > valeur par défaut du fichier de configuration**

Les sorties privées affichent toujours tout.
Les sorties publiques respectent le masquage.

Le niveau événement est celui de l'événement qui prête son nom au passage, s'il y en a un ([#399](https://github.com/dascritch/machincast/issues/399), [§ 4.3](#43-liste-de-lecture-dun-événement)) ; pour le sonore en cours, dès l'heure où le prêt commence ou cesse.

Quand l'artiste et le titre sont masqués, la sortie publique affiche à leur place :

1. le premier nom public renseigné, dans le même ordre que le masquage : celui de l'événement, puis de la séquence, puis de la banque ([#99](https://github.com/dascritch/machincast/issues/99)) ;
2. sinon, le texte public par défaut de la configuration (`metadata.public_text`).

Mise en œuvre ([#19](https://github.com/dascritch/machincast/issues/19), `machincast.player.outputs`) : chaque indicateur `hide_metadata` vide hérite du niveau suivant.
Les indicateurs sont lus en base quand la page publique est écrite, à chaque passage.
Un passage sans artiste ni titre affiche aussi le premier nom public renseigné, ou le texte public.
Un nom public vide compte comme non renseigné.

### 4.9 Interruption manuelle

Le responsable d'antenne peut revenir au début du sonore ou de l'événement à l'antenne ([#366](https://github.com/dascritch/machincast/issues/366)), sauter au sonore suivant, sauter après la séquence en cours, couper l'événement par le fil musical ([#104](https://github.com/dascritch/machincast/issues/104), [#228](https://github.com/dascritch/machincast/issues/228)), ou avancer l'événement suivant ([#257](https://github.com/dascritch/machincast/issues/257)).
L'interface envoie la demande sur la socket d'état ([§ 5.4](#54-socket-détat)), depuis le menu « Diffusion » ([§ 8.11](#811-menu)), ou le clic droit sur le prochain sonore de l'onglet Antenne ([§ 8.1](#81-écran-par-défaut)) ; `Machin_player` la traite au début de son pas suivant (`Broadcast.interruptions.interrupt`).

- **Arrêt du sonore** : le sonore en cours est coupé aussitôt, avec un fondu de la durée du crossfade de fin par défaut de la configuration (`crossfades.end`), ou net sans lui, quels que soient ses propres crossfades.
	Le suivant monte pendant le crossfade de début par défaut (`crossfades.start`), ou démarre à plein volume sans lui ; il démarre aussitôt, sauf s'il n'a pas de montée sous un fondu : il attend alors la fin du fondu.
	Le passage coupé se termine sans incident : c'est une opération normale.
- **Revenir au début de ce sonore** (`restart_sound`, [#366](https://github.com/dascritch/machincast/issues/366)) : pour un début d'émission raté, le même sonore, du même élément de liste ou de séquence, repart de son début dans un nouveau passage, avec les fondus de l'arrêt du sonore ; la séquence continue après lui, et les sonores à venir sont gardés.
	Sur un stream, qui n'a pas de début, la demande est ignorée.
- **Recommencer cet événement** (`restart_event`, [#366](https://github.com/dascritch/machincast/issues/366), `Scheduler.restart`) : l'occurrence à l'antenne, celle qui prête son nom au fil musical s'il y en a une ([#399](https://github.com/dascritch/machincast/issues/399)), repart du premier élément de sa liste : sa liste se compte depuis l'instant de la demande (`Occurrence.restarted`, retenu en mémoire seulement), même pour un fil musical, qui continue ensuite de là.
	Une séquence en cours est abandonnée ; une occurrence qui prêtait son nom cesse de le prêter, rejoue sa liste, puis le prête de nouveau à sa fin.
	Les sonores à venir sont recalculés.
- **Recommencer cette séquence** (`restart_sequence`, [#530](https://github.com/dascritch/machincast/issues/530), `Scheduler.restart_sequence`) : la séquence à l'antenne, d'un événement ou insérée, repart de son premier sonore jouable, aussitôt, puis continue jusqu'au bout ; hors d'une séquence, la demande est ignorée.
- **Insérer après ce sonore** (demande `insert`, [#530](https://github.com/dascritch/machincast/issues/530), `Interruptions.insert`, `Scheduler.insert`) : une séquence, jusqu'au bout, un sonore d'une banque, selon son mode, ou un sonore choisi, depuis la recherche ([#675](https://github.com/dascritch/machincast/issues/675)), passent après le sonore en cours, qui n'est pas coupé, au nom de l'occurrence à l'antenne ; puis la liste de l'événement reprend à l'élément qui suit son dernier passage.
	Le prochain sonore et ceux à venir sont choisis de nouveau aussitôt.
	Un passage inséré n'a pas d'élément d'événement dans l'airplay (`event_item_id` vide, `rundown.INSERTED`), et ne compte pas pour la suite de la liste (`History.last_item`) ; une séquence insérée continue tant que son occurrence reste active, et une séquence de l'événement interrompue par l'insertion ne reprend pas.
	Le journal note `insertion manuelle`, « de la séquence « Annonce » après le sonore « … » » ; pendant un blanc, ou pour une séquence ou une banque absente ou supprimée, la demande est ignorée (`insertion ignorée`).
	La demande peut ajouter un blanc de 5 secondes avant ce qui est inséré, après, ou les deux (`"blank": "before"`, `"after"` ou `"both"`, [#594](https://github.com/dascritch/machincast/issues/594), `broadcast.BLANK`) : le sonore qui précède le blanc joue jusqu'au bout, sans fondu, et celui qui le suit démarre à plein volume ; les sonores d'une séquence insérée s'enchaînent sans blanc.
	L'airplay n'enregistre pas le blanc ; le journal le note avec l'insertion, « …, avec un blanc de 5 secondes avant » ; la socket d'état l'annonce (`blank_before` d'un sonore annoncé, `blank` pendant qu'il dure, [§ 5.4](#54-socket-détat)).
	Un événement qui commence pendant le blanc attend sa fin, 5 secondes au plus.
- **Sauter au sonore suivant** (`sonore`) : le suivant est le prochain sonore annoncé ([§ 4.10](#410-playlist-immédiate)), s'il est encore jouable : les sonores à venir avancent d'un cran.
	Sinon, ou si le prochain sonore n'est annoncé que pour après une coupure, c'est celui que l'ordonnanceur choisit, et les sonores à venir sont recalculés.
- **Sauter après la séquence** (`sequence`) : le reste de la séquence n'est pas joué (`Scheduler.abandon_sequence`).
	Le suivant est le premier sonore annoncé, prochain ou à venir, qui ne continue pas la séquence ; les sonores à venir qui le suivent sont gardés.
	Si aucun n'est annoncé, ou qu'il n'est plus jouable, l'ordonnanceur choisit l'élément qui suit la séquence, et les sonores à venir sont recalculés.
	Hors d'une séquence, la demande est ignorée.
- **Couper l'événement par le fil musical** (`event`) : chaque occurrence active au-dessus du fil musical se termine, comme une liste épuisée, jusqu'à sa fin prévue (`Scheduler.return_to_background_programming`) : un spécial et l'émission qu'il recouvre ; un stream tombé n'est plus reconnecté.
	Une occurrence qui prête son nom au fil musical cesse de le prêter ([#399](https://github.com/dascritch/machincast/issues/399)) : elle se coupe aussi quand le sonore à l'antenne vient du fil musical, et l'entrée du menu la nomme.
	Une séquence en cours est abandonnée, et le fil musical prend aussitôt l'antenne, à l'élément qui suit son dernier joué ; les sonores à venir sont recalculés.
	Dans le fil musical, la demande est ignorée.
	Une occurrence terminée ainsi n'est retenue qu'en mémoire : un redémarrage de `Machin_player` la rend à l'antenne, comme une occurrence terminée plus tôt.
- **Avancer l'événement suivant** ([#257](https://github.com/dascritch/machincast/issues/257), `Broadcast.advance`, `Scheduler.advance`) : l'événement suivant est la première occurrence qui commencera après l'instant et prendra l'antenne, dans les sept jours (`grid.following_event`, en heure murale) ; un fil musical qui reprend, ou une occurrence déjà commencée qui retrouve l'antenne, n'en est pas un.
	`Machin_player` le publie (`next_event`, [§ 5.4](#54-socket-détat)) ; la demande nomme son identifiant, et elle est ignorée si un autre est devenu l'événement suivant (`avance ignorée : l'événement suivant est « Journal », pas « Concert »`), ou s'il n'y en a pas (`avance ignorée : aucun événement suivant`).
	Avancée, l'occurrence est active aussitôt, au-dessus de toute autre, même d'un spécial (`grid.active_event`, `advanced`), jusqu'à son début prévu, où la grille la retrouve, avec la même clé : rien n'y change, ni coupure, ni reprise de sa liste.
	Sa liste se compte depuis l'avance (`Occurrence.started`), et une émission qui a une fin boucle jusqu'à elle.
	Le sonore en cours s'éteint comme pour une interruption, une séquence en cours ne continue pas (l'occurrence avancée a commencé après son dernier passage, `Scheduler._remainder`), et les sonores à venir sont recalculés ; pendant un blanc, l'occurrence avancée joue au pas suivant.
	Comme une occurrence coupée, l'avance n'est retenue qu'en mémoire : un redémarrage de `Machin_player` rend la grille telle qu'elle est prévue.
	L'info `événement avancé` est notée : `de l'événement « Journal », prévu le 14/10/2026 à 20:30`.
- **Couper par le secours, ou par un feed** ([#323](https://github.com/dascritch/machincast/issues/323), `Broadcast.cut_by_fallback`, `Broadcast.cut_by_feed`, `Scheduler.cut_by`) : comme la coupure par le fil musical, chaque occurrence active au-dessus du fil musical se termine ; puis un remplacement (`Replacement`) tient l'antenne, au-dessus de la grille, jusqu'à la fin prévue des occurrences coupées (la plus tardive), ou, si l'une n'a pas de fin, ou sous le fil musical, jusqu'au début de l'événement suivant (sans lui, jusqu'à une autre coupure).
	Le secours, un événement de priorité `fallback` non supprimé, y joue sa liste depuis le début, sous son nom ; quand il n'a plus rien de jouable, la grille reprend.
	Un feed y fait passer le stream actif qui le suit, le plus ancien, au nom de l'occurrence coupée, sans élément de liste (`event_item_id` NULL, `rundown.OUTSIDE_LIST`) ; s'il n'est plus jouable, ou qu'il tombe, la grille reprend, sans secours ni reconnexion (`reconnexion abandonnée`).
	Un secours inconnu, un feed qu'aucun stream actif ne suit, ou rien à l'antenne, et la demande est ignorée et signalée dans le journal du binaire.
	Une coupure par le fil musical, ou une avance, met fin au remplacement.
	Comme une occurrence coupée, le remplacement n'est retenu qu'en mémoire.
- **Log** : l'info `interruption manuelle`, avec ce qui est interrompu, et pour une coupure, par quoi (`de l'événement « Matinale » par le secours « Attente »`, `du fil musical « Continue » par le feed « Studio mobile »`) : `du sonore « Café à minuit »`, `de la séquence « Pub », dans « Matinale »`, `de l'événement « Matinale »`, et le sonore et l'événement en cours.
	Sans rien à l'antenne, hors d'une séquence pour une séquence, ou dans le fil musical pour un événement, la demande est ignorée, sans ligne de log, et signalée dans le journal du binaire (`interruption manuelle ignorée : …`).

### 4.10 Playlist immédiate

Après le prochain sonore, `Machin_player` prévoit les 5 sonores qui seront normalement diffusés ensuite ([#228](https://github.com/dascritch/machincast/issues/228), `Broadcast.upcoming`, `UPCOMING`).
La socket d'état les publie ([§ 5.4](#54-socket-détat)), et l'onglet Antenne de l'interface les montre au-dessus de l'airplay ([§ 8.1](#81-écran-par-défaut)).

- **Prévision** : chaque sonore à venir est choisi comme le serait le prochain, à l'heure où le précédent appellera son suivant : au début de son crossfade de fin, à la coupure par un événement qui commence ([§ 4.2](#42-transitions)), ou, pour un stream, à la fin de son événement.
	Les sonores prévus comptent comme joués pour les suivants : position dans les listes et les séquences, cycles des banques, compteurs de lectures.
	La prévision ne laisse aucune trace (`Scheduler.forecast`, `PlannedHistory`) : rien n'est consigné, ni en base ni dans le log, et l'état de l'ordonnanceur est rétabli, sauf le hasard.
	La liste s'arrête sur un blanc, ou après un sonore dont la fin est inconnue (un stream sans fin d'événement).
- **Engagement** : les sonores à venir sont ceux qui passeront, dans cet ordre, tirages au hasard compris.
	À chaque changement de sonore, dans la situation attendue (c'est le prochain sonore qui a démarré, la grille n'a pas changé, et la coupure du sonore en cours est celle qui était prévue), le premier sonore à venir devient le prochain, et un cinquième est prévu au bout de la liste ; les occurrences que sa décision avait terminées le sont pour de bon (`Scheduler.engage`), et ce qu'elle aurait consigné, comme un élément sauté, l'est alors (`Planned.recorded_list`).
- **Imprévu** : sur une interruption manuelle ([§ 4.9](#49-interruption-manuelle)), sauf le saut au sonore annoncé, une coupure qui n'était pas prévue, une grille modifiée dans ce qui règle l'antenne (dates, jours, priorité et suppression des événements, leur fin de liste et leurs secours ([#564](https://github.com/dascritch/machincast/issues/564)), leurs listes, leurs sessions sautées, les listes des séquences : `GRID_FINGERPRINT` ; un nom, un nom public, un masquage ou la seule date de modification n'en sont pas, [#266](https://github.com/dascritch/machincast/issues/266)), un stream tombé, ou un sonore annoncé qui n'est plus jouable à son tour, le prochain sonore et les 5 sonores à venir sont recalculés aussitôt que le sonore suivant démarre.
	Après une session sautée ou rétablie ([#273](https://github.com/dascritch/machincast/issues/273)), et après une fiche enregistrée, supprimée ou restaurée ([#266](https://github.com/dascritch/machincast/issues/266)), l'interface demande en plus de relire la grille ([§ 5.4](#54-socket-détat)) : si l'empreinte a changé, la durée de lecture du sonore en cours (sa coupure par un événement), le prochain sonore et les sonores à venir sont recalculés sans attendre (`Broadcast.reread_grid`), sauf quand le sonore suivant est déjà lancé, au crossfade de fin ; sinon, rien ne change, et les sonores déjà tirés restent ceux qui passeront.
	Un sonore annoncé qui n'est plus jouable (désactivé, expiré, fichier introuvable) est remplacé par la décision prise à son tour.
- **Relecture** ([#858](https://github.com/dascritch/machincast/issues/858)) : quand la grille n'a pas changé, la même demande de relecture ne retire aucun sonore à venir, mais lui fait relire ce qu'il faut pour le jouer : artiste, titre, durée jouée, points de lecture, crossfades et texte public (`Broadcast._refresh_announced`).
	Une fiche de sonore, de banque ou d'événement enregistrée vaut ainsi pour les sonores déjà tirés, dans le player comme dans l'interface, qui suit ce que le player publie.
	La demande `regenerate` refait en plus leur tirage (`Broadcast.regenerate`), même sans changement.
	Le prêt de nom est lu à l'heure où chaque sonore annoncé commencera (`Scheduler.lender_at`) : l'émission qui prêtera le sien au fil musical le donne déjà à ses sonores à venir.
- **Coupure** : à la coupure par un événement, ou quand le sonore coupé finit plus tôt, le sonore annoncé pour cet événement est joué, même tiré au hasard, s'il est encore valable.

## 5. Binaire lecture

`Machin_player` ne fait que lire les événements et les jouer.
Il lit le fichier de configuration à son lancement et tourne comme service systemd.
Sans périphérique d'antenne (`audio.device`), il refuse de diffuser, sauf sur la sortie `factice` ([#116](https://github.com/dascritch/machincast/issues/116)).

Boucle de diffusion ([#88](https://github.com/dascritch/machincast/issues/88), `machincast.player.broadcast`) : connecté à la base de production avec le rôle `machincast_player`, le binaire consigne son démarrage, puis avance par pas d'environ 50 ms, à l'heure de son horloge.
À chaque pas : les voies finies terminent leur passage dans l'airplay ; pendant un sonore, l'ordonnanceur dit s'il faut couper net ; au début du crossfade de fin du sonore en cours, il donne le suivant, lancé aussitôt s'ils se superposent et que son fade-in n'est pas plus court que le fade-out du sortant, sinon à la fin du sortant moins ce fade-in ([#823](https://github.com/dascritch/machincast/issues/823), `engine.sequencing`) ; s'ils ne se superposent pas, à la fin du sonore en cours ; sans rien sur la sortie, le suivant démarre, ou c'est un blanc.
SIGTERM et SIGINT demandent l'arrêt, pris en compte à la fin du pas : les passages en cours se terminent sans incident, et l'arrêt est consigné.
Base injoignable, perdue, ou sortie audio impossible à créer : code de sortie 1.

### 5.1 Lecture audio

- Bibliothèque : GStreamer via PyGObject (lecture, crossfade, streams).
- Sortie au choix dans la configuration : ALSA, PulseAudio ou PipeWire, chacune fournie par son greffon GStreamer (`gstreamer1.0-alsa`, `gstreamer1.0-pulseaudio`, `gstreamer1.0-pipewire`).
	La sortie `factice` ne joue aucun son, pour les tests et les essais (`machincast.audio`).
- L'heure courante est lue par une horloge injectable (`machincast.clock`) et les tirages aléatoires par un générateur à graine (`machincast.randomness`).
- Crossfade selon `crossfade_start` et `crossfade_end` de chaque sonore ([#15](https://github.com/dascritch/machincast/issues/15), `machincast.player.engine`) : le sonore monte de 0 à plein volume pendant `crossfade_start` ; il s'éteint pendant ses `crossfade_end` dernières secondes, et le sonore suivant démarre à ce moment-là.
	Deux sonores ne se superposent que si le sortant a un `crossfade_end` et l'entrant un `crossfade_start` : si l'un des deux vaut 0, le sortant joue jusqu'au bout à plein volume, puis l'entrant démarre à plein volume (décidé en relecture de [PR #86](https://github.com/dascritch/machincast/pull/86)).
	Si le fade-in de l'entrant est plus court que le fade-out du sortant, l'entrant démarre à la fin du sortant moins son fade-in, et le fade-out du sortant garde sa durée ([#823](https://github.com/dascritch/machincast/issues/823)) : avec un fade-out de 2 secondes et un fade-in de 0,5 seconde, l'entrant démarre 0,5 seconde avant la fin du sortant ; avec un fade-in plus long, il démarre au début du fade-out.
	Chaque sonore joue dans sa propre voie (pipeline GStreamer) : deux voies se superposent pendant un crossfade, et la sortie les mélange (en ALSA, un périphérique qui mélange, comme `default`).
	La coupure nette arrête toutes les voies aussitôt.
- Le crossfade retenu, côté par côté ([#143](https://github.com/dascritch/machincast/issues/143), [#145](https://github.com/dascritch/machincast/issues/145), `machincast.shared.fades.crossfade`) : celui que la banque qui a fourni le sonore impose ; sinon celui du sonore, s'il est paramétré (0 seconde en est un) ; sinon celui que la banque applique à défaut ; sinon celui de la configuration (`crossfades.start`, `crossfades.end`) ; sinon aucun.
- Le seuil de crête propre d'un sonore et les règles de fade d'une banque ([#823](https://github.com/dascritch/machincast/issues/823)) :
	la fiche d'un sonore règle son seuil par une case et un champ en dB, de -100 à 0 (`properties` → `crossfade_peak_limit`), et la position de son fade-in et de son fade-out (`properties` → `fade_in_position` et `fade_out_position`), par défaut celles des paramètres du service, et le point propre de ses fondus par une case et un champ en secondes (`properties` → `fade_in_point` et `fade_out_point`, [#937](https://github.com/dascritch/machincast/issues/937)) : sur sa frise, les quatre curseurs de la pré-écoute se glissent (`Plan.sliders`, `machincast.shared.fades.fade_point`), et à distance égale `Timeline.slider_in` prend celui d'un fade plutôt que la borne de la lecture.
	La fiche d'une banque ne règle que son fade-in et son fade-out, chacun par « Forcer » (le crossfade reste, sans tenir compte des pics), « Interdire » (il vaut 0) ou « Selon les réglages du sonore et globaux » par défaut (`properties` → `fade_in_rule` et `fade_out_rule`, valeurs `force` et `forbid`, clé absente par défaut).
	Aucune nouvelle colonne : décocher ou revenir au défaut retire la clé, et les autres propriétés sont gardées.
	Ce n'est pas un champ saisi à la main : l'indexeur ne le remplit jamais.
	Un sonore placé directement dans un événement ou une séquence n'a pas de banque : il garde les siens, ou prend ceux de la configuration, même s'il figure dans une banque qui les impose.
	Les séquences et les événements n'ont pas de réglage de crossfade.
	L'enchaînement, l'heure estimée du prochain sonore sur la socket d'état et la simulation suivent les mêmes crossfades.
- Détection de silence ([#146](https://github.com/dascritch/machincast/issues/146), `machincast.shared.fades`, `machincast.player.engine`) : un fichier dont le sonore active la détection (`sounds.silence_detection`), ou fourni par une banque qui l'active (`banks.silence_detection`), est joué sans ses silences détectés.
	Ses fondus se placent par rapport à ses bornes détectées ([#234](https://github.com/dascritch/machincast/issues/234), `fades.put`) : le fade-in « commence », « est en cours » ou « se termine » au début détecté (il en part, il en part la moitié de sa durée avant, ou toute sa durée avant ; par défaut, il se termine au début détecté) ; le fade-out « commence », « est en cours » ou « se termine » à la fin détectée (par défaut, il commence à la fin détectée).
	Les positions viennent des paramètres du service (`crossfades.fade_in_position`, `crossfades.fade_out_position`), sauf celles qu'un sonore règle lui-même dans sa fiche (`properties` → `fade_in_position` et `fade_out_position`, [#823](https://github.com/dascritch/machincast/issues/823)) ; une valeur inconnue est ignorée.
	Une banque n'a pas de position : elle ne règle que la présence et la durée des crossfades, et, près d'une crête, son fade-in et son fade-out.
	Le point d'un fondu, autour duquel sa position le place, est celui du silence détecté, ou celui du sonore (`properties` → `fade_in_point`, depuis le début du fichier, et `fade_out_point`, depuis sa fin, en secondes, [#823](https://github.com/dascritch/machincast/issues/823)) ; il vaut même pour un sonore joué sans retrait de silence.
	La lecture va du début du fade-in à la fin du fade-out : elle s'étend dans les silences d'autant que les fondus y débordent.
	Un fondu qui sortirait du fichier n'est pas joué hors du fichier : la lecture commence, ou s'arrête, au bord du fichier, au volume qu'aurait le fondu à cet instant (`Parameters.departure_volume`, `arrival_volume`, `engine.envelope`), et le fondu garde sa pente.
	La voie pré-lit le fichier, puis borne sa lecture par une recherche (seek) ; sa position, son enveloppe et ses fondus se comptent depuis le début de sa lecture.
	La durée jouée est celle de la partie jouée : l'enchaînement, l'heure estimée du prochain sonore sur la socket d'état et la simulation la suivent.
	Un côté sans silence détecté (`NULL`) a son silence nul ; des silences qui ne laissent rien du sonore sont ignorés, et le sonore joué en entier, ses fondus aux bouts du fichier, comme un sonore joué avec ses silences.
	Un stream n'est jamais rogné.
	Le fichier n'est jamais modifié.
- Avant de jouer un fichier, le binaire compare sa date de modification et sa taille avec la base.
	En cas d'écart, il le consigne dans le log (`warning`, `fichier modifié`) et joue le fichier ; c'est l'indexeur qui mettra la base à jour.
	Un fichier introuvable n'est pas joué (`incident`, `fichier introuvable`) : l'ordonnanceur l'écarte pendant une heure, comme un sonore non jouable, et passe au suivant.
	Un fichier que le compte de Machin player ne lit pas, ou dont il ne traverse pas un répertoire, n'est pas joué non plus (`warning`, `fichier illisible`, avec le compte et `Machin grant-read`, [#381](https://github.com/dascritch/machincast/issues/381)) : le service de diffusion tourne sous son propre compte.
- Lecteur bloqué ([#281](https://github.com/dascritch/machincast/issues/281), `Track.blocked`, `Broadcast._discard_blocked_playback`) : `playbin` se bloquait au démarrage d'un AIFF, sans erreur ni son, avec GStreamer 1.24 comme avec 1.28 (36 fois sur 300 en temps réel) ; `playbin3`, le lecteur des voies depuis [#284](https://github.com/dascritch/machincast/issues/284), ne s'est jamais bloqué, et la garde reste contre tout lecteur qui ne démarre pas.
	Un fichier dont la voie n'a pas atteint l'état PLAYING 10 secondes après son démarrage (`engine.GUARD_DELAY`, le délai de garde, [#278](https://github.com/dascritch/machincast/issues/278), à l'horloge monotone du poste) est coupé : son passage se termine en incident (`lecture bloquée`), et le sonore suivant joue, comme après un sonore fini.
	Le sonore n'est pas écarté : le blocage est fortuit, et il rejoue à son tour suivant.
	Un stream n'est pas concerné : sa connexion a son propre délai, et sa chute son repli ([§ 4.7](#47-streams)).
- Blanc dans un sonore ([#122](https://github.com/dascritch/machincast/issues/122), `Track.dead_air`, `Broadcast._handle_dead_air`) : dans chaque voie, un élément `level`, placé avant l'élément `volume`, mesure le niveau du sonore lui-même toutes les 100 ms (`engine.LEVEL_MEASURE`) : les fondus et une voie muette ne font pas de blanc.
	Le sonore en cours qui reste `dead_air.duration` (10 s par défaut) sous `dead_air.threshold` (-90 dB crête par défaut), sur tous ses canaux, présente un blanc, signalé une fois même s'il dure ; le suivant vient après du son.
	Le log note l'incident `blanc dans un sonore`, avec l'emplacement, la durée, la position du début du blanc dans le fichier (depuis le début de la lecture pour un stream) et son niveau moyen, en énergie : `…/jingle.flac : blanc de 10 s à 1:23,4 du sonore, niveau moyen -95,2 dB`, ou `silence numérique` sous -200 dB.
	Avec `dead_air.fallback`, un fichier est coupé, son passage se termine en incident, et le sonore suivant joue aussitôt (`, le sonore suivant est joué`) ; un stream passe au secours ([§ 4.7](#47-streams)).
	Sans, le sonore continue, et son passage reste sans incident.
	Seul le sonore en cours compte : ni un sonore qui s'éteint, ni la simulation, qui n'a pas de son.
	À ne pas confondre avec un silence, au début ou à la fin d'un fichier, ni avec l'alerte `blanc`, rien à diffuser.
- S'il n'a aucun élément à lire dans le fil musical, il laisse un blanc et lève une alerte dans le log.
- Analyse au dernier moment ([#181](https://github.com/dascritch/machincast/issues/181), `machincast.player.analysis`) : au début de chaque sonore, quand il réserve le suivant et prévoit les sonores à venir, le binaire regarde si le prochain sonore, puis chacun des sonores à venir, et le sonore qui démarre sans avoir été réservé (le premier, ou après une coupure), est un fichier sans audit complet depuis la dernière modification de son fichier ([#401](https://github.com/dascritch/machincast/issues/401), [#646](https://github.com/dascritch/machincast/issues/646), `machincast.fingerprint.audited_since_modification`) : pas de date d'audit (`audited_at` vide, même vérifié par une indexation rapide), une date d'audit plus ancienne que la date de modification du fichier, un fichier changé depuis (date de modification ou taille), ou un fichier sain sans mesure de son niveau (`properties` → `loudness`, [#642](https://github.com/dascritch/machincast/issues/642)).
	Si c'est le cas, il lance `Machin_indexer --full-audit --sound N`, par son propre Python et avec sa configuration, dans un processus détaché de sa session, sans fenêtre, et ne l'attend jamais : un indexeur qui plante, ou pas encore fini, ne retarde ni ne bloque la lecture.
	Il le consigne (`info`, `analyse du prochain sonore`) ; une commande qui ne peut pas être lancée donne l'alerte `analyse impossible`.
	Cet audit ne prend aucun verrou : il se fait même pendant une indexation rapide ou un audit complet de toute la base ([§ 6](#6-binaire-indexation)).
	Les sonores s'analysent dans l'ordre où ils joueront : le prochain, ceux à venir, puis, de plus en plus en avance, les fichiers placés dans la liste des événements dont une occurrence touche les six heures suivantes, ou dans leurs séquences (`analysis.files_ahead`), par exemple une émission d'une heure derrière des sonores de moins de trois minutes ; une banque ne dit pas d'avance ce qu'elle jouera.
	Un même sonore n'est pas redemandé avant une heure ; deux analyses tournent à la fois, au plus : la suivante part dès qu'une finit, au pas suivant de la diffusion, qui examine au plus dix sonores par pas.
	Un stream n'est jamais analysé.
	La simulation ne lance aucune analyse.

- Présentation au serveur audio ([#296](https://github.com/dascritch/machincast/issues/296), `machincast.audio.present`) : chaque sortie PipeWire ou PulseAudio dit le nom de son programme (`client-name`, `application.name`), celui de son flux (`media.name`) et l'icône `machincast` (`application.icon-name`, `application.icon_name`), pour PipeWire aussi dans les propriétés du client (`client-properties`) : « MachinCast lecteur », « Antenne » pour Machin player ; « MachinCast interface », « Pré-écoute » pour la pré-écoute ; « MachinCast interface », « Écoute de l'antenne » pour la source du vumètre de l'interface (`pipewiresrc`, `pulsesrc`, [#343](https://github.com/dascritch/machincast/issues/343)), dont la présentation garde les autres propriétés du flux (`stream.capture.sink`) ; « MachinCast installation », « Son de test » pour l'essai de la sortie.
- Identité d'un nœud PipeWire ([#855](https://github.com/dascritch/machincast/issues/855), `machincast.audio.node_name`) : sans nom donné, PipeWire nomme le nœud d'après le processus, « python ».
  `pipewiresink` et `pipewiresrc` reçoivent `node.name`, le nom du programme et celui du flux sans accents ni espaces, `MachinCast_lecteur.Antenne`, et `node.description`, « MachinCast lecteur : Antenne ».
  Les sorties ALSA et PulseAudio n'en ont pas.
	Sans elles, la sortie se présentait sous le nom de l'interpréteur, « Python 3.14 ».
	Le réglage du son de Plasma ne montre qu'une icône du thème : `install.sh` installe celle de MachinCast en `icons/hicolor/512x512/apps/machincast.png` du compte.
	Une sortie ALSA ou factice n'a rien à présenter.
	Dès le début de leur `run`, `Machin_player` et `Machin_interface` se nomment aussi auprès de GLib (`machincast.audio.identify` : `GLib.set_application_name`, et le binaire en `GLib.set_prgname`), pour les clients du serveur audio que MachinCast ne présente pas lui-même, comme celui du `Gst.DeviceMonitor` sous PulseAudio.
	GLib n'accepte qu'un nom d'application par processus : le premier reste, et un nouvel essai, dans un processus qui lance plusieurs binaires comme les scénarios, ne le redonne pas, sans avertissement ([#619](https://github.com/dascritch/machincast/issues/619)).
- Verrou sur le périphérique ([#345](https://github.com/dascritch/machincast/issues/345), `machincast.audio.lock`) : une sortie PipeWire qui vise un périphérique (`target-object`) le garde, par trois propriétés de son flux (`stream-properties`, `audio.LOCK`) : `node.dont-fallback`, jamais de repli sur la sortie par défaut ; `node.linger`, qui attend le périphérique absent au lieu de finir en erreur ; `node.dont-move`, qui refuse un déplacement par le réglage du son du poste.
	Le VU-mètre ([§ 8.1](#81-écran-par-défaut)) verrouille de même sa source.
	Sans verrou, quand le périphérique de l'antenne disparaissait, WirePlumber reliait l'antenne à la sortie par défaut, souvent la pré-écoute.
	Avec le verrou, tant que le périphérique manque, la voie reste en lecture (PLAYING), reliée à rien, sans erreur, et sa position n'avance plus : le sonore reprend où il en était dès que le périphérique revient.
	La garde du lecteur bloqué ne se déclenche donc pas.
	Une sortie sans périphérique (`audio.device` vide), PulseAudio, ALSA ou factice n'a pas de verrou.

### 5.2 Écritures

- `airplay` : une ligne par passage, insérée à son début, puis sa fin remplie (`ended_at`, `played_duration`, `without_incident`), par `machincast.player.saving` ([#17](https://github.com/dascritch/machincast/issues/17), [#674](https://github.com/dascritch/machincast/issues/674)).
	L'artiste et le titre restent ceux du moment du passage, même modifiés entre-temps.
	Au démarrage, avant toute action (`Broadcast.start`, `saving.close_unfinished`), Machin player ferme les passages qu'un arrêt brutal a laissés sans fin : chacun finit au plus tard à la fin de son sonore, s'il a une durée, sinon à son début, jamais après ce démarrage, sans incident faux (`without_incident` à faux), avec un incident `player interrompu` au log : « « Café à minuit », commencé le 2026-10-15 20:00:00, était sans fin : clos au démarrage de Machin player ».
	Une coupure nette n'est pas un incident (`without_incident` vrai) ; une lecture interrompue par une erreur, si.
- `log` : toutes les opérations, normales comme incidents, avec l'heure de l'horloge du binaire.
	Natures déjà consignées : `démarrage` (info), `arrêt` (info), `début d'événement`, `fin d'événement`, `début de séquence` et `fin de séquence` (info, [#153](https://github.com/dascritch/machincast/issues/153)), `coupure nette` (info), `interruption manuelle` (info, [§ 4.9](#49-interruption-manuelle)), `événement avancé` (info, [#257](https://github.com/dascritch/machincast/issues/257)), `sonore expiré` (info), `élément sauté` (info), `reconnexion abandonnée` (info), `blanc` (alerte ; `silence` avant [#291](https://github.com/dascritch/machincast/issues/291)), `événement terminé plus tôt` (alerte), `sortie inaccessible` (alerte), `socket d'état indisponible` (alerte), `fichier modifié` (alerte), `fichier introuvable` (incident), `lecture interrompue` (incident), `lecture bloquée` (incident, [#281](https://github.com/dascritch/machincast/issues/281)), `blanc dans un sonore` (incident, [#122](https://github.com/dascritch/machincast/issues/122)), `flux tombé` (incident), `reprise du flux` (incident), `analyse du prochain sonore` (info) et `analyse impossible` (alerte), [#181](https://github.com/dascritch/machincast/issues/181).
- Débuts et fins à l'antenne ([#153](https://github.com/dascritch/machincast/issues/153), `Broadcast._note_on_air`) : avant chaque passage qui commence, et à l'arrêt, le binaire note, au niveau info et avec l'événement, la fin de la séquence puis de l'événement que le passage ne continue pas, puis le début des siens.
	Un événement commence avec son premier passage (`« Journal », émission, de 20:00 à 20:30`, `« Élections », spécial, depuis 20:00`, `« Continue », fil musical, permanent`) et finit quand un passage d'un autre événement commence, coupure comprise, ou à l'arrêt (`« Journal »`).
	Une séquence (`« Pub », dans « Continue »`) commence avec un passage qui ne suit pas le précédent un élément plus loin dans la même séquence : une séquence qui revient aussitôt recommence.
	Les heures sont celles de l'antenne ; un blanc ne termine rien.
	La simulation les note de même dans son log.
- Démarrages et fins des programmes ([#341](https://github.com/dascritch/machincast/issues/341), [#342](https://github.com/dascritch/machincast/issues/342), `machincast.runs`) : `Machin_indexer`, `Machin_maintenance-db`, `Machin_purge` et `Machin_player`, hors simulation, notent au journal et au log, à chaque lancement (`machincast.cli.launch`, `recording`), leur démarrage, nature `start` (`démarrage`, info) : `Machin_indexer 0.9.0, pid 4812: --full-audit`, puis leur fin, nature `end` (`fin`) : `Machin_indexer, pid 4812: exit code 0`, au niveau info pour le code 0, incident sinon ; une exception qui interrompt le programme donne le code 1, Ctrl-C le code 130. Au démarrage, si le précédent du même programme n'a pas de fin et que son processus ne tourne plus (son pid n'existe plus, ou le démarrage est d'avant celui du poste, `/proc/stat`), un incident `probable crash` (`plantage probable`) le note : `Machin_purge, pid 3920, started on 2026-11-03 12:00, did not log its end`, suivi, s'il a laissé un rapport de crash ([§ 2, Rapports de crash](#rapports-de-crash)), de `; crash report <chemin>`.
	La purge et la maintenance écrivent avec le compte propriétaire de la base, l'indexation et la lecture avec leur rôle ; la lecture garde sa ligne `stop` (`arrêt demandé`) à l'arrêt par Ctrl-C ou SIGTERM, et ne note plus de ligne `start` à elle ([#342](https://github.com/dascritch/machincast/issues/342)).
	Un `systemctl stop` envoie SIGTERM : la fin est notée ; un `kill -9`, le manque de mémoire ou une coupure de courant n'en laissent pas, et le redémarrage du service note le plantage probable.
	Ne notent rien : `Machin indexer --sound N`, que demande `Machin player` avant chaque sonore ; un lancement à la configuration invalide, qui ne sait pas quelle base joindre ; une base injoignable, ce que dit le journal.
	`Machin maintenance-db --keep-open` note sa fin avant de garder son terminal ouvert (`then`).
- `sounds.state` : passage à `expired` ([§ 4.5](#45-sonore-jouable)).

### 5.3 Modules de sortie

| Module | Visibilité | Contenu |
| --- | --- | --- |
| stdout | privé | Sonores lancés : une ligne d'information `à l'antenne : artiste – titre (événement)` par passage qui commence, précédée comme toute ligne de son heure ISO 8601 (`machincast.log`, [#253](https://github.com/dascritch/machincast/issues/253)). Débuts et fins d'événements et de séquences, comme dans le log : `début d'événement : « Journal », émission, de 20:00 à 20:30` ([#153](https://github.com/dascritch/machincast/issues/153)). |
| stderr | privé | Alertes et incidents du log (`alerte : nature : message`), erreurs du binaire. |
| CSV | privé | Airplay, un fichier par jour, nommé avec la date du jour au format ISO 8601. Une ligne par passage terminé : `start;end;duration;artist;title;location;event;sequence;bank;without_incident` (la colonne `sequence`, nom interne de la séquence qui a fait jouer le sonore, depuis [#99](https://github.com/dascritch/machincast/issues/99)), heures `AAAA-MM-JJ HH:MM:SS`, durée `HH:MM:SS`, `yes` ou `no`. En-tête et valeurs en anglais, un format de données qui ne dépend pas de la langue de la session ([#367](https://github.com/dascritch/machincast/issues/367)) ; un CSV écrit avant garde son en-tête français (`debut;fin;…;sans_incident`) ; celui du jour de la mise à jour reçoit sous cet en-tête ses nouvelles lignes, à `yes` ou `no`, et le jour suivant commence un fichier au nouvel en-tête. Séparateur `;`, UTF-8 avec BOM, en-tête à la création ; jamais réécrit. |
| .pls | privé | Les 100 derniers fichiers joués, streams compris par leur adresse, du plus ancien au plus récent, avec artiste et titre ; réécrit à chaque passage. |
| HTML | public | Le sonore à l'antenne et les 20 précédents, du plus récent au plus ancien, avec masquage appliqué et sans emplacement de fichier ; page statique sans JavaScript, rafraîchie toutes les 30 s, réécrite à chaque passage. |

Les fichiers .pls et HTML sont remplacés d'un coup : un lecteur ne voit jamais une page à moitié écrite.
Une sortie qui ne peut pas être écrite est consignée une fois dans le log (`sortie inaccessible`, alerte) et n'arrête pas la diffusion ; elle l'est de nouveau si elle redevient inaccessible après une écriture réussie.
Choix décidés avec le ticket ([commentaire](https://github.com/dascritch/machincast/issues/19#issuecomment-6198038989)).

Un module privé indique tous les sonores.
Un module public applique le masquage ([§ 4.8](#48-métadonnées-publiques-et-masquage)).

### 5.4 Socket d'état

Le binaire expose une socket Unix donnant à l'interface : état de marche, sonore en cours (début, durée, fin estimée, progression), prochain sonore (début et fin estimés, durée, indicateur « sain »), et les 5 sonores à venir après lui ([§ 4.10](#410-playlist-immédiate)).

Mise en œuvre ([#20](https://github.com/dascritch/machincast/issues/20), `machincast.player.state`) :

- **Chemin** : `player.state_socket` dans la configuration ; par défaut, avec le service de diffusion, `/run/machincast/lecture.sock`, dans son répertoire d'exécution, quand le compte y écrit (`machincast.service.shared_runtime`, [#381](https://github.com/dascritch/machincast/issues/381)) : la socket y est en `0660`, au groupe `machincast`, où est le compte de MachinCast, et le répertoire reste celui de tmpfiles.d (`2770`) ; sinon `$XDG_RUNTIME_DIR/machincast/lecture.sock`, ou `/run/user/<uid>/machincast/lecture.sock` sans cette variable, dont le répertoire est en `0700` et la socket en `0600` : seul le compte qui diffuse les lit.
	Une socket déjà ouverte par un autre `Machin player` refuse la seconde diffusion (code de sortie 1, « un autre Machin player diffuse déjà ») ; une socket laissée par un binaire arrêté brutalement est remplacée.
	Une socket impossible à créer pour une autre raison est consignée (`socket d'état indisponible`, alerte), et la diffusion continue sans elle.
- **Protocole** : à la connexion, le binaire envoie le dernier état, puis chaque nouvel état, une ligne JSON en UTF-8 par état.
	Il publie à chaque changement, et au moins chaque seconde pendant un sonore pour la progression.
	Un client lent ou qui se déconnecte ne gêne jamais la diffusion.
- **Demandes** ([#104](https://github.com/dascritch/machincast/issues/104)) : un client peut envoyer des demandes d'interruption manuelle ([§ 4.9](#49-interruption-manuelle)), une ligne JSON en UTF-8 par demande : `{"command": "interrupt", "item": "sound"}`, ou `"sequence"`, ou `"event"`, ou, pour revenir au début du sonore ou de l'événement à l'antenne, `"restart_sound"` ou `"restart_event"` ([#366](https://github.com/dascritch/machincast/issues/366), sans changer la version) ; et, après une session sautée ou rétablie, ou une fiche enregistrée, supprimée ou restaurée ([#266](https://github.com/dascritch/machincast/issues/266)), `{"command": "reread_grid"}`, sans autre champ ([#273](https://github.com/dascritch/machincast/issues/273), [§ 4.10](#410-playlist-immédiate)) ; et `{"command": "advance", "event": 12}`, pour que l'événement suivant publié, d'identifiant 12, commence aussitôt ([#257](https://github.com/dascritch/machincast/issues/257), [§ 4.9](#49-interruption-manuelle)), sans autre champ, l'identifiant étant un entier ; `{"command": "regenerate"}`, sans autre champ, pour refaire le tirage du prochain sonore et des sonores à venir même sans changement de la grille ([#858](https://github.com/dascritch/machincast/issues/858)) ; `{"command": "cut_by_fallback", "event": 5}` et `{"command": "cut_by_feed", "feed": 2}`, pour couper l'antenne par l'événement de secours 5, ou par le stream du feed 2 ([#323](https://github.com/dascritch/machincast/issues/323), [§ 4.9](#49-interruption-manuelle)), de même.
	`{"command": "interrupt", "item": "restart_sequence"}` recommence la séquence à l'antenne, et `{"command": "insert", "sequence": N}` ou `{"command": "insert", "bank": N}` insère après le sonore en cours la séquence N ou un sonore de la banque N ([#530](https://github.com/dascritch/machincast/issues/530)), et `{"command": "insert", "sound": N}` le sonore N ([#675](https://github.com/dascritch/machincast/issues/675)), avec, s'il le faut, `"blank": "before"`, `"after"` ou `"both"`, un blanc de 5 secondes avant ce qui est inséré, après, ou les deux ([#594](https://github.com/dascritch/machincast/issues/594), [§ 4.9](#49-interruption-manuelle)) ; un autre blanc refuse la demande.
	Un fil par client les lit ; la diffusion les traite au début de son pas suivant, dans l'ordre d'arrivée.
	Une demande illisible, inconnue, ou de plus de 4096 octets est ignorée et signalée dans le journal du binaire (`demande ignorée sur la socket d'état`).
	Seul le compte qui diffuse peut ouvrir la socket : il n'y a pas d'autre contrôle.
- **Socket de l'intranet** ([#549](https://github.com/dascritch/machincast/issues/549)) : le binaire ouvre une seconde socket, au même protocole et aux mêmes états, que seul le serveur intranet joint : `player.intranet_socket` dans la configuration ; par défaut, à côté de `player.state_socket` quand la configuration la donne, sinon, avec le service, `/run/machincast-webserver/intranet.sock`, dans le répertoire que tmpfiles.d recrée au compte du service et au groupe `machincast-webserver` (`2750`), la socket en `0660` ; sinon à côté de la socket d'état par défaut, privée au compte.
	Chaque demande y nomme le compte de l'API qui la fait, `"user": "regie"`, obligatoire : le serveur intranet le tient de la session, et le binaire ne le croit que là, où rien d'autre ne se connecte ; sur la socket d'état, une demande qui nomme un compte est ignorée.
	Le log dit, pour chaque action d'antenne demandée, d'où elle vient, et le compte de l'API qui l'a faite (`log.origin`, `log.api_user`).
	Une demande de l'intranet peut aussi donner un identifiant, `"id": "a1"`, de 1 à 64 lettres, chiffres, `_` ou `-` ([#593](https://github.com/dascritch/machincast/issues/593)) : le binaire lui répond, sur la même connexion, entre deux états, par une ligne qui le reprend, `{"version": 3, "reply": "a1", "done": true}`, ou `{"reply": "a1", "done": false, "reason": "no sequence on air"}`, la raison en anglais, que le serveur intranet traduit (`live.ask`, qui attend la réponse 5 secondes au plus).
	Une demande illisible ou inconnue qui donne un identifiant valide reçoit aussi son refus ; sur la socket d'état, une demande qui donne un identifiant est ignorée.
	Un refus d'une demande de l'intranet se consigne au log, au niveau `warning`, avec son origine et son compte, comme une demande faite (`Interruptions._refuse`).
	À l'arrêt, un dernier message `"state": "stopped"` part, puis la socket est fermée et effacée.
- **Version** : le champ `version` vaut 3. Il change quand un champ change de sens ou disparaît ; l'ajout d'un champ ne le change pas.
	Version 2 ([#291](https://github.com/dascritch/machincast/issues/291)) : l'état `silence` de la version 1 s'appelle `blanc`.
	Version 3 ([#359](https://github.com/dascritch/machincast/issues/359)) : les clés, les valeurs d'état et les demandes sont en anglais (`etat` → `state`, `diffusion`, `blanc`, `arret` → `playing`, `dead_air`, `stopped`, `commande` → `command`…).
- **Prochain sonore** : il est réservé dès le début du sonore en cours (décidé en relecture de [#20](https://github.com/dascritch/machincast/issues/20)) : c'est lui qui est joué ensuite, tiré au hasard compris.
	La réservation tombe si un événement coupe la diffusion, si son événement n'est plus actif, ou s'il n'est plus jouable (désactivé, expiré) : le suivant est alors choisi à ce moment-là.
	Une réservation sans rien de jouable ne déclenche pas l'alerte de blanc, qui vient à la fin du sonore en cours.
	Pendant un stream qui s'éteindra à la fin de son événement, le prochain sonore est choisi pour cette fin ([#242](https://github.com/dascritch/machincast/issues/242)) : c'est celui de l'événement qui reprendra l'antenne, et non le stream lui-même, que son émission, qui boucle, redonnerait à son début.

Champs d'un message :

| Champ | Type | Sens |
| --- | --- | --- |
| `version` | entier | Version du format : 3. |
| `timestamp` | date ISO 8601 | Heure de l'état, à l'horloge du binaire. |
| `state` | texte | `playing` (un sonore est sur la sortie), `dead_air` (rien à diffuser) ou `stopped` (dernier message, la diffusion s'arrête). |
| `current` | objet ou `null` | Sonore à l'antenne ; `null` pendant un blanc et à l'arrêt. |
| `blank` | objet ou `null` | Le blanc qu'une insertion a demandé, pendant qu'il dure : `end`, sa fin, date ISO 8601 ; `state` reste `playing` ([#594](https://github.com/dascritch/machincast/issues/594), sans changer la version). `null` sinon. |
| `next` | objet ou `null` | Sonore réservé pour la suite ; `null` s'il n'y en a pas. |
| `next_event` | objet ou `null` | L'événement suivant, celui qu'avancerait la demande `advance` ([#257](https://github.com/dascritch/machincast/issues/257), sans changer la version) : `id`, `name` (nom interne), `priority`, `start` et `end` de son occurrence, en heure murale du poste, sans fuseau (`end` à `null` pour une occurrence sans fin). `null` sans événement suivant dans les sept jours, et à l'arrêt. Cherché au début de chaque sonore, après une demande, à son début, et au moins chaque minute. |
| `outgoing` | objet ou `null` | Pendant un crossfade, le sonore sortant encore audible, avec les mêmes champs que `current` ([#955](https://github.com/dascritch/machincast/issues/955), sans changer la version) ; `current` reste alors le sonore entrant, qui joue déjà. `null` hors superposition. Tant que le sonore entrant n'a pas démarré (son fade-in plus court que le fade-out du sortant, [#823](https://github.com/dascritch/machincast/issues/823)), il reste annoncé dans `next`. |
| `upcoming` | liste d'objets | Sonores prévus après le prochain, dans l'ordre, 5 au plus ([§ 4.10](#410-playlist-immédiate), [#228](https://github.com/dascritch/machincast/issues/228), sans changer la version) ; vide sans prochain sonore, pendant un blanc et à l'arrêt. Chacun a les champs de `next`. |

Champs communs à `current`, `next` et à chaque sonore de `upcoming` :

| Champ | Type | Sens |
| --- | --- | --- |
| `sound_id` | entier | Identifiant du sonore. |
| `type` | texte | `file` ou `stream`. |
| `artist`, `title` | texte ou `null` | Métadonnées de la base, jamais masquées : l'interface est privée. |
| `event` | texte | Nom interne de l'événement qui le joue (ou de l'événement de secours). |
| `lender`, `lender_id` | texte, entier ou `null` | L'événement au nom de qui le sonore passe, quand il prête son nom à l'événement qui le joue ([#399](https://github.com/dascritch/machincast/issues/399), sans changer la version) : nom interne et identifiant ; `null` sinon. Pour le sonore en cours, dès l'heure où le prêt commence ou cesse. |
| `location` | texte ou `null` | Chemin du fichier, ou adresse du stream (directe ou de son feed), comme dans l'`airplay`. Ajouté en relecture de [PR #106](https://github.com/dascritch/machincast/pull/106), sans changer la version. |
| `duration` | nombre ou `null` | Durée en secondes ; `null` pour un stream, dont la durée est inconnue. |
| `estimated_end` | date ISO 8601 ou `null` | Fin prévue, `null` quand la durée ou le début sont inconnus. Pour le sonore en cours qu'un événement coupera, l'instant de la coupure, même pour un stream ([#169](https://github.com/dascritch/machincast/issues/169)). Pour un stream que rien ne coupe, la fin de son événement, où il s'éteint, `null` sans elle ([#242](https://github.com/dascritch/machincast/issues/242)). |
| `event_id` | entier | Identifiant de l'événement ([#144](https://github.com/dascritch/machincast/issues/144), sans changer la version). |
| `event_priority` | texte | Priorité de l'événement, valeur de la base : `breaking` ([#402](https://github.com/dascritch/machincast/issues/402)), `special`, `show`, `background_programming` ou `fallback` ([#228](https://github.com/dascritch/machincast/issues/228), sans changer la version). |
| `event_start`, `event_end` | date ISO 8601 ou `null` | Début et fin de l'occurrence de l'événement, en heure murale du poste, sans fuseau ; `null` pour un fil musical permanent, et pour la fin d'une occurrence sans fin. |
| `sequence`, `sequence_id` | texte, entier ou `null` | Séquence qui joue le sonore, nom interne et identifiant ; `null` hors d'une séquence. |
| `bank`, `bank_id` | texte, entier ou `null` | Banque qui a fourni le sonore ; `null` pour un sonore placé directement dans la liste. |

Champs propres à `current` : `start` (date ISO 8601 du début du passage), `position` (secondes jouées), `progress` (de 0 à 1, `null` pour un stream) et `public_text` ([#144](https://github.com/dascritch/machincast/issues/144)) : ce que la page publique affiche du passage, masquage appliqué ([§ 4.8](#48-métadonnées-publiques-et-masquage)) ; `null` si le passage n'est pas encore dans l'airplay.
`next` et chaque sonore de `upcoming` ont aussi `public_text` ([#858](https://github.com/dascritch/machincast/issues/858)) : ce que la page publique affichera du sonore, masquage appliqué, au nom de l'événement qui lui prêtera le sien ; absent en simulation, sans base.
`buffer` ([#351](https://github.com/dascritch/machincast/issues/351)) : pour le stream d'un feed, sa mémoire tampon, `{"level": 1.2, "target": 2.0}`, ce qu'elle contient et sa durée, en secondes ; `null` sinon.
Comme `position`, il ne suffit pas à republier l'état.
`cut_by` et `cut_by_id` ([#169](https://github.com/dascritch/machincast/issues/169)) : le nom interne et l'identifiant de l'événement qui commencera pendant le sonore et le coupera net ([§ 4.2](#42-transitions)), `null` s'il ira jusqu'à sa fin.
La coupure est cherchée au début du sonore, jusqu'au début de son crossfade de fin ; pour un stream, jusqu'à la fin de son occurrence, et 12 heures au plus.
Le contexte d'un sonore (événement, séquence, banque, texte public) est lu une fois par sonore, pas à chaque message.

Champs propres à `next` et aux sonores de `upcoming` : `blank_before`, 5.0, quand une insertion demande un blanc de 5 secondes avant ce sonore, absent sinon ([#594](https://github.com/dascritch/machincast/issues/594)) ; `estimated_start` (après le blanc, s'il y en a un ; date ISO 8601 : au début du crossfade de fin du sonore précédent s'ils se superposent, à sa fin sinon ; à l'instant de la coupure si un événement coupe le sonore précédent ; après un stream, à la fin de son événement, ou après son crossfade de fin sans superposition ; `null` après un sonore dont la fin est inconnue).
Leur `estimated_end` est l'instant de la coupure si un événement coupera le sonore, sinon son début estimé plus sa durée.
Puis `healthy` (indicateur du [§ 4.6](#46-sonore--sain-) : `true` ou `false`, `null` pour un stream, qui n'est pas testé automatiquement).
Après une coupure annoncée, le prochain sonore est **anticipé** ([#169](https://github.com/dascritch/machincast/issues/169)) : c'est celui que choisira la décision prise à la coupure, si rien ne change d'ici là, tirage au hasard compris.
L'anticipation ne laisse aucune trace : rien n'est consigné, aucune occurrence n'est terminée et le hasard n'avance pas ; c'est la décision prise à la coupure qui choisit le sonore et consigne ce qu'il faut, comme un élément sauté.

Exemple, présenté ici sur plusieurs lignes ; le binaire envoie chaque message sur une seule :

```json
{"version": 3, "timestamp": "2026-10-14T20:00:30+02:00", "state": "playing",
 "current": {"sound_id": 12, "type": "file", "artist": "Les Gaufres", "title": "Café à minuit",
  "location": "/srv/musique/Les Gaufres/Café à minuit.flac", "event": "Fil de jour",
  "start": "2026-10-14T20:00:00+02:00", "duration": 214.5, "estimated_end": "2026-10-14T20:03:34.500000+02:00", "cut_by": null, "cut_by_id": null, "position": 30.0, "progress": 0.14},
 "next": {"sound_id": 31, "type": "file", "artist": null, "title": "Jingle", "location": "/srv/habillage/jingle.flac",
  "event": "Fil de jour",
  "estimated_start": "2026-10-14T20:03:30.500000+02:00", "duration": 8.0, "estimated_end": "2026-10-14T20:03:38.500000+02:00", "healthy": true},
 "upcoming": [{"sound_id": 18, "type": "file", "artist": "Les Gaufres", "title": "Le matin",
  "location": "/srv/musique/Les Gaufres/Le matin.flac", "event": "Fil de jour",
  "estimated_start": "2026-10-14T20:03:38.500000+02:00", "duration": 180.0, "estimated_end": "2026-10-14T20:06:38.500000+02:00", "healthy": true}]}
```

### 5.5 Mode simulation

Sur option de lancement, le binaire simule la diffusion entre deux dates et heures :

- aucune écriture en base, aucune sortie sonore ;
- l'état de départ (positions séquentielles, cycles aléatoires, compteurs de lectures, séquence en cours) est lu depuis `airplay`, puis tenu en mémoire pendant toute la simulation ; les règles sont celles de la diffusion, séquences comprises ;
- une graine (seed) rend le hasard reproductible, notamment pour les tests ;
- la grille est lue une fois pour toute la simulation (`FrozenSchedule`) : en lecture seule, rien ne la change, et la relire à chaque pas coûtait plusieurs milliers de requêtes par journée ([#879](https://github.com/dascritch/machincast/issues/879)) ;
- seules des sorties .csv, .pls et .html sont produites, nommées par défaut avec un préfixe `simulation` suivi des dates de début et de fin, nommage modifiable par paramètre ;
- le .pls et le .html montrent ce que la page publique montrerait, masquage appliqué ; le CSV, interne, garde l'artiste et le titre réels, même masqués, et ajoute la colonne `public_text`, le texte que le public lirait ([#878](https://github.com/dascritch/machincast/issues/878)).

Mise en œuvre ([#21](https://github.com/dascritch/machincast/issues/21), `machincast.player.simulation`, choix notés sur le [ticket](https://github.com/dascritch/machincast/issues/21#issuecomment-6199262518)) :

- **Commande** : `Machin_player --simulation DEBUT FIN [--seed N] [--name NOM] [--directory REPERTOIRE] [--temporary] [--progress]`.
	Les dates sont en ISO 8601, en heure du poste, et la fin suit le début.
	Code de sortie 2 sinon, et pour `--seed`, `--name`, `--directory`, `--temporary` ou `--progress` sans `--simulation`.
	`--temporary`, que passe l'onglet Simulation de l'interface, laisse ses sorties hors de la liste des fichiers créés ([§ 10](#10-installation-et-déploiement), [#652](https://github.com/dascritch/machincast/issues/652)) : des fichiers d'exécution, dans le répertoire temporaire de l'onglet.
	`--progress`, qu'il passe aussi, compte sur la sortie standard la part simulée de la période, en pour cent, une ligne à chaque changement ([#996](https://github.com/dascritch/machincast/issues/996), `player.__main__.Progress`).
- **Aucune écriture en base**, au sens du cahier des charges (« pas une seule entrée ») : la simulation ouvre une seule transaction `REPEATABLE READ, READ ONLY` (`read_only`), annulée à la fin.
	PostgreSQL y refuse toute écriture, et l'état de départ est celui de son ouverture.
- **État en mémoire** : la logique de lecture lit et écrit l'historique par un `Historique` (`machincast.player.history`), la base en diffusion (`IN_DATABASE`) ou la mémoire en simulation (`SimulatedHistory`).
	En mémoire, les passages, le log et les expirations simulés s'ajoutent à ce que la base contient : compteurs de lectures, cycles des banques, dernier élément de chaque événement.
- **Aucune sortie sonore** : `SimulatedEngine` ne crée aucun pipeline GStreamer.
	La diffusion (`Diffusion`, la même qu'à l'antenne) avance d'échéance en échéance : fin prévue d'une voie, début du crossfade de fin du sonore en cours, prochain début ou fin d'une occurrence (`grid.next_change`), fin de la période ; pendant un blanc, toutes les minutes.
- **Durées** : celles de la base.
	Un stream n'est pas contacté et tient jusqu'à la fin de son événement ou jusqu'à une coupure ; une entrée audio, non captée, de même ([#623](https://github.com/dascritch/machincast/issues/623)).
- **Sorties** : `<nom>.csv`, `<nom>.pls` et `<nom>.html` dans le répertoire de `outputs.csv`, ou dans celui de `--directory` ([#37](https://github.com/dascritch/machincast/issues/37)).
	Le nom par défaut est `simulation-AAAA-MM-JJTHHMM-AAAA-MM-JJTHHMM`.
	Ce sont trois fichiers pour toute la période.
	L'artiste et le titre y sont masqués comme sur la page publique ([§ 4.8](#48-métadonnées-publiques-et-masquage)), et l'emplacement de chaque fichier, donné dans les trois, permet de vérifier ce qui est joué (décidé en relecture de [PR #95](https://github.com/dascritch/machincast/pull/95)).
	La page HTML liste les alertes et incidents simulés, puis les passages, avec leur emplacement.
	Les alertes et incidents vont aussi sur la sortie d'erreur, préfixés de `simulation :`.

## 6. Binaire indexation

`Machin_indexer` est déclenché depuis l'interface, par son menu ([§ 8.11](#811-menu), [#38](https://github.com/dascritch/machincast/issues/38)), dans un processus à part avec la fenêtre de son journal (`--window`, [#120](https://github.com/dascritch/machincast/issues/120)), ou depuis un terminal.
Une seule indexation rapide et un seul audit complet à la fois sur une base ([#401](https://github.com/dascritch/machincast/issues/401)) : chacun tient le verrou consultatif de PostgreSQL de son mode (`pg_try_advisory_lock`, `indexer.LOCKS`) pendant tout son passage, et un deuxième du même mode s'arrête aussitôt, sans rien toucher (code de sortie 3, `indexer.ONGOING_CODE`, [#455](https://github.com/dascritch/machincast/issues/455), `indexation refusée : une autre indexation rapide est en cours sur cette base`, ou `un autre audit complet`).
Une indexation rapide et un audit complet tournent donc ensemble, et l'audit d'un sonore nommé (`--sound`, la vérification de l'interface) ne prend aucun verrou.
Deux parcours qui trouvent le même nouveau fichier ne l'enregistrent qu'une fois : chaque enregistrement et chaque rattachement du parcours tient, le temps de sa transaction, un troisième verrou (`pg_advisory_xact_lock`, `directories.DIRECTORIES_LOCK`), que l'autre parcours attend.
Une indexation peut être arrêtée entre deux fichiers ; le travail fait est gardé.
Un cron ou un timer systemd pourra être ajouté plus tard selon les retours du terrain.

### 6.0 Modes d'indexation

Deux modes ([#69](https://github.com/dascritch/machincast/issues/69)).

- **Indexation rapide**, par défaut : un nouveau fichier est enregistré à l'état `preview`, sans être décodé ([§ 6.2](#62-indexation-des-répertoires-de-banques)).
	Seuls les sonores en aperçu, et ceux dont le fichier a changé depuis sa dernière vérification (date de modification ou taille, [#10](https://github.com/dascritch/machincast/issues/10)), sont ensuite décodés et leurs tags lus.
	Pour les autres, seule la présence du fichier est contrôlée : un fichier disparu passe quand même son sonore à `missing`.
	Un sonore `missing` dont le fichier est revenu est décodé, même si sa date et sa taille n'ont pas changé.
	Un fichier jamais vérifié, sans date ni taille enregistrées, n'est pas comparé.
- **Audit complet**, option `--full-audit` : les sonores de type fichier sont décodés, comme décrit ci-dessous ; lui seul mesure les silences ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](#61-vérification-des-sonores-existants-hors-streams)).
	Il saute un sonore déjà audité au même seuil de silence (`audited_at`, `audit_threshold`) dont le fichier n'a pas changé depuis : date de modification au plus égale à celle de l'audit, date et taille égales à celles enregistrées ([#206](https://github.com/dascritch/machincast/issues/206), `check.already_audited`).
	Il ne décode donc que les sonores jamais audités, ceux dont le fichier a changé, et tous après un changement de `silences.threshold`.
	Une ligne d'information compte les sonores sautés (« 120 sonores déjà audités au seuil de -40 dB, aux fichiers inchangés : non décodés ; --force décode tous les sonores ») ; le bilan ne les compte pas parmi les vérifiés.
	Un fichier disparu est toujours repéré.
	La règle vaut pour tout audit complet : général, demandé ou d'un seul sonore.
	**`--force`**, avec `--full-audit` seulement (sinon code 2), décode tous les sonores, comme avant : c'est lui qui repère un fichier abîmé sans que sa date ni sa taille aient changé.
- **Audit demandé** ([#114](https://github.com/dascritch/machincast/issues/114)) : un sonore marqué depuis l'interface (`audit_requested`) est audité en entier par la prochaine indexation, même rapide : décodé, ses silences mesurés au seuil de la configuration.
	Sa marque s'efface quand son fichier est trouvé et vérifié ; l'audit complet et `--sound` l'effacent aussi.
	Un sonore déjà audité au même seuil, au fichier inchangé, n'est pas redécodé : sa marque s'efface quand même ([#206](https://github.com/dascritch/machincast/issues/206)).
- **Un seul sonore**, option `--sound N` ([#181](https://github.com/dascritch/machincast/issues/181)) : seul le sonore N est vérifié, rapidement ou en audit complet, sans parcours des répertoires, sans aucun verrou, même pendant une indexation rapide ou un audit complet ([#401](https://github.com/dascritch/machincast/issues/401)), et sans document d'audit ; ses anomalies vont sur la sortie d'erreur.
	Un sonore inconnu ou un stream est refusé (code 1), `--window` aussi (code 2).
	C'est ainsi que `Machin_player` fait analyser le prochain sonore ([§ 5.1](#51-lecture-audio)).

### 6.1 Vérification des sonores existants (hors streams)

- Type du fichier, avant tout décodage ([#121](https://github.com/dascritch/machincast/issues/121), `machincast.indexer.file_type`) : libmagic lit ses premiers octets, et le type est enregistré dans `mime_type`.
	Un type `audio/…`, ou un conteneur sonore (`video/mp4`, `application/ogg`), est décodé.
	Un type indéterminé (`application/octet-stream`, `inode/x-empty`) aussi : le décodage tranche.
	Tout autre type donne le verdict **non supporté**, sans décodage : sonore `preview`, `active`, `corrupt` ou `unsupported` passé `unsupported`, les autres états conservés.
	Un fichier non supporté qui devient sain repasse `active`, compté parmi les rétablis.
- Décodage complet du fichier (GStreamer), pour s'assurer qu'il n'est pas endommagé ([#7](https://github.com/dascritch/machincast/issues/7)).
	Le fichier est décodé sans être joué, bien plus vite que le temps réel (une dizaine de minutes de son en moins d'une seconde).
- GStreamer est tolérant : la plupart des fichiers tronqués ou corrompus se décodent sans erreur, en un son plus court ou parasité.
	Le verdict repose donc sur trois signes :
	- **introuvable** : aucun fichier à son emplacement ;
	- **illisible** : erreur de GStreamer (fichier qui n'est pas du son, vide, conteneur cassé), aucun son décodé, ou décodage qui ne progresse plus pendant 30 secondes (disque ou partage réseau bloqué).
		Un décodage qui ne produit aucun son en 2,5 secondes est repris depuis le début, jusqu'à six tentatives : `decodebin` se bloque au démarrage d'un AIFF, une fois sur cinq à dix avec GStreamer 1.24 ([#280](https://github.com/dascritch/machincast/issues/280)), environ une fois sur vingt-cinq avec GStreamer 1.28 ([#284](https://github.com/dascritch/machincast/issues/284)), et un disque réseau en veille a ainsi 15 secondes pour répondre ;
	- **endommagé** : rupture de continuité dans le son décodé, signe que le décodeur a sauté des données (constaté en MP3, Ogg, M4A et AAC brut) ;
	- **endommagé** : durée décodée plus courte que la durée annoncée par l'en-tête, au-delà de 75 ms ou de 0,1 % (fichier tronqué ou trames perdues, constaté en FLAC et M4A).
- Limites propres aux formats : des octets altérés dans un WAV passent inaperçus (ni somme de contrôle ni trames) ; un WAV, un Ogg, un MP3 sans en-tête de durée ou un AAC brut (`.aac`, sans durée annoncée) tronqué se décode comme un fichier plus court et sain.
- Fichier sain : la durée décodée, la date de modification et la taille du fichier sont enregistrées ; un sonore `preview` ou `corrupt` devient `active`.
- Le verdict s'écrit sur la ligne du sonore telle qu'elle est à la fin de l'examen, pas telle qu'elle était lue avant ([#561](https://github.com/dascritch/machincast/issues/561)) : un titre saisi ou un sonore désactivé dans l'interface pendant l'examen le restent, et un sonore supprimé ou déplacé entre-temps n'est pas réécrit.
- Silences, en audit complet seulement ([#146](https://github.com/dascritch/machincast/issues/146), `machincast.indexer.decoding`) : un élément `level` de GStreamer, entre `audioconvert` et `fakesink`, relève le niveau crête de chaque tranche de 10 ms, par canal.
	Le début détecté va du début du son décodé à la première tranche dont le canal le plus fort atteint le seuil (`silences.threshold`, -40 dB par défaut) ; la fin détectée, de la fin de la dernière tranche qui l'atteint à la fin du son décodé.
	Un fichier sain enregistre ses silences dans `detected_start` et `detected_end`, `NULL` tous deux s'il n'atteint jamais le seuil, sauf ceux listés dans `edited_fields`.
	Les silences d'un fichier défectueux, ou d'un fichier décodé par l'indexation rapide, ne changent pas.
	Un nouveau seuil vaut donc pour les audits complets suivants, y compris l'analyse au dernier moment ([§ 5.1](#51-lecture-audio)).
- Niveau, en audit complet seulement ([#642](https://github.com/dascritch/machincast/issues/642), `machincast.indexer.loudness`) : le son décodé passe, à 48 kHz en flottants (`audioresample`, `capsfilter`), par `level`, puis par la pondération K de l'ITU-R BS.1770 (deux `audioiirfilter`, aux coefficients de la recommandation).
	La crête absolue est le plus grand échantillon avant la pondération, en dBFS, la référence de la saturation ; la sonie intégrée EBU R128, en LUFS, se calcule avec numpy, sur des blocs de 400 ms qui se recouvrent de 75 %, sous la porte absolue de −70 LUFS puis sous la porte relative, 10 LU sous la sonie des blocs retenus ; les canaux comptent 1, au-delà du troisième 1,41, le LFE d'un 5.1 rien.
	Une sinusoïde de 1 kHz à −23 dBFS sur les deux canaux d'un stéréo, ou à −20 dBFS en mono, fait −23 LUFS (EBU Tech 3341).
	Un fichier sain audité les range dans `properties` → `loudness`, au dixième près, sans toucher aux autres clés ; `integrated` est `null` pour un son plus court qu'un bloc ou qui n'atteint jamais la porte absolue, `peak` pour un silence numérique.
	La crête de chacune des dix secondes qui suivent le silence du début, et qui précèdent celui de la fin, l'accompagne, `start_peaks` et `end_peaks`, avec `start_from` et `end_from` ([#823](https://github.com/dascritch/machincast/issues/823)) : un sonore dont la mesure date d'avant elles compte comme jamais audité, et l'audit complet suivant les mesure.
	Un fichier défectueux, ou décodé par l'indexation rapide, garde sa mesure.
	Un fichier sain audité sans mesure, par une version d'avant elle, compte comme jamais audité : l'audit complet suivant le décode et le mesure, son fichier inchangé ([#646](https://github.com/dascritch/machincast/issues/646)).
- Fichier illisible ou endommagé : signalé sur STDERR, sonore `preview` ou `active` passé `corrupt`.
- Fichier introuvable (supprimé ou déplacé) : signalé sur STDERR, sonore `preview`, `active` ou `corrupt` passé `missing`.
	Un fichier déplacé sera réindexé comme nouveau sonore ; un fichier revenu sain rend son sonore `missing` actif, endommagé, `corrupt`.
- Un sonore `disabled` ou `expired` garde son état ; son fichier défectueux est quand même signalé ([§ 3.1](#sounds), [#66](https://github.com/dascritch/machincast/issues/66)).
- Chaque décodage libère tout ce qu'il a ouvert : une indexation de milliers de fichiers ne garde aucun descripteur de fichier ouvert ([#149](https://github.com/dascritch/machincast/issues/149)).
- Décodeur GStreamer absent pour un format : la vérification s'arrête et indique les paquets à installer, sans changer l'état du sonore, car le fichier n'y est pour rien.
- Date de modification ou taille changée : nouvelle vérification complète, mise à jour de la durée et des tags, **sans toucher aux champs édités à la main**.

### 6.2 Indexation des répertoires de banques

- Parcours récursif de chacun des répertoires de chaque banque ([#9](https://github.com/dascritch/machincast/issues/9)), avant la vérification des sonores, dans le même passage : un nouveau fichier, enregistré à l'état `preview`, est décodé aussitôt après, en indexation rapide comme en audit complet.
- Formats : mp3, AAC en conteneur MP4 (`.m4a`) ou brut en trames ADTS (`.aac`), ogg, flac, wav, reconnus à l'extension `.mp3`, `.m4a`, `.aac`, `.ogg`, `.flac` ou `.wav`, quelle que soit sa casse.
	L'AIFF (`.aiff`, `.aif`) n'est pas pris en charge ([#284](https://github.com/dascritch/machincast/issues/284)) : GStreamer en bloque parfois le démarrage, sans erreur ni son, avec 1.24 comme avec 1.28 (`decodebin`, 44 sur 1 000 ; `playbin`, 36 sur 300 en temps réel ; [mesures](developpement/poste.md#mesurer-les-blocages-de-gstreamer)).
	L'indexation l'ignore, comme une extension inconnue (`protection.INDEXED_EXTENSIONS`) ; un AIFF déjà en base y reste, se joue et se vérifie, sans garantie.
	Il reste un fichier sonore protégé (`protection.SOUND_EXTENSIONS`, [#96](https://github.com/dascritch/machincast/issues/96)).
	L'extension `.mp4`, souvent une vidéo, n'est pas prise.
	Les autres fichiers sont ignorés, ainsi que les fichiers et répertoires cachés (nom commençant par un point, comme les `._*` de macOS).
- Sous-répertoires parcourus dans l'ordre de leur nom ; les liens symboliques vers des répertoires ne sont pas suivis (boucles), sauf le répertoire de la banque lui-même.
	Un répertoire relatif, introuvable ou illisible est signalé sur STDERR avec le nom de la banque ; les autres sont indexés.
- Chaque fichier non encore indexé est ajouté à `sounds` (`preview`, `indexed_at` renseigné), puis rattaché à la banque en fin de liste ; les fichiers d'un même passage dans l'ordre de leur chemin.
	Sa durée et ses tags sont enregistrés par la vérification qui suit.
- L'emplacement est unique : un fichier trouvé par plusieurs banques donne un seul sonore, rattaché à chacune.
	Un sonore trouvé dans le répertoire d'une banque dont il n'est pas membre, par exemple retiré à la main, y est rattaché en fin de liste ; l'interface l'annonce au moment du retrait.
- Durées d'une banque ([#195](https://github.com/dascritch/machincast/issues/195), `machincast.indexer.directories`) : un sonore déjà connu, de durée connue, qui sort des durées minimale ou maximale d'une banque (bornes comprises dans les durées), n'y est pas rattaché.
	Un sonore de durée encore inconnue, un nouveau fichier par exemple, trouvé dans le répertoire d'une banque qui a des durées, n'y est rattaché qu'après la vérification, même arrêtée, s'il est dans ses durées ou que sa durée reste inconnue (`attach_in_waiting`, [#210](https://github.com/dascritch/machincast/issues/210)) : sinon, il n'y passe jamais, sans ligne au journal ni rattachement ou retrait au bilan.
	Après la vérification, chaque indexation, rapide ou audit complet, retire de chaque banque les sonores dont la durée en base est connue et sort de ses durées, qu'ils viennent de ses répertoires ou qu'ils aient été ajoutés à la main (`remove_outside_durations`).
	`--sound N` le fait pour ce seul sonore ; une indexation arrêtée et la vérification des fichiers ajoutés depuis l'interface ne retirent rien.
	La durée comparée est la durée complète en base, même saisie à la main ; un sonore de durée inconnue, un stream par exemple, n'est jamais retiré.
	Seule la ligne de `bank_sounds` disparaît : le sonore reste en base, dans ses autres banques, séquences et événements, et son fichier n'est jamais touché.
	Un retrait libère sa position, sans renuméroter les autres.
- Une transaction par fichier : une interruption garde le travail fait.

#### Tags ([#8](https://github.com/dascritch/machincast/issues/8))

- Les tags sont lus par GStreamer pendant le décodage complet de la vérification, sans autre lecture du fichier : ID3 (MP3), Vorbis comments (Ogg, FLAC), atomes MP4 (M4A), chunk INFO (WAV : artiste, titre, album, genre, année seulement).
- Correspondance : artiste ← artiste ; titre ← titre ; `year` ← date de sortie ; `album`, `album_artist`, `genre`, `composer` ← tags du même nom ; `label` ← organisation (Vorbis `ORGANIZATION`) ou éditeur (ID3 `TPUB`) ; `track` ← numéro de piste.
- L'année vient d'une date, ou d'un horodatage **sans heure** : un horodatage avec heure est une date de création, comme celle qu'un M4A sans date de sortie annonce pour son conteneur, et ne devient jamais l'année du morceau.
- Jeu de caractères ([#826](https://github.com/dascritch/machincast/issues/826)) : un texte valide en UTF-8 est lu en UTF-8, même dans un tag ID3v2 qui se déclare en Latin-1 ; sinon, GStreamer le lit dans le jeu de `GST_TAG_ENCODING`, que l'indexeur fixe à ISO-8859-15 (`machincast.indexer.tags.prefer_fallback_charset`) sans écraser celui de l'exploitant.
	Cela vaut pour ID3v1, ID3v2 et le chunk INFO d'un WAV ; les commentaires Vorbis, UTF-8 par norme, ne sont pas devinés, et un texte invalide y est ignoré avec son tag.
- Textes conformés comme ceux de l'interface ([#108](https://github.com/dascritch/machincast/issues/108), [§ 8](#8-interface-graphique)), puis ignorés s'ils sont vides, au profit du tag suivant ; artiste et titre tronqués à 255 caractères, la limite des colonnes.
- Pour un fichier sain, l'indexeur tient l'artiste, le titre et les clés ci-dessus à l'image des tags : un tag absent vide le champ, sauf s'il a été édité à la main.
	Les tags d'un fichier défectueux ne sont pas lus : les valeurs en base restent telles quelles.

### 6.3 Sorties

STDOUT et STDERR uniquement, plus une sortie texte au format CSV et HTML.
L'indexeur n'écrit pas dans le log.

- STDERR : une ligne par fichier défectueux, en retrait, avec le problème et la conséquence ; son chemin est dans la ligne qui ouvre son analyse, sur STDOUT, juste avant ([#413](https://github.com/dascritch/machincast/issues/413)) (« sonore passé erroné », « état désactivé conservé »).
	Les messages passent par `logging` : anomalies (`warning`) et erreurs (`error`) sur STDERR, informations sur STDOUT.
- Incidents ([#401](https://github.com/dascritch/machincast/issues/401), `machincast.indexer.check`) : chaque sonore est vérifié à part.
	Une erreur imprévue pendant sa vérification est un incident, sur STDERR (niveau `ERROR`) et dans le document d'audit, de verdict `incident` : `  incident, erreur imprévue pendant la vérification : <erreur> ; sonore laissé tel quel`, après la ligne qui ouvre l'analyse du fichier.
	Le sonore n'est pas modifié (ni état, ni date de vérification, ni demande d'audit), et la vérification passe au suivant ; seuls un décodeur absent et une base injoignable arrêtent tout.
	L'examen de chaque fichier (type, puis décodage) tourne dans un fil à part, que la vérification attend au plus 10 minutes (`check.AUDIT_LIMIT`) : au-delà, il est abandonné en incident, `vérification abandonnée au bout de 10 minutes`.
	Le module `signal` ne convient pas : il n'interrompt pas un appel bloqué dans GStreamer, libmagic ou le système de fichiers.
	Le fil abandonné n'écrit rien en base, et se termine seul s'il le peut.
	Le bilan se termine alors par `; N incident(s)`.
- Document d'audit ([#11](https://github.com/dascritch/machincast/issues/11), `machincast.indexer.audit`) : à chaque passage qui va au bout, un `.csv` (séparé par des points-virgules, UTF-8 avec BOM) et un `.html`, dans `/tmp`, nommés avec l'horodatage ISO 8601 du lancement en heure locale, sans fuseau : `/tmp/machincast-audit-2026-10-15T08:15:00.csv`.
	L'heure vient de `machincast.clock`.
	Une ligne par anomalie de fichier : date du passage, chemin (jamais l'identifiant du sonore), verdict, problème, conséquence ; la dernière ligne du CSV, de verdict `bilan`, porte le bilan.
	Aucune opération normale.
	Sans anomalie, le document ne porte que le bilan.
	Ses chemins sont annoncés sur STDOUT, après le bilan ; un document impossible à écrire est signalé sur STDERR, sans changer le code de sortie.
- STDOUT, au fil de l'indexation ([#120](https://github.com/dascritch/machincast/issues/120)) : une ligne par fichier trouvé dans les répertoires des banques (« nouveau sonore, ajouté à la banque … », « rattaché à la banque … » ; pour un sonore de durée encore inconnue, après la vérification, dans les seules banques dont il respecte les durées, ou « nouveau sonore » seul, [#210](https://github.com/dascritch/machincast/issues/210)), par fichier analysé, au début de son analyse (« <chemin> : analyse… », [#413](https://github.com/dascritch/machincast/issues/413) : la dernière de ces lignes nomme le fichier d'un plantage dans le décodeur), suivie de son résultat en retrait, sans le chemin : sain (« sain, Artiste – Titre ; sonore passé actif », « … ; état actif conservé ») sur STDOUT, défectueux ou incident sur STDERR ; et par retrait d'une banque ([#195](https://github.com/dascritch/machincast/issues/195) : « retiré de la banque Jingles, durée 2:01 plus longue que son maximum, 2:00 »), désigné par son chemin.
- STDOUT, à la fin : le mode et le bilan, par exemple « indexation rapide : 3 nouveaux sonores, 1 rattachement, 0 retrait ; 3 sonores vérifiés ; 1 erroné, 0 non supporté, 1 supprimé, 0 rétabli, 3 sortis d'aperçu ».
	Les nouveaux sonores et les rattachements (sonore déjà connu ajouté à une banque) viennent du parcours des répertoires ; les retraits, des durées des banques ([#195](https://github.com/dascritch/machincast/issues/195)) ; les sonores vérifiés sont ceux qui ont été décodés ; les autres nombres comptent les changements d'état.
- Code de sortie : 0 quand la vérification est allée au bout, même si des sonores ont changé d'état : ce sont des anomalies non bloquantes ; 1 si la base est injoignable ou si un décodeur manque ; 2 pour une configuration invalide.

## 7. Wrapper Machin

Script bash `Machin` ([#6](https://github.com/dascritch/machincast/issues/6)) :

```
Machin [--config FICHIER] BINAIRE [OPTIONS…]
Machin logs [OPTIONS DE journalctl…]
Machin [--config FICHIER] tasks
Machin dev | dev-test [--scenarios NOM…] | dev-screenshots [REPERTOIRE]
Machin -h | --help | --binaries
```

- `Machin BINAIRE` appelle `Machin_BINAIRE` (`player`, `indexer`, `interface`, `maintenance-db`, `backup-db`, `restore-db`, `purge`, `grant-read`, `status`, `webserver` ou `prepare` ; noms anglais depuis [#356](https://github.com/dascritch/machincast/issues/356), sans compatibilité avec `lecture` ni `indexation`, ni avec `intranet`, devenu `webserver` depuis [#654](https://github.com/dascritch/machincast/issues/654)) en lui transmettant toutes les options qui suivent, intactes, et se termine avec son code de sortie.
	Le binaire est cherché d'abord dans le venv du projet (`.venv`, à côté du répertoire `bin/` du wrapper, même appelé par un lien symbolique), puis dans le `PATH` : le wrapper prépare ainsi l'environnement, sans qu'il soit besoin d'activer le venv.
- `--config FICHIER` (ou `--config=FICHIER`), placé avant le binaire, lui est transmis, notamment pour les tests.
	Placé après le binaire, il est transmis tel quel.
- `-h` affiche une aide minimale de deux lignes, `--help` l'aide complète.
- `Machin prepare` ([#372](https://github.com/dascritch/machincast/issues/372), `machincast.prepare`) est la prise en main d'une installation neuve : une application graphique indépendante de l'interface, qui écrit dans `machincast.toml` (`created_files`) et, pour les scénarios qui ont des banques, dans la base de production.
	Son assistant a trois pages : la langue des services (`service.language`), le nom de la radio (`metadata.public_text`, obligatoire), puis le scénario d'usage.
	Un scénario qui a des banques ajoute une quatrième page, les répertoires de ses banques, un par banque, qui doivent tous exister.
	Il crée alors, dans la base de production et avec le rôle de l'interface, ses banques aléatoires, chacune sur son répertoire, puis les événements du scénario, leurs éléments dans l'ordre et avec les répétitions du scénario : un fil musical permanent qui enchaîne les banques, ou, pour la syndication, des événements de feeds et de secours.
	Les répertoires ne sont que notés : aucun fichier n'y est lu, ni touché.
	Un répertoire choisi dans un répertoire personnel (`machincast.access.personal_home`), que le service de diffusion ne lit jamais, est signalé sous la liste, avec les banques concernées : l'assistant propose de le placer ailleurs, par exemple dans le répertoire d'accueil des sonores, ou de laisser `install.sh --service` l'y déplacer avec l'accord de l'administrateur (`machincast.personal`).
	Ce signalement ne bloque pas : `Machin prepare` ne déplace jamais un sonore ([#96](https://github.com/dascritch/machincast/issues/96)).
	Après la page du scénario, l'assistant montre, dans cet ordre, celles dont le scénario a besoin : ses options, les adresses de ses feeds, les répertoires de ses banques, puis, pour tout scénario sauf « Sauter l'installation », les plugins que le scénario ne présélectionne pas et qui ne sont pas déjà activés (une case chacun, décochée), et les sorties son.
	Les sorties son sont le bloc des cartes son des préférences (`machincast.interface.sound_cards`) : le type de sortie, les cartes de l'antenne et de la pré-écoute, chacune avec son bouton « Tester » ; elles s'écrivent dans `audio.output`, `audio.device` et `audio.preview`.
	L'antenne peut être sur la sortie virtuelle quand un plugin choisi la permet (`virtual_output`), comme le streaming de la « Webradio ».
	La « Configuration minimale » crée la banque « Music » et le fil « Background programming » qui la joue.
	La « Radio avec un fil musical » et la « Webradio » proposent les mêmes banques, aléatoires, normalisées à −5 LUFS avec une crête à −1 dBFS (réglage propre à la banque du plugin `loudness_normalization`), silences retirés, de 1 à 15 minutes : « Identifiant station » (sans répétition, de 2 secondes à 1 minute), « Musique rotation lourde », « Musique rotation moyenne » et « Musique rotation basse ».
	Seuls l'identifiant station et la rotation lourde demandent un répertoire ; les deux autres banques se remplissent plus tard.
	Le fil « Fil musical » enchaîne la rotation type de [#119](https://github.com/dascritch/machincast/issues/119) : identifiant station, lourde, moyenne, lourde, basse.
	Une page d'options précède les répertoires : le fil de nuit, de 22 h 30 à 6 h 30 tous les jours, avec sa propre banque « Musique rotation de nuit » (décochée par défaut), et le station ID régulier (coché par défaut) : sans lui, le plugin `timely_station_id` n'est pas activé ; avec lui, `machincast.toml` a `[plugins.timely_station_id] bank` sur la banque des identifiants, et le fil musical, comme le fil de nuit, a le station ID régulier.
	La « Syndication de radio ou modulation d'émetteur » active `feed`, `loudness_normalization`, `public_title` et `timely_station_id`.
	Une page des feeds demande l'adresse de chacun, avec son protocole (`http://`…).
	Elle crée trois événements : le fil musical « Flux antenne », dont le seul élément est le stream du premier feed ; l'événement de secours « Flux secours perte du premier flux », avec le stream du second feed ; l'événement de secours « Musiques secours perte du second flux », avec la banque « Musique » et le station ID régulier.
	Chaque événement désigne le suivant comme secours quand un stream de sa liste est perdu (`stream_fallback_event`).
	Ses banques « Musique » et « Identifiant station » (sans répétition, de 2 secondes à 1 minute) sont normalisées à −23 LUFS, crête à −1 dBFS, silences retirés, et demandent leur répertoire.
	La « Sonorisation d'un espace » crée les banques « Couleur musicale », « Musiques à essayer » et « Annonces » (sans répétition), et le fil « Ambiance » : une annonce, deux couleurs musicales, une musique à essayer, puis deux couleurs musicales.
	La base est atteinte avant l'écriture de `machincast.toml` : si elle est injoignable, rien n'est écrit, le code de sortie est 1, et l'installateur relance `Machin prepare`.
	Un scénario (`machincast.prepare.scenarios.Scenario`) a une clé, un nom, une description, les plugins qu'il présélectionne, ses banques et son fil musical ; ils se décrivent dans un fichier Python, que l'installateur édite à la main, et que l'assistant lit.
	Les six scénarios sont « Sauter l'installation » (qui n'écrit rien), « Configuration minimale », « Radio avec fil musical », « Webradio », « Sonorisation d'un espace » et « Syndication de radio ou modulation d'émetteur ».
	`plugins.enabled` garde les plugins déjà activés, puis reçoit ceux du scénario, sans doublon.
	Sur une installation neuve (aucune banque, événement, séquence ni sonore), une page de reprise d'activité suit la langue : le fichier `machincast.toml` et la sauvegarde de la base (`machincast.prepare.recovery`).
	La reprise remet le schéma à neuf, restaure la sauvegarde (`machincast.backup.restore`) et installe le fichier en gardant le `[database]` du poste.
	Une page liste les répertoires de banques dont des sonores actifs manquent sur le disque, sans rien déplacer : aucun fichier sonore n'est touché ([#96](https://github.com/dascritch/machincast/issues/96)).
	`Machin prepare --reset` vide la base et `machincast.toml` (sauf `[database]`), après le mot de passe de l'installateur si le service est installé.
	`Machin prepare --test` déroule les questions sans rien écrire, ni la base ni `machincast.toml` : il dit seulement ce qui serait créé, et la reprise se joue à blanc (le fichier est lu, la sauvegarde n'est pas restaurée).
	`--test` ne va pas avec `--reset`.
	Sans affichage graphique, le code de sortie est 1.
	À venir dans le ticket : les banques et événements des scénarios restants, les plugins en plus, les sorties son, la ré-installation par une sauvegarde, et le lancement par l'installation neuve.
	L'aide d'un binaire s'obtient par `Machin BINAIRE --help`.
- `Machin logs` suit en direct le journal du service de lecture, `machincast.service` (`journalctl --unit=machincast.service --follow`).
	Les options qui suivent sont transmises à `journalctl`, par exemple `--since "1 hour ago"`.
	Le journal d'un service système n'est lisible que par les groupes `adm` (dont fait partie le premier compte créé à l'installation d'Ubuntu) et `systemd-journal` : le compte qui utilise MachinCast doit pouvoir le lire, `install.sh` l'ajoute donc au groupe `systemd-journal`, qui donne la lecture du journal sans les droits d'administration de `adm` (voir [§ 10](#10-installation-et-déploiement)).
- `Machin tasks` ([#455](https://github.com/dascritch/machincast/issues/455)) lance les tâches régulières dues, l'une après l'autre ; le minuteur `machincast-tasks.timer` du service le lance tous les quarts d'heure (voir [§ 10](#10-installation-et-déploiement)).
	Aujourd'hui, la tâche quotidienne : `python -m machincast.schedule claim`, avec la configuration ; code 0, `Machin purge` puis `Machin indexer --full-audit`, la purge en échec arrêtant la tâche ; code 1, rien.
	D'autres tâches peuvent s'y ajouter, et la périodicité du minuteur changer, sans toucher aux unités systemd.
	Il ne prend pas d'argument ; `--config FICHIER`, placé avant, est transmis à chaque tâche.
- `--binaries` liste les binaires, un par ligne ; l'autocomplétion s'en sert.
- Poste de développement ([#77](https://github.com/dascritch/machincast/issues/77)) : `Machin dev` ouvre un sous-shell interactif dans le répertoire de MachinCast, qui lit le `.bashrc` du compte, active le venv, définit `MACHINCAST_DEV=1` et préfixe l'invite de `(MachinCast dev)` ; `exit` en sort, avec son code.
	`Machin dev-test` lance, dans le répertoire de MachinCast, avec le venv en tête du `PATH` et `VIRTUAL_ENV` défini, `ruff check --no-cache .`, `ruff format --no-cache --check .`, `mypy --strict src/`, `shellcheck -x` sur les scripts bash, `pytest` puis `bats tests/wrapper`.
	Il les lance tous, même après un échec, puis affiche un bilan par outil.
	Sans cache, ruff ne garde pas le verdict d'un fichier dont l'ordre des imports dépend d'un autre.
	Un outil absent compte comme un échec, avec un message qui propose `./install.sh --dev`.
	`Machin dev` ne prend pas d'argument.
	`Machin dev-test --scenarios NOM…` ([#408](https://github.com/dascritch/machincast/issues/408)) garde ruff, mypy et shellcheck, mais ne donne à pytest que les modules des fonctionnalités nommées, précédés de ceux de `base`, `language`, `documentation` et `guide`, toujours lancés, chacun une seule fois ; un nom est celui d'un fichier de `tests/features`, avec ou sans `.feature` et son répertoire, et son module est le `tests/test_*.py` qui appelle `scenarios("<nom>.feature")`. bats n'est lancé que si l'un des noms est `wrapper` ; sinon le bilan le dit non lancé.
	`Machin dev-screenshots [REPERTOIRE]` ([#128](https://github.com/dascritch/machincast/issues/128)) refait les captures d'écran du guide de l'antenne dans chacune de ses langues ([#766](https://github.com/dascritch/machincast/issues/766)), dans `doc/fr/captures` et `doc/en/captures`, ou dans les sous-répertoires `fr` et `en` du répertoire donné : `tests/screenshots.py`, lancé par le Python du venv depuis le répertoire de MachinCast, remplit la base de test d'une démonstration dans la langue des captures, ouvre l'interface hors de l'écran à une heure fixe, et enregistre chaque écran en PNG ; il refuse `--config`, et n'ouvre jamais la base de production.
- Codes de sortie : celui du binaire, de `journalctl` ou du sous-shell de `dev` ; pour `tasks`, 0 si rien n'était dû ou si tout a réussi, le code 3 de l'indexeur (un audit déjà en cours) compris, sinon celui de la première tâche en échec, ou de `machincast.schedule` (2 sans répertoire d'état) ; 1 pour `dev-test` si un outil a échoué ou manque ; 2 pour un appel incorrect du wrapper (binaire ou option inconnus, `--config` sans fichier, argument donné à `dev` ou à `tasks`, à `dev-test` autre que `--scenarios`, `--scenarios` sans nom ou avec une fonctionnalité inconnue, plus d'un à `dev-screenshots`, `--config` avec `dev-screenshots`) ; 127 si le binaire, `journalctl` ou le venv est introuvable.

- `Machin maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127), `machincast.maintenance`) entretient la base de production, avec le compte propriétaire de la base, sans endosser de rôle : sauvegarde par `pg_dump --format=plain --no-owner`, en SQL texte ([#922](https://github.com/dascritch/machincast/issues/922)), dans un fichier daté du répertoire des sauvegardes, en `0600`, puisqu'elle garde les empreintes des mots de passe de l'intranet ([#553](https://github.com/dascritch/machincast/issues/553)) (`backup.directory`, le répertoire personnel du compte par défaut, [#347](https://github.com/dascritch/machincast/issues/347) ; ou `--backups`), qui arrête tout si elle échoue ; migrations manquantes, puis vérification que chaque rôle est endossable (`pg_has_role(…, 'SET')`), un rôle manquant étant signalé avec les commandes qui l'autorisent ; `VACUUM (ANALYZE)`.
	`--keep-open` garde le terminal ouvert une fois la maintenance finie : le programme lit l'entrée standard jusqu'à sa fin (fermeture du terminal, `Ctrl-D`) ou `Ctrl-C`, sans réagir à Entrée.
	Code 0 si tout est fait, 1 sinon.
	Aucune sauvegarde n'est effacée.
	La maintenance n'efface rien de la base : c'est le rôle de `Machin purge`.
- `Machin backup-db` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) fait la seule sauvegarde de la maintenance, `maintenance.back_up`, dans le répertoire des sauvegardes ou celui de `--backups` ; code 0 si elle est faite, 1 sinon.
- `Machin restore-db FICHIER` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) réimporte une sauvegarde dans la base de production, avec le compte propriétaire de la base, après trois vérifications, qui la refusent avec le code 1, sans rien modifier :
	un fichier présent, en SQL texte, dont le script crée les tables `_yoyo_migration`, `sounds` et `events` (`backup.recorded_migrations`), qu'il ait été édité ou non ;
	aucune migration inconnue de cette version parmi celles du registre de la sauvegarde, lues dans le `COPY` de cette table : sinon, une version plus récente de MachinCast ;
	une base de production vide, sans relation dans son schéma `public` : une base n'est jamais écrasée.
	Puis le script est rejoué, traduit ligne à ligne, par `psql --single-transaction --set=ON_ERROR_STOP=1` : un échec laisse la base vide ; les objets reviennent au compte, avec les droits donnés aux rôles de MachinCast, qui doivent exister sur le serveur.
	Une sauvegarde d'avant le renommage de Machin intranet en Machin webserver ([#654](https://github.com/dascritch/machincast/issues/654)) donne ses droits à `machincast_intranet` : seules ses lignes de droits (`GRANT`, `REVOKE`, `ALTER DEFAULT PRIVILEGES`) passent à `machincast_webserver` (`backup.Translation`, `admin_queries.FORMER_ROLES`), jamais les données de ses `COPY`.
	Les migrations qui manquent à une sauvegarde plus ancienne sont ensuite appliquées (`maintenance.update_schema`).
	Code 0 si tout est fait, 1 sinon.
- `Machin purge` ([#268](https://github.com/dascritch/machincast/issues/268), `machincast.purge`) efface de la base de production, avec le compte propriétaire de la base, sans endosser de rôle, ce qui précède la limite : l'heure du lancement moins `database.retention` jours.
	Les passages de l'airplay dont la dernière ligne la précède, un passage à cheval restant entier ; les lignes du log ; les sonores, banques, séquences et événements dont `deleted_at` la précède ; les sonores à l'état `missing` dont `missing_at` la précède ; les sessions sautées d'un jour qui la précède ([#273](https://github.com/dascritch/machincast/issues/273)), sans les compter dans le bilan.
	Une seule transaction, qui écrit aussi son bilan dans le log (`purge`), annoncé sur la sortie standard : « purge de la base machincast, au-delà de 60 jours (avant le 21/10/2026 12:00) : 412 passages de l'airplay, 37 lignes du log, 2 sonores, 1 banque, 0 séquence, 1 événement effacés ».
	Aucun fichier ni répertoire n'est touché.
	Code 0 si la purge est faite, 1 si la base est injoignable ou refuse, rien n'étant alors effacé.
- `Machin grant-read` ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.access`) donne au compte du service de diffusion (`machincast.service.ACCOUNT`, `machincast`) la lecture des chemins donnés, ou, sans chemin, des répertoires des banques actives et des fichiers ajoutés hors de ces répertoires, de la base de production (rôle `machincast_interface`) : par `setfacl`, `u:machincast:x` sur les répertoires parents qu'il ne traverse pas, `u:machincast:rX` sur le chemin, récursif avec l'ACL par défaut `d:u:machincast:rX` pour un répertoire.
	Les droits se calculent comme le noyau (`machincast.access.blocking`) : propriétaire, groupe et autres du mode, ACL POSIX (`system.posix_acl_access`), entrée nommée du compte, groupes du compte, masque.
	Il refuse tout changement dans une arborescence sensible (`machincast.access.sensitive_tree`) : un répertoire personnel (`personal_home` : `/home`, sauf `/home/machincast`, `/root`, celui de tout compte humain, liens résolus) ou une arborescence du système (`SYSTEM_TREES` : `/etc`, `/bin`, `/sbin`, `/usr`, `/media`, `/mnt`, `/boot`…, et `/` elle-même) ; rien n'est alors changé.
	Le répertoire d'accueil des sonores, `/opt`, `/srv` et `/var` peuvent recevoir une discothèque (`LIBRARY_TREES`) : leur racine ne change jamais et doit déjà se traverser, et les répertoires du système de `/var` (`VAR_SYSTEM` : `lib`, `log`, `cache`, `spool`…) restent sensibles ; en dessous, la lecture se donne.
	Un répertoire d'un autre compte, ailleurs, est signalé avec la commande `sudo setfacl` d'un administrateur.
	Code 0 quand le service lit tout, 1 sinon ou sans compte du service.
	`--keep-open`, pour le terminal qu'ouvre l'interface.
	Rien d'autre ne change : ni propriétaire, ni droits du groupe et des autres, ni contenu ([#96](https://github.com/dascritch/machincast/issues/96)).
- `Machin banner` ([#517](https://github.com/dascritch/machincast/issues/517)) affiche la bannière de MachinCast : le logo en ASCII, son losange en orange.
	À sa droite, sur la première ligne, le numéro de version ; puis, avec les réponses de `Machin status summary` ([#518](https://github.com/dascritch/machincast/issues/518)) : la radio et le serveur (« Radio FMR · service »), « Machin player : en marche » ou « arrêté » et, quand il diffuse, « En cours : … » et « Suivant : … », l'événement actuel et le suivant.
	Sans le binaire `Machin_status`, seul le numéro de version est à droite, et l'état du service, lu à son unité, est écrit sous le logo.
	Les couleurs ne viennent que sur un terminal, jamais avec `NO_COLOR` ; `install.sh --service` installe `/etc/profile.d/machincast.sh` (`machincast.installation profile`), qui le lance à chaque nouveau shell interactif sur un terminal, et `--remove-service` le retire.
	Le même script met, dans bash, l'état de Machin player en tête de l'invite ([#707](https://github.com/dascritch/machincast/issues/707)) : « [ON AIR] » s'il joue, « [stopped] » sinon, entre crochets compris en blanc brillant gras sur fond rouge, sans couleur avec `NO_COLOR`.
	Il se relit avant chaque invite (`PROMPT_COMMAND`, un seul appel à `systemctl show`) et ne change pas le reste de l'invite, que le `~/.bashrc` du compte règle après lui ; sans l'unité installée, l'invite reste celle du compte.
- `Machin status` ([#518](https://github.com/dascritch/machincast/issues/518), `machincast.status`) répond par une ligne sur la sortie standard, pour un script, une barre d'état ou une supervision.
	`Machin status`, seul, ou `Machin status player`, dit l'état de Machin player : « running » quand une diffusion tourne, sous un compte quelconque, « stopped » sinon ; une simulation n'est pas une diffusion.
	Le code de sortie est 0 s'il tourne, 1 sinon.
	`Machin status summary` ([#517](https://github.com/dascritch/machincast/issues/517)) donne, pour la bannière, une ligne « clé, tabulation, valeur » par réponse : `server`, `radio`, `player` et, quand Machin player diffuse, `now` et `next` ; la base injoignable n'enlève que ces deux dernières.
	`Machin status server` dit « service » quand le service de diffusion est installé, « test » sinon.
	`Machin status radio` donne le nom de la radio, `metadata.public_text`.
	`Machin status event --now`, ou `Machin status event` seul, et `Machin status event --next` donnent l'événement actuel et le suivant, « {début} → {fin} : {nom privé} », aux heures du poste au format `HH:MM`.
	Un fil musical permanent n'a ni début ni fin : l'heure de début est celle où il a pris l'antenne, quand l'événement d'avant s'est terminé, et l'heure de fin celle où il sera interrompu, par le début du suivant ([#518](https://github.com/dascritch/machincast/issues/518)).
	Elles se cherchent dans la semaine d'avant et la semaine d'après ; « `--:--` » dit celle qui n'y est pas.
	Les événements viennent de la grille de la base de production, lue avec le rôle `machincast_interface` : une session sautée est sautée, mais un événement avancé ou terminé à la main, que seul le service de lecture connaît, ne l'est pas.
	Sans événement, rien n'est écrit et le code de sortie est 1 ; 3 si la base est injoignable ; 2 pour un appel incorrect.

Autocomplétion bash (`bash-completion/Machin`) : binaires, `logs`, `dev` et `dev-test`, `--scenarios` après `dev-test` puis les fonctionnalités de `tests/features` et `wrapper`, options du wrapper, fichiers après `--config`, options d'un binaire lues dans son aide, options courantes de `journalctl` après `logs`.

Le wrapper n'est pas copié dans le venv : en développement, il s'appelle par `bin/Machin`.
`install.sh` installe le wrapper et l'autocomplétion pour tout le système (voir [§ 10](#10-installation-et-déploiement)).

## 8. Interface graphique

Python, PySide6 (Qt 6.10.2, version de Kubuntu 26.04 LTS).

**Style du bureau** ([#728](https://github.com/dascritch/machincast/issues/728), `machincast.interface.desktop_style`) : sous KDE (`XDG_CURRENT_DESKTOP`), l'interface se dessine par les greffons de Qt du système, le style (Breeze, ou celui que choisit le compte) et le thème de Plasma, `plasma-integration` : menus, survols, espacements, police, icônes et sélecteur de fichiers sont ceux des applications de KDE.
Le Qt de PySide6, installé par pip, ne les cherche pas dans le système : `desktop_style.install` ajoute leur répertoire aux siens (`/usr/lib/<architecture>-linux-gnu/qt6/plugins`), en dernier, avant la création de l'application.
Ils se lient à l'ABI interne de Qt, qui change à chaque correctif : ils ne servent qu'à la version exacte du Qt de PySide6, que `pyproject.toml` fixe à celle de Kubuntu : le système doit avoir `libQt6Core.so.6.10.2`.
À une autre version, ils empêcheraient l'interface de s'ouvrir : elle garde alors Fusion, le style de Qt, et le journal le dit (« Style de KDE non chargé : le système n'a pas Qt 6.10.2 »).
Les autres bureaux gardent Fusion ; `QT_STYLE_OVERRIDE=Fusion` le force sous KDE.
**Survol** (`machincast.interface.row_hover`) : dans un tableau qui se choisit par lignes, le survol teinte la ligne entière, et non la seule cellule sous la souris ; Fusion n'en dessine aucun.
**Blocs titrés** (`machincast.interface.sections`, qu'appelle `forms.align`), dépliables ou non, sous tout style : sans cadre ; leur titre, à gauche, en gras ([#996](https://github.com/dascritch/machincast/issues/996)), à la taille des autres textes, puis un trait jusqu'au bord, comme les sections des applications de KDE ; Breeze centrerait ce titre, et le grossirait.
Celui qui a le focus est souligné, dans la couleur de mise en évidence du thème.
Un bloc dépliable a devant son titre la flèche du style, vers le bas déplié, vers la droite replié ; replié, son résumé suit son titre, en maigre, et se coupe par « … », sans élargir l'écran, s'il est plus long que le bloc.
Sur l'onglet Antenne, des lignes verticales séparent « Sonore en cours », « Antenne » et « Prochain sonore », et leurs titres n'ont pas de trait (propriété `untraced` de l'écran .ui).
Ailleurs, un trait vertical sépare deux colonnes tant qu'elles sont côte à côte ([#996](https://github.com/dascritch/machincast/issues/996), `scrolling.separate`) : fiches d'un événement, d'un sonore, d'une banque et d'une séquence, réglages par défaut des préférences, fenêtre du plugin « Push ».
Il disparaît dans une fenêtre trop étroite, où elles passent l'une sous l'autre.
Les autres encarts gardent le titre de leur style.
**Formulaires** (`machincast.interface.forms`) : un intitulé est à la hauteur du texte de son champ, même plus haut que lui ou suivi d'un bouton ; des cases à cocher en intitulés s'alignent à gauche, l'une sous l'autre.
Les intitulés du sonore en cours et du prochain sonore s'alignent aussi à gauche ; ailleurs, le style les place, à droite sous KDE.
**Onglets** (`machincast.interface.tab_widget`) : le titre de l'onglet ouvert n'est souligné que si la barre d'onglets a reçu le focus du clavier.

**Conformation des textes** ([#108](https://github.com/dascritch/machincast/issues/108), `machincast.conformation.conform`) : les noms (interne et public) des événements, séquences, banques et feeds, l'artiste, le titre et les métadonnées musicales des sonores saisis dans une fiche sont conformés à l'enregistrement : tout espace Unicode (tabulation, retour à la ligne, espace insécable, espace fine…) devient une espace simple, les espaces de début et de fin sont retirées et jamais deux ne se suivent ; les caractères de contrôle, les sélecteurs de variante, les caractères spéciaux (U+FFF0 à U+FFFF), les caractères à usage privé, les caractères non attribués et les espaces sans largeur (U+200B, U+FEFF) sont supprimés.
Rien d'autre n'est changé : accents, écritures non latines et emoji restent tels quels.
Les chemins et les adresses ne le sont jamais.
Une fiche compare des textes conformés : un texte relu tel qu'en base, non conforme, n'est pas une modification.

**Intention des actions** ([#294](https://github.com/dascritch/machincast/issues/294), `machincast.interface.intents`) : un bouton, une entrée de menu, général ou contextuel, ou la réponse d'une question commence par ➕ quand il ajoute des lignes à un tableau (« ➕ Ajouter des sonores… », « ➕ Ajouter à des banques… », « ➕ Ajouter » du choix), par ➖ quand il en retire (« ➖ Retirer l'élément », « ➖ Retirer de banques… », « ➖ Retirer quand même »), par ❌ quand il supprime une fiche, ou le confirme (« ❌ Supprimer… », « ❌ Supprimer »).
L'emoji est dans le texte, suivi d'une espace : sa couleur est celle de la police d'emoji du poste, sans teinte propre, Qt ne colorant pas une partie du texte d'un bouton.
Les titres des fenêtres et des questions n'en ont pas (`Action.title`, `without_intent`).

### 8.1 Écran par défaut

- Heure actuelle.
- État du binaire lecture (en marche ou non).
- Un seul tableau des sonores, dans l'ordre du temps ([#617](https://github.com/dascritch/machincast/issues/617)) : les 5 prochains ([§ 4.10](#410-playlist-immédiate)), ceux à l'antenne, en couleurs de lecture, puis les 10 derniers passés de l'airplay ([#244](https://github.com/dascritch/machincast/issues/244)) ; l'airplay sur plusieurs heures est dans son propre onglet.
- Sonore en cours mis en avant : adresse d'un stream, heure de début, durée totale, heure de fin estimée, temps qui reste, dans un cartouche ; pour un fichier, sa frise, le cartouche en son milieu.
- Juste à côté, le prochain sonore : adresse d'un stream, heures de début et de fin estimées, durée, indicateur « sain ».
	Le sonore en cours et le prochain sonore se partagent également la largeur de l'écran, de part et d'autre de la colonne de l'antenne ([#24](https://github.com/dascritch/machincast/issues/24)) ; un titre ou un nom d'événement trop long passe à la ligne (demandé en relecture de [PR #106](https://github.com/dascritch/machincast/pull/106)).
- Pour un stream, durée et heure de fin affichées comme inconnues.
- VU-mètre et bargraph de la sortie sonore (indisponibles avec la sortie ALSA).

Mise en œuvre ([#23](https://github.com/dascritch/machincast/issues/23), `machincast.interface.default_screen`) :

- **État, sonore en cours et prochain sonore** : de la socket d'état ([§ 5.4](#54-socket-détat)), par `machincast.interface.state.StateClient`, un `QLocalSocket` dans la boucle d'événements de Qt.
	Sans socket, ou quand elle se ferme, le binaire lecture est « À l'arrêt » et le client retente la connexion chaque seconde.
	Un message illisible est signalé sur la sortie d'erreur et ignoré.
- **Statut coloré** ([#495](https://github.com/dascritch/machincast/issues/495), `machincast.interface.broadcast_status`) : l'état de la diffusion a en permanence un liseré de 2 px, rouge (`#c62828`) quand le service de diffusion est installé, vert (`#2e7d32`) sans lui, pour une diffusion d'essai.
	« En diffusion » prend aussi ce fond, et le texte blanc ou noir dont le rapport de contraste du WCAG 2 avec lui est le plus grand.
	Le titre de la fenêtre est « MachinCast », suivi du témoin de l'onglet Antenne (🟩 ou 🟥) en diffusion et pendant un blanc à l'antenne, de « ⛶ » à l'arrêt, puis du nom de la radio, `metadata.public_text` ; tous deux suivent l'état du service et celui de la diffusion (`MainWindow.show_status`).
- **Témoins des zones** ([#793](https://github.com/dascritch/machincast/issues/793), `DefaultScreen._show_marks`) : le titre de la colonne de l'antenne commence par le témoin du titre de la fenêtre (`DefaultScreen.mark_on_air`, [#322](https://github.com/dascritch/machincast/issues/322)) : « ⛶ » sans diffusion, « 🟩 » en diffusion sans le service installé, « 🟥 » avec lui.
	« Sonore en cours » commence par « 🟥 » quand la diffusion joue un sonore, « ⛶ » sinon ; « Prochain sonore », par « 🟥 » quand il a déjà commencé, en fondu sous le sonore en cours (son début estimé est passé), « ⛶ » sinon.
- **Airplay** : le ou les passages en cours, puis les 10 derniers passés, même anciens (`airplay.LAST_LIST`, [#244](https://github.com/dascritch/machincast/issues/244)), dans le tableau des sonores.
	Lu en base avec le rôle de l'interface (`machincast.interface.airplay.read_airplay`), à l'ouverture, puis seulement quand la socket annonce un autre sonore en cours (ou aucun) que celui que la table connaît.
	Jamais en boucle.
	Chaque relecture le dit (`DefaultScreen.reread_airplay`), et l'onglet Airplay ouvert se relit aussi.
	Artiste et titre toujours affichés : l'interface est privée.
- **Encart dépliable** ([#244](https://github.com/dascritch/machincast/issues/244), `machincast.interface.expandable`) : « Sonores : les 5 prochains, à l'antenne, et les 10 derniers » se replie d'un clic sur son titre, comme les encarts des fiches ; déplié par défaut, replié il le reste pour le compte, dans les réglages des vues (`accueil/encarts-replies`).
- **Onglet Airplay** ([#244](https://github.com/dascritch/machincast/issues/244), `machincast.interface.airplay_tab.AirplayScreen`) : fermé au lancement, unique, il s'ouvre par « Affichage → Ouvrir l'onglet Airplay » et se ferme par sa croix ; son icône est celle de l'airplay.
	En haut, « Dernières heures », de 1 à 744 (un mois), 12 par défaut : le nombre d'heures montré, retenu pour le compte (`onglet-airplay/heures`).
	**Archives** ([#629](https://github.com/dascritch/machincast/issues/629)) : à gauche, « Aujourd'hui », coché au départ ; décoché, il remplace « Dernières heures » par deux moments, « Du » et « Au » (`since`, `until`, `AirplayScreen.period`), affichés en ISO 8601 (`yyyy-MM-ddTHH:mm`), d'abord les dernières heures jusqu'à maintenant.
	Le début va de maintenant moins la durée de péremption (`database.retention`, au-delà de laquelle Machin purge efface l'airplay) à maintenant ; la fin, du début à maintenant, et suit le début s'il la dépasse.
	La table montre les passages commencés entre eux, la fin comprise jusqu'à la dernière seconde de sa minute (`read_airplay(..., until=)`), le début et la fin de chaque passage en date et heure, séparées d'une espace comme partout dans l'interface (`display.dated_hour`, `2026-10-16 18:00:00`) ; l'export en fait autant (`read_plays(..., until=)`), sous le nom proposé `airplay-AAAA-MM-JJ-HHMM-AAAA-MM-JJ-HHMM.csv`, le titre de la page HTML « Airplay du 2026-10-15 19:00 au 2026-10-16 19:00 ».
	Recocher « Aujourd'hui » revient aux dernières heures ; les deux moments ne sont pas retenus.
	La table a les colonnes de l'airplay de l'onglet Antenne, dans le même ordre (vue `onglet-airplay`), du plus récent au plus ancien ; double-clic vers les fiches et « Pré-écoute… » au clic droit, comme dans l'onglet Antenne.
	Elle se relit à l'ouverture, à chaque réglage, quand l'onglet Antenne relit son airplay, et par F5.
	**Filtre et tri** ([#393](https://github.com/dascritch/machincast/issues/393)) : comme l'onglet des Incidents, un champ « Filtrer… » en haut ne garde que les passages dont une colonne contient le texte, sans majuscules ni accents (`FilterWithoutAccents`, par-dessus le modèle), et un compte, « n passages », ou « n passages sur N » avec un filtre.
	Un clic sur le titre d'une colonne la trie, par une clé de tri (rôle `SORT`, `_sort_keys`) : le début et la fin par leur instant, un passage en cours en dernier pour la fin ; la durée en secondes, un passage en cours avant les autres ; les autres colonnes par leur texte sans accents.
	À l'ouverture, aucune colonne n'est triée : l'ordre est celui de la base, du plus récent au plus ancien.
	Le clic droit et le double-clic suivent la ligne, triée ou filtrée.
	« Exporter… » relit en base les passages montrés (`outputs.read_plays`, avec `depuis`), et les enregistre au format du filtre choisi (`dialogs.choose_export`, `machincast.interface.export_airplay`), sous le nom proposé `airplay-AAAA-MM-JJ-HHMM-12h.csv`, qui reçoit l'extension du format s'il ne l'a pas : un export ne remplace jamais un fichier sonore ([#96](https://github.com/dascritch/machincast/issues/96)).
	Chaque format donne les informations privées et publiques du passage : l'artiste, le titre et l'emplacement, et le texte public tel que la page publique l'affiche, masquage de la configuration appliqué ([§ 4.8](#48-métadonnées-publiques-et-masquage)) :
	- **CSV** (« Tableur CSV ») : UTF-8 avec BOM, séparateur `;`, en-tête `start;end;duration;artist;title;public_text;location;event;sequence;bank;without_incident`, `yes` ou `no` pour `without_incident` ([#367](https://github.com/dascritch/machincast/issues/367)), heures et durées comme le CSV de la diffusion ([§ 5.3](#53-modules-de-sortie)), du plus récent au plus ancien ;
	- **HTML** (« Page HTML ») : une page autonome, sans JavaScript, au tableau des mêmes colonnes, « Incident » à `oui` pour un passage qui en a eu un ;
	- **M3U** (« Liste de lecture M3U ») : `#EXTM3U`, puis du plus ancien au plus récent, comme le .pls, pour chaque passage qui a un emplacement : `#EXTINF:` sa durée diffusée (`-1` inconnue) et son artiste et titre, son texte public en commentaire (`# texte public : …`), et son emplacement.

	La barre d'état dit où l'export est enregistré (« Airplay exporté dans … »), ou pourquoi il ne l'a pas été.
- **Inconnus** : un stream a sa durée et sa progression « inconnue », et son indicateur « sain » « non testé ».
	Un stream qui finit avec son événement a pour horaire « 19:00:00 → 20:00:00 (fin de l'événement) », et le temps qui lui reste jusqu'à cette fin ([#242](https://github.com/dascritch/machincast/issues/242)) ; sans fin d'événement, « 19:00:00, durée inconnue », et le début estimé du prochain sonore est « inconnu ».
- **Disposition** ([#144](https://github.com/dascritch/machincast/issues/144)) : en haut, l'heure seule, à la seconde, dans la police des horloges, DSEG7 Classic en italique et en gras ([#732](https://github.com/dascritch/machincast/issues/732), `display.counter`), la date du jour en infobulle (demandé avec [#191](https://github.com/dascritch/machincast/issues/191)), le texte public du sonore en cours entre guillemets (champ `public_text` de la socket, `—` sans texte) et l'état ; puis l'événement à l'antenne et ses heures (« de 20:00 à 22:00 », « depuis 19:00 » sans fin, « permanent » pour un fil musical).
	Le bandeau ne montre que ces valeurs, sans intitulé : l'infobulle de l'état dit « État de Machin player », celle de l'événement « Événement à l'antenne » ([#191](https://github.com/dascritch/machincast/issues/191)).
	Joué au nom d'un autre événement ([#399](https://github.com/dascritch/machincast/issues/399), champs `lender` de la socket, `DisplayedSound.shown_event`), l'événement d'un sonore se dit « Continue, au nom de « Matinale » », dans le bandeau, pour le sonore en cours, le prochain et les sonores à venir.
	Pour un sonore à venir, le prêt est celui que l'ordonnanceur lit à l'heure où il commencera (`Scheduler.lender_at`, [#858](https://github.com/dascritch/machincast/issues/858)) : il porte le nom de l'émission avant que le prêt ne commence, pas seulement une fois à l'antenne.
	Chaque sonore a, une ligne par information, son événement, sa séquence, sa banque (`—` sans), son horaire sur une ligne (« 20:00:00 → 20:03:34 (3:34) », « 20:00:00, durée inconnue » pour un stream) et, pour un stream seulement, son emplacement ([#344](https://github.com/dascritch/machincast/issues/344)), qui compte quand le flux tombe, et, sous lui, pour le stream d'un feed en cours, sa **mémoire tampon** ([#351](https://github.com/dascritch/machincast/issues/351)) : une barre remplie de ce qu'elle contient, « 1,2 s sur 2 s » (champ `buffer` de la socket), cachée pour tout autre sonore ; pour le stream d'une entrée audio, en cours ou prochain, à sa place, « Entrée » et le VU-mètre de l'entrée ([#625](https://github.com/dascritch/machincast/issues/625), `InputLevel`, `DefaultScreen.input_levels`), qui l'écoute comme celui des paramètres du service, son périphérique en infobulle, ou dit qu'elle est introuvable ; « Tester le flux » ne s'y propose pas ; celui d'un fichier, information technique, se copie au clic droit.
	Le clic droit sur le sonore en cours (`DefaultScreen.ongoing_menu`) et sur le prochain (`next_menu`, après ses entrées), sur une ligne des sonores à venir, de l'airplay de l'onglet Antenne ou de l'onglet Airplay (`default_screen.line_menu`, après « Pré-écoute… ») finit par l'emplacement (`display.offer_location`) : « Copier l'emplacement » (presse-papiers du bureau) et « Ouvrir le dossier » (`dialogs.open_folder`, le navigateur de fichiers, sans rien modifier) pour un fichier, « Copier l'URL du feed » pour un stream.
	L'emplacement d'une ligne de l'airplay est celui recopié au passage (`airplay.location`) : une ligne d'un sonore supprimé depuis n'a que lui ; un chemin absolu est un fichier, le reste l'adresse d'un stream (`display.is_stream_location`).
	Rien sans emplacement connu.
	Le temps qui reste au sonore en cours, sans intitulé, à la seconde entamée : « reste 3:05 », dans un cartouche, ses chiffres dans la police des horloges, en gras ([#732](https://github.com/dascritch/machincast/issues/732), [#793](https://github.com/dascritch/machincast/issues/793), `machincast.interface.cartouche`), sur un fond qui le garde lisible : au milieu de la frise d'un fichier (`Timeline.legend`), seul pour un stream, qui n'a pas de frise ni de barre de progression (`DefaultScreen.ongoing_cartouche`).
	**Rafraîchissement** ([#801](https://github.com/dascritch/machincast/issues/801)) : l'heure, le temps qui reste et le décompte du prochain sonore se rafraîchissent tous les dixièmes de seconde, sur un minuteur précis (`REFRESH`) ; en diffusion, le temps qui reste part de la position du dernier état de Machin player, avancée du temps passé depuis à l'horloge de l'interface (`DefaultScreen._show_rest`) : ses états, publiés à peu près chaque seconde, ne font que le recaler, et aucune seconde ne saute.
	**Décompte du prochain sonore** ([#793](https://github.com/dascritch/machincast/issues/793), `DefaultScreen.countdown`) : en diffusion, « début dans 0:08 », dans un cartouche, au milieu de la frise d'un fichier, seul pour un stream (`DefaultScreen.next_cartouche`), quand il reste au plus `interface.next_countdown` secondes avant son début estimé (10 par défaut, de 0 à 60), ou toujours (`"always"`) ; il avance avec l'horloge, et s'efface au début du sonore.
	Les préférences de l'interface le règlent, page « Interface » : « Décompte du prochain sonore », une case « toujours » ou un curseur de 0 à 60 secondes, à la seconde.
- **Frises** ([#230](https://github.com/dascritch/machincast/issues/230), `DefaultScreen._show_timeline`) : un fichier, en cours ou prochain, a la frise de la pré-écoute ([§ 8.3](#83-écran-de-détails-dun-sonore), `machincast.interface.timeline`), non interactive (`Timeline(interactive=False)`) : aucun clic, glissement ni touche n'y demande de position, et elle ne prend pas le focus.
	Elle montre les curseurs de la pré-écoute, sans qu'on puisse les prendre ([#934](https://github.com/dascritch/machincast/issues/934), `Plan.sliders`, `Timeline.show_sliders`, `Timeline(locked=True)`) : le début et la fin joués, grands crochets rouges, la fin du fade-in et le début du fade-out.
	À droite de l'horaire du sonore, `DefaultScreen._show_gain` montre, pour un fichier, le gain appliqué (`properties` → `applied_gain`, lu avec le plan, `Plan.gain`) en dB signé, « Gain +2,3 dB », s'il n'est pas nul, dans un champ à part (`ongoing_gain`, `next_gain`) aligné à droite de la ligne d'horaire, sous les boutons à icônes ([#941](https://github.com/dascritch/machincast/issues/941)).
	Un stream n'a pas de frise : son cartouche est à sa place.
	Frise et cartouche sont en tête de chaque sonore, au-dessus de son titre : les deux frises sont au même niveau, et le contenu des deux sonores se tasse vers le haut.
	Le VU-mètre de l'antenne prend toute la hauteur de sa colonne que lui laissent ses voyants, celle que les frises donnent à la ligne des sonores.
	Son plan est celui que la diffusion joue (`read_plan`) : silences retirés si le sonore ou la banque qui l'a fourni (`bank_id` de la socket) active la détection, crossfades selon les règles de cette banque, puis les crossfades par défaut des paramètres du service, et leurs positions des fondus ([#234](https://github.com/dascritch/machincast/issues/234)), comme `machincast.shared.fades.crossfade` ; l'infobulle d'un crossfade qui ne vient pas du sonore dit d'où il vient (« imposé par la banque », « de la banque », « défaut »).
	Il se lit une fois par sonore et par banque, pas à chaque état publié ; une base injoignable laisse la frise sans plan, avec sa forme d'onde.
	La tête de lecture du sonore en cours suit `position`, comptée depuis le début de sa lecture, que les silences et la position du fade-in placent ([§ 5.1](#51-lecture-audio), [#234](https://github.com/dascritch/machincast/issues/234)) ; celle du prochain n'en a pas, sauf pendant un crossfade : le sortant reste alors à gauche et l'entrant, qui joue déjà, est à droite avec sa tête de lecture, et le sonore d'après en tête des à venir ([#955](https://github.com/dascritch/machincast/issues/955)).
	Cette tête, que le fondu ne laisse lire que quelques secondes tout près du début, est mise en évidence : plus épaisse que celle du sonore en cours.
	Toute tête de lecture reste dans le cadre de la frise, même à 0 seconde.
	La forme d'onde se calcule en tâche de fond, une fois par sonore et par fichier : celle du prochain sonore sert encore quand il passe à l'antenne ; un minuteur de 100 ms la relève tant qu'un calcul est en cours, et seules restent celles des deux sonores montrés.
	Les deux calculs de l'onglet Antenne se font l'un après l'autre, celui du sonore en cours d'abord, pour ne pas geler l'interface à l'ouverture ([#943](https://github.com/dascritch/machincast/issues/943)).
	Le fichier est celui de l'`emplacement` de la socket : un fichier introuvable depuis le poste de l'interface le dit sur la frise.
- **Tableau des sonores** ([#228](https://github.com/dascritch/machincast/issues/228), [#617](https://github.com/dascritch/machincast/issues/617), `DefaultScreen._fill_sounds`) : un seul tableau, dans l'encart « Sonores : les 5 prochains, à l'antenne, et les 10 derniers », dans l'ordre du temps, le plus vieux en bas :
	- les 5 prochains sonores (`UPCOMING`), le plus lointain en haut : le prochain sonore annoncé, puis ceux que publie la socket après lui (champ `upcoming`) ; ils suivent chaque état publié, et disparaissent pendant un blanc et à l'arrêt ;
	- le ou les sonores à l'antenne, les passages de l'airplay sans fin, en couleurs de lecture ([#793](https://github.com/dascritch/machincast/issues/793), `_on_air_colours`, à la place du liseré rouge de [#617](https://github.com/dascritch/machincast/issues/617)) : « Début », « Fin », « Durée » et « Incident » en blanc sur rouge (`ON_AIR_RED`, « Début » depuis [#858](https://github.com/dascritch/machincast/issues/858)), « Artiste », « Titre », « Événement », « Séquence » et « Banque » en couleurs inversées, le texte du tableau en fond et son fond en texte ; sans étiquette « LIVE » ([#674](https://github.com/dascritch/machincast/issues/674), retirée par [#678](https://github.com/dascritch/machincast/pull/678)) ;
	- les 10 derniers passages finis de l'airplay, du plus récent au plus ancien.
	Le tableau ne remonte jamais avant le dernier lancement de Machin player, sa ligne `start` du log (`airplay.last_launch`, [#674](https://github.com/dascritch/machincast/issues/674)) : le service arrêté ou tout juste lancé, rien d'avant n'y paraît.
	Il se relit à chaque changement d'état de Machin player (arrêt, démarrage, blanc) et de sonore en cours, au début et à la fin de la lecture d'un sonore, jamais en boucle.
	Machin player écrit la fin d'un passage après avoir annoncé le sonore suivant, ou à la fin d'un fondu : tant qu'un passage à l'antenne n'est pas le sonore en cours (`DefaultScreen.stale_plays`), le tableau se relit toutes les 2 secondes (`AIRPLAY_RECHECK`), 15 fois au plus après chaque changement (`AIRPLAY_RECHECKS`, [#793](https://github.com/dascritch/machincast/issues/793)).
	Chaque ligne porte sa sorte (rôle `KIND` : `coming`, `on_air`, `played`).
	Le tableau ne se trie pas : l'ordre du temps est le seul.
	Ses colonnes sont celles de l'airplay : début et fin, estimés pour un sonore à venir (`en cours` pour un sonore à l'antenne), durée, artiste, titre, événement, séquence, banque, « Nom public diffusé » ([#858](https://github.com/dascritch/machincast/issues/858), ce que les auditeurs lisent ou liront du passage, masquage appliqué : pour un passage passé, `DisplayedPlay.public_text`, calculé par `outputs.shown_text` avec la configuration `[metadata]` ; pour un sonore à venir, le champ `public_text` de la socket d'état), et « Incident », `oui` pour un passage qui en a eu un, `pas sain` pour un sonore à venir dont le fichier a posé problème ([§ 4.6](#46-sonore--sain-)) ; elles se règlent et se retiennent comme celles de tout tableau (`Colonnes`, vue `accueil-sonores`).
	Un double-clic sur l'artiste ou le titre, l'événement, la séquence ou la banque ouvre sa fiche ; le clic droit sur une ligne propose « Pré-écoute… » de son sonore, puis son emplacement (`DefaultScreen.sounds_menu`).
	Le tableau prend la hauteur que lui laissent les sonores en cours et prochain, et se tasse jusqu'à 2 lignes sur un petit écran, avec une barre de défilement.
- **Écouter le prochain sonore** ([#223](https://github.com/dascritch/machincast/issues/223)) : sur la ligne « Sain » du prochain sonore, « Pré-écoute », au casque, émet `DefaultScreen.requested_preview` avec le sonore, comme un double-clic sur sa frise (`Timeline.double_clicked`, émis par une frise non interactive ; un simple clic ne l'ouvre plus, [#732](https://github.com/dascritch/machincast/issues/732)) ; inactif sans prochain sonore.
	Pour un stream, « Tester la connexion du flux » le précède : le test de la fiche d'un sonore ([§ 8.3](#83-écran-de-détails-dun-sonore), `StreamTrial`) sur l'`location` de la socket, dont le résultat s'écrit dessous, et reste tant que ce stream est le prochain sonore.
- **Clic droit sur le sonore en cours** ([#366](https://github.com/dascritch/machincast/issues/366), `DefaultScreen.ongoing_menu`) : les sous-menus « Recommencer », « Sauter », « Insérer après ce sonore » et « Couper » du menu « Diffusion » ([§ 8.11](#811-menu), [#530](https://github.com/dascritch/machincast/issues/530), `interruption.OnAirMenu`), puis, après un trait, son emplacement ([#344](https://github.com/dascritch/machincast/issues/344)).
- **Clic droit sur le prochain sonore** ([#257](https://github.com/dascritch/machincast/issues/257), `DefaultScreen.next_menu`, `interruption.offer_to_next`) : sur le cadre « Prochain sonore », « Pré-écoute… » du prochain sonore, s'il y en a un ; « Sauter à ce sonore », l'interruption `sonore` ([§ 4.9](#49-interruption-manuelle)), active avec un sonore à l'antenne et un prochain sonore, son infobulle les nommant (« « Spot », aussitôt : « Café à minuit » s'arrête ») ; « Avancer « Journal », prévu le mercredi 21 octobre à 12:00 », d'après le champ `next_event` de la socket d'état, active hors de l'arrêt, son infobulle donnant sa fin (« Il commence aussitôt, au-dessus de la grille, jusqu'à sa fin, à 12:30 »).
	Sans événement suivant, l'entrée s'appelle « Avancer l'événement suivant », inactive : « Aucun événement suivant dans les sept jours » ; à l'arrêt, les deux entrées le sont : « Machin player ne diffuse pas ».
	Choisie, une entrée envoie sa demande aussitôt, sans question (`DefaultScreen.requested_skip`, `DefaultScreen.requested_advance`, `advance_request`) ; la barre d'état l'annonce : « Saut au sonore suivant demandé. », « Avance de l'événement « Journal » demandée. », ou « Avance impossible : Machin player ne répond pas sur sa socket d'état. » Entre le saut et l'avance, les coupures du menu « Diffusion » ([#323](https://github.com/dascritch/machincast/issues/323)) : les sous-menus du menu « Diffusion » ([#530](https://github.com/dascritch/machincast/issues/530)), actives et nommées comme dans le menu (`interruption.offer`, `DefaultScreen.requested_interruption`, `DefaultScreen.requested_fallback`).
- **Coupure** ([#169](https://github.com/dascritch/machincast/issues/169)) : un sonore qu'un événement coupera (champ `cut_by` de la socket) a pour horaire « 20:00:00 → 20:02:00 (coupé par « Journal », sur 3:34) », ou « … (coupé par « Flash », durée inconnue) » pour un stream ; sa barre se remplit de son début à la coupure et dit « reste 1:30 avant « Journal » ».
	Le prochain sonore annoncé est celui de l'événement, à l'instant de la coupure.
- **Fiches** ([#144](https://github.com/dascritch/machincast/issues/144)) : un bouton à droite du titre de chaque sonore, et un à droite de son événement, de sa séquence et de sa banque, émettent `DefaultScreen.opened(genre, identifiant, nom)`, que la fenêtre traite comme une ligne de liste ouverte ; ils sont inactifs sans sonore, et ceux de l'événement, de la séquence et de la banque sans leur identifiant dans l'état publié (`event_id`, `sequence_id`, `bank_id`).
	Dans l'airplay, un double-clic sur l'artiste ou le titre ouvre la fiche du sonore, sur l'événement, la séquence ou la banque celle de l'élément ; ailleurs, ou sur un élément supprimé depuis, il ne fait rien.
	La colonne « Incident » ne dit `oui` que pour un passage qui en a eu un.
- **VU-mètre de l'antenne** ([#24](https://github.com/dascritch/machincast/issues/24), `machincast.interface.monitor`, `machincast.interface.vu_meter`) : une colonne verticale « Antenne », entre le sonore en cours et le prochain sonore.
	Par canal, le VU, niveau moyen (RMS), en barre pleine, de -60 à 0 dBFS, vert, orange au-delà de -12 dB, rouge au-delà de -3 dB ; par-dessus, le bargraph de crête, plus clair, et un repère qui garde la plus haute crête 2 secondes.
	Les canaux gauche et droit, nommés « G » et « D » dessous, sont séparés par l'échelle en dB, graduée de 0 en haut à -60 en bas (0, -6, -12, -20, -30, -40, -50, -60) ; un nombre qui chevaucherait un nombre plus important n'est pas écrit (0 et -60 d'abord, puis -20, -6, -12, -40, -30, -50).
	Un son qui n'est pas stéréo a son échelle à droite.
	Deux voyants, écrits en petit : au-dessus du VU-mètre, « Saturation », allumé dès qu'une crête atteint -1 dBFS, et pendant 3 secondes ; dessous, « Blanc », allumé après 5 secondes à -50 dBFS ou moins sur tous les canaux.
	Allumé, un voyant est plein de sa teinte, son texte en noir ou en blanc ; éteint, son texte a la couleur des autres, sans fond ([#978](https://github.com/dascritch/machincast/issues/978), `default_screen.light_style`).
	Le voyant « Saturation » se cache par les préférences (`interface.clipping`, [#191](https://github.com/dascritch/machincast/issues/191)) ; le VU-mètre montre toujours les crêtes, et « Blanc » reste affiché.
	- Port de monitoring : les niveaux se lisent sur le périphérique de l'antenne (`audio.device`), sans rien demander à Machin player.
		Avec PipeWire, `pipewiresrc` sur son nœud, qui en capture la sortie (`stream.screenshot.sink`), verrouillé sur lui ([#345](https://github.com/dascritch/machincast/issues/345)) : jamais l'écoute d'un autre périphérique ; avec le service de diffusion, sur le PipeWire du service, que l'interface joint par sa socket, `/run/machincast/pipewire-0` (propriété `fd`, `machincast.service.connect_pipewire`, [#381](https://github.com/dascritch/machincast/issues/381)) : celui de la session ne voit pas la carte de l'antenne ; un compte qui ne le joint pas, hors du groupe `machincast` ou d'une session ouverte avant d'y entrer, le dit sous les voyants (« Indisponible : le PipeWire du service de diffusion ne répond pas… ») ; avec PulseAudio, `pulsesrc` sur son « .monitor » ; sur l'entrée « sortie factice » d'une sortie PipeWire ou PulseAudio, la carte virtuelle « MachinCast antenne factice » où Machin player joue l'antenne ([#400](https://github.com/dascritch/machincast/issues/400), `Audio.monitored_on_air`) ; sur la sortie factice des tests, et sur l'entrée « sortie factice » d'une sortie ALSA, un signal de test de GStreamer.
		Le port est capté en stéréo (filtre `audio/x-raw,channels=2`) : sans contrainte, `pipewiresrc` et `pulsesrc` se contentent d'un canal.
		Le pipeline (port, `audioconvert`, `level`, `fakesink`) ne joue rien ; son bus est relevé toutes les 50 ms par un minuteur de Qt.
	- Indisponible ([#497](https://github.com/dascritch/machincast/issues/497), `DefaultScreen._grey_out`) : toute la colonne de l'antenne, VU-mètre, échelle et voyants, se grise, sans texte qui bouscule la fenêtre ; la raison est l'infobulle de la colonne et du VU-mètre, qui reprend celle de son port quand l'écoute revient.
		Une raison qui demande une action (`Unavailable.action` : sortie ALSA, périphérique d'antenne à renseigner, PipeWire du service injoignable) s'annonce aussi, une fois, dans la barre d'état (`DefaultScreen.unavailable_action`).
		Avec la sortie ALSA, qui n'a pas de port de monitoring, ou sans périphérique d'antenne, le VU-mètre est indisponible, sans erreur ni nouvel essai.
		Un port qui ne s'ouvre pas, ou qui se ferme, est signalé avec l'erreur de GStreamer, puis rouvert toutes les 5 secondes.
		Un port qui ne donne plus aucun relevé pendant 3 secondes (`monitor.FREEZE_DELAY`), depuis son ouverture ou son dernier relevé, sans erreur ni fin, est gelé ([#311](https://github.com/dascritch/machincast/issues/311)) : c'est ce que fait un flux PipeWire au retour d'une session verrouillée et d'un écran éteint.
		Il est arrêté, ses niveaux effacés, le VU-mètre se grise, avec l'infobulle `Indisponible : le port de monitoring ne donne plus rien depuis 3 secondes.`, et le port est rouvert de même.
		Un port ralenti ([#627](https://github.com/dascritch/machincast/issues/627)) donne moins de la moitié des relevés attendus sur 2 secondes (`SLOW_WINDOW`, `SLOW_RATIO`), son dernier il y a moins d'une demi-seconde (`SLOW_SILENCE`) : sous PipeWire, l'écoute de l'antenne qui s'ouvre et se ferme sur sa carte fait des décrochages sur le port du moniteur (colonne ERR de `pw-top`), qui ne donne plus ensuite qu'une part du son, de moins en moins grande.
		Il est rouvert 0,6 seconde plus tard (`REOPENING`), sans être dit indisponible, et le journal le note ; au plus 3 fois d'affilée (`SLOW_REOPENINGS`), une fenêtre au bon rythme remettant le compte à zéro.
		Un seul port attend à la fois ([#346](https://github.com/dascritch/machincast/issues/346)) : un port arrêté a une demi-seconde pour libérer son périphérique (`monitor.RELEASE`, `Pilot.released`) ; sinon, aucun autre ne s'ouvre, le VU-mètre se grise, avec l'infobulle `Indisponible : le port de monitoring précédent ne s'est pas encore fermé.`, et réessaie toutes les 5 secondes.
		Un serveur audio qui ne répondait plus laissait sinon, à chaque essai, un fil, un pipeline et leurs descripteurs : au bout de quelques heures de session verrouillée, l'interface n'avait plus de descripteurs, et son processus restait chargé après le déverrouillage.
	- En pause ([#346](https://github.com/dascritch/machincast/issues/346), `machincast.interface.screen_saver`) : quand la session est verrouillée ou l'économiseur d'écran actif, signal `ActiveChanged` de `org.freedesktop.ScreenSaver` sur le bus de session, que KDE et GNOME émettent, le port de monitoring est fermé, les voyants éteints, et le VU-mètre se grise, avec l'infobulle `En pause : session verrouillée ou économiseur d'écran actif.`, sans nouvel essai, même si les préférences changent l'antenne ; à la fin de la veille, il est rouvert.
		Sans bus de session ni économiseur d'écran, le VU-mètre n'est jamais en pause.
	- L'infobulle nomme le port écouté ; les préférences qui changent l'antenne le changent aussitôt.
		Un clic sur le VU-mètre, disponible, écoute l'antenne dans la fenêtre de pré-écoute ([§ 8.3](#83-écran-de-détails-dun-sonore)).
		La fermeture de l'interface arrête la capture.
- **Lancement** : `Machin_interface` se connecte à la base avant d'ouvrir son écran.
	Sans base, ou sans droit sur elle, il montre une fenêtre d'erreur (`machincast.interface.error.UnreachableDatabaseWindow`, demandée en relecture de [PR #106](https://github.com/dascritch/machincast/pull/106)) : l'interface n'est pas utilisable et pourquoi, une invitation à lire le document d'installation du répertoire de MachinCast, dans la langue de la session (`INSTALL.fr.md`, section « En cas de problème », en français), avec un bouton qui ouvre ce document, et l'erreur de PostgreSQL en détail.
	Puis il s'arrête avec le code 1. La fenêtre n'est montrée que si un affichage graphique peut la montrer (`DISPLAY`, `WAYLAND_DISPLAY` ou `QT_QPA_PLATFORM`, sauf les plateformes invisibles `offscreen` et `minimal`) ; sinon, seul le message de la sortie d'erreur reste.
	Les textes propres à Qt, comme « Montrer les détails… », sont en français (`machincast.interface.application`).

### 8.2 Recherche et navigation

- Écrans de liste avec recherche pour les sonores, les banques, les séquences et les événements, menant aux écrans de détail.

Mise en œuvre des listes ([#26](https://github.com/dascritch/machincast/issues/26), `machincast.interface.lists`, `machincast.interface.window`) :

- **Onglets** : la fenêtre a un onglet par écran, décidé avec le ticket : Antenne (l'écran par défaut, « Accueil » jusqu'à [#322](https://github.com/dascritch/machincast/issues/322) ; son titre porte 🟩 tant que le service de diffusion n'est pas installé, 🟥 dès qu'il l'est, [§ 8.1](#81-écran-par-défaut)), ouvert au lancement, puis le Calendrier de la grille, onglet fixe ([§ 8.2](#82-recherche-et-navigation), [#307](https://github.com/dascritch/machincast/issues/307)), puis une liste par type, dans l'ordre de la recherche : Événements, Séquences, Banques, Sonores ; puis les Feeds ([§ 8.13](#813-feeds-de-streams)) ; enfin les Incidents ([§ 8.6](#86-écran-des-incidents)).
	Les listes des Sonores et des Feeds ne s'ouvrent pas au lancement ([#180](https://github.com/dascritch/machincast/issues/180), `TabManager.open_list`) : le menu « Affichage » les ouvre, ou les ramène au premier plan ; elles se ferment, et une liste fermée est gardée, avec son filtre et son tri.
	Les autres onglets fixes ne se ferment pas.
	**Ouverture et déplacement** ([#405](https://github.com/dascritch/machincast/issues/405)) : un onglet s'ouvre à droite de l'onglet ouvert, celui d'où il est ouvert (`TabManager.add_tab`) : une fiche à droite de sa liste, une liste à la demande, la recherche, la simulation ou l'airplay à droite de l'onglet où l'on était.
	Comme dans Firefox, les onglets ouverts depuis un même onglet se rangent dans l'ordre de leur ouverture : chacun après le dernier ouvert depuis lui, s'il est encore ouvert et à sa droite, sinon directement à sa droite (`_place_from`, `last_opened`).
	Un onglet déjà ouvert revient au premier plan sans changer de place.
	Fermer l'onglet ouvert, par sa croix, Ctrl+W, « Annuler les modifications » ou une fiche qui se ferme après « Enregistrer », ramène à l'onglet montré juste avant lui, s'il est encore ouvert, sinon à celui d'avant ([#632](https://github.com/dascritch/machincast/issues/632), `TabManager.visited`) : une fiche enregistrée rend la main à la liste ou au calendrier d'où elle a été ouverte ; fermer un autre onglet ne change pas l'onglet ouvert.
	Pendant la construction de la fenêtre et la réouverture des onglets retenus, ils s'ajoutent à la fin (`appending`), puis reprennent l'ordre retenu (`_order_tabs`) : les onglets retenus échangent leurs places entre eux, et un onglet absent de l'ordre retenu garde la sienne.
	Les onglets se déplacent à la souris (`QTabWidget.setMovable`), sauf l'onglet Antenne, qui revient en tête (`TabManager.moved_tab`) ; les raccourcis, les infobulles et le menu « Onglets » suivent le nouvel ordre, retenu avec les onglets.
	Les 12 premiers onglets ont les raccourcis Maj+F1 à Maj+F12, selon leur rang ([#192](https://github.com/dascritch/machincast/issues/192), `TabManager.create_shortcuts`) : Maj+F1 est toujours l'onglet Antenne ; ouvrir ou fermer un onglet décale les suivants, et l'infobulle de chaque onglet donne son raccourci.
	Le titre affiché d'un onglet a au plus 40 caractères ([#398](https://github.com/dascritch/machincast/issues/398), `TAB_TITLE`, `short_title`) : au-delà, il est coupé et finit par « … », et son infobulle donne le titre entier au-dessus du raccourci ; le titre entier reste dans l'onglet (`QTabBar.tabData`, `TabManager.full_title`).
	Le menu **Onglets**, entre Affichage et Diffusion, liste les onglets ouverts dans leur ordre, avec leur icône, leur titre entier et leur raccourci affiché après une tabulation (sans être celui de l'entrée) ; l'onglet ouvert y est coché, et choisir une entrée l'ouvre.
	Il se relit à chaque ouverture (`TabManager.list_tabs`).
	Il finit par un séparateur, puis **Fermer tous les onglets fermables** ([#405](https://github.com/dascritch/machincast/issues/405), `TabManager.close_closable`) : de gauche à droite, les fiches, les listes à la demande, la recherche, la simulation et l'airplay (`_closable`), jamais les onglets fixes ; une fiche modifiée pose la question de sa fermeture, et « Continuer l'édition » arrête là, elle et les suivantes restant ouvertes.
	L'entrée est inactive sans onglet à fermer.
	Ctrl+PageUp et Ctrl+PageDown vont à l'onglet de gauche et de droite, sans boucler, Ctrl+Home au premier, l'onglet Antenne, et Ctrl+End au dernier ([#318](https://github.com/dascritch/machincast/issues/318)) : raccourcis de la fenêtre, ils l'emportent sur le widget qui a le focus, champ d'une ligne et tableau compris (`TabKey`, un filtre de l'application qui ne laisse pas le widget réclamer ces touches) ; la barre d'onglets de Qt, qui bouclait, ne les reçoit plus.
	Ctrl+W ferme l'onglet ouvert, s'il est de ceux qui se ferment (`_closable`), comme sa croix, question de fermeture comprise ; Ctrl+S enregistre la fiche ouverte, si elle est modifiée, et la laisse ouverte ; Ctrl+Entrée (Ctrl+Return et Ctrl+Enter, du pavé numérique) l'enregistre puis la ferme, une fiche sans modification se fermant simplement, une fiche refusée restant ouverte ; Ctrl+Maj+T rouvre le dernier onglet fermé ([#428](https://github.com/dascritch/machincast/issues/428), `TabManager.close_current`, `save_current`, `save_and_close_current`, `reopen_last`).
	Un clic du milieu sur le label d'un onglet le ferme comme sa croix, un onglet fixe restant ouvert ([#854](https://github.com/dascritch/machincast/issues/854), `tab_manager.MiddleClose`).
	Ctrl+W ferme aussi toute fenêtre qui n'est pas la principale, par le filtre d'application `secondary_windows.CloseKey`, et celles qui s'ouvrent non modales depuis la fenêtre principale (« Espace disque », « Éléments supprimés », « Vérifier la grille », « Statut des indexations ») ont sa taille moins 60 points de large et 40 de haut (`secondary_windows.fit`) ; le moniteur de l'antenne, fenêtre à part, garde la sienne.
	L'aide contextuelle active donne à la souris le curseur d'aide, avec son point d'interrogation (`QApplication.setOverrideCursor`, `ContextualHelp.release`, rendu à la fermeture de la fenêtre).
	Ctrl+Échap (`key_hints.CANCEL_AND_CLOSE`, `TabManager.cancel_and_close_current`, [#529](https://github.com/dascritch/machincast/issues/529)) ferme la fiche ouverte sans l'enregistrer ni rien demander ; sur un autre onglet, rien.
	Maintenir Ctrl ou Alt seule une seconde (`key_hints.HOLD_DELAY`) montre en surimpression les raccourcis qui commencent par cette touche (`machincast.interface.key_hints.KeyHints`) : sur chaque bouton visible qui en a, son raccourci de Qt ou ceux qu'on lui attache (`key_hints.attach` : Ctrl+S et Ctrl+Entrée sur « Enregistrer », Ctrl+Échap sur « Annuler les modifications » d'une fiche), et, dans un encart en bas à droite, ceux des entrées actives des menus.
	Relâcher la touche, en presser une autre, même prise par un raccourci, ou quitter la fenêtre, les cache.
	Un onglet fermé qui se rouvre est retenu, le temps de la session, parmi les 5 derniers (`RECENTLY_CLOSED`, `TabManager.closed`), par sa clé, son titre entier et son genre ; il les quitte quand il se rouvre, par n'importe quel chemin ; la fiche d'un élément supprimé n'y entre pas, celle d'un élément pas encore enregistré, sans clé, non plus.
	Tout onglet s'ajoute et se retire par `TabManager.add_tab` et `TabManager.remove_tab`, qui les renumérotent.
	Les onglets ouverts sont retenus d'un lancement à l'autre ([#321](https://github.com/dascritch/machincast/issues/321)) : à la fermeture acceptée de la fenêtre (`TabManager.retain_tabs`), les réglages des vues du compte (`vues.ini`) gardent la clé de chaque onglet, dans l'ordre (`onglets/ouverts` : `on_air`, `calendar`, `list:feed`, `incidents`, `search`, `simulation`, `airplay`, `card:<genre>:<id>`, le genre en anglais, `sound`, `bank`, `sequence`, `event` ou `feed` ; les clés françaises d'avant [#368](https://github.com/dascritch/machincast/issues/368), `antenne`, `liste:Feeds`, `fiche:banque:12`…, se lisent encore), et celle de l'onglet actif (`onglets/actif`) ; une fiche pas encore enregistrée, ou celle d'un élément supprimé, n'a pas de clé.
	Au lancement (`reopen_tabs`), chaque onglet retenu se rouvre comme par son menu, ou par l'ouverture de sa fiche ; une fiche dont l'élément n'est plus en base, ou a `deleted_at`, est oubliée, notée au journal, sans question.
	Puis l'onglet actif revient au premier plan ; sans lui, l'onglet Antenne.
- **Tableaux en zebra** ([#412](https://github.com/dascritch/machincast/issues/412), `machincast.interface.zebra`) : chaque tableau, arbre ou liste de l'interface alterne ses lignes (`alternatingRowColors`, posé dans les `.ui` et pour les tableaux créés dans le code : recherche, simulation, airplay), fenêtres à part comprises ; les listes déroulantes et les complétions, non.
	Le fond alterné (`QPalette.AlternateBase`) ne vient pas du thème, souvent trop proche du fond pour se voir (#f7f7f7 sur blanc pour Fusion) : c'est le fond (`Base`), mêlé par pas de 0,5 % de la couleur du texte (`Text`), jusqu'à un contraste de 1,12:1 avec le fond (`VISIBLE`, contraste des WCAG).
	Le mélange s'arrête avant que le texte y descende sous 4,5:1 (`READABLE`, RGAA critère 3.2, WCAG 1.4.3) ; un thème dont le texte n'atteint déjà pas ce contraste garde un seul fond.
	`install`, à la création de l'application (`application.application`), le pose pour chaque groupe de la palette (actif, inactif, désactivé), sans figer les autres couleurs, qui suivent le thème ; il est recalculé à chaque changement de la palette (`paletteChanged`), passage du clair au sombre compris.
	La partie passée de chaque jour de la grille, peinte du fond alterné, en devient plus visible.
- **Icônes des genres** ([#215](https://github.com/dascritch/machincast/issues/215), `machincast.interface.icons`) : chaque genre a son icône monochrome, dessinée pour MachinCast (SVG dans `src/machincast/interface/icons/`) : une croche pour un sonore, une feuille et sa liste à puces pour une séquence, un dossier pour une banque, une montre pour un événement, un calendrier pour la grille, une boule de divination pour la simulation.
	Elle prend la couleur du texte du thème (`QPalette.WindowText`), clair ou sombre, à la création de l'élément qui la porte.
	Elle désigne le genre partout : onglets des listes, des fiches (une nouvelle fiche comprise), de la grille (« Calendrier ») et de la simulation ; entrées du menu « Affichage » qui les ouvrent ; colonne « Type » de la recherche ; colonne du genre des relations de la fiche d'un sonore ; boutons « Fiche… » de l'onglet Antenne, pour le sonore en cours comme pour le suivant (sonore, événement, séquence, banque).
	Les onglets de l'onglet Antenne, des incidents, de la recherche et des feeds n'en ont pas.
	Un écran `.ui` ne prend jamais une icône du thème du poste pour un genre ; seuls « Dossier… » (`folder-open`) et « Pré-écoute… » (`audio-headphones`) de la fiche d'un sonore en gardent une, puisqu'ils ne désignent pas un genre.
- **Colonnes et ordre** : après la colonne `⚠️` des anomalies, sauf pour les feeds : événements (nom, nom public, priorité, début, fin, l'heure seule pour un événement récurrent, [#668](https://github.com/dascritch/machincast/issues/668), récurrence, prochaine diffusion, anomalie : « événement vide », [#140](https://github.com/dascritch/machincast/issues/140), ou « secours non local », un secours qui fait appel à un stream, [#403](https://github.com/dascritch/machincast/issues/403), `queries.lists.EVENT_CALLS_STREAM`), du plus prioritaire au moins prioritaire ; séquences (nom, nom public, anomalie : « séquence vide », [#138](https://github.com/dascritch/machincast/issues/138)) ; banques (nom, nom public, mode, ne pas répéter, premier répertoire dans l'ordre alphabétique) ; sonores (artiste, titre, type, état, durée, emplacement ; les durées d'une banque n'y sont pas signalées, [#210](https://github.com/dascritch/machincast/issues/210)), par artiste puis titre ; feeds (nom, adresse, nombre de streams qui le suivent), par nom.
	Un clic sur un titre de colonne trie, par le rôle `lists.SORT` de chaque cellule : son texte, ou la clé que donne la ligne (`Line.sorts`).
	La priorité des événements se trie par importance, imprévu ([#402](https://github.com/dascritch/machincast/issues/402)), spécial, émission, fil musical, secours, jamais par ordre alphabétique (`lists.IMPORTANCE`, [#272](https://github.com/dascritch/machincast/issues/272)).
	Les colonnes de temps se trient dans l'ordre du temps ([#302](https://github.com/dascritch/machincast/issues/302)) : la durée des sonores par ses secondes, un fichier pas encore mesuré après les durées connues (`WITHOUT_DURATION`), un stream en dernier (`AFTER_ALL`) ; le début et la fin des événements par leur instant, sans date en dernier ; leur récurrence par le rang de ses jours, du premier jour de la semaine au dernier, sans récurrence en dernier (`WITHOUT_DAY`) ; ses jours s'y lisent dans cet ordre ([#762](https://github.com/dascritch/machincast/issues/762)).
	La prochaine diffusion d'un événement ([#670](https://github.com/dascritch/machincast/issues/670), `interface.next_broadcast`) est le premier moment où il est à l'antenne d'après le planning du calendrier (`grid.plan`), sur huit semaines (`HORIZON`) : une session sautée ne compte pas, ni une session qu'un événement plus prioritaire recouvre ; un événement qu'un plugin fait jouer par un autre, comme une émission du plugin alternation, prend les occurrences que celui-ci lui donne (point `grid.substitutions`).
	Elle s'écrit « 2026-10-23 07:00 », « à l'antenne » pour un événement qui y est déjà, et rien pour un secours ou sans diffusion avant huit semaines ; elle se trie dans l'ordre du temps, « à l'antenne » en premier.
	Au clic droit sur sa cellule, seulement, « Reprogrammer la prochaine diffusion… » (`MainWindow._next_broadcast_menu`, `List.item_menu_column`) décale cette seule session, comme « Décaler cette session… » du calendrier (`calendar.move_session`) : le choix du moment montre en tête un calendrier réduit à la semaine de la session (`Calendar.show_week_of`).
	L'entrée est inactive, avec son infobulle, pour un fil musical permanent, sans session (« Un fil musical permanent n'a pas de session à décaler »), pour un événement déjà à l'antenne (« Déjà à l'antenne ») ou sans diffusion avant huit semaines (« Aucune diffusion dans les huit semaines »).
- **Anomalies** ([#138](https://github.com/dascritch/machincast/issues/138), [#327](https://github.com/dascritch/machincast/issues/327)) : une ligne en anomalie (`Line.anomaly`) a son explication en infobulle sur toutes ses cellules.
	Les listes des événements, des séquences, des banques et des sonores (`Source.anomalies`) ont, tout à gauche, la colonne `⚠️` (`lists.ANOMALY_COLUMN`, infobulle « Anomalie : la ligne a un problème, que dit son infobulle ») : ⚠️ sur une ligne en anomalie, rien sinon, triable ; la colonne des noms ne porte plus d'icône.
	Sont en anomalie : une séquence ou un événement vide ; une banque sans sonore `active` non supprimé (`BANK_WITHOUT_ACTIVE_SOUND`), ou sinon qui contient un sonore `corrupt` ou `unsupported` (`bank_to_sounds_in_anomaly`, qui les compte) ; un sonore `corrupt` ou `unsupported` (`SOUND_IN_ANOMALY`).
	La liste des feeds n'a pas cette colonne ; le compte ajoute « dont n en anomalie », parmi les lignes que garde le filtre.
- **Filtre** : les lignes dont une colonne contient le texte, sans tenir compte des majuscules ni des accents (`FilterWithoutAccents`) ; un compte « n sonores sur N ».
- **Sonores par pages** ([#383](https://github.com/dascritch/machincast/issues/383), `Source.paged`, `PagedSounds`) : la liste des sonores ne garde en mémoire que les lignes lues, par pages de `interface.table_rows` ; la table demande la suivante en arrivant à son bas (`canFetchMore`, `fetchMore`, à travers un `QIdentityProxyModel`).
	Avec un filtre, la page est de `lists.SEARCH_ROWS` (500) lignes, quel que soit `interface.table_rows` : la recherche ne remplit pas la table de milliers de lignes d'un coup ([#857](https://github.com/dascritch/machincast/issues/857)).
	La page suivante commence après le dernier sonore montré, dans l'ordre et le filtre du moment (`queries.lists.sound_page_after`, `row_number()`), pas à son rang par `OFFSET` : un sonore que l'indexeur ajoute ou retire pendant la lecture ne fait ni répéter ni sauter de ligne ([#567](https://github.com/dascritch/machincast/issues/567)) ; un sonore déjà montré n'est pas repris.
	Le tri et le filtre se font donc dans la base, sur tous les sonores, et relisent la première page : chaque colonne se trie comme le tri de la table sur ses textes montrés (`lower(…) COLLATE "C"`, l'état et le type par leur texte traduit, la durée par secondes, puis les fichiers pas encore mesurés, puis les streams, l'anomalie en dernier), puis dans l'ordre de la base ; le filtre cherche dans l'artiste, le titre, l'emplacement et la durée montrée, sans majuscules ni accents latins (`translate` par la table que donne `without_accents`, `ACCENTED`, `PLAIN`), et dans les textes traduits du type, de l'état et de l'anomalie.
	Le compte, « n sonores sur N, dont A en anomalie », vient de la base.
	« Exporter ce tableau… » lit d'abord toutes les lignes qui passent le filtre, comme pour les fiches (`Columns.before_export`).
	Les autres listes, petites, restent entières en mémoire.
- **Sélection multiple** ([#114](https://github.com/dascritch/machincast/issues/114), `machincast.interface.groups`) : les listes des sonores et des banques sélectionnent plusieurs lignes (Ctrl, Maj) ; les autres, une seule.
	Le clic droit propose les actions sur la sélection, ou sur la seule ligne cliquée si elle n'en fait pas partie.
	Chaque action demande confirmation (`dialogs.confirm_action`), s'exécute en une transaction, relit la liste et annonce dans la barre d'état ce qui a réellement changé ; un choix abandonné ou une confirmation refusée ne change rien.
	- Sonores : **Activer**, **Désactiver** (un sonore en aperçu reste en aperçu), **➕ Ajouter à des banques…** (choix parmi toutes, chaque sonore à la fin de chaque banque, sans doublon), **➖ Retirer de banques…** (choix parmi celles où figure l'un des sonores ; les positions se resserrent ; un fichier d'un répertoire de la banque y reviendra à la prochaine indexation), **Demander un audit complet** (fichiers seulement, [§ 6.0](#60-modes-dindexation)).
		La colonne État d'un sonore marqué dit « actif, audit demandé ».
	- Banques : **Demander l'audit complet de leurs sonores**, et le masquage de l'artiste et du titre de leurs sonores : **Masquer**, **Afficher**, ou **hérités du sonore** (`banks.hide_metadata`).
		« Dupliquer » ne vaut que pour une seule banque.
- **Lecture** : en base, avec le rôle de l'interface, chaque fois que l'onglet s'ouvre ; jamais en boucle.
	Le filtre est gardé.
- **Colonnes** ([#207](https://github.com/dascritch/machincast/issues/207), `machincast.interface.columns.Columns`) : tout tableau de l'interface, liste, recherche, incidents, airplay de l'onglet Antenne et de son onglet, simulation et tableaux des fiches, est une vue nommée (`liste-sonores`, `recherche`, `fiche-banque-sonores`…).
	Ses colonnes sont de largeur libre, la dernière s'étirant jusqu'au bord quand le tableau le prévoit, et s'ajustent à leur contenu à chaque lecture (modèle remis à zéro, lignes ajoutées ou réordonnées) et quand le tableau se montre ou change de taille : jamais par le mode `ResizeToContents` de Qt, qui ignore le contenu quand l'en-tête vertical est masqué.
	Une colonne élargie à la souris arrête l'ajustement pour la vue.
	Les titres se déplacent en les glissant ; le clic droit sur les titres ouvre le menu des colonnes : une case par colonne, dans l'ordre affiché, la dernière montrée inactive, puis « Rétablir les colonnes », qui revient à l'ordre et aux colonnes d'origine et réajuste.
	La disposition (`QHeaderView.saveState`) est gardée par vue, pour le compte, dans `$XDG_CONFIG_HOME/machincast/vues.ini` (`~/.config` par défaut), jamais dans `machincast.toml` ; une disposition gardée pour d'autres colonnes est oubliée, et le tri de la vue n'en est pas repris.
	Le clic droit dans le tableau ([#329](https://github.com/dascritch/machincast/issues/329), `Columns.table_menu`) propose les entrées de la ligne, que le tableau donne (`Columns.line_menu`), puis, après un trait, « Exporter ce tableau… » : le fichier choisi (`columns.choose_file`, `<vue>.csv` proposé, `.csv` ajouté s'il manque, jamais un fichier sonore, `protection.check_writing`) reçoit le tableau tel qu'il est affiché (`Columns.in_csv`) : les titres et les cellules des colonnes montrées, dans l'ordre affiché, et les lignes montrées, dans l'ordre du tri, seules les lignes de premier niveau d'un arbre ; séparateur « ; », UTF-8 avec BOM.
	La barre d'état de la fenêtre dit « Tableau exporté dans … » ou « Export impossible : … ».
- **Détail** : un double-clic ou Entrée sur une ligne émet `MainWindow.requested_detail(genre, identifiant)`, et ouvre la fiche de l'élément ([§ 8.5](#85-écran-de-détails-dun-événement), [§ 8.12](#812-écran-de-détails-dune-séquence), [§ 8.4](#84-écran-de-détails-dune-banque), [§ 8.3](#83-écran-de-détails-dun-sonore)).
- **Création** : une liste peut avoir un bouton de création (`Source.new`, signal `List.requested_creation`) ; les listes des événements, des séquences, des banques et des sonores l'ont : « Nouvel événement », « Nouvelle séquence », « Nouvelle banque » et « Nouveau stream ».
	La liste des sonores a aussi « ➕ Ajouter des fichiers… » et accepte les dépôts de fichiers (`Source.files`, signaux `List.requested_addition` et `List.dropped_files`) ; une liste dans un choix d'éléments n'a ni l'un ni l'autre.
- Champ de recherche globale, résultats au fil de la frappe dans l'ordre : événements, séquences, banques, sonores.
	Un écran de résultats dédié.

Mise en œuvre de la recherche globale ([#27](https://github.com/dascritch/machincast/issues/27), [#105](https://github.com/dascritch/machincast/issues/105), `machincast.interface.search`) :

- **Onglets** ([#502](https://github.com/dascritch/machincast/issues/502)) : « Recherche », qui se ferme ; plusieurs s'ouvrent à la fois.
	**Affichage → Rechercher…** ou Ctrl+F ouvre toujours un nouvel onglet, le curseur dans son champ, sauf sur une recherche encore vide, où le curseur va seulement (`MainWindow._open_search`).
	Chaque onglet est titré de son texte, « Recherche : jingle », au fil de la frappe (`SearchScreen.title`).
	Sa clé, `search:` suivi de son texte (`SearchScreen.key`), le rouvre tel quel : fermé, par Ctrl+Maj+T ou le menu des onglets fermés ; ouvert, au lancement suivant, avec ses résultats.
	Une recherche retenue par une version d'avant, `search` ou `recherche`, se rouvre vide.
- **Champs cherchés** : le nom interne et le nom public des événements, des séquences et des banques ; l'artiste et le titre des sonores, jamais leur emplacement.
	Le texte est cherché dès 2 caractères (`MINIMUM`), n'importe où dans le champ, sans tenir compte des majuscules ni des accents (`translate()` et `lower()` en base, `lists.without_accents` pour le texte tapé) ; `%`, `_` et `\` sont cherchés tels quels.
	En dessous, le compte dit « Tapez au moins 2 caractères. ».
- **Ordre** : événements, séquences, banques, sonores ; dans chaque type, par nom, sans tenir compte des majuscules.
	Un sonore se nomme « artiste – titre ».
- **Sans suggestions** : le champ ne propose pas de suggestions sous lui, jugées peu pratiques à l'usage ; la table suit la frappe.
- **Table des résultats** : colonnes Type, Nom interne, Nom public, Statut (l'état d'un sonore) ; `PAGE` (500, `lists.SEARCH_ROWS`) lignes à la fois, la page suivante se lisant en arrivant au bas de la table (`SearchScreen._scrolled`, `queries.search.found` avec `OFFSET`) ([#857](https://github.com/dascritch/machincast/issues/857)).
	Le compte dit « aucun résultat », « 1 résultat », « N résultats », ou « N premiers résultats sur T » tant que la suite n'est pas lue ; une nouvelle frappe relit la première page.
	Un double-clic ou Entrée sur une ligne ouvre la fiche de l'élément, sans toucher au texte tapé.
- **Copier** ([#129](https://github.com/dascritch/machincast/issues/129), `SearchScreen.copy`, `machincast.interface.clipboard`) : plusieurs résultats se choisissent (Ctrl, Maj) ; Ctrl+C, ou « Copier » au clic droit, les copie, quel que soit leur genre, dans le presse-papiers des listes d'éléments.
- **Insérer après le sonore en cours** ([#675](https://github.com/dascritch/machincast/issues/675), `SearchScreen.line_menu`, `BroadcastControl.insert`) : au clic droit sur une séquence, une banque ou un sonore, comme le sous-menu « Insérer après ce sonore » du menu « Diffusion » ; la demande `insert` part à Machin player et la barre d'état l'annonce, « Insertion du sonore « Jingle » après ce sonore demandée. ».
	Inactive sans sonore à l'antenne, avec l'infobulle « Rien à l'antenne » ; un événement ne s'insère pas.
	La table ne propose pas « Coller ».
	Une banque n'en colle que les sonores, un événement ou une séquence ses sonores, banques et séquences (pas de séquence dans une séquence) ; un événement copié est laissé de côté partout (« Laissé de côté, un événement n'est pas un élément d'une liste de lecture : … »), et la fiche dit ce qu'elle laisse.
- **Lecture** : en base, avec le rôle de l'interface, à chaque frappe, à l'ouverture de l'onglet et par F5 ; jamais en boucle.
	Une erreur de base s'affiche à la place du compte.
- Vue calendrier (jour, semaine) montrant à la fois l'airplay (ce qui a effectivement été diffusé) et les événements prévus.

Mise en œuvre du calendrier ([#36](https://github.com/dascritch/machincast/issues/36), [#118](https://github.com/dascritch/machincast/issues/118), `machincast.interface.calendar`) :

- **Onglet** : « Calendrier », onglet fixe, juste après l'onglet Antenne et sans bouton de fermeture ([#307](https://github.com/dascritch/machincast/issues/307), `MainWindow.calendar`).
	Il n'existe que si un événement non supprimé a un début ou une fin, ou une fois appelé par « Ouvrir l'onglet Grille horaire » du menu « Affichage », qui l'ouvre ou le ramène au premier plan ([#882](https://github.com/dascritch/machincast/issues/882), `TabManager.show_calendar`, `MainWindow._check_empty_screens`).
	Sans événement borné, ce menu ouvre aussi une information : « Bienvenue dans la grille horaire de vos événements. Cliquez un horaire pour créer un événement. »
	Il se relit quand son onglet passe au premier plan, à chaque changement de période et par F5 ; jamais en boucle.
- **Vues** : semaine, du premier jour de la semaine au dernier, lundi ou dimanche selon `grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762), `Calendar.realign` quand il change), ou jour, au choix d'une liste déroulante, « Jour » ou « Semaine » ([#326](https://github.com/dascritch/machincast/issues/326), `Calendar.view`) ; en haut à gauche, « Aujourd'hui », puis « ◀ Avant » et « Après ▶ », dont l'infobulle dit « Semaine précédente », « Semaine suivante » (ou « Jour … »), jusqu'à 28 jours après aujourd'hui, et pas avant le premier jour de la durée de péremption, aujourd'hui moins `database.retention` jours ([#269](https://github.com/dascritch/machincast/issues/269)) : une période se montre tant qu'elle touche cette portée.
- **Titre de la période** (`calendar.Title`) : à côté de « Après ▶ », trop long pour la barre, il se termine par « … » plutôt que d'élargir la fenêtre, et son infobulle le donne entier.
	La barre a deux lignes ([#978](https://github.com/dascritch/machincast/issues/978)) : le moment montré (navigation, titre, vue, zoom), puis ce qui en est montré (cases des priorités, noms des blocs) ; le titre est ainsi entier dans une fenêtre de 1024 pixels.
	À l'étroit, celui d'une semaine se passe des noms des jours, « Semaine du 19 au 25 octobre 2026 », avant d'être coupé (`calendar.Title`, [#728](https://github.com/dascritch/machincast/issues/728)).
- **Semaine type** ([#757](https://github.com/dascritch/machincast/issues/757), `machincast.interface.typical_week`, `calendar.typical_blocks`) : une troisième vue, « Semaine type », montre la grille entière sur une semaine sans date, chaque événement récurrent à ses jours et heures, même quinzomadaire ou mensuel, avec sa récurrence sous son nom (« Chaque semaine » sinon) ; un créneau en alternance cède sa place à ses émissions, côte à côte, chacune avec sa règle ; ni airplay, ni sessions sautées, ni événements ponctuels, ni le fil musical permanent ; « Aujourd'hui », « ◀ Avant » et « Après ▶ » y sont inactifs, le menu contextuel et le clic sur une heure libre aussi ; le double-clic ouvre la fiche.
- **Noms des blocs** ([#666](https://github.com/dascritch/machincast/issues/666), `Calendar.titles`, `block_name`) : une liste déroulante, en fin de deuxième ligne, « Vue privée » (par défaut), le nom de l'événement, ou « Titres affichés », son nom public, ou son nom sans nom public ; le choix se retient pour le compte, avec les réglages des vues (`calendrier/titres-affiches`).
	Un nom reste dans son bloc, sans y être tranché ([#978](https://github.com/dascritch/machincast/issues/978), `machincast.interface.block_label`) : trop long, il finit par « … » ; dans un bloc plus bas qu'une ligne, il rapetisse jusqu'à 8 pixels, et disparaît en dessous ; l'infobulle le donne entier.
	Il est noir ou blanc, le plus lisible sur ce qu'il y a sous lui, à l'antenne ou estompé, en thème clair comme sombre (`calendar.name_colour`).
	En vue semaine, les jours d'avant le premier sont voilés de gris, leur nom grisé, sans bloc ni bande (`Calendar.outdated_days`) ; l'airplay ne se lit pas avant le premier jour.
	Une période tout entière d'avant, après une durée raccourcie dans les paramètres du service, revient à celle du premier jour à sa relecture.
	Passer en vue jour montre aujourd'hui s'il est dans la semaine montrée, sinon son premier jour.
- **Début du jour** ([#756](https://github.com/dascritch/machincast/issues/756), [#787](https://github.com/dascritch/machincast/issues/787), `machincast.shared.week`, `week.opening`, `grid_day`) : un jour va de 0 h à 24 h, ou de `grid.day_start`, 2 h, 4 h ou 6 h, à la même heure le lendemain ; une nuit de programmation se lit ainsi d'un seul tenant, avec la soirée qui la précède : une émission de 23 h à 1 h reste un seul bloc dans son jour, quand il commence à 4 h.
	Les heures de la colonne de gauche partent de ce début (« 04:00 » à « 03:00 », `Grid.hour_labels`) ; la grille s'ouvre toujours sur 07:00, et garde l'heure de son bord haut quand le début change.
	Aujourd'hui, en gras, et le trait de l'heure actuelle (`Grid.now_line`) sont ceux du jour du calendrier : à 2 h 30, la veille, quand le jour commence à 4 h ; « Aujourd'hui » et la vue jour aussi.
	Un clic sur une heure libre de la nuit propose l'événement au lendemain du jour de sa colonne ; les sessions sautées suivent leurs blocs.
	Un réglage d'affichage seulement : une émission calée le lundi à 2 h, quand un jour commence à 4 h, se dessine dans la colonne du dimanche, et son infobulle, sa fiche et la grille disent toujours le lundi à 2 h.
	Le début choisi dans les paramètres du service, page « Préférences locales », vaut aussitôt (`Calendar.realign`).
	Zoom des heures ([#326](https://github.com/dascritch/machincast/issues/326)) : la liste « 🔍 », en fin de première ligne, montre 4, 8, 12 ou 24 heures dans la hauteur visible de la grille (`calendar.ZOOMS`, « vue 12h » à l'ouverture, la grille sur 07:00) ; une heure fait la hauteur visible partagée entre ces heures, au moins `MINIMAL_HEIGHT` points (`Calendar.hour_height`), et suit la taille de la fenêtre.
	Maj + molette, dans la grille, passe au zoom voisin, vers le haut plus près (`Calendar.zoom_in_notch`) ; la molette seule fait défiler.
	Le zoom garde l'heure du haut de la grille.
- **Prévu** : chaque occurrence d'un événement, récurrences comprises (`machincast.shared.grid.plan`, qui suit les règles de `active_event`).
	Un bloc est plein là où son événement serait à l'antenne, estompé là où un autre le masque (priorité plus haute, ou fil permanent qui cède).
	Une occurrence sans fin se dessine jusqu'au début suivant d'une priorité égale ou plus haute, au plus tard à la fin de son jour du calendrier, minuit ou l'heure où commence un jour ([#756](https://github.com/dascritch/machincast/issues/756), `plan(…, day_start)`) ; ce qui joue se calcule avec cette fin.
	Une occurrence de 24 heures ou plus et un fil musical permanent vont dans la bande de la journée entière, entre le nom du jour et les heures ; une occurrence qui passe le début d'un jour donne un bloc par jour.
	Des blocs qui se chevauchent se placent côte à côte, chacun à la première colonne libre de leur groupe.
	Les événements de secours, hors grille, n'y sont pas.
	Un événement supprimé ([#267](https://github.com/dascritch/machincast/issues/267)) garde ses occurrences commencées avant sa suppression, arrêtées à elle (`read_grid(…, deleted_list=True)`, `grid.plan`), jusqu'à ce que la purge l'efface ; son infobulle dit « Supprimé le mardi 20 octobre à 08:00 : la suite n'est plus prévue » ([#269](https://github.com/dascritch/machincast/issues/269)).
- **Diffusé** : l'airplay, en bandes étroites à droite de chaque jour, sur le fond du passé.
	Les passages successifs d'un même événement font une bande ; un passage sans fin dure jusqu'au passage suivant, ou jusqu'à maintenant pour le dernier, en cours.
	Un événement effacé de la base se nomme « Événement supprimé ».
- **Priorités** : une case par priorité (« Spécial », « Émission », « Fil musical »), toutes cochées à l'ouverture, montre ou cache ses blocs et ses bandes ; un carré de la couleur de ses blocs (`COLOURS`, `colour_square`) précède son nom, et son infobulle nomme la couleur (« Montrer ou cacher les émissions, en bleu », [#293](https://github.com/dascritch/machincast/issues/293)) ; ce qui joue ne change pas.
	L'airplay d'un événement supprimé est toujours montré.
	Un imprévu ([#402](https://github.com/dascritch/machincast/issues/402)), qui ne se programme pas, n'a pas de case : ses blocs et son airplay, en violet (`#c48cf0`), sont toujours montrés, comme l'airplay d'un événement de secours.
- **Survol** : l'infobulle d'un bloc donne l'événement et son nom public, sa priorité, ses heures, sa récurrence et ce qui en joue ; celle d'une bande, ses heures à la seconde et son nombre de passages.
- **Double-clic** sur un bloc ou une bande : la fiche de son événement ([§ 8.5](#85-écran-de-détails-dun-événement)).
- **Sessions sautées** ([#273](https://github.com/dascritch/machincast/issues/273)) : le clic droit sur le bloc d'une session à venir d'un événement récurrent, qui n'est pas supprimé, propose « Sauter cette session », « Sauter les sessions jusqu'au… » et « Décaler cette session… » ; ce dernier fait choisir le dernier jour, à partir de celui de la session (`dialogs.choose_day`, Entrée valide, Échap abandonne), et saute les sessions de l'événement jusqu'à lui, compris, celles déjà sautées le restant (`grid.sessions`).
	Une session sautée reste dessinée, hachurée, à l'état « sauté » ; elle ne joue rien, ne masque rien, se clique comme une heure libre, et son infobulle dit « Session sautée : « Rétablir cette session » au clic droit ».
	Le clic droit sur elle, tant qu'elle est à venir, propose « Rétablir cette session », refusé si un événement de même priorité a pris sa place (`grid.overlap`) : « Session de « Matinale » du jeudi 22 octobre non rétablie : elle chevaucherait « Vacances » à 07:30. ».
	La barre d'état dit ce qui a été sauté ou rétabli (`Calendar.announces`), et la fenêtre demande à Machin player de relire la grille (`Calendar.modified_grid`, [§ 5.4](#54-socket-détat)).
	Aucune autre session ne se saute : ni passée, ni d'un événement sans récurrence, ni d'un fil musical permanent.
	« Décaler cette session… » ([#631](https://github.com/dascritch/machincast/issues/631), `Calendar.move_session`, `sessions.move`) fait choisir le nouveau début (`dialogs.choose_moment`, proposé au début de la session, pas avant maintenant) : la session est sautée, et une copie ponctuelle de son événement, sans jour de récurrence, la joue au nouveau moment, de même durée ; elle reprend son nom public, sa priorité, son masquage, sa fin de liste, ses propriétés (secours, plugins) et ses éléments, dans le même ordre, et s'appelle « {événement} (session décalée du {jour}) », suivi d'un numéro si ce nom est pris.
	Rien ne relie la copie à la session en base : aucune table ni colonne de plus ; rétablir la session laisse la copie.
	Un décalage qui chevaucherait un événement de même priorité, d'autres sessions du même événement comprises, est refusé (`sessions.moved_overlap`) : « Session de « Matinale » du jeudi 22 octobre non décalée : elle chevaucherait « Matinale » le vendredi 23 octobre à 08:00. » ; sinon, « Session de « Matinale » du jeudi 22 octobre décalée au samedi 24 octobre à 10:00. ».
- **Clic sur une heure libre** pas encore passée : `dialogs.confirm_creation` propose un événement sur l'heure entière cliquée, 13:00 – 14:00 pour un clic à 13:37 (« Créer », par défaut, ou « Annuler la création ») ; « Créer » ouvre la fiche d'un nouvel événement, début et fin cochés, modifiée mais pas enregistrée (`EventCard.plan`).

### 8.3 Écran de détails d'un sonore

- Édition de tous les champs : artiste, titre, métadonnées musicales (année, etc.), crossfades, maximum de lectures, état (actif ou désactivé ; expiré, erroné et supprimé sont affichés, et l'interface peut les ramener à actif), masquage, période de diffusion.
	Tout champ saisi ici est marqué comme édité à la main et n'est plus modifié par l'indexeur.
- Pré-écoute dans une fenêtre de l'interface, sur un périphérique de sortie obligatoirement différent de celui du binaire lecture (mise en œuvre ci-dessous).
- Pour un stream : choix entre URL directe et feed, choix de l'événement de secours ([§ 4.7](#47-streams)), test du stream à la demande.
- Table des derniers passages, avec indication des incidents.

Mise en œuvre ([#28](https://github.com/dascritch/machincast/issues/28), `machincast.interface.sound_card`, `machincast.interface.stream_trial`), avec ce qui est commun aux fiches (`machincast.interface.card`, [§ 8.4](#84-écran-de-détails-dune-banque)) :

- **Encarts** ([#190](https://github.com/dascritch/machincast/issues/190), [#223](https://github.com/dascritch/machincast/issues/223), `machincast.interface.expandable`) : « Métadonnées », « Diffusion », « Enchainement », « Relations » et « Fichier » sont repliés à la première ouverture d'une fiche ; un clic sur leur titre, ou Espace et Entrée quand l'encart a le focus, les déplie ou les replie.
	Seul un conteneur intérieur se cache : ce que la fiche montre ou cache dans l'encart selon le sonore n'est pas touché.
	« Sonore » et « Stream » restent dépliés.
	Ils sont sur deux colonnes ([#728](https://github.com/dascritch/machincast/issues/728)) : à gauche, ce qu'est le sonore, « Sonore », « Stream », « Métadonnées » et « Fichier » ; à droite, comment il passe à l'antenne, « Diffusion », « Enchainement » et « Relations ».
	Dans une fenêtre trop étroite pour elles, les deux colonnes passent l'une sous l'autre (`scrolling.Scrolling`) ; elles défilent sous la frise, qui reste en place.
	« Derniers passages », dessous, sur toute la largeur, prend la place libre ; déplié par défaut, il se replie de même, et reste replié pour le compte (`fiche-sonore/encarts-replies`).
	Les encarts dépliés ou repliés à la main sont retenus pour le compte, dans les réglages des vues (`fiche-sonore/encarts-deplies`) : les fiches de sonore ouvertes ensuite, même après un redémarrage de l'interface, les déplient de même.
- **Frise** ([#223](https://github.com/dascritch/machincast/issues/223), `SoundCard._refresh_timeline`) : pour un fichier, la frise de la pré-écoute, non interactive, sur toute la largeur de la fiche, au-dessus des encarts.
	Sa forme d'onde se calcule en tâche de fond, une fois par fichier.
	Son plan suit aussitôt les champs de la fiche, même pas encore enregistrés : crossfades, début et fin détectés, « Toujours jouer sans les silences en début et en fin », avec les crossfades par défaut et les positions des fondus des paramètres du service ; son infobulle donne le résumé du plan ; ce plan est celui de la pré-écoute et de la diffusion ([#937](https://github.com/dascritch/machincast/issues/937)) : toutes les propriétés du sonore, gain appliqué compris, ses positions propres de fondus, et le retrait des silences que demande une banque qui le contient.
	Un stream n'a pas de frise.
- **Vérification complète** ([#190](https://github.com/dascritch/machincast/issues/190), `machincast.interface.check.FullCheck`) : le bouton, à côté de « Pré-écoute… », pour un fichier enregistré, fait l'audit complet de ce seul sonore en tâche de fond, comme `Machin indexer --full-audit --sound N` : décodage, tags, silences au seuil `silences.threshold`.
	Déjà audité au même seuil, au fichier inchangé, il n'est pas redécodé, et la barre d'état le dit (« Déjà audité au seuil de -40 dB, fichier inchangé : Neige, actif. », [#206](https://github.com/dascritch/machincast/issues/206)).
	Le bouton devient « Vérification… », inactif, et la fiche dit « Vérification complète en cours… » ; à la fin, la barre d'état donne le résultat (« Vérification terminée : neige.flac, actif. »), et une question (`dialogs.offer_refresh`) propose de rafraîchir la fiche, qui montre alors ce que l'indexeur a écrit.
	Une fiche fermée entre-temps ne demande rien.
	Un stream ne se vérifie pas.
	Pendant la vérification, l'artiste, le titre, la durée et le début et la fin détectés ont l'infobulle « Vérification complète en cours : cette valeur sera mise à jour. », et la dernière vérification complète est « en cours… » ; tout revient à la fin ([#388](https://github.com/dascritch/machincast/issues/388)).
	La vérification ne prend pas le verrou de `Machin_indexer` : elle tourne même pendant une indexation.
- **Analyse complète proposée** ([#388](https://github.com/dascritch/machincast/issues/388)) : sous les champs, au-dessus des boutons, la fiche d'un fichier jamais audité (`audited_at` vide) dit « Jamais vérifié en entier : ses silences ne sont pas mesurés. « Vérification complète » le fait maintenant. ».
	Des champs que l'indexeur remplit, saisis à la main (`sound_card.AUTOMATIC` : artiste, titre, durée, début et fin détectés, et les clés des métadonnées musicales, `music_metadata.<clé>`), sont nommés à la suite (« Saisis à la main : titre, début détecté. … »), avec le bouton « Revenir aux valeurs du fichier… ».
	Confirmé (`dialogs.confirm_action`), il retire ces champs de `edited_fields` (`queries.sounds.forget_edited`), puis lance la vérification complète forcée (`FullCheck.launch(…, force=True)`), qui relit le fichier même déjà audité au même seuil et inchangé, et réécrit ces valeurs.
	Le bouton n'est visible qu'avec de tels champs, et inactif sur une fiche modifiée, avec l'infobulle « Enregistrer ou annuler d'abord les modifications de la fiche. » ; rien n'est proposé pendant une vérification.
- **Onglet** : « Sonore : » suivi du titre, ou du nom du fichier, ou de l'adresse d'un stream.
	Une fiche par sonore ; une banque et un sonore de même identifiant ont chacun la leur.
- **Champs** : artiste, titre, les clés de `music_metadata` tenues par l'indexeur (`year` et `track` en nombres entiers) ; dans « Diffusion », dans cet ordre ([#223](https://github.com/dascritch/machincast/issues/223)) : masquage de l'artiste et du titre (« Selon la configuration », « Masqués », « Affichés »), période de diffusion à cocher (« Diffusion à partir du », « Diffusion jusqu'au »), maximum de lectures (0 = illimité) ; dans « Enchainement », pour un fichier, la détection de silence ([#146](https://github.com/dascritch/machincast/issues/146)) : la case `silence_detection` (« Toujours jouer sans les silences en début et en fin »), et le début et la fin détectés, au centième de seconde, chacun à cocher (décoché : `NULL`, aucun silence détecté de ce côté), qui ensemble restent plus courts que la durée du sonore.
	Ils s'appellent « Début détecté » et « Fin détectée » tant qu'ils sont ceux de l'indexeur, « Début » et « Fin » dès qu'ils sont saisis à la main, dans la fiche ou avant (`edited_fields`, `sound_card.MARKERS`, [#330](https://github.com/dascritch/machincast/issues/330)).
	Cochés, chacun a un curseur sur la frise de la fiche (`Timeline.show_sliders`) : un trait pointillé, à prendre à la souris à `SLIDER_SOCKET_JACK` points près, qui se glisse et règle sa case (`Timeline.moved_slider`), le début depuis le début du fichier, la fin depuis sa fin.
	Le début ne passe jamais après la fin : chaque curseur est borné par l'autre (`Timeline.bound`), chaque case a pour maximum la durée moins l'autre silence coché (`SoundCard._bound_silences`), et l'enregistrement refuse deux silences qui couvrent la durée ; puis, pour tout sonore, les crossfades de début et de fin, à cocher : décoché, non paramétré, `NULL` ([#145](https://github.com/dascritch/machincast/issues/145)).
	Chaque crossfade se règle d'un curseur horizontal (`machincast.interface.slider.DurationSlider`), de 0 à la durée maximale des paramètres du service (10 s par défaut), au pas des préférences, la valeur écrite à sa droite (« 2,5 s ») ; un crossfade enregistré plus long allonge le curseur, sans être raboté.
	L'état.
	Les autres clés des métadonnées sont montrées, jamais modifiées.
	Les textes sont enregistrés sans les espaces qui les entourent ; un champ vide est NULL, ou une clé absente.
	Sous la case, l'encart nomme les banques qui jouent le sonore sans ses silences détectés, leur détection de silence cochée, même sa case décochée : « Joué sans ses silences détectés par les banques « Jingles », « Nuit ». » ([#672](https://github.com/dascritch/machincast/issues/672), `queries.sounds.relations`) ; seules les banques ont ce réglage, une séquence ou un événement joue le sonore tel que sa fiche le règle.
	Avec le plugin loudness_normalization, l'encart « Niveau » donne de même le gain de chaque banque qui a ses propres cible ou plafond, l'ajustement manuel compris.
- **Écriture** : seuls les champs qui diffèrent de ce que la fiche a lu sont écrits, sous verrou de la ligne ; les autres gardent ce que l'indexation ou la diffusion y a mis entre-temps.
	Chacun est ajouté à `edited_fields`, sauf l'état.
	La fin de la période doit suivre son début ; un stream doit avoir une adresse ou un feed ; un sonore effacé de la base entre-temps n'est pas enregistré.
- **État** : la fiche montre tous les états, dans l'ordre de la liste des sonores ; seuls l'état du sonore, puis `active` et `disabled`, se choisissent, les autres sont grisés ([#223](https://github.com/dascritch/machincast/issues/223)) ; un sonore `preview` ne change pas d'état.
- **Stream** : adresse directe ou feed existant (leur gestion : [§ 8.13](#813-feeds-de-streams)) ; événement de secours parmi les événements `fallback`, ou aucun.
	Le **test à la demande** décode le flux de l'adresse saisie, sans le jouer ni l'enregistrer, par GStreamer (`uridecodebin`, `fakesink`) : il répond dès une seconde de son décodée, et dit alors le type du flux et son débit, lus dans les tags de GStreamer (codec, débit nominal, sinon mesuré ; « de type inconnu », « à débit inconnu » sans eux, [#223](https://github.com/dascritch/machincast/issues/223)) : « Le flux répond : du son arrive, en MPEG-1 Layer 3 (MP3) à 128 kbit/s. » ; il ne répond pas sur une erreur ou après 10 s.
	Le bus est relevé par un minuteur de Qt : l'interface reste utilisable.
	La connexion se ferme à la fin du test, à la fermeture de la fiche et à celle de la fenêtre.
- **Passages** : les 50 derniers débuts de passage du sonore dans `airplay`, avec leur fin, et les lignes du log de ce sonore, de niveau `warning` ou `incident`, notées entre le début et la fin du passage (ou depuis le début, pour le passage en cours).
	La colonne « sans incident » de l'airplay n'est plus montrée ([#125](https://github.com/dascritch/machincast/issues/125)) : les incidents eux-mêmes le disent.
- **Dossier** ([#125](https://github.com/dascritch/machincast/issues/125)) : un bouton ouvre le dossier du fichier dans le navigateur de fichiers du poste (`dialogs.open_folder`), pour un fichier seulement.
- **Relations** : séquences (`sequence_items`), banques (`bank_sounds`) et événements (`event_items`) qui citent directement le sonore, dans cet ordre, puis par nom ; un double-clic demande leur fiche (`requested_opening`).
	Une banque dont le sonore sort des durées a l'icône d'anomalie et une infobulle qui dit pourquoi ([#147](https://github.com/dascritch/machincast/issues/147)).
	Le clic droit sur une relation ([#331](https://github.com/dascritch/machincast/issues/331), `SoundCard.relation_menu`) propose « ➖ Retirer de la séquence « … » », « … de la banque « … » » ou « … de l'événement « … » », sauf pour un sonore supprimé : la relation quitte la fiche, modifiée, et « Enregistrer » efface, dans la même transaction, toutes les places du sonore dans la liste de l'élément (`RELATION_LISTS`) ; « Annuler les modifications » la rétablit.
	D'une banque dont un répertoire contient le fichier, le retrait passe d'abord par l'avertissement de réintégration de la fiche de la banque (`dialogs.confirm_removal`).
	Ni le fichier ni l'élément ne sont touchés autrement.
- **Fichier**, pour un fichier : `mime_type` ([#121](https://github.com/dascritch/machincast/issues/121)) ; encodage moyen, taille × 8 / durée, en kbit/s ; taille (unités décimales) et date de modification lues par `stat` à l'ouverture de la fiche, et date de création par `stat --format=%W` (statx), inconnue si le système de fichiers ne la garde pas ; `checked_at`, la dernière vérification complète par l'indexeur.
- **Pré-écoute** ([#116](https://github.com/dascritch/machincast/issues/116), [#29](https://github.com/dascritch/machincast/issues/29), `machincast.interface.preview`) : le bouton « Pré-écoute… » de la fiche, inactif pour un nouveau stream pas encore enregistré, envoie le sonore à la fenêtre de pré-écoute (`Card.requested_preview`).
	La fenêtre de pré-écoute (`PreviewWindow`) est unique, et sans fenêtre parente ([#325](https://github.com/dascritch/machincast/issues/325)) : une fenêtre de premier niveau, sans `transientParent`, qui a sa propre entrée dans le gestionnaire des tâches du bureau et n'est pas gardée au-dessus de l'interface ; l'interface la ferme en se fermant, et la détruit avec elle.
	Fermée, elle arrête sa lecture, puis sa relève de 50 ms, qui reprend à sa réouverture ([#627](https://github.com/dascritch/machincast/issues/627)) : cachée, elle occupait sinon l'interface, au détriment du VU-mètre de l'onglet Antenne.
	Le clic droit sur la ligne d'un sonore propose aussi « Pré-écoute… », en tête du menu, séparée des autres entrées, avec l'icône du bouton (`display.offer_preview`, [#226](https://github.com/dascritch/machincast/issues/226)) : dans l'airplay de l'onglet Antenne (`DefaultScreen.airplay_menu`), la liste des sonores (`List.line_menu`, hors des choix), les éléments d'une séquence ou d'un événement (`ItemList.line_menu`) et les sonores d'une banque (`BankCard.sound_menu`).
	Elle vaut pour le sonore de la ligne cliquée, même dans une sélection ; une ligne sans sonore en base (banque, séquence, fichier déposé pas encore enregistré, passage d'un sonore supprimé depuis) n'a pas cette entrée, ni de menu s'il n'en a pas d'autre.
	Chaque écran émet `requested_preview`, que la fenêtre principale relie à sa pré-écoute.
	Cette fenêtre est indépendante, et unique pour toute l'interface (`MainWindow.preview`) : un autre sonore y remplace le précédent, à l'arrêt ; « Affichage → Pré-écoute… » la ramène au premier plan, avec son sonore, ou l'ouvre sans sonore.
	Elle se ferme avec l'interface, et sa fermeture arrête la lecture.
	- Paramètres fins de lecture ([#823](https://github.com/dascritch/machincast/issues/823), `machincast.interface.fine_settings`) : sous la frise d'un fichier, un tableau replié, `FineSettings`, règle les fondus du sonore qu'on y pré-écoute.
		Ses colonnes sont le début (fade-in) et la fin (fade-out), ses lignes la lecture (début et fin détectés), le fade avec son auto, le point de fade, la position du fade et la durée du fade, qui n'excède jamais 10 secondes.
		Le fade coché vaut un crossfade non nul ; décoché, il vaut 0, et grise les cellules dessous et sa case auto.
		Le fade auto, à droite du fade dans la même cellule, coché, laisse le crossfade non réglé à la main (colonne à NULL, donc celui de la banque ou de la configuration) et grise le point, la position et la durée de sa colonne ; décoché, la durée du curseur est le crossfade du sonore.
		Le point de fade est celui autour duquel le fondu se place, selon sa position : par défaut le silence détecté, sinon `properties` → `fade_in_point`, depuis le début du fichier, et `fade_out_point`, depuis sa fin, en secondes, sans nouvelle colonne.
		La frise suit chaque réglage, avant tout enregistrement, et quatre curseurs s'y glissent : le début et la fin joués, deux grands crochets rouges « [ » et « ] », règlent les silences de la ligne lecture, la fin du fade-in et le début du fade-out règlent le point de leur côté.
		Un sonore fourni par une banque qui retire les silences détectés est joué sans eux dans la pré-écoute, qui ne sait pas de quelle banque il sort (`queries.banks_detect_silences`).
		Au-dessus du tableau, la case « Toujours jouer sans les silences en début et en fin » est celle de la fiche du sonore (`silence_detection`), enregistrée comme le reste quand la souris quitte le tableau ; la pré-écoute retire aussi les silences si une banque qui contient le sonore le demande.
		La fiche du sonore ouverte se relit quand la pré-écoute se ferme, ou quand le focus revient sur la fenêtre principale, si le tableau a enregistré des réglages de ce sonore entre-temps ; une fiche modifiée demande d'abord quoi faire de ses modifications.
		Les cellules ont la précision du dixième de seconde : y passer la souris n'enregistre rien d'une valeur plus fine.
		Le tableau n'a pas de bouton « Enregistrer » : quand la souris le quitte (`leaveEvent`), avant de passer à un autre sonore et à la fermeture de la fenêtre, `save_changes` écrit les réglages changés, et rien sinon ; les colonnes modifiées s'ajoutent à `edited_fields`, puis viennent les propriétés.
		L'écoute comme à l'antenne suit aussitôt le plan réglé, sans recharger la pré-écoute ; « Revenir aux précédents réglages » remet les réglages de l'ouverture.
		« Valeurs auto » de la lecture retire les silences de `edited_fields` et demande l'audit complet du sonore, qui les remesure ([#939](https://github.com/dascritch/machincast/issues/939)) : tant que l'audit dure, `FineSettings.locked` grise le tableau, ses boutons et la case des silences, montre la pastille « Un instant, recalculs en cours » et verrouille les curseurs de la frise (`Timeline.locked`) ; `FineSettings.finish_audit`, que la fenêtre principale appelle à la fin de l'audit, relit la base et lève le verrou ; celles du point retirent la clé de `properties`, celles de la position et de la durée reviennent aux réglages globaux.
		Un stream n'a pas de tableau actif.
	- Lecteur : un pipeline playbin3 de GStreamer (`machincast.audio.PLAYER`, [#284](https://github.com/dascritch/machincast/issues/284)), relevé par un minuteur de Qt.
		Ses changements d'état (lecture, pause, arrêt), comme ceux du VU-mètre de l'antenne, de la forme d'onde et du test d'un flux, se font hors du fil de l'interface, un à un dans l'ordre demandé (`machincast.interface.states.Pilot`, [#259](https://github.com/dascritch/machincast/issues/259)) : un serveur audio qui tarde à répondre, au retour d'un écran verrouillé, ne fige pas l'interface ; une erreur de la sortie arrête la pré-écoute, qui la signale.
		Boutons ([#732](https://github.com/dascritch/machincast/issues/732)) : « Lecture », un triangle vert devant le mot (`preview.play_icon`), de la taille d'un bouton « Pré-écoute », caché pendant la lecture ; « Arrêt » à sa place, un carré gris de la hauteur du triangle (`stop_icon`).
		Pour un fichier, « Arrêt » garde la position : c'est sa pause ; « Lecture » reprend, et « ↺ Recommencer », montré à côté en pause seulement, relance du début.
		Une source en direct, l'antenne, un stream ou une entrée audio (`Source.live`), n'a ni pause ni « Recommencer » : « Arrêt » la coupe, « Lecture » la reprend au présent.
		La position d'un fichier se règle sur sa frise, pendant sa lecture ou sa pause ; temps écoulé sur durée, la durée en base avant la lecture, dans la police des horloges (`display.counter`).
		La fin du fichier ramène à l'arrêt ; un fichier introuvable ou une erreur de GStreamer est signalé (« Lecture impossible : … »).
		Lecteur bloqué ([#504](https://github.com/dascritch/machincast/issues/504), `Player._blocked`, `_relaunch`) : avec GStreamer 1.28.2, playbin3 ne démarre parfois jamais, sans erreur ni fin, decodebin3 ne créant pas de décodeur (3 lectures sur 300 d'un FLAC d'une seconde, sous charge).
		Comme une voie de l'antenne ([#281](https://github.com/dascritch/machincast/issues/281)), un fichier dont le pipeline n'a pas reçu de son (état PAUSED ou PLAYING) 2 secondes après sa construction (`GUARD_DELAY`) est relancé dans un nouveau pipeline, dans l'état demandé, lecture ou pause, deux fois au plus (`RELAUNCHES`), puis signalé (« Lecture impossible : aucun son 2 s après son lancement, après 2 relances »).
		Un déplacement demandé avant que le pipeline ait reçu du son, sur la frise ou au début de la partie jouée, attend qu'il en ait, relance comprise, au lieu d'être perdu.
		Chaque relance est notée au journal (« pré-écoute : aucun son 2 s après son lancement, lecture relancée (1/2) »).
		Un stream, qui a son délai de connexion, et l'écoute de l'antenne n'y sont pas soumis.
	- Entrée audio ([#732](https://github.com/dascritch/machincast/issues/732), `Player._build_input`) : le stream du feed d'une entrée audio, d'adresse `input:` et son périphérique, se pré-écoute en captant l'entrée (`antenna_port.input_source`, le signal de test sur la sortie factice), sur la sortie de pré-écoute, jamais à l'antenne ; la ligne de la source dit « Entrée audio : » et son périphérique, sans secondes pré-décodées, comme l'antenne.
	- Frise d'un fichier ([#224](https://github.com/dascritch/machincast/issues/224), `machincast.interface.timeline`) : elle tient lieu de barre de position, sur toute la durée du fichier ; un stream, l'antenne et la fenêtre sans sonore n'ont ni frise ni barre de position.
		Elle montre :
		- la forme d'onde, calculée en tâche de fond dès que le fichier est chargé (`WaveShape`) : un pipeline GStreamer à part (`uridecodebin`, `audioconvert`, `level`, `fakesink` sans synchronisation) décode le fichier aussi vite qu'il le peut, et relève le niveau crête et le niveau moyen (RMS) du canal le plus fort ([#223](https://github.com/dascritch/machincast/issues/223)), par mesures de la durée du fichier sur 1 500, d'au moins 10 ms.
			Le minuteur de la fenêtre relève son bus : l'interface n'attend jamais, et la forme apparaît au fil du décodage.
			Une relève ne lit le bus que 20 ms au plus (`WaveShape.read_budget`), puis rend la main ; le reste se lit à la relève suivante : sur un fichier de plus d'une heure, ou sans durée connue (une mesure toutes les 50 ms), le décodage poste des mesures aussi vite qu'on les lit, et sans budget la relève ne finirait qu'avec lui, l'interface figée ([#949](https://github.com/dascritch/machincast/issues/949)).
Le dessin de la forme d'onde, calcul des colonnes et de la teinte compris, se fait dans un fil de travail : la peinture de la frise ne fait que recopier l'image déjà dessinée, et l'image d'avant reste montrée jusqu'à l'arrivée de la nouvelle ([#949](https://github.com/dascritch/machincast/issues/949)).
Sans durée connue de la base, la forme d'onde la lit dans le fichier à son préchargement, avant de choisir le pas des mesures : elle compte alors 1 500 mesures environ, reprend celles du cache disque s'il les a, et la frise garde la proportion de ce qui est déjà mesuré au lieu de s'étirer ([#951](https://github.com/dascritch/machincast/issues/951)).
Pendant son calcul, la frise ne se rafraîchit que toutes les minutes de sonore mesurées (environ 60 fois pour un sonore d'une heure) : le premier dessin vient dès la première mesure, le dernier à la fin du calcul, et une autre taille, couleur ou durée de la frise la redessine aussitôt ([#953](https://github.com/dascritch/machincast/issues/953)).

			La frise dessine la forme d'onde dans une image gardée, que chaque peinture ne fait que recopier : une autre taille la redessine tout entière, une mesure de plus ne redessine que le morceau de colonnes qu'elle touche, et un déplacement de la tête de lecture rien ([#943](https://github.com/dascritch/machincast/issues/943)).
			Les quatre dernières images de formes d'onde finies sont gardées avec ce dont elles dépendent, et une frise qui montre une forme d'onde déjà dessinée à sa taille, sa couleur et sa durée la reprend aussitôt : un sonore qui passe de « prochain » à « en cours » sur l'onglet Antenne n'est pas redessiné ([#957](https://github.com/dascritch/machincast/issues/957)).
			Si la largeur de l'autre frise diffère de moins de 10 points, comme avec une fenêtre de largeur impaire, l'image est étirée au lieu d'être redessinée ([#957](https://github.com/dascritch/machincast/issues/957)).
			Les mesures d'un fichier décodé jusqu'au bout sont aussi gardées dans le cache disque de l'utilisateur, `$XDG_CACHE_HOME/machincast/waveforms/ab/cd/<sha256 du chemin complet>.npz` (`ab` et `cd` : les quatre premiers caractères du hachage), sur 8 bits pour les crêtes et le niveau moyen : une entrée pèse environ 3 Ko, 8 Ko avec une teinte ([#945](https://github.com/dascritch/machincast/issues/945), `WaveformCache`).
			Une entrée n'est reprise, aussitôt et sans décodage, que si la taille et la date de modification du fichier, le pas de mesure et la définition de la teinte sont les mêmes ; sinon elle est supprimée et le fichier décodé de nouveau.
			Un fichier de durée inconnue n'a pas d'entrée : ses mesures sont trop nombreuses.
			Le cache tient dans `interface.waveform_cache` Mo (200 par défaut, 0 : pas de cache) et laisse toujours 10 % d'espace libre sur son point de montage : les entrées les moins récemment lues, une lecture mettant leur date à jour, partent d'abord.
			Il s'élague à l'ouverture de l'interface, en tâche de fond, au début de toute indexation qu'elle lance, et quand l'espace libre manque à l'écriture d'une entrée.
			Absent, non inscriptible ou plein, il ne gêne rien : le fichier est décodé comme sans cache, sans erreur affichée.
			Le fichier n'est que lu.
			Un autre sonore, ou la fermeture de la fenêtre, arrête le calcul ; un fichier introuvable ou illisible le dit sur la frise (« Forme d'onde indisponible : … ») ;
		- les silences détectés (`detected_start`, `detected_end`, [§ 6.1](#61-vérification-des-sonores-existants-hors-streams)) : hachures pleines, sur un voile, si le sonore est joué sans ses silences (`silence_detection`), hachures pâles s'ils sont joués ;
		- les crossfades, en rampes posées comme l'enveloppe de la diffusion (`machincast.shared.fades.envelope`), autour des silences retirés selon les positions des fondus ([#234](https://github.com/dascritch/machincast/issues/234)) : une rampe qui déborde du fichier part, ou s'arrête, au volume qu'elle a au bord du fichier ; l'infobulle d'un fondu d'un sonore joué sans ses silences dit sa position (« se termine au début détecté ») ; un crossfade non paramétré est celui des paramètres du service ([§ 8.11](#811-menu)), et son infobulle le marque « (défaut) ».
			La montée n'a lieu à l'antenne que si le sonore précédent a un crossfade de fin, ce que dit son infobulle ;
		- la tête de lecture.
			Un clic, ou un glissement à son relâchement, place la lecture ; au clavier, les flèches la déplacent d'une seconde.
			L'infobulle nomme la zone sous la souris (« Silence de fin : 0,50 s, retiré à l'antenne »), ou l'instant (« 0:01,00 »).
			Les zones se distinguent par leur motif, pas qu'à la couleur, celles du thème du poste.
			Hors de la lecture, la frise est inactive, mais ne se grise pas : elle garde ses couleurs.
		- Sous la frise, la partie jouée à l'antenne et sa durée (« Joué à l'antenne : 0:01,00 → 0:38,00 (0:37,00) »), qui suit la règle de la diffusion (`machincast.shared.fades.put`, [#234](https://github.com/dascritch/machincast/issues/234)) : la lecture et ses fondus se placent autour des silences selon les positions des fondus, suivie de « · silences jamais mesurés » pour un fichier jamais audité (`audited_at`).
			« Début joué » place la lecture au début de la partie jouée, « Fin jouée » 5 secondes avant le fondu de sortie, ou avant la fin de la partie jouée sans fondu, jamais avant son début ; l'un et l'autre lancent la lecture au besoin.
			« Écouter comme à l'antenne », cochée à l'ouverture de la fenêtre, avec à sa gauche le bouton des paramètres fins de lecture ([#823](https://github.com/dascritch/machincast/issues/823)), ne joue que la partie jouée : la lecture y commence, s'arrête à sa fin, et son volume (propriété `volume` du playbin) suit l'enveloppe des fondus, réglé à chaque relève ; décochée, la lecture reprend son plein volume.
		- La frise montre les valeurs enregistrées en base : une fiche modifiée s'enregistre avant d'être pré-écoutée.
			La banque par laquelle passera le sonore n'est pas connue : ses règles de crossfade et de détection de silence n'y figurent pas.
	- VU-mètre : celui de l'onglet Antenne ([§ 8.1](#81-écran-par-défaut)), horizontal : niveau RMS de chaque canal (élément `level`), de -60 à 0 dB, orange au-delà de -12 dB, rouge au-delà de -3 dB, et crête par-dessus, avec son repère, comme l'imprévu vers un flux ([#796](https://github.com/dascritch/machincast/issues/796)) ; son échelle en dB, sous les canaux, va de -60 à gauche à 0 à droite.
	- Informations : format (codec), débit (celui des tags, sinon « ≈ » la taille du fichier sur sa durée), échantillonnage, sur une même ligne, et, pour un stream reçu par le réseau, sa **mémoire tampon** ([#803](https://github.com/dascritch/machincast/issues/803)) : la jauge de l'onglet Antenne (`machincast.interface.buffer_gauge.BufferGauge`), « 1,2 s sur 7 s », vide à l'arrêt ; elle vise la mémoire tampon du feed du stream, sinon 5 secondes (`STREAM_BUFFER`), et le lecteur reçoit autant de son d'avance ; ni l'antenne ni une entrée audio n'en ont.
	- **Connexion ratée** ([#803](https://github.com/dascritch/machincast/issues/803), `machincast.interface.connection_error`) : « Lecture impossible : connexion à <adresse> impossible : » suivi, pour une réponse HTTP en erreur, de son code et de son message, lus dans le détail de l'erreur de souphttpsrc (« HTTP 404 Not Found ») ; sinon, GStreamer ne disant qu'« Internal data stream error. », la pré-écoute interroge le réseau dans un fil à part (`Diagnosis`), « recherche de la cause… » le temps qu'il réponde : « nom de serveur introuvable : … », « connexion refusée par hôte:port », « pas de réponse de hôte:port en 5 s », ou le message de GStreamer si le serveur accepte la connexion.
	- Sortie : sur la sortie de l'antenne (`audio.output`), le périphérique `audio.preview`, jamais celui de l'antenne.
		Le choix liste les périphériques du poste que voit GStreamer, comme `gst-device-monitor-1.0 Audio/Sink`, ceux de la sortie configurée seulement (`machincast.audio.devices`), lus sur le seul moniteur de périphériques du processus, démarré à la première liste et jamais arrêté ([#305](https://github.com/dascritch/machincast/issues/305)) : avec GStreamer 1.28.2, le lire trop tôt donnait une liste incomplète, et l'arrêter pendant son démarrage ([#289](https://github.com/dascritch/machincast/issues/289)), ou pendant que des sorties vont et viennent avec PipeWire 1.6.2, tuait l'interface ([Mesurer la liste des périphériques audio](developpement/poste.md#mesurer-la-liste-des-périphériques-audio)) : nœuds PipeWire, désignés par leur `node.name`, périphériques PulseAudio ou ALSA, par leur nom interne ; celui de la diffusion y est grisé, suivi de « (diffusion) », et ne peut pas être choisi, même par le clavier ; le périphérique configuré vient d'abord, « (introuvable) » s'il est absent.
		Le choix arrête la lecture, et s'enregistre dans `audio.preview` du fichier de configuration, qui garde ses commentaires ; sans fichier, il vaut pour la session.
	- Désactivée ([#339](https://github.com/dascritch/machincast/issues/339)) : sur l'entrée « Sortie factice » (`audio.preview = "dummy"`, `Audio.disabled_preview`), la fenêtre de pré-écoute ne s'ouvre jamais (`MainWindow._preview`), et chaque bouton et chaque entrée de menu qui lance une pré-écoute est grisé, avec l'infobulle « Pré-écoute désactivée : sa carte son est la sortie factice (Fichier → Préférences de l'interface…, page Audio). » (`display.set_preview`) : « Pré-écoute… » du menu « Affichage » et des menus contextuels, « Pré-écoute de l'antenne » du menu « Diffusion » et Alt+P, le bouton « Pré-écoute » du prochain sonore, celui de la fiche d'un sonore ; un clic sur le VU-mètre ou sur la frise du prochain sonore n'ouvre rien.
		La fenêtre principale suit la configuration à son ouverture, puis les préférences, fiches ouvertes comprises.
	- Écoute de l'antenne ([#24](https://github.com/dascritch/machincast/issues/24)) : un clic sur le VU-mètre de l'onglet Antenne, le bouton « Moniteur de l'antenne » du cartouche de l'état de la diffusion, l'icône du casque seule, aux couleurs des autres boutons, son intitulé gardé pour l'accessibilité, montré seulement quand la diffusion tourne, blanc compris, ou pendant l'écoute de l'antenne ([#531](https://github.com/dascritch/machincast/issues/531), [#604](https://github.com/dascritch/machincast/issues/604)), ou « Moniteur de l'antenne », en tête du menu « Diffusion », chargent l'antenne dans la fenêtre de pré-écoute, à la place du sonore précédent, et la lancent aussitôt ([#223](https://github.com/dascritch/machincast/issues/223), [#245](https://github.com/dascritch/machincast/issues/245)).
		Le titre de la fenêtre est « en cours : » suivi du texte public du sonore en cours (champ `public_text` de la socket d'état, `—` sans), qu'il suit tant que la fenêtre écoute l'antenne ; la ligne de la source est ce même texte public, à la place du port de monitoring ([#531](https://github.com/dascritch/machincast/issues/531)).
		Le moniteur de l'antenne n'a ni temps, ni « Début joué », « Fin joué » et « Écouter comme à l'antenne » ([#604](https://github.com/dascritch/machincast/issues/604)) : ces commandes sont cachées ; il a « Lecture » et « Arrêt », comme toute source en direct ([#732](https://github.com/dascritch/machincast/issues/732)) ; et la frise est la forme d'onde du direct (`machincast.interface.live_wave.LiveWave`), dessinée à la volée, une colonne par relevé du niveau du canal le plus fort, sur les trente dernières secondes ; elle se vide à chaque nouvelle écoute.
		Sous PipeWire, quand l'antenne et la pré-écoute y sont toutes deux, la lecture relie dans le graphe de PipeWire, par `pw-link` (`machincast.interface.binding`), chaque port de monitoring de l'antenne (`<antenne>:monitor_FL`) à l'entrée du même canal du périphérique de pré-écoute (`<preecoute>:playback_FL`) ; une entrée unique, un casque mono, les reçoit tous.
		C'est une copie du flux de sortie, cadencée par PipeWire, sans rejouer le son ; le pipeline (port, `audioconvert`, `audioresample`, `level`, `fakesink`) ne fait que mesurer pour le VU-mètre.
		La pause, l'arrêt, un autre sonore, un autre périphérique et la fermeture de la fenêtre défont ces liens ; sans ports, ou sans `pw-link`, la lecture s'arrête et le dit.
		Avec le service de diffusion ([#381](https://github.com/dascritch/machincast/issues/381)), l'antenne est sur le PipeWire du service, et la pré-écoute sur celui de la session, que `pw-link` ne relie pas : le pipeline joue le port de monitoring sur la sortie de pré-écoute, comme avec PulseAudio.
		Avec PulseAudio, le pipeline joue ce port sur la sortie de pré-écoute.
		Dans les deux cas, comme un stream : sans position ni durée.

### 8.4 Écran de détails d'une banque

- Édition du nom interne et du nom public ([#99](https://github.com/dascritch/machincast/issues/99)).
- Masquage de l'artiste et du titre.
- Mode « Ordre descendant du tableau des sonores » (séquentiel), « Ordre ascendant du tableau des sonores » ([#535](https://github.com/dascritch/machincast/issues/535)), aléatoire, ou dans l'ordre du nom de fichier, A→Z ou Z→A ([#454](https://github.com/dascritch/machincast/issues/454)) ; seuls les deux ordres du tableau se réordonnent à la main (`bank_card.TABLE_ORDERS`), les autres se trient par colonne.
- Case « ne pas répéter » : la banque ne passe jamais deux fois de suite ([#63](https://github.com/dascritch/machincast/issues/63)).
- Case « détection de silence », décochée pour une nouvelle banque : ses sonores sont joués sans leurs silences détectés ([#146](https://github.com/dascritch/machincast/issues/146)).
- Durées minimale et maximale des sonores ([#147](https://github.com/dascritch/machincast/issues/147)), facultatives : un sonore qui en sort est marqué dans la liste de la fiche, d'après ses durées, avant même l'enregistrement, avec une infobulle (« 3:20 : plus court que le minimum de la banque, 3:30. »).
	Seules les durées de cette banque marquent ses sonores : un sonore hors des durées d'une autre banque n'y est pas marqué ([#210](https://github.com/dascritch/machincast/issues/210)) ; rien n'est refusé, sauf une minimale qui dépasse la maximale.
	La prochaine indexation le retire de la banque ([#195](https://github.com/dascritch/machincast/issues/195)).
- Crossfades de début et de fin ([#143](https://github.com/dascritch/machincast/issues/143)) : pour chacun, une règle, « Garder ceux des sonores », « Appliquer si le sonore n'en a pas » ou « Imposer à tous les sonores », et une durée, qui ne se modifie pas tant que la banque garde ceux des sonores.
- Encart « Enchainement » ([#728](https://github.com/dascritch/machincast/issues/728), `machincast.interface.expandable`) : la détection de silence, les crossfades et le fade-in et le fade-out près d'une crête, sous le nom de l'encart de la fiche d'un sonore.
	Il est replié à la première ouverture d'une fiche ; déplié ou replié à la main, il le reste pour le compte, dans les réglages des vues (`fiche-banque/encarts-deplies`).
	Replié, son titre résume ce que la banque règle elle-même (`BankCard._summarize`, `expandable.summarize`), d'après les champs, avant même l'enregistrement : « Enchainement : sans les silences · crossfade de début imposé 2,5 s · crossfade de fin 1,0 s · fade-in forcé · fade-out interdit » ; ce que la banque laisse décider aux sonores ne s'y dit pas.
- Liste des répertoires indexés : ajout et retrait.
- Liste des sonores liés, réordonnable par glisser-déposer dans l'ordre du tableau, descendant ou ascendant.
	Ajout de sonores, y compris hors des répertoires de la banque.
- Lecture par pages ([#383](https://github.com/dascritch/machincast/issues/383)) : la liste des sonores lit d'abord les `interface.table_rows` premiers (1 000 par défaut), dans l'ordre de la banque (`bank_card.PAGE`, par position, `LIMIT` d'une ligne de plus pour savoir s'il en reste) ; arriver au bas de la liste lit la page suivante (`BankCard._scrolled`, `load_more`), sans modifier la fiche.
	Tant qu'il en reste, le titre du groupe dit « Sonores : N montrés sur T, la suite se charge en descendant », et l'avertissement en haut de la fiche compte aussi les états des sonores pas encore lus (`queries.banks.TAIL_STATES`).
	L'ajout de sonores et le dépôt de fichiers lisent d'abord tout (`load_all`) : ils vont en fin de banque.
	À l'enregistrement, une liste à laquelle l'utilisateur n'a pas touché n'est pas réécrite (`_sounds_changed`) ; une liste modifiée garde, à la suite et dans leur ordre, les sonores pas encore lus, comme ceux qu'une indexation a rattachés entre-temps.
	Un retrait en masse, vidage compris, ne relance qu'une fois l'avertissement (`_in_bulk`) : l'enregistrement d'une banque de 30 000 sonores, sans modification, passait de 472 s à moins d'une seconde.
- Retrait d'un sonore issu d'un répertoire de la banque : l'interface prévient qu'il sera réintégré à la prochaine indexation, et propose un lien ouvrant le navigateur de fichiers dans son répertoire.
	La suppression du fichier se fait hors de l'outil, parfois depuis un autre poste quand l'utilisateur n'a pas le droit d'écriture sur l'emplacement.
- **Filtre et tri des sonores** ([#393](https://github.com/dascritch/machincast/issues/393), `BankCard._filter_sounds`, `_follow_mode`) : un champ « Filtrer… » au-dessus du tableau cache les sonores dont aucune colonne ne contient le texte, sans majuscules ni accents ; il lit d'abord toutes les pages (`load_all`), et le titre du groupe devient « Sonores : n affichés sur N ».
	Une ligne ajoutée ou déposée est filtrée aussi.
	Tant qu'un filtre est rempli, l'ordre ne se change pas : glisser-déposer, « ↥ Monter » et « ↧ Descendre » sont inactifs, un déplacement entre lignes cachées étant ambigu.
	Le tri par colonne (`SoundLine`, la durée par secondes, les autres colonnes par leur texte sans accents) n'existe qu'en mode aléatoire, où l'ordre ne compte pas ; il lit aussi toutes les pages.
	Chaque ligne porte son rang dans la banque (rôle `ORDER`), renuméroté à l'entrée en mode aléatoire ; le passage à l'ordre du tableau, descendant ou ascendant, désactive le tri et, si une colonne était triée, remet les lignes dans ce rang (`_restore_order`) : un ordre trié n'est jamais enregistré.
- Sélection multiple des sonores liés ([#114](https://github.com/dascritch/machincast/issues/114)) : une colonne État ; le clic droit sur plusieurs sonores les active ou les désactive, à l'enregistrement de la fiche (« Annuler les modifications » l'oublie ; un sonore en aperçu reste en aperçu) ; « ➖ Retirer le sonore » les retire tous, avec un seul avertissement pour ceux des répertoires de la banque ; « Monter » et « Descendre » ne servent qu'à un sonore seul.
- Copier-coller des sonores ([#129](https://github.com/dascritch/machincast/issues/129), `BankCard.copy_sounds`, `paste_sounds`, `machincast.interface.clipboard`) : le même presse-papiers que les éléments d'un événement ou d'une séquence, dans les deux sens.
	Les sonores collés sont relus en base, et ajoutés une fois chacun : après la ligne courante dans l'ordre du tableau, sans filtre, en fin de liste ou à leur place dans le tri sinon.
	Une banque ou une séquence copiée est laissée de côté (« Laissé de côté, une banque ne contient que des sonores : … »), comme un stream pas encore créé ; un sonore déjà dans la banque n'est pas collé (« Déjà dans la banque, pas collé une seconde fois : … »).
	Un fichier pas encore en base est collé comme un fichier déposé, au crible du service.

Mise en œuvre ([#31](https://github.com/dascritch/machincast/issues/31), `machincast.interface.bank_card`, `machincast.interface.choice`, `machincast.interface.dialogs`) :

- **Onglet** : la fiche s'ouvre dans un onglet de la fenêtre, « Banque : <nom interne> », depuis la liste des banques ; une fiche déjà ouverte revient au premier plan.
	Le bouton « Nouvelle banque » de la liste ouvre une fiche vide, « Nouvelle banque » : séquentielle, au masquage hérité, sans « ne pas répéter ».
	Seuls les onglets des fiches se ferment.
- **Enregistrement** : les modifications restent dans la fiche jusqu'à « Enregistrer », qui les écrit en une transaction, puis relit la banque ; pendant l'enregistrement, toute la fiche est grisée ([#382](https://github.com/dascritch/machincast/issues/382), `Card.save`), et se dégrise à la fin.
	Réussi par « Enregistrer », l'enregistrement d'une banque, d'un événement, d'une séquence, d'un sonore ou d'un feed ferme son onglet (`Card.CLOSES_AFTER_SAVE`, `Card.finished`), sans autre annonce : seuls les problèmes se signalent ; l'enregistrement demandé au rafraîchissement d'une fiche modifiée la laisse ouverte ; refusé, la fiche reste ouverte et dit pourquoi ; « Annuler les modifications » la relit sans rien écrire.
	Les deux boutons ne servent qu'à une fiche modifiée.
	Les noms sont enregistrés sans les espaces qui les entourent, un nom public vide comme NULL.
	Un nom interne vide ou déjà pris, ou une base injoignable, laisse la fiche modifiée, avec un message.
- **Fermeture** : fermer une fiche modifiée, ou la fenêtre qui en a, demande Enregistrer (Entrée), Abandonner ou Continuer l'édition (Échap), qui garde la fiche ouverte et modifiée ; un enregistrement refusé garde la fiche ouverte.
	Un bouton d'annulation dit ce qu'il annule ([#822](https://github.com/dascritch/machincast/issues/822)) : « Annuler les modifications » sur une fiche, « Continuer l'édition » à la fermeture, « Annuler : <action> » à la confirmation d'une action sur plusieurs éléments et au choix d'un jour ou d'un moment, « Annuler la suppression », « le retrait », « la création », « l'ajout » ou « la maintenance » aux autres questions ([#983](https://github.com/dascritch/machincast/issues/983)), « Ne pas tester » avant l'enregistrement d'un flux de streaming.
- **Avertissement** ([#328](https://github.com/dascritch/machincast/issues/328), `Card.warn`) : ce qui ne refuse rien, mais que la diffusion ne jouera pas comme prévu, s'affiche en haut de la fiche, sous l'erreur, dans un cadre au liseré orange de 4 pixels (`card.WARNING_OUTLINE`, `#ef6c00`), nommé « Avertissement » pour les lecteurs d'écran, précédé de « ⚠️ » : un événement vide, avec ce qu'en fait la diffusion selon sa priorité ; un secours qui fait appel à un flux externe, un stream, directement, par une banque ou par une séquence, feeds ajoutés compris ([#403](https://github.com/dascritch/machincast/issues/403), `lists.calls_stream`) : « Un secours qui fait appel à un flux externe n'est pas recommandé : une perte du réseau le ferait taire, comme le flux qu'il secourt. » ; une séquence vide ; une banque sans sonore actif, ou avec des sonores erronés ou non supportés (comme la liste des banques), d'après les états que montre la fiche, choisis compris.
	Les appels sautés d'une banque « ne pas répéter » restent sous la liste des éléments.
	Le masquage `True` s'appelle « Masqué par le nom public de l'événement », « … de la séquence » ou « … de la banque ».
- **Erreurs** ([#270](https://github.com/dascritch/machincast/issues/270), `Card.flag_error`, valable pour toutes les fiches : événement, séquence, banque, sonore, feed) : un enregistrement refusé (`Refus`, qui nomme les champs en cause), ou impossible, et une suppression ou une restauration empêchée ou impossible, s'affichent en haut de la fiche, au-dessus de tout, dans un cadre au liseré rouge de 4 pixels (`card.OUTLINE`, `#d32f2f`, lisible en thème clair comme sombre), nommé « Erreur » pour les lecteurs d'écran.
	Le libellé de chaque champ en cause est précédé de « ⚠️ » (`card.REPORTED`) : l'étiquette de sa ligne de formulaire, ou la case à cocher qui le nomme (nom interne ; priorité et début pour une émission sans début ; début et fin pour une fin qui ne suit pas le début ; priorité, début et fin pour un chevauchement ; priorité d'un secours désigné ; durées minimale et maximale ; début et fin de diffusion ; début et fin détectés ; adresse directe et feed d'un stream ; nom et adresse d'un feed).
	L'erreur et les ⚠️ restent jusqu'au prochain enregistrement, à « Annuler les modifications » ou à la relecture de la fiche.
	Le message au pied de la fiche ne dit plus que ce qui informe : fichiers ignorés d'un dépôt, élément supprimé, copie dont l'original a disparu.
- **Masquage** : « Hérité du sonore » (NULL), « Masqués » (vrai), « Affichés » (faux).
- **Répertoires** : enregistrés sous leur forme normale (`os.path.normpath`), sans doublon, rangés dans l'ordre de leurs caractères.
- **Sonores** : réordonnables par glisser-déposer ou par « ↥ Monter » et « ↧ Descendre », dans l'ordre du tableau seulement, descendant ou ascendant ; une ligne ne se dépose pas dans une autre.
	« ↥ Monter » et « ↧ Descendre » bougent ensemble tous les sonores choisis, d'un rang, en gardant leur ordre ([#527](https://github.com/dascritch/machincast/issues/527)).
	Les boutons d'une ligne ne servent qu'à une ligne choisie.
	L'ajout se fait parmi les sonores déjà en base (`Choice`, la liste filtrable des sonores à sélection multiple), ou par dépôt de fichiers (ci-dessous) ; l'ajout de fichiers depuis la liste des sonores est décrit au [§ 8.8](#88-ajout-dun-sonore).
	L'avertissement de réintégration vaut pour un fichier sous l'un des répertoires de la fiche, sous-répertoires compris, et ouvre le dossier du fichier.
	Un double-clic ou Entrée sur un sonore demande sa fiche (`requested_opening`, [#115](https://github.com/dascritch/machincast/issues/115)) ; une ligne de fichier déposé, sans identifiant, n'en demande pas.
- **Dépôt depuis le navigateur de fichiers** (`machincast.interface.drop.FileDrop`, un filtre d'événements sur la zone d'une liste) : des dossiers sur les répertoires, des fichiers sonores sur les sonores, dans les deux modes.
	Le dépôt est toujours accepté comme une copie, jamais comme un déplacement que le navigateur de fichiers achèverait en supprimant l'original ([#96](https://github.com/dascritch/machincast/issues/96)) ; un glisser qui ne propose pas la copie est refusé.
	Les chemins sont pris sous leur forme normale.
	Un fichier déjà en base reprend son sonore ; un fichier pas encore en base devient, à l'enregistrement seulement, un sonore à l'état `preview` ([§ 8.8](#88-ajout-dun-sonore)).
	Le reste est ignoré, et la fiche le dit.
	Un glisser sans fichier local (texte, adresse web, ligne d'une liste) passe au travers.
- **Indexation concurrente** : à l'enregistrement, la liste en base est réécrite dans l'ordre de la fiche, suivie des sonores rattachés depuis la lecture de la fiche, ni présents dans la fiche, ni retirés par elle.
	Un sonore effacé de la base entre-temps est oublié.

### 8.5 Écran de détails d'un événement

- Nom interne et nom public.
- Priorité, choisie de la plus basse à la plus haute, comme `fallback` < `background_programming` < `show` < `special` ([#253](https://github.com/dascritch/machincast/issues/253)) : secours, fil musical, émission, spécial.
	L'imprévu ([#402](https://github.com/dascritch/machincast/issues/402)) ne s'y choisit pas : la fiche d'un imprévu en base montre « Imprévu », grisé, avec l'infobulle « Un imprévu ne se programme pas : sa priorité ne se choisit pas. » ; elle s'enregistre en le gardant, et refuse un jour coché (« Un imprévu ne se répète pas : aucun jour ne se coche. »).
- Masquage de l'artiste et du titre.
- Dates et heures de début et de fin, avec les règles du [§ 3.1](#events).
- Récurrence : jours de la semaine à cocher.
- **Fin de la liste** ([#350](https://github.com/dascritch/machincast/issues/350)) : « Rejouer la liste de lecture » (par défaut), « Basculer vers le fil musical », « Basculer vers un secours », avec le secours à choisir à côté, ou « Prêter son nom au fil musical » ([#399](https://github.com/dascritch/machincast/issues/399) : une liste vide n'est alors pas une anomalie : la fiche n'en avertit pas ([#669](https://github.com/dascritch/machincast/issues/669)), l'infobulle du choix dit « Liste vide : l'événement en dessous, le plus souvent le fil musical, joue sous son nom pendant sa plage. », et la liste des événements ne la marque pas « événement vide »), parmi les événements de priorité secours ; grisée sur « Rejouer la liste de lecture » sans fin cochée, et pour un fil musical ou un secours.
	Une fin décochée rend « Rejouer la liste de lecture ».
	« Basculer vers un secours » sans secours choisi refuse l'enregistrement.
	**Secours d'un stream tombé** : « Celui de chaque stream » (par défaut) ou un secours, qui l'emporte sur celui du stream ; grisé tant que la liste n'a pas de stream, sonore de type stream ou feed ajouté.
	Un événement de secours qu'un événement désigne garde sa priorité, comme celui d'un stream.
- Liste de lecture de banques, de sonores et/ou de séquences ([#99](https://github.com/dascritch/machincast/issues/99)), réordonnable par glisser-déposer, doublons autorisés.
- Avertissement quand une banque « ne pas répéter » occupe deux lignes contiguës, y compris la dernière et la première d'un événement qui boucle : le deuxième appel sera ignoré à la diffusion ([§ 4.4](#44-choix-dun-sonore-dans-une-banque), [#63](https://github.com/dascritch/machincast/issues/63)).
	L'avertissement n'empêche pas d'enregistrer.
- Refus d'un chevauchement avec un événement de même priorité, à partir de l'heure de l'horloge : un chevauchement passé ne bloque rien ([#271](https://github.com/dascritch/machincast/issues/271)) ; une session sautée, de l'événement ou des autres, ne chevauche rien ([#273](https://github.com/dascritch/machincast/issues/273)).
	Un événement qu'un autre fait jouer, une émission d'un créneau en alternance, ne chevauche rien non plus : il ne joue jamais son propre créneau, même réglé à l'heure du créneau ([#702](https://github.com/dascritch/machincast/issues/702), `grid.played_elsewhere`).
	Le chevauchement se vérifie dans la transaction de l'enregistrement, après les sections des plugins (`Card._check_written`), sur la grille relue : l'événement tel qu'écrit, avec le rythme que vient d'écrire la section d'un plugin ([#712](https://github.com/dascritch/machincast/issues/712)).
- Enregistré, supprimé ou restauré, l'événement vaut aussitôt à l'antenne ([#266](https://github.com/dascritch/machincast/issues/266)) : la fenêtre demande à Machin player de relire la grille (`BroadcastControl.modified_grid`), comme pour toute autre fiche, et la diffusion recalcule le sonore en cours et les sonores à venir si ce qui règle l'antenne a changé ([§ 4.10](#410-playlist-immédiate)).
- Session sautée ([#295](https://github.com/dascritch/machincast/issues/295), `machincast.interface.sessions`, `EventCard._announce_session`) : la première session sautée de l'événement qui n'est pas passée, en cours ou à venir, s'annonce en haut de la fiche, sous l'erreur, sur un liseré orange de 4 pixels ; un avertissement, qui ne refuse rien.
	Le saut tient au jour : l'annonce suit l'heure de l'événement.
	Son bouton « Rétablir » rétablit la session, sans toucher aux champs de la fiche, aux règles du clic droit du calendrier ([§ 8.2](#82-recherche-et-navigation)) : inactif, avec une infobulle qui dit pourquoi, pour une session commencée ou dont un événement de même priorité a pris la place.
	Rétablie, la session s'annonce dans la barre d'état, et la fenêtre demande à Machin player de relire la grille.

Mise en œuvre ([#32](https://github.com/dascritch/machincast/issues/32), `machincast.interface.event_card`, `machincast.interface.items`), avec ce qui est commun aux fiches (`machincast.interface.card`, [§ 8.4](#84-écran-de-détails-dune-banque)) :

- **Onglet** : « Événement : <nom interne> », depuis la liste des événements ; « Nouvel événement » ouvre une fiche vide, de priorité `show`, au masquage hérité.
- **Champs** : noms enregistrés sans les espaces qui les entourent, un nom public vide comme NULL, un nom interne unique ; priorité ; masquage « Selon la séquence, la banque ou le sonore » (NULL), « Masqués » (vrai), « Affichés » (faux).
- **Grille** : début et fin de la première occurrence, chacun à cocher, et sept cases de jours.
	Un jour coché, « Début » et « Fin » ne montrent que l'heure de chaque occurrence ([#535](https://github.com/dascritch/machincast/issues/535), `EventCard._hour_only`) ; leur date reste en base, celle de la première occurrence.
	Une heure de fin avant celle du début est celle du lendemain, « 00:00 le lendemain » comprise, moins de 24 heures après le début : « le lendemain » s'affiche à côté, et l'enregistrement met la fin le lendemain du début ([#671](https://github.com/dascritch/machincast/issues/671), `EventCard._next_day`) ; la même heure que le début reste refusée.
	Cocher un jour place la première occurrence, début et fin ensemble, au premier jour coché de la semaine de son début, du premier jour de la semaine au dernier ([#762](https://github.com/dascritch/machincast/issues/762)), à l'heure du début, s'il n'est pas encore passé ; sinon, au premier jour coché qui suit ([#606](https://github.com/dascritch/machincast/issues/606), `EventCard._align_first_occurrence`).
	Posé le jeudi 4 depuis la grille, un lundi 1, puis coché le mercredi, l'événement commence le mercredi 3, et toutes ses sessions avec lui ; un début déjà passé, celui d'un événement enregistré avant, va au premier jour coché de sa semaine ; l'enregistrement fait de même.
	Le chargement d'une fiche ne déplace rien.
	Un début coché part de l'heure de l'horloge, à la minute ; une fin cochée qui ne suit pas le début, d'une heure après lui.
	Sans début, la fin et les jours se décochent et ne se saisissent pas ; la priorité `fallback` décoche le début.
	Refusés : une émission ou un spécial sans début, une fin qui ne suit pas le début, un chevauchement ([§ 4.1](#41-choix-de-lévénement-actif)), nommé avec le premier instant commun, et un changement de priorité d'un événement de secours qu'un stream désigne, que la base refuserait aussi.
- **Liste de lecture** : sonores, banques et séquences, comme la liste d'une séquence ([§ 8.12](#812-écran-de-détails-dune-séquence)) ; « ➕ Ajouter des feeds… » ([#167](https://github.com/dascritch/machincast/issues/167), `ItemList._add_feeds`) ajoute, pour chaque feed choisi, le premier stream par titre qui le suit, ou, sans stream qui le suive, crée à l'enregistrement un stream actif titré du nom du feed, un seul par feed ; un feed effacé entre-temps est oublié ; une séquence a pour détail son nombre d'éléments.
- **Boutons d'ajout** ([#737](https://github.com/dascritch/machincast/issues/737), `ItemList._show_add_buttons`) : dans la fiche d'un événement comme dans celle d'une séquence, un bouton d'ajout ne se montre que s'il y a de quoi ajouter, un sonore, une banque ou une séquence non supprimés, ou un feed ; la fiche le relit à chaque lecture de sa liste, à son ouverture et par F5.
	Une liste vide s'enregistre, pour être complétée plus tard, avec un avertissement selon la priorité : une émission ou un spécial vide laisse l'antenne à l'événement de priorité inférieure, un fil musical vide se tait avec une alerte, un secours vide laisse le stream tombé à l'événement de priorité inférieure ([§ 4.2](#42-transitions), [#140](https://github.com/dascritch/machincast/issues/140)).
	Une ligne restée dans la liste garde son identifiant dans `event_items`, que `airplay.event_item_id` désigne ([§ 4.2](#42-transitions)).
- **Avertissement** : `rundown.ignored_calls_to_edges`, la liste bouclant sauf pour une émission ou un spécial sans fin ; une séquence compte par la banque de sa première ligne et celle de sa dernière.
	Recalculé à chaque changement de la liste, de la priorité ou de la fin.

### 8.6 Écran des incidents

Table des incidents du log : horaire, lien vers le sonore, lien vers la banque, lien vers l'événement quand il est renseigné.

Mise en œuvre ([#35](https://github.com/dascritch/machincast/issues/35), `machincast.interface.incidents.IncidentScreen`) :

- **Onglet** « Incidents », le dernier des onglets fixes ; il se relit à chaque ouverture, comme une liste.
- **Entrées** : niveaux `warning` et `incident`, et `info` sur demande (« Montrer aussi les informations ») ; du plus récent au plus ancien ; les 500 plus récentes au plus, ce que dit le compte.
	Colonnes : horaire (heure du poste), niveau, nature, message, sonore (artiste et titre, ou fichier, ou adresse), banque, événement.
- **Filtre** : `FilterWithoutAccents`, comme les listes ([§ 8.2](#82-recherche-et-navigation)).
- **Liens** : un double-clic sur une cellule de sonore, de banque ou d'événement demande sa fiche (`IncidentScreen.opened`) ; ailleurs, rien.
	Un élément supprimé laisse sa cellule vide.

### 8.7 Écran de simulation

L'utilisateur saisit une date et heure de début et de fin.
L'interface lance le binaire lecture en mode simulation et présente la table des sonores qui seraient joués, exportable en .pls, .csv et .html.

Mise en œuvre ([#37](https://github.com/dascritch/machincast/issues/37), `machincast.interface.simulation`) :

- **Onglet** : « Simulation », qui se ferme, unique ; **Affichage → Ouvrir l'onglet Simulation** l'ouvre, ou y revient avec son dernier résultat.
- **Période** : deux champs de date et d'heure, à la minute ; d'abord de l'heure qu'il est, à la minute, à une heure plus tard ; une période d'un jour se construisait trop lentement ([#879](https://github.com/dascritch/machincast/issues/879)) (`PERIOD`).
	Une fin qui ne suit pas le début ne lance rien (« La fin doit suivre le début. »).
	Pas de graine : chaque simulation tire au hasard (décision du ticket).
- **Lancement** : « Simuler » lance `Machin_player --simulation DEBUT FIN --directory R --name simulation` (`simulation_command`), par le Python de l'interface et avec sa configuration, dans un processus enfant (`QProcess`), sans attendre : l'interface reste utilisable, et la simulation garde le rôle de la lecture, sans rien écrire en base ([§ 5.5](#55-mode-simulation)).
	`R` est un répertoire temporaire, propre à l'onglet, jamais celui des sorties de la configuration ; il est effacé à la fermeture de l'onglet ou de la fenêtre, qui arrête une simulation en cours.
- **Pendant la simulation** ([#996](https://github.com/dascritch/machincast/issues/996)) : la table est grisée, sous un encadré « Calcul en cours » en son milieu, dont la barre de progression suit ce que compte `--progress` (`Computation`).
- **Résultat** : à la fin du processus, la table montre les passages de son CSV : Début, Fin, Artiste, Titre (toujours les vrais, même masqués au public : une information interne, [#878](https://github.com/dascritch/machincast/issues/878)), Emplacement, Événement, Séquence, Banque, puis Nom public diffusé ([#858](https://github.com/dascritch/machincast/issues/858)) : ce que les auditeurs liront, lu dans la colonne `public_text` du CSV.
	La cellule de l'événement prend le trait de la couleur que lui donne un plugin, comme dans les tableaux d'airplay (`grid.event_colour`).
	Le bilan compte les passages et les alertes ou incidents ; la liste sous la table donne ces derniers, lus sur la sortie d'erreur du binaire (les lignes `simulation : …`).
	Un échec affiche « Simulation impossible : » suivi du dernier message du binaire.
	Une nouvelle simulation remplace la précédente.
- **Export** : « Exporter… », actif après une simulation réussie, ouvre le sélecteur de fichier (`dialogs.choose_export`), dont le filtre choisit la sortie copiée : .csv, .pls ou .html.
	Le nom proposé est `default_name` de la période, et le fichier reçoit l'extension du format s'il ne l'a pas déjà (`with_extension`) : un export ne remplace jamais un fichier sonore ([#96](https://github.com/dascritch/machincast/issues/96)).
	La barre d'état annonce le chemin écrit.

### 8.8 Ajout d'un sonore

- Fichier : par sélecteur de fichiers ou glisser-déposer.
	Déposer un fichier sur les sonores d'une banque l'enregistre déjà, à l'état `preview` ([§ 8.4](#84-écran-de-détails-dune-banque)).
	Le fichier est référencé là où il se trouve, sans copie.
	Il peut être synchronisé depuis un autre ordinateur et changer de contenu sous le même nom (émission pré-enregistrée, rediffusion d'un direct).
	Il passe immédiatement par la vérification de l'indexeur.
	Les vérifications demandées se font l'une après l'autre, dans un seul fil ; une demande qui arrive pendant qu'il se termine en lance un autre, et n'est jamais perdue (`check.Checker`, [#552](https://github.com/dascritch/machincast/issues/552)).
- Stream : URL directe ou feed, et l'événement de secours.

Mise en œuvre ([#30](https://github.com/dascritch/machincast/issues/30), `machincast.interface.adding`, `machincast.interface.check`, `machincast.interface.sound_card`) :

- **Fichiers** : « ➕ Ajouter des fichiers… » dans la liste des sonores (`dialogs.choose_files`, plusieurs à la fois), ou dépôt de fichiers sur la liste (`FileDrop`, copie seulement).
	Les fichiers sonores entrent en base en une transaction, sous leur chemin normalisé, à l'état `preview` ; un fichier déjà en base ou choisi deux fois n'est pas ajouté de nouveau ; le reste est ignoré.
	La barre d'état annonce l'ajout.
- **Vérification immédiate** : `Checker` décode les sonores ajoutés dans un fil à part, l'une après l'autre des vérifications demandées, avec le code de l'indexeur (`check_sounds`, limité à ces sonores par `identifiants`) et son rôle en base (`Role.INDEXING`, sur le socket et la base de la connexion de l'interface).
	Sa fin s'annonce dans la barre d'état, avec l'état de chaque sonore, et la liste ouverte se relit.
	Un décodeur absent ou une base injoignable laisse les sonores en aperçu, pour la prochaine indexation.
	Fermer la fenêtre attend la fin de la vérification en cours.
	Les fichiers déposés sur une banque, une séquence ou un événement ne sont pas vérifiés aussitôt (décision du ticket).
- **Stream** : « Nouveau stream » ouvre une fiche de sonore vide ; l'adresse directe ou le feed est obligatoire.
	Le stream entre en base à l'état `active`, et ses autres champs s'écrivent comme une modification, marqués comme saisis à la main.

### 8.9 Suppression

- Un sonore présent dans un événement ou une banque n'est supprimé qu'après validation, en rappelant les événements et banques où il figure.
- Supprimer un sonore le retire des listes où il figure, **jamais son fichier**, qui reste à sa place ([#96](https://github.com/dascritch/machincast/issues/96)).
	Si le fichier est toujours dans le répertoire d'une banque, la prochaine indexation l'enregistre de nouveau comme un nouveau sonore.
- Même règle pour la suppression d'une banque, d'une séquence ou d'un événement.
- **Suppression différée** ([#267](https://github.com/dascritch/machincast/issues/267), partie de [#251](https://github.com/dascritch/machincast/issues/251)) : un sonore, une banque, une séquence ou un événement supprimé reste en base, marqué « supprimé » (`deleted_at`), jusqu'à sa péremption ; il n'est plus joué, ni proposé dans les listes, la recherche, les choix, les suggestions et la grille.
	Sa fiche se rouvre depuis l'historique, ou depuis « Éléments supprimés… », et se restaure.
	Un nouvel élément peut reprendre son nom, ou son créneau : seuls les éléments non supprimés comptent.
	Un feed quitte la base.
- Les lignes `airplay` sont conservées jusqu'à leur péremption ([#268](https://github.com/dascritch/machincast/issues/268)).
- **Péremption** ([#268](https://github.com/dascritch/machincast/issues/268)) : passé la durée de péremption (`database.retention`, 60 jours par défaut, [§ 9](#9-configuration)), `Machin purge` efface de la base l'élément supprimé, qui ne se restaure plus, et le sonore dont le fichier a disparu (`missing_at`).
	Ses lignes de listes et de répertoires partent avec lui ; l'airplay et le log plus récents gardent leurs lignes, la référence passée à vide.

Mise en œuvre ([#33](https://github.com/dascritch/machincast/issues/33), `machincast.interface.deletion`, `Card.delete`) :

- **Bouton** « ❌ Supprimer… » au pied de chaque fiche, actif dès que l'élément est en base.
	La confirmation est toujours demandée (`dialogs.confirm_deletion`, Entrée et Échap gardent l'élément), même pour un élément qui ne figure nulle part.
- **Question** : les banques, séquences et événements dont la liste contient l'élément, par nom, en signalant ceux qui n'auraient plus rien ; pour un sonore, son fichier, qui reste en place, et les banques dont un répertoire le contient, qui le réindexeront ; pour une banque, ses répertoires ; pour un événement, les streams qu'il secourt.
- **Question** : elle finit, sauf pour un feed, par « Marqué « supprimé », il se restaure depuis sa fiche. » (au féminin pour une banque ou une séquence).
- **Suppression** (`deletion.delete`, dans une transaction) : les lignes qui citent l'élément dans les listes des banques, des séquences et des événements sont effacées ; un événement ne secourt plus aucun stream (`fallback_event_id` vidé) ; puis l'élément est marqué, `deleted_at` à l'heure de l'interface.
	Ses propres listes, ses répertoires, et les références de l'airplay et du log restent.
	Un feed est effacé (`DELETE`).
	Aucun fichier ni répertoire n'est touché.
	La fiche se ferme ensuite sans question ; un élément déjà effacé de la base ferme simplement sa fiche.
- **Fiche d'un élément supprimé** (`Card._show_deletion`) : rouverte depuis l'airplay, les incidents ou toute cellule qui le cite, elle dit « Supprimé le 19/10/2026 à 15:30, effacé de la base après le 18/12/2026 : « Restaurer » le remet en service. » (`deletion.marks`), la date d'effacement suivant la durée de péremption de l'interface ; ses champs, ses listes et ses boutons ne se modifient pas, et « Restaurer » remplace « ❌ Supprimer… ».
- **Restaurer** (`deletion.restore`) : `deleted_at` redevient vide ; l'élément ne revient pas dans les listes d'où il avait été retiré, ni comme secours des streams.
	Il est refusé si un autre élément a pris son nom, ou, pour un sonore, son fichier : « Restauration impossible : une autre banque s'appelle déjà « Publicité ». ».
	Pour un événement, il l'est aussi si un événement de même priorité a pris son créneau, à partir de l'heure de l'interface ([#700](https://github.com/dascritch/machincast/issues/700)) : « Restauration impossible : il chevauche l'événement « Réveil », de même priorité, le 26/10/2026 à 08:00. ».
- **Éléments supprimés** ([#700](https://github.com/dascritch/machincast/issues/700), `machincast.interface.deleted_elements`) : « Éléments supprimés… », du menu « Maintenance », ouvre une fenêtre qui liste les événements, séquences, banques et sonores supprimés, du plus récent au plus ancien : leur nature, leur nom (le titre d'un sonore, sinon son fichier), le jour de leur suppression et celui après lequel `Machin purge` les efface.
	Un double-clic ouvre la fiche de l'élément, qui le restaure ; la fenêtre se relit en revenant au premier plan.
- **Vérifier la grille** ([#703](https://github.com/dascritch/machincast/issues/703), `machincast.interface.grid_check`) : les sessions ne sont pas stockées, la grille les recalcule à chaque lecture ; il n'y a rien à purger ni à reconstruire.
	« Vérifier la grille… », du menu « Maintenance », ouvre une fenêtre qui liste ce que d'importants changements dans les événements laissent dans la grille à venir.
	D'abord les restes périmés : les sessions annulées, à venir, d'un jour qui n'est plus une session de leur événement, « Session annulée du 27/10/2026 de « Matinale », qui n'a plus de session ce jour-là », et ce que les plugins signalent au point « interface.grid_check ».
	« ➖ Retirer les restes périmés » les retire tous, après confirmation, sans changer les sessions de la grille ; Machin player la relit quand même ([#710](https://github.com/dascritch/machincast/issues/710), `modified_grid`).
	Ses deux tableaux, comme celui des éléments supprimés, ont leurs colonnes retenues (`verifier-la-grille-restes`, `verifier-la-grille-chevauchements`, `elements-supprimes`) et leurs lignes alternées.
	Ensuite les chevauchements à venir, sur six mois, entre événements de même priorité, « « Matinale » chevauche « Réveil », de même priorité, le 26/10/2026 à 08:00 » : ils se corrigent dans les fiches, et un double-clic ouvre celle du premier événement.
- **Lecture et indexation** : la grille ignore les événements supprimés ; l'indexation ignore les sonores supprimés, et les répertoires des banques supprimées ; elle date la disparition d'un fichier (`missing_at`).

### 8.10 Fil musical garanti

Si aucun événement de priorité fil musical n'existe, l'interface en recrée un.

Mise en œuvre ([#39](https://github.com/dascritch/machincast/issues/39), `machincast.interface.background_programming.guarantee`, appelé par `MainWindow`) :

- **Quand** : à l'ouverture de la fenêtre, après la suppression d'un événement, et après l'enregistrement d'un événement (qui peut avoir changé de priorité).
- **Quoi** : « Fil musical », permanent (sans début, ni fin, ni jours) et sans élément ; si ce nom est pris par un autre événement, le premier libre parmi « Fil musical 2 », « Fil musical 3 »…
	Sa liste reste à remplir dans sa fiche ; en attendant, la diffusion se tait et alerte quand il est à l'antenne ([§ 4.2](#42-transitions)).
- **Signalement** : la barre d'état le dit, et le journal le note en avertissement.

Prise en main au lancement : la fenêtre des suggestions « Pour bien démarrer » ([#119](https://github.com/dascritch/machincast/issues/119)) a disparu, remplacée par `Machin prepare`, lancé à l'installation ([#372](https://github.com/dascritch/machincast/issues/372)).
`MainWindow.offer_to_launching`, appelé par `Machin_interface` une fois la fenêtre montrée, ne fait plus que montrer les nouveautés de la version, puis garantir le fil musical comme ci-dessus.
La clé `interface.suggestions` est ignorée : un fichier qui la porte encore se charge.

### 8.11 Menu

- Ajouter un sonore, une banque, une séquence, un événement.
- Démarrer, arrêter le binaire lecture (via systemd et polkit, authentification par mot de passe ou empreinte digitale).
- Lancer une ré-indexation générale de toutes les banques.
- Choisir la sortie audio des pré-écoutes.

Mise en œuvre du menu ([#117](https://github.com/dascritch/machincast/issues/117), `MainWindow._fill_menus`) :

- **Fichier** : « Préférences de l'interface… » et « Paramètres du service… » ([#145](https://github.com/dascritch/machincast/issues/145), [#389](https://github.com/dascritch/machincast/issues/389), `machincast.interface.preferences`) : deux fenêtres d'une même classe, `PreferencesWindow`, chacune avec ses pages (`kind`), dans l'ordre de [#996](https://github.com/dascritch/machincast/issues/996).
	Le service installé, « Paramètres du service… » demande d'abord à polkit l'action `org.machincast.service-settings` ([#603](https://github.com/dascritch/machincast/issues/603), `machincast.interface.administrator`) : `pkcheck --action-id org.machincast.service-settings --process <pid> --allow-user-interaction`, dans un `QProcess`, jamais attendu dans le fil de l'interface, fait demander par l'agent polkit le mot de passe d'un administrateur, le sien pour un administrateur, gardé quelques minutes (`auth_admin_keep`, `auth_self_keep`).
	Refusée, annulée, ou `pkcheck` absent, la fenêtre s'ouvre en consultation (`read_only`) : titrée « Paramètres du service (consultation) », un bandeau le dit, chaque page se lit sans se régler, ses onglets toujours au choix, et seul « Fermer » reste.
	Sans le service installé, sur un poste d'essai, et pour les préférences de l'interface, rien n'est demandé.
	Ce verrou est celui de l'interface : `machincast.toml` reste un fichier du compte de MachinCast.
	Les préférences de l'interface, qui valent aussitôt et ne touchent pas la diffusion : page « Audio », le voyant « Saturation » et la carte de la pré-écoute ; page « Interface », la précision des réglages de crossfade, le décompte du prochain sonore, les tableaux des fiches, l'icône et « Votre installation » ; page « Réglages par défaut ».
	La page « Réglages par défaut » ([#667](https://github.com/dascritch/machincast/issues/667), `interface.blank_cards_page`, `machincast.blank_cards`) règle ce dont part une nouvelle fiche, enregistré dans la section `[blank_cards]` : « Artiste et titre » et « Fin de la liste » d'un événement, « Artiste et titre » d'une séquence, « Mode », « Artiste et titre », « Détection de silence », « Durée minimale des sonores » et « Durée maximale des sonores » d'une banque, « Toujours jouer sans les silences en début et en fin », « Crossfade de début » et « Crossfade de fin » d'un sonore.
	Une nouvelle fiche d'événement, de séquence, de banque ou de stream les prend (`preferences.blank_cards`) ; une fiche déjà enregistrée, ou une copie, garde les siennes.
	Un nouveau fichier que trouve Machin indexer prend celles d'un sonore (`indexer.queries.insert_file`), lues dans `machincast.toml`, ou dans les préférences pour une indexation lancée de l'interface.
	La fin de liste d'un nouvel événement, grisée sur « Rejouer la liste » tant qu'il n'a pas de fin, reprend celle des fiches vierges quand sa fin se coche.
	Une durée de banque à 0 seconde se montre « sans limite » : la case de la fiche reste décochée.
	Les paramètres du service, que Machin player ne prend qu'à son redémarrage : page « Ajustements de sonores », le seuil de silence, le maximum et les durées par défaut des crossfades, la position des fondus et leur frise, et le seuil de crête ([#823](https://github.com/dascritch/machincast/issues/823)) ; page « Audio », le type de sortie, la carte de l'antenne et son niveau, les entrées audio et le blanc dans un sonore ; page « Tâches », la tâche quotidienne, la durée de péremption et les sauvegardes ; puis les pages « Intranet », « Préférences locales » (la langue des services, le premier jour de la semaine et le début d'un jour) et « Plugins ».
	La page « Intranet » ([#538](https://github.com/dascritch/machincast/issues/538), [§ 13.1](#131-serveur-https)) rappelle que l'intranet ne fonctionne pas sans les plugins « API » et « Espace web », et avertit, d'un ⚠️, tant que la page « Plugins » de la même fenêtre n'a pas les deux cochés (`PreferencesWindow._remind_plugins`).
	Le groupe « Sauvegarde » de la page « Tâches » règle les sauvegardes ([#347](https://github.com/dascritch/machincast/issues/347)) : le répertoire des sauvegardes, saisi ou choisi par « Choisir… », enregistré dans `backup.directory` (la section `[backup]` ne le reçoit que s'il diffère du répertoire personnel ou y figurait déjà), et « Copier machincast.toml… », qui copie le fichier de configuration dans un répertoire choisi, sous le nom `machincast-AAAA-MM-JJTHH-MM-SS.toml`, jamais par-dessus un autre fichier (`preferences.copy_configuration`), et dit sur la page où, ou pourquoi elle n'a pas pu ; grisé sans fichier de configuration.
	La page « Plugins » est la dernière ([#587](https://github.com/dascritch/machincast/issues/587), `interface.plugins_page`, [§ 14](#14-plugins)) : un élément dépliable par plugin du répertoire des plugins, puis par plugin de `[plugins] enabled` qui n'y est plus, les uns sous les autres, sans tableau (`PluginEntry`) : sa flèche, sa case, et sa ligne « nom version · activable » ou « · pas activable », que la flèche ou un clic sur la ligne déplie ; déplié, sa description puis « Il ne peut pas être activé : » et chacune de ses raisons (`plugins.availability`), par exemple « la table « cartwall__buttons » manque : installez le plugin avec …/plugins/cartwall/install.sh » ; un plugin dont les tables sont à créer est activable, et dit « Ses tables seront créées à la validation des paramètres, après une sauvegarde de la base. » ; un plugin qui ne peut pas être activé est déplié d'emblée, jamais grisé, pour que ses raisons se lisent, et n'a pas de case, sauf s'il est déjà activé, pour se décocher.
	La liste cochée s'enregistre dans `[plugins] enabled`, dans l'ordre du fichier puis celui de la page, sans toucher aux sections `[plugins.<nom>]` ; sans plugin activé, la section ne se crée pas ; changée, elle redémarre le service de diffusion comme un autre paramètre, et la page dit de relancer la diffusion, l'indexation et l'interface.
	Chaque fenêtre rend tels quels les réglages qu'elle cache.
	Un paramètre du service changé (`preferences.service_changed`), service de diffusion en marche, s'enregistre puis lance `systemctl restart machincast.service`, qui demande le mot de passe d'un administrateur (règle polkit) ; refusé ou en échec, le fichier de configuration d'avant est réécrit, les réglages d'avant reviennent dans l'interface, et la barre d'état le dit (`MainWindow._restarted`).
	Service arrêté, ou sans service, ils valent au prochain démarrage de Machin player.
	La page « Ajustements de sonores », la première des paramètres du service ([#234](https://github.com/dascritch/machincast/issues/234)), règle la durée maximale et les durées par défaut des crossfades, et la position des fondus par rapport aux silences détectés : « Le fade-in, au début détecté » et « Le fade-out, à la fin détectée », chacun « commence », « est en cours » ou « se termine », enregistrés dans `crossfades.fade_in_position` et `crossfades.fade_out_position`.
	Elle règle aussi le seuil de silence, de -100 à -0,1 dB, enregistré dans `silences.threshold` ([#146](https://github.com/dascritch/machincast/issues/146), [#324](https://github.com/dascritch/machincast/issues/324)).
	Un seuil changé lance aussitôt l'audit complet, comme le menu « Maintenance » (`MainWindow._audit_new_threshold`, [#401](https://github.com/dascritch/machincast/issues/401)) ; si un audit complet lancé de l'interface tourne encore, il garde l'ancien seuil, et la barre d'état demande de le relancer à sa fin.
	Une frise de démonstration, celle de la pré-écoute ([§ 8.3](#83-écran-de-détails-dun-sonore)), non interactive, montre un sonore inventé de 30 s, aux silences de 3 s et 4 s retirés à l'antenne, avec une forme d'onde inventée (`timeline.demonstration_shape`), les durées par défaut saisies, même décochées, et les positions choisies ; elle suit chaque réglage, et sa légende donne la partie jouée.
	La page « Audio » règle, dans son groupe « Cartes son », le bloc des cartes son ([#339](https://github.com/dascritch/machincast/issues/339) ; en mode service, sur la sortie PipeWire, il ajoute le niveau de la carte de l'antenne (0 à 100 %) et sa sourdine, lus et réglés aussitôt dans le PipeWire du service par `wpctl get-volume`, `set-volume` et `set-mute`, sur le nœud trouvé par `pw-dump` (`machincast.service_mixer`, [#381](https://github.com/dascritch/machincast/issues/381)), jamais enregistrés dans la configuration ; indisponibles, leur infobulle dit pourquoi, `machincast.interface.sound_cards.SoundCards`), que partage Machin prepare : le type de sortie, `audio.output`, parmi PipeWire, PulseAudio et ALSA, la sortie factice des essais seulement si elle est déjà configurée ; la carte son de l'antenne et celle de la pré-écoute, `audio.device` et `audio.preview`, chacune parmi les périphériques du poste, la carte configurée en tête, « (à renseigner) » pour une antenne qui n'en a pas, « (introuvable) » pour une carte absente, et l'entrée « Sortie factice » (`factice`).
	La carte de l'une est grisée dans l'autre, sortie factice comprise, et « OK » ne donne jamais la même aux deux ([#116](https://github.com/dascritch/machincast/issues/116)).
	Un autre type de sortie relit les cartes : l'antenne revient à « (à renseigner) », sauf sur la sortie factice, et la pré-écoute garde la sienne si elle y est, sinon la première autre carte, sinon la sortie factice.
	Le service de diffusion, lu par `systemctl` à l'ouverture de la fenêtre (`service.read_state`) : installé, l'entrée « Sortie factice » de l'antenne est grisée, avec l'infobulle « Seulement sans service de diffusion installé : l'antenne d'un poste dédié joue toujours sur une carte son. », sauf sur une sortie PipeWire ou PulseAudio quand un plugin chargé déclare `virtual_output` dans son manifest (`plugins.active().virtual_outputs`) : l'entrée s'appelle alors « Sortie virtuelle (<plugins>) » et reste permise, comme à `install.sh --service` (`plugins.virtual_outputs`, [#822](https://github.com/dascritch/machincast/issues/822)) ; en marche, le type de sortie, la carte de l'antenne et son bouton « Tester » sont grisés, avec l'infobulle « Arrêter la diffusion pour choisir la carte son de l'antenne. ».
	Chaque carte a son bouton « Tester », qui joue 2 secondes de sinusoïde à 1000 Hz, à -3 dB (`sound_cards.sample_sound`), présentée comme « MachinCast interface », flux « Son de test », par le pilote de son pipeline, jamais dans le fil de l'interface : les deux boutons sont grisés pendant le son, et le bloc dit `Son de test sur « Carte »…`, puis `Son de test joué sur « Carte ».`, ou `Son de test impossible sur « Carte » : …` (sortie qui ne se crée pas, carte qui ne s'ouvre pas, erreur de GStreamer, ou pas de fin 5 secondes après la durée du son).
	« Tester » est grisé pour une antenne à renseigner (« Choisir d'abord une carte son. ») et pour la sortie factice (« La sortie factice ne joue aucun son. »).
	Le bloc caché arrête son son de test ; elle règle aussi, dans le groupe « Blanc dans un sonore, à l'antenne », le passage au secours, la durée, de 1 à 300 s, et le niveau, de -100 à -0,1 dB, d'un blanc, enregistrés dans la section `[dead_air]` ([#122](https://github.com/dascritch/machincast/issues/122)) ; les réglages des crossfades s'enregistrent dans la section `[crossfades]` du fichier de configuration par tomlkit, qui garde ses commentaires ; les fiches ouvertes ensuite les suivent, et Machin player les prend à son prochain démarrage ; inactive sans fichier de configuration ; « Quitter » (Ctrl+Q, [#854](https://github.com/dascritch/machincast/issues/854)), qui ferme la fenêtre comme sa case de fermeture, après la question sur les fiches modifiées.
	Le groupe « Base » de la page « Tâches » règle la durée de péremption, de 1 à 3650 jours, enregistrée dans `database.retention` ([#268](https://github.com/dascritch/machincast/issues/268)) : la section `[database]` ne la reçoit que si elle diffère de 60 jours ou y figurait déjà ; les fiches ouvertes ensuite datent d'après elle l'effacement d'un élément supprimé, et `Machin purge` la prend à son prochain lancement.
	La page « Audio » des préférences de l'interface affiche ou cache le voyant « Saturation » de l'onglet Antenne, enregistré dans `interface.clipping`, et l'onglet Antenne le suit aussitôt ([#191](https://github.com/dascritch/machincast/issues/191)).
	La page « Interface » règle, dans son groupe « Réglages de durées », la granularité des crossfades (« Précision des réglages », `crossfades.granularity`) et le décompte du prochain sonore de l'onglet Antenne, « toujours » ou de 0 à 60 secondes, enregistré dans `interface.next_countdown` s'il diffère de 10 secondes ou y figurait déjà, et l'onglet Antenne le suit aussitôt ([#793](https://github.com/dascritch/machincast/issues/793)).
	Elle règle les lignes chargées à la fois par la liste des sonores d'une fiche de banque, celle des éléments d'une fiche de séquence ou d'événement, et la liste des sonores, de 100 à 1 000 000, enregistrées dans `interface.table_rows` si elles diffèrent de 1 000 ou y figuraient déjà ([#383](https://github.com/dascritch/machincast/issues/383)) ; les fiches ouvertes ensuite les suivent.
	Elle choisit enfin l'icône de l'application ([#111](https://github.com/dascritch/machincast/issues/111)) : un aperçu, le chemin de l'image ou « Icône de MachinCast », « Choisir une image… » (SVG, PNG ou JPEG ; une image que Qt ne sait pas lire n'est pas prise, et la page affiche « Image illisible : … ») et « Icône de MachinCast », qui y revient.
	L'image est enregistrée dans `interface.icon`, retiré pour l'icône de MachinCast.
	Son groupe « Votre installation » ([#451](https://github.com/dascritch/machincast/issues/451)) règle le document, vide pour celui du Bureau, qu'indique le champ, ou choisi par « Choisir le document… » (`dialogs.choose_document`, un fichier existant ou à créer, jamais remplacé), et le lien de l'équipe ; « OK » est inactif tant que le lien n'est pas une adresse `http://` ou `https://` ; enregistrés dans `interface.notes` et `interface.team_link`, retirés quand ils sont vides.
	Une icône changée vaut aussitôt pour les fenêtres, et pour les raccourcis déjà installés dans le menu des applications et sur le bureau (`machincast.shortcut.rewrite`), réécrits en gardant leurs droits, puisque sous Wayland la barre des tâches et le menu prennent l'icône du raccourci ; aucun raccourci n'est créé.
	La barre d'état dit où l'icône a été mise à jour.
	Au lancement, une icône illisible ou introuvable laisse celle de MachinCast, et la barre d'état le dit.
- **Affichage** : « Rechercher… » (Ctrl+F) ouvre l'onglet de la recherche globale ([#27](https://github.com/dascritch/machincast/issues/27), [§ 8.2](#82-recherche-et-navigation)) ; « Ouvrir l'onglet Sonores » et « Ouvrir l'onglet Feeds » ouvrent ces listes ([#180](https://github.com/dascritch/machincast/issues/180)) ; « Ouvrir l'onglet Grille horaire » ramène au premier plan l'onglet fixe du calendrier, « Calendrier » ([§ 8.2](#82-recherche-et-navigation)) ; « Ouvrir l'onglet Simulation » ouvre l'onglet de la simulation ([#37](https://github.com/dascritch/machincast/issues/37), [§ 8.7](#87-écran-de-simulation)) ; « Ouvrir l'onglet Airplay » ouvre l'onglet de l'airplay ([#244](https://github.com/dascritch/machincast/issues/244), [§ 8.1](#81-écran-par-défaut)) ; « Ouvrir l'onglet API » ouvre l'onglet des comptes de l'intranet ([#537](https://github.com/dascritch/machincast/issues/537), [§ 8.15](#815-onglet-api)) ; « Pré-écoute… » ouvre la fenêtre de pré-écoute ([#116](https://github.com/dascritch/machincast/issues/116), [§ 8.3](#83-écran-de-détails-dun-sonore))  ; après un trait, « Rouvrir l'onglet fermé » (Ctrl+Maj+T) et le sous-menu « Onglets fermés récemment », les 5 derniers, le plus récent en tête, relu à chaque ouverture, tous deux inactifs sans onglet à rouvrir ([#428](https://github.com/dascritch/machincast/issues/428), `TabManager.add_reopening`).
	F5, sans entrée de menu depuis [#532](https://github.com/dascritch/machincast/issues/532) ([#148](https://github.com/dascritch/machincast/issues/148), `MainWindow.refresh`), relit l'onglet ouvert, l'airplay de l'onglet Antenne et chaque fiche ouverte (`Card.refresh`).
	Une fiche modifiée pose la question de fermeture (« avant de rafraîchir la fiche ») : enregistrer puis relire, abandonner et relire, ou la laisser telle quelle ; un enregistrement refusé la laisse aussi.
	La fiche d'un élément qui n'est plus en base se ferme.
	La barre d'état nomme les fiches laissées et fermées.
	Passer à un onglet le relit aussi ([#241](https://github.com/dascritch/machincast/issues/241), `MainWindow._opened_tab`), s'il n'est pas en cours d'édition : une liste, les incidents, le calendrier, la recherche, l'onglet Airplay, l'airplay de l'onglet Antenne, et une fiche qui n'est pas modifiée, sans question ; une fiche modifiée reste telle quelle, et celle d'un élément effacé de la base se ferme (« Fiche fermée, son élément n'est plus en base : … »).
- **Diffusion**, en tête : « Moniteur de l'antenne » ([#531](https://github.com/dascritch/machincast/issues/531)), avec l'icône du casque, puis un trait ([#245](https://github.com/dascritch/machincast/issues/245)) ; elle écoute l'antenne aussitôt dans la fenêtre de pré-écoute ([§ 8.3](#83-écran-de-détails-dun-sonore)).
	En bas, après un trait, « Régénérer les prochains titres » ([#858](https://github.com/dascritch/machincast/issues/858), `BroadcastControl.regenerate`) demande à Machin player de refaire le tirage du prochain sonore et des sonores à venir, sans arrêter le sonore en cours ni changer la grille ; la barre d'état dit « Prochains titres régénérés. »
	Pendant l'écoute de l'antenne, lancée ou en pause, l'entrée, et le bouton du cartouche de l'état de la diffusion de l'onglet Antenne, deviennent « Arrêter le moniteur de l'antenne », qui l'arrête ; ils redeviennent « Moniteur de l'antenne » à l'arrêt, à la fermeture de la fenêtre ou quand elle passe à un sonore (`PreviewWindow.changed_listening`, [#256](https://github.com/dascritch/machincast/issues/256)).
	Alt+P fait l'un ou l'autre, dans la fenêtre principale ; pour le lui laisser, « Nom public » se saisit par Alt+U dans les fiches.
	Puis ([#25](https://github.com/dascritch/machincast/issues/25), `machincast.interface.control`) : « Démarrer la diffusion » ou « Arrêter la diffusion », seule l'entrée qui sert étant montrée ([#530](https://github.com/dascritch/machincast/issues/530)) ; chaque entrée qui pilote ou modifie l'antenne porte son icône, dans ce menu et dans les clics droits de l'onglet Antenne (`icons` : `start`, `stop`, `restart`, `skip`, `insert`, `cut`), plus aucun emoji.
	Avec le service `machincast.service` ([§ 10](#10-installation-et-déploiement)), chacune appelle `systemctl start|stop|restart machincast.service` dans un processus à part (`QProcess`), sans attendre : la règle polkit demande l'authentification d'un administrateur à l'agent polkit de la session ; jamais `sudo`.
	Ce processus a sa propre session, sans terminal (`control.systemctl`, [#558](https://github.com/dascritch/machincast/issues/558)) : lancée depuis un terminal, l'interface ne laisse pas systemctl y demander le mot de passe en mode texte, en concurrence avec le shell qui lit le même terminal.
	Sans agent polkit dans la session (`ssh -X`, `su`), systemctl répond « Interactive authentication required » avec systemd 255, ou « Access denied as the requested operation requires interactive authentication… » avec les versions récentes, celle d'Ubuntu 26.04 comprise (`control.INTERACTIVE`) : la même commande s'ouvre dans une fenêtre de terminal (`control.authenticate_in_terminal`), où systemctl demande le mot de passe, et la barre d'état le dit ; l'interface suit l'unité, jusqu'à un nouveau démarrage (`InvocationID`, `service.invocation`) ou son arrêt, pendant 2 minutes (`control.AUTHENTICATION_WINDOW`), puis dit ce qu'il en est, comme après une commande réussie, ou que rien n'a été authentifié.
	Sans terminal non plus, la barre d'état donne la commande `sudo systemctl …` à lancer.
	La barre d'état dit la réussite (« Diffusion démarrée. », « Diffusion arrêtée. », « Diffusion redémarrée. ») ou l'échec, avec le message de systemctl (« Diffusion non démarrée : … »).
	`systemctl start` réussit dès que `Machin player` est lancé ([#376](https://github.com/dascritch/machincast/issues/376)) : la barre d'état dit alors « Démarrage de la diffusion… », et l'interface suit le service (`machincast.service.read_startup` : `ActiveState`, `SubState`, `ExecMainStatus`), chaque seconde pendant 8 secondes (`control.STARTUP_WINDOW`).
	En marche au bout de ce délai, « Diffusion démarrée. » ; arrêté, en échec ou relancé par systemd (`auto-restart`) avant, une alerte (`dialogs.warn_not_started`) et la barre d'état disent « Diffusion non démarrée : Machin player s'est arrêté, code de sortie 2. », suivi de ce que veut dire le code (`control.CODES` : 1, 2, 127), l'alerte avec les dernières lignes du journal du service depuis la demande en détails (`machincast.service.journal`, `journalctl --unit=machincast.service --output=cat`, lisible par le groupe `systemd-journal`).
	Les entrées suivent l'état du service (`ActiveState` de `systemctl show`, `machincast.service.read_state`), relu au lancement, à l'ouverture du menu et après chaque commande : arrêté ou en échec, démarrer ; en marche, arrêter.
	Tant que la diffusion ne tourne pas (état `arret` de la socket d'état, [§ 5.4](#54-socket-détat)), la barre d'état affiche en permanence « 🔇 Diffusion arrêtée » ([#322](https://github.com/dascritch/machincast/issues/322)).
	**Sans le service**, l'installation n'est pas définitive : la barre d'état le signale en permanence (« Installation non définitive : diffusion sans service »), avec une infobulle qui dit comment installer le service ; le menu pilote alors une **diffusion d'essai**, `Machin player` lancé à la main (ce n'est pas `Machin player --simulation`, qui ne joue rien) : « Démarrer la diffusion d'essai » lance `bin/Machin player`, la commande même du service (`control.SERVICE_COMMAND`), qui lit la configuration du service, le `machincast.toml` du répertoire de MachinCast, et diffuse donc sur le même périphérique que lui ; dans une fenêtre de terminal (konsole, sinon x-terminal-emulator), détachée de l'interface.
	Une interface lancée sur une autre configuration le dit dans sa barre d'état ; `Machin player` annonce à son démarrage sa sortie, son périphérique et sa configuration ; « Arrêter la diffusion d'essai » envoie `SIGTERM`, comme `Ctrl-C`, au processus qui répond sur la socket d'état (son pid, lu par `SO_PEERCRED`, `StateClient.player_pid`), et annonce l'arrêt quand la socket se ferme.
	Démarrer n'est montrée que sans diffusion sur la socket, arrêter qu'avec elle.
- **Interruptions** ([#104](https://github.com/dascritch/machincast/issues/104), [#228](https://github.com/dascritch/machincast/issues/228), [#530](https://github.com/dascritch/machincast/issues/530), `machincast.interface.interruption.OnAirMenu`) : après un trait, quatre sous-menus : « Recommencer » « ce sonore », « cette séquence », « cet événement » ([#366](https://github.com/dascritch/machincast/issues/366)) ; « Sauter » « au sonore suivant », « après cette séquence » ; « Insérer après ce sonore » « une séquence », « un sonore d'une banque », chacune choisie dans le sous-menu des séquences ou des banques non supprimées, relu à son ouverture ; « Couper » « cet événement par un fil musical », « par un secours ».
	Elles suivent l'état de la socket d'état : chacune n'est active que si son élément est à l'antenne, la dernière hors du fil musical (`event_priority`), et son infobulle le nomme (« « Café à minuit » ») ou dit pourquoi elle est inactive (« Rien à l'antenne », « Aucune séquence à l'antenne », « Le fil musical est déjà à l'antenne », « Un stream n'a pas de début »).
	Recommencer l'événement nomme celui qui prête son nom, et reste actif dans le fil musical.
	Détruites par Qt sans que l'interface le demande ([#658](https://github.com/dascritch/machincast/issues/658), `OnAirMenu.alive`, `watched`), les entrées se recréent à l'état suivant, au lieu de lever une erreur à chaque état.
	Un menu entier détruit, « Diffusion » ou « Plugins », ou l'entrée de « Maintenance » qui donne les droits de lecture, est laissé de côté (`machincast.interface.lost`) : ni l'état suivant, ni l'ouverture d'un menu ne lèvent d'erreur, et le journal consigne, une fois pour chacun, la pile des appels qui l'a trouvé détruit.
	Le journal consigne une fois `entrées du menu Diffusion détruites, recréées au prochain état de Machin player`, avec la pile des appels de leur destruction, pour en trouver la cause ; les entrées du menu « Onglets », reconstruites à chaque ouverture, le consignent de même (`TabManager._lost`).
	À la fermeture de la fenêtre, leur destruction n'est pas consignée, ni celle des entrées des anciens sous-menus qu'une reconstruction fait supprimer.
	Choisie, elle envoie la demande aussitôt, sans question (décision de [#104](https://github.com/dascritch/machincast/issues/104)) ; la barre d'état l'annonce (« Saut au sonore suivant demandé. »), ou dit que `Machin_player` ne répond pas sur sa socket d'état.
	« Couper » « par un secours » ([#323](https://github.com/dascritch/machincast/issues/323), `interruption.fill_fallback`) : les événements de secours non supprimés sont relus à l'ouverture du menu et quand la grille change (`interruption.read_fallback`) ; inactive sans eux (« Aucun événement de secours ») ou sans rien à l'antenne ; avec un seul, elle coupe par lui, son infobulle le nommant ; avec plusieurs, un sous-menu les nomme, par nom.
	Choisie, elle envoie la demande `cut_by_fallback` ([§ 5.4](#54-socket-détat)), et la barre d'état l'annonce (« Coupure par le secours « Attente » demandée. »), ou « Coupure impossible : Machin player ne répond pas sur sa socket d'état. ».
- **Plugins** ([#587](https://github.com/dascritch/machincast/issues/587), `plugins_page.fill_menu`), ouvert par Alt+U (Alt+P reste au moniteur de l'antenne), relu à chaque ouverture : une entrée « <nom>… » par plugin de `[plugins] enabled`, dans son ordre, ou « Aucun plugin activé », grisée.
	Elle ouvre la fenêtre du plugin (`PluginWindow`), large d'au moins 70 caractères, pour que ses textes s'y lisent : son nom, sa version et sa description, dans la langue de MachinCast, puis les réglages qu'il apporte, un `QWidget` qu'il répond au point demandé `interface.plugin_window`, avec la fenêtre en `parent` (`Points.collect_from`, le seul plugin de la fenêtre) ; sans réglages, « Ce plugin n'apporte pas de réglages ici. ».
	Cette fenêtre n'a pas de bouton « Fermer » : la croix et Échap la ferment, et un plugin qui enregistre la ferme à la fin de son enregistrement ([#959](https://github.com/dascritch/machincast/issues/959)).
	Le bouton « Enregistrer » d'une fenêtre de plugin est grisé tant qu'un champ n'a pas changé, et le redevient une fois enregistré ([#959](https://github.com/dascritch/machincast/issues/959)).
- **Écrans vides** ([#882](https://github.com/dascritch/machincast/issues/882), `machincast.interface.empty_screen`) : tant qu'un genre n'a aucun élément non supprimé, son onglet remplace son tableau (`List._show_invitation`), ou son écran pour l'onglet Antenne sans aucun événement (`DefaultScreen.show_empty`), par une invitation centrée : un texte qui dit à quoi sert le genre, et des boutons qui créent le premier élément.
	Chaque bouton commence par ➕ et émet `requested_first(genre, préréglage)`, que la fenêtre traite par `MainWindow._create_first` : une fiche neuve, préremplie pour un événement par `EventCard.prefill` : « continuous », un fil musical nommé comme celui que crée l'interface ; « show », une émission régulière de la prochaine heure pleine, le jour de la semaine coché ; sinon la fiche vierge.
	Un filtre qui ne trouve rien garde le tableau ; l'invitation se relit comme l'onglet, à son ouverture et à F5.
	Le lancement crée un fil musical, par la garantie du fil musical ([§ 8.10](#810-fil-musical-garanti)).
	Le texte d'une invitation se lit sur toute sa hauteur, quelle que soit la largeur de l'onglet : ses paragraphes sont dans une colonne centrée, de 640 pixels au plus ([#898](https://github.com/dascritch/machincast/issues/898)).
- **Genres montrés** ([#898](https://github.com/dascritch/machincast/issues/898), `machincast.interface.kinds`) : une radio sans séquence, ou à moins de deux événements ou de deux banques non supprimés, n'a rien à y distinguer.
	La séquence se montre dès qu'il en existe une, l'événement et la banque dès qu'il en existe deux.
	Un genre qui ne se montre pas n'a pas de colonne dans les tableaux de l'interface : l'onglet Antenne, l'onglet airplay, les incidents (banque, événement) et la simulation (`Columns.absent`).
	Il n'a pas non plus de ligne « Événement », « Séquence » ou « Banque » pour le sonore en cours et le prochain de l'onglet Antenne (`DefaultScreen.show_kinds`), et ses entrées sont absentes du menu « Diffusion » et des menus du clic droit de l'Antenne : « Recommencer cette séquence », « Recommencer cet événement », « Sauter après cette séquence », « Couper cet événement par la programmation de fond », « Insérer une séquence » et « Insérer un sonore d'une banque » (`OnAirMenu.show_kinds`).
	Les genres se relisent comme l'invitation de l'Antenne (`MainWindow._check_empty_screens`), et à chaque relecture d'un tableau ; une base illisible les montre tous.
	Une colonne que le compte avait cachée le reste quand son genre revient, et une colonne cachée pour son genre n'est jamais gardée comme cachée dans les réglages des vues.
- **Bandeau des plugins** ([#822](https://github.com/dascritch/machincast/issues/822), `machincast.interface.plugin_banners`) : sous le bandeau des connexions à valider, au-dessus des onglets, un cadre au liseré orange montre les textes que les plugins répondent au point `interface.banners`, demandé toutes les secondes, une ligne chacun ; il disparaît quand aucun plugin n'a rien à dire.
	Une réponse qui n'est pas une liste de textes est consignée au log, et laissée.
- **Maintenance** : « Moniteur de la sortie… », à venir ; « Indexation rapide » et « Audit complet » (ci-dessous).
- **Aide** : « Aide sur … » et « Aide contextuelle » d'abord, puis un trait ([#534](https://github.com/dascritch/machincast/issues/534), `machincast.interface.tab_help`).
	« Aide sur … » nomme le genre de l'onglet affiché, comme « Aide sur la liste des banques » ou « Aide sur la fiche d'un événement », et ouvre sa page d'aide, `doc/<langue>/utilisateur/aide/<page>.md` dans la langue de la session ([#769](https://github.com/dascritch/machincast/issues/769)), sur GitHub, à la même version que « Documentation » (`tab_help.address`).
	Chaque genre d'onglet a sa page : l'Antenne, les cinq listes, les cinq fiches, la grille horaire, la simulation, l'airplay, la recherche et les incidents (`tab_help.KINDS`).
	Une page décrit chaque élément de l'écran sur une ligne numérotée, « 1. **Nom**<!-- nom_qt --> : ce qu'il fait. », `nom_qt` étant le nom d'objet Qt du widget, ou son attribut dans l'écran, en commentaire, invisible du lecteur ([#975](https://github.com/dascritch/machincast/issues/975)) ; le numéro est celui de son image annotée, `doc/fr/captures/aide/<page>.png`, et `doc/en/captures/aide/<page>.png` en anglais, que refait Machin dev-screenshots.
	« Aide contextuelle » (F1) reprend ces lignes en infobulles (`tab_help.ContextualHelp`) : survoler un élément décrit de l'onglet affiché montre son aide, et cliquer dessus la garde ouverte, sans transmettre le clic ; l'entrée devient « Désactiver l'aide contextuelle » (F1), et la barre d'état le rappelle.
	L'aide contextuelle suit l'onglet affiché ; sans la page d'aide dans l'installation, elle ne montre rien.
	« Documentation » ouvre le guide de l'antenne dans la langue de la session, `doc/fr/utilisateur/README.md` en français, `doc/en/utilisateur/README.md` sinon ([#769](https://github.com/dascritch/machincast/issues/769)), sur GitHub, dans le navigateur web ([#128](https://github.com/dascritch/machincast/issues/128)) : celui du tag `v<version>` quand le code installé est celui de la release (au commit du tag, ou hors d'un dépôt git pour une version publiée), celui de `main` sinon ([#208](https://github.com/dascritch/machincast/issues/208), `version.documentation`)  ; « Votre installation… » ([#451](https://github.com/dascritch/machincast/issues/451), `machincast.interface.installation_notes`) ouvre le document de l'équipe, `interface.notes` ou, sans elle, celui du Bureau (`xdg-user-dir DESKTOP`, le répertoire personnel à défaut), nommé « Votre installation MachinCast.md » en français (`machincast.notes`) : s'il manque, il se crée depuis le modèle de la langue de la session (`templates/installation.<langue>.md`, `installation.md` en anglais), jamais par-dessus un fichier.
	Il s'ouvre toujours dans un éditeur de texte, détaché ([#491](https://github.com/dascritch/machincast/issues/491)) : le premier présent de `EDITORS`, kate, kwrite, gnome-text-editor, gedit, mousepad, xed, pluma, featherpad, sinon l'application que le bureau associe à `text/plain` (`xdg-mime query default text/plain`, son `.desktop` cherché dans `XDG_DATA_HOME` puis `XDG_DATA_DIRS`), lancée par `gio launch` ; jamais celle des `.md`, souvent une visionneuse comme Okular ; sans éditeur, la barre d'état dit « Votre installation : aucun éditeur de texte trouvé ; le document est … » ; sinon, la barre d'état dit lequel, et s'il vient d'être créé.
	« Lien de l'équipe… » ouvre `interface.team_link` dans le navigateur, inactive sans elle, avec l'infobulle « Adresse à donner dans Fichier → Préférences de l'interface…, page Interface. » ; « Signaler un problème… » ouvre les tickets GitHub dans le navigateur web (`dialogs.open_page`) ; « Version » montre le numéro de version et la date du dernier commit du dépôt d'où MachinCast est installé, à l'heure du poste (`machincast.interface.version`, `dialogs.show_version`), ou dit qu'elle est inconnue hors d'un dépôt git ou sans git.
	Pour une version publiée ([#208](https://github.com/dascritch/machincast/issues/208)) : `MachinCast 0.9.0, publiée le 2026-10-28, commit 1a2b3c4.` au commit de son tag `v<version>` (`git describe --tags --long --match v<version>`), `…, plus 3 modifications, la dernière le 2026-10-30 à 15:00, commit 5d6e7f8.` après lui, `MachinCast 0.9.0, publiée le 2026-10-28.` hors d'un dépôt git ; sous ce texte, les liens « Code » (le dépôt), « Auteur : DaScritch » (https://dascritch.com), « Co-auteur : Guillaume St Étienne » (https://fr.linkedin.com/in/guillaumese/fr) et « Pour : <FMR> » (https://radio-fmr.net), qui s'ouvrent dans le navigateur web ([#332](https://github.com/dascritch/machincast/issues/332), `dialogs.version_window`), puis ses nouveautés.
	La date de publication et les nouveautés viennent du fichier des nouveautés de la langue de la session ([#369](https://github.com/dascritch/machincast/issues/369), `version.news_file`) : `src/machincast/interface/news.fr.md` en français, `news.md`, en anglais, pour toute langue qui n'a pas son `news.<langue>.md` ; une section `## <version> — <AAAA-MM-JJ>` par version publiée, la plus récente d'abord, la même que dans `RELEASE.md`.
	Les nouveautés de la version installée s'ouvrent aussi une fois, au premier lancement qui la découvre (`MainWindow._show_news`, `dialogs.show_news`), avant la garantie du fil musical ; la version vue est retenue, pour le compte, dans `vues.ini` (clé `nouveautes/vues`).
	Procédure de publication : [doc/fr/developpement/release.md](developpement/release.md).
- **À venir** : une entrée inactive, dont l'infobulle donne le ticket ; elle s'active avec son ticket.
	Ajouter un élément se fait depuis sa liste ([§ 8.2](#82-recherche-et-navigation)) ; la sortie des pré-écoutes se choisit dans la fenêtre de pré-écoute, que le menu « Affichage » ouvre ([#29](https://github.com/dascritch/machincast/issues/29)).

Mise en œuvre de la ré-indexation ([#38](https://github.com/dascritch/machincast/issues/38), [#120](https://github.com/dascritch/machincast/issues/120), `machincast.interface.index`) :

- **Menu** « Maintenance », avec « Indexation rapide » et « Audit complet » : les deux modes de `Machin_indexer` ([§ 6.0](#60-modes-dindexation)).
	Puis « Statut des indexations… » ([#392](https://github.com/dascritch/machincast/issues/392), `machincast.interface.indexing_status`) : une fenêtre, unique, relue dans la base toutes les deux secondes tant qu'elle est ouverte, qui compte les répertoires des banques actives, chacun une fois, scannés depuis le dernier démarrage de `Machin_indexer` noté dans le log (`bank_directories.scanned_at` ; sans démarrage noté, ceux déjà parcourus une fois) et à scanner, et les sonores fichiers non supprimés : détectés, à l'indexation sommaire seule (`checked_at` sans `audited_at`) et à l'indexation complète (`audited_at`) ; dessous, deux camemberts dessinés par la fenêtre, répertoires et sonores, avec légende, nombres et proportions.
	Après un séparateur, « Maintenance de la base de données… » ([#127](https://github.com/dascritch/machincast/issues/127)) demande d'abord « Êtes-vous sûr de vouloir lancer cette opération ? », en donnant l'emplacement absolu où la sauvegarde sera enregistrée (`dialogs.confirm_maintenance`, `control.maintenance_backups`).
	« Choisir l'emplacement… » ouvre le sélecteur de répertoires sur cet emplacement, puis repose la question avec celui choisi ; un choix abandonné garde le précédent.
	Entrée et Échap l'annulent, et la barre d'état dit alors que rien n'a été lancé.
	« Exporter la base… » ([#347](https://github.com/dascritch/machincast/issues/347), `control.Export`) lance `Machin backup-db --backups <répertoire des sauvegardes>`, avec la configuration de l'interface, dans un `QProcess`, sans terminal ; l'entrée est inactive jusqu'à sa fin, que la barre d'état annonce : « Base exportée dans … », ou « Export de la base impossible : … », avec la dernière ligne de sa sortie, sans son horodatage.
	« Exporter le fichier de paramètres… » ([#853](https://github.com/dascritch/machincast/issues/853), `parameters_export.run`) copie le `machincast.toml` de l'interface dans le répertoire des sauvegardes de sa configuration, créé au besoin, par `preferences.copy_configuration`, celle du bouton « Copier machincast.toml… » des paramètres du service.
	La copie, `machincast-AAAA-MM-JJTHH-MM-SS.toml`, ne remplace jamais un autre fichier, n'est lisible que de son propriétaire (0600) et s'inscrit dans la liste des fichiers de MachinCast.
	La barre d'état dit « Fichier de paramètres exporté dans … », ou « Export du fichier de paramètres impossible : … ».
	Confirmée, la maintenance ouvre `Machin maintenance-db --backups <emplacement> --keep-open`, avec la configuration de l'interface, dans un terminal du poste (`control.launch_maintenance`, konsole ou x-terminal-emulator) ; la barre d'état dit qu'elle est lancée, ou qu'aucun terminal n'a été trouvé.
	Une indexation rapide et un audit complet peuvent tourner ensemble ([#401](https://github.com/dascritch/machincast/issues/401)) : l'entrée d'un mode est inactive tant que son indexation, lancée d'ici, tourne, et la maintenance de la base tant que l'une ou l'autre tourne (`MainWindow.launched_indexings`).
	Enfin, « Donner les droits de lecture des fichiers sonores au service de diffusion… » ([#381](https://github.com/dascritch/machincast/issues/381), `control.launch_grant_read`) ouvre `Machin grant-read --keep-open`, avec la configuration de l'interface, dans un terminal ; elle est inactive sans compte du service, avec une infobulle qui dit que Machin player lit alors avec le compte qui le lance.
	« Espace disque… » ([#533](https://github.com/dascritch/machincast/issues/533)) ouvre la fenêtre de `machincast.interface.disk_space` : les points de montage du répertoire d'accueil des sonores et des répertoires des banques que le compte du service lit, ou, sans service, le compte de l'interface (`disk_space.mounts`), chacun une fois, avec son espace libre et sa taille, puis une ligne pour le cache disque des formes d'onde (`disk_space.waveform_line`, [#947](https://github.com/dascritch/machincast/issues/947)) : son répertoire, l'espace libre et la taille de son point de montage, et, s'il n'écrit pas, pourquoi (« désactivé : plafond de 0 Mo », « n'écrit plus : moins de 10 % d'espace libre sur ce disque » ou « n'écrit plus : répertoire non inscriptible ») ; puis un tableau des répertoires indexés par une banque non supprimée (répertoire, banque, volume occupé, espace libre de son point de montage).
	Le volume se compte dans un fil à part (`disk_space.Counter`, `occupied`), sans suivre les liens, « comptage… » en attendant, « inaccessible » pour un répertoire absent ou illisible ; un double-clic sur le répertoire l'ouvre dans le gestionnaire de fichiers (`dialogs.open_folder`).
	Rien n'est écrit.
	« Cartes son toujours éveillées » ([#499](https://github.com/dascritch/machincast/issues/499), `interface.power_save_switch`) n'est plus dans ce menu, mais dans les paramètres du service, page « Audio », sous les cartes son ([#532](https://github.com/dascritch/machincast/issues/532)) : la case agit aussitôt, sans attendre « OK », et écrit sous elle ce qui est fait ; elle est cochée quand les réglages de `machincast.power_save` sont installés : sans compte du service, la choisir lance `pkexec` sur `python -m machincast.power_save enable`, ou `disable`, avec l'authentification d'un administrateur, et elle dit ce qui est fait, ou que l'authentification est refusée (codes 126 et 127 de pkexec) ; avec le service, elle est inactive, install.sh --service tenant les réglages.
	Le bloc « Entrées audio » ([#622](https://github.com/dascritch/machincast/issues/622), ticket enfant de [#513](https://github.com/dascritch/machincast/issues/513), `interface.audio_inputs.AudioInputs`), dans les paramètres du service seulement, page « Audio », après les cartes son, liste les entrées de carte son que MachinCast peut passer à l'antenne, comme un stream, `audio.inputs` : un tableau à deux colonnes, « Nom », modifiable, et « Entrée », le nom que le poste donne au périphérique, son identifiant en infobulle.
	Les entrées à ajouter sont celles du poste (`audio.input_devices`, classe `Audio/Source`, sans les moniteurs `.monitor` des sorties ; avec le service, celles de son PipeWire aussi), hors de l'antenne, de la pré-écoute et des entrées déjà listées ; « Ajouter cette entrée » l'ajoute sous ce nom, « Retirer l'entrée » retire la ligne choisie.
	Une entrée de la configuration que le poste ne voit plus reste, « {périphérique} (introuvable) ».
	Un nom vide, ou pris par deux entrées, rend « OK » inactif, et le bloc dit pourquoi ; un nom s'enregistre sans les espaces qui l'entourent.
	Chaque entrée a, dans une troisième colonne « Niveau », son VU-mètre ([#624](https://github.com/dascritch/machincast/issues/624), `InputLevel`, `monitor.InputMonitor`), qui montre sa modulation tant que le bloc est affiché, et s'arrête quand la fenêtre se ferme ; une entrée introuvable dit à sa place « Introuvable : le poste ne voit pas cette entrée audio. », et se réessaie comme un port de monitoring.
	« 🎧 Pré-écoute », actif pour une ligne choisie, écoute cette entrée sur la sortie de pré-écoute, jamais à l'antenne (`InputPreview`), jusqu'à « ⏹ Arrêter la pré-écoute » ; une pré-écoute sur la sortie factice le rend inactif, avec l'infobulle « La sortie de pré-écoute est la sortie factice : rien à entendre. ».
	L'un et l'autre captent l'entrée par `monitor.input_source` : sous PipeWire, `pipewiresrc` verrouillé sur elle, par le PipeWire du service quand il tourne, comme le moniteur de l'antenne ; sous PulseAudio ou ALSA, `pulsesrc` ou `alsasrc` ; le signal de test sur la sortie factice.
	Ils se présentent comme le flux « Écoute d'une entrée audio » de « MachinCast interface ».
	Le service installé, des entrées changées se réservent aussitôt après « OK », sans relancer `install.sh --service` (`InputReservation`) : `pkexec` lance `python -m machincast.input_reservation --config <configuration>`, avec l'authentification d'un administrateur, qui réécrit le fragment WirePlumber des sessions du poste ([§ 10](#10-installation-et-déploiement)) et relance `machincast-wireplumber.service` ; puis l'interface relance le WirePlumber de sa session (`systemctl --user restart wireplumber.service`), qui lâche les entrées.
	La barre d'état dit « Entrées audio réservées au service de diffusion. », ou pourquoi elles ne le sont pas : authentification refusée (codes 126 et 127 de pkexec), pkexec absent, ou la dernière ligne de l'erreur.
	La commande se termine par 0 si les entrées sont réservées, 1 si elles n'ont pas pu l'être, 2 pour une configuration invalide, sans rien écrire.
	Avec le service installé, l'ajout d'un répertoire à une banque, ou de fichiers à la liste des sonores ou à une banque, les passe au crible avant de les ajouter (`machincast.interface.service_access.screen`) : ce que le service lit déjà est toujours accepté, même dans `/home` (un répertoire comme `/home/musiques`, ouvert au compte `machincast` par l'administrateur) ; illisibles dans un répertoire personnel, ils sont refusés, et l'interface dit de déposer les sonores dans `/home/machincast` ; illisibles par le service dans une autre arborescence sensible, refusés aussi ; ailleurs, illisibles, ils s'ajoutent, et l'interface propose de les faire lire au service (« Les lui faire lire »).
	Elle dit ce qu'il en est, dans la fiche ou la barre d'état.
- **Processus à part** : l'interface lance `Machin_indexer --window` (et `--full-audit`), par le Python de l'interface et avec sa configuration (`indexing_command`), dans un processus détaché (`launch_detached`, `QProcess.startDetached`).
	Fermer l'interface ne l'attend pas et ne l'arrête pas.
	Tant que ce processus tourne (`active_process`, regardé chaque seconde), les actions du menu sont inactives ; à sa fin, la barre d'état le dit, et renvoie au rafraîchissement des onglets.
	Un processus qui ne se lance pas est signalé dans la barre d'état.
- **Journal** (`machincast.interface.indexing_log.LogWindow`) : la fenêtre de `Machin_indexer --window`.
	`Indexation` y fait tourner `indexer` dans un fil à part, avec son rôle en base, et relaie au fil de l'eau les lignes que l'indexeur journalise, comme dans le terminal ([§ 6.3](#63-sorties)) : sonores indexés, anomalies, bilan.
	À la fin, la fenêtre conclut par le bilan et le nombre d'anomalies.
	Un décodeur absent, une base injoignable ou une autre indexation du même mode en cours interrompt l'indexation, et le journal le dit ; les transactions déjà faites restent.
- **Fermeture du journal** : pendant l'indexation, `dialogs.confirm_indexing_stop` demande s'il faut l'arrêter (« Continuer » par défaut, Échap aussi).
	« Arrêter » pose l'arrêt de l'indexeur, qui s'arrête après le fichier en cours ; la fenêtre se ferme ensuite, et le processus s'arrête.

### 8.12 Écran de détails d'une séquence

Décidé avec le ticket [#99](https://github.com/dascritch/machincast/issues/99).

- Nom interne et nom public.
- Masquage de l'artiste et du titre.
- Liste ordonnée de sonores et/ou de banques, réordonnable par glisser-déposer, doublons autorisés, jamais une autre séquence.
	Une séquence vide s'enregistre, avec un avertissement, et la liste des séquences la signale en anomalie ([#138](https://github.com/dascritch/machincast/issues/138)).
- Avertissement quand une banque « ne pas répéter » occupe deux lignes contiguës : le deuxième appel sera ignoré à la diffusion (`rundown.ignored_calls`, sans boucle).
	L'avertissement n'empêche pas d'enregistrer.
- Liste des événements où la séquence figure.
	Sa suppression suit la règle du [§ 8.9](#89-suppression).

Mise en œuvre ([#112](https://github.com/dascritch/machincast/issues/112), `machincast.interface.sequence_card`), avec ce qui est commun aux fiches (`machincast.interface.card`, [§ 8.4](#84-écran-de-détails-dune-banque)) :

- **Onglet** : « Séquence : <nom interne> », depuis la liste des séquences ; « Nouvelle séquence » ouvre une fiche vide, au masquage hérité.
- **Champs** : noms enregistrés sans les espaces qui les entourent, un nom public vide comme NULL ; masquage « Selon la banque ou le sonore » (NULL), « Masqués » (vrai), « Affichés » (faux).
	Un nom interne vide ou déjà pris laisse la fiche modifiée, avec un message ; une séquence sans élément s'enregistre, et la fiche avertit qu'elle ne joue rien ([#138](https://github.com/dascritch/machincast/issues/138)).
- **Éléments** (`machincast.interface.items`, commun avec la fiche d'un événement) : genre, nom (artiste et titre d'un sonore, le nom du fichier d'un sonore pas encore décodé, le nom interne d'une banque) et détail (emplacement d'un sonore ; mode d'une banque, et « ne pas répéter »).
	Réordonnables par glisser-déposer ou par « ↥ Monter » et « ↧ Descendre », qui bougent ensemble toutes les lignes choisies ([#527](https://github.com/dascritch/machincast/issues/527)) ; une ligne ne se dépose pas dans une autre.
	Copier-coller ([#129](https://github.com/dascritch/machincast/issues/129), `ItemList.copy`, `paste`, `machincast.interface.clipboard`) : les lignes se choisissent à plusieurs (Ctrl, Maj) ; Ctrl+C, ou « Copier » au clic droit, met les lignes choisies, dans leur ordre, au presse-papiers, au format `application/x-machincast-items` (genre, identifiant, fichier d'un sonore pas encore en base, feed d'un stream à créer) et en texte, une ligne par élément, ses colonnes séparées par des tabulations.
	Couper ([#528](https://github.com/dascritch/machincast/issues/528), `ItemList.cut`, `BankCard.cut_sounds`) : Ctrl+X ou « Couper » au clic droit copie les lignes choisies puis les retire ; « Tout sélectionner » au clic droit les choisit toutes, la dernière courante.
	Le menu « Tableau » de la fenêtre, après « Onglets » (`machincast.interface.table_menu`), agit sur le tableau de l'onglet affiché, celui qui a ou a eu le focus (`columns.of_widget`) : « Copier des lignes », « Couper des lignes », « Coller des lignes », « Exporter des lignes… », « Rétablir les colonnes » ; une entrée que ce tableau ne permet pas est inactive.
	Ctrl+V, ou « Coller », relit les éléments en base, les ajoute après la ligne courante, ou en fin de liste, et les laisse choisis, dans la même fiche ou une autre, d'un événement ou d'une séquence ; « ➖ Retirer l'élément » retire toutes les lignes choisies.
	Une séquence collée dans une séquence est laissée de côté, et la fiche le dit (« Laissé de côté, une séquence ne contient pas de séquence : … ») ; un élément effacé de la base depuis la copie n'est pas collé.
	L'ajout se fait parmi les sonores et les banques déjà en base (`Choix`, avec la remarque qu'un élément peut revenir), ou par dépôt de fichiers sonores, comme sur la fiche d'une banque : copie seulement, un fichier pas encore en base devenant un sonore `preview` à l'enregistrement.
- **Pages** ([#383](https://github.com/dascritch/machincast/issues/383), `ItemList.load`, `load_more`, `load_all`) : comme les sonores d'une banque ([§ 8.4](#84-écran-de-détails-dune-banque)), les éléments se lisent par pages de `interface.table_rows`, dans l'ordre des positions ; arriver au bas de la liste lit la suivante, sans modifier la fiche (signal `loaded`, distinct de `changed`).
	Tant qu'il en reste, le titre du groupe dit « Éléments : N montrés sur T, la suite se charge en descendant » ; l'avertissement « ne pas répéter » ne porte que sur les lignes lues, et ne boucle pas ; la fiche d'un événement sait s'il reste un stream parmi les éléments pas encore lus (`tail_stream`), pour son secours d'un stream tombé.
	Une copie lit tout.
	Les ajouts lisent d'abord tout ; à l'enregistrement, une liste que l'utilisateur n'a pas changée n'est pas réécrite (`ItemList.modified`), et une liste changée lit d'abord ce qui reste, puis s'écrit en une requête pour les lignes gardées (`UPDATE … FROM unnest`) et une par genre pour les nouvelles.
- **Écriture** : à l'enregistrement, une ligne restée dans la liste garde son identifiant dans `sequence_items`, à sa nouvelle position, pour que `airplay.sequence_item_id` la désigne toujours ([§ 4.3](#43-liste-de-lecture-dun-événement)) ; les lignes retirées sont supprimées, les nouvelles ajoutées.
	Un sonore ou une banque effacé de la base entre-temps est oublié.
- **Avertissement** : sous la liste, une ligne par appel sauté, « Ligne N : la banque « … » vient de passer, et ne passe jamais deux fois de suite : cet appel sera sauté. », recalculé à chaque changement de la liste.
- **Liens** : ouvrir un élément ou un événement ouvre sa fiche, par `Card.requested_opening`, que la fenêtre traite comme l'ouverture d'une ligne de liste.

### 8.13 Feeds de streams

- Création, modification et suppression des feeds ([§ 3.1](#feeds)) ; un feed qu'un stream suit ne se supprime pas.
- Pré-écoute du flux tel que la fiche le règle.

Mise en œuvre ([#34](https://github.com/dascritch/machincast/issues/34), `machincast.interface.feed_card`, `lists.FEEDS`) :

- **Onglet** : la liste des feeds (nom, adresse, nombre de streams qui le suivent), avec « Nouveau feed » ; une fiche par feed, « Feed : <nom> », avec ce qui est commun aux fiches ([§ 8.4](#84-écran-de-détails-dune-banque)).
- **Mémoire tampon** ([#351](https://github.com/dascritch/machincast/issues/351)) : un curseur de 2 à 10 secondes, au pas d'une seconde, sa valeur à côté (« 6 s »), 2 pour un nouveau feed, avec son explication : courte, le stream démarre vite mais elle risque d'être insuffisante ; longue, il tient mieux mais met plus de temps à démarrer et à redémarrer.
	Elle vaut pour les streams qui suivent le feed, à leur prochain démarrage.
- **Champs** : nom obligatoire et unique, adresse obligatoire, enregistrés sans les espaces qui les entourent.
	La diffusion lit l'adresse du feed à chaque passage : une nouvelle adresse vaut pour tous les streams qui le suivent.
- **Pré-écoute…** ([#803](https://github.com/dascritch/machincast/issues/803), `FeedCard.source`, `FeedCard.requested_source`, `PreviewWindow.preview_source`) : ouvre la fenêtre de pré-écoute ([§ 8.3](#83-écran-de-détails-dun-sonore)) sur le flux tel que la fiche le règle, même pas encore enregistré : son adresse et sa mémoire tampon, que vise la jauge de la pré-écoute ; le titre de la fenêtre est le nom saisi, « Nouveau feed » sans nom.
- **Authentification** ([#804](https://github.com/dascritch/machincast/issues/804), `FeedCard.wanted_authentication`) : une liste, « Aucune », « Compte et mot de passe » ou « En-tête HTTP à jeton » ; le compte pour un mot de passe, le nom de l'en-tête pour un jeton (« Authorization » s'il est vide), et le secret, « Mot de passe » ou « Valeur », masqué.
- **Adresses de secours** ([#805](https://github.com/dascritch/machincast/issues/805), `FeedCard.fallbacks`) : une liste éditable, « + » ajoute une ligne à saisir, « − » retire celle choisie, « ▲ » et « ▼ » la font essayer plus tôt ou plus tard ; double-cliquer sur une adresse la change.
Elles s'enregistrent sans les espaces qui les entourent, sans les vides ; une adresse « input: » y est refusée.
La pré-écoute les essaie dans l'ordre de même, et dit l'adresse de secours jouée, avec la raison de celle laissée.
Un feed d'entrée audio n'en a pas.
	Un compte vide, ou un secret vide sans secret de la même sorte en base, est refusé (« Le compte est obligatoire. », « Le secret est obligatoire. ») ; un secret à écrire sans clé `parameters.key` aussi (`MissingSecretKey`).
	Le champ vide, marqué « inchangé », garde le secret en base ; « Aucune » retire l'authentification.
	L'œil révèle le secret, saisi ou déchiffré : le service installé, une question explique qu'il faut le mot de passe de la session, pas celui du flux, puis `pkcheck` vérifie l'action `org.machincast.reveal-secret` ([#797](https://github.com/dascritch/machincast/issues/797)) ; refusée, le secret reste masqué, et la fiche avertit « Secret non révélé : … » ; sans le service, il se révèle sans rien demander.
	La pré-écoute s'authentifie de même, avec le secret saisi, sinon celui en base.
	Sans adresse, le bouton est inactif, « Saisissez l'adresse du feed pour le pré-écouter » ; sur l'entrée « Sortie factice » de la pré-écoute, grisé comme partout ([#339](https://github.com/dascritch/machincast/issues/339)).
	Il remplace le test du flux, que la fiche d'un feed n'a plus ; la fiche d'un stream et l'onglet Antenne gardent le leur.
- **Clic droit sur un feed** ([#323](https://github.com/dascritch/machincast/issues/323), `List.item_menu`, `interruption.fill_feed`) : « Pré-écoute… » du stream qui suit le feed (un actif d'abord, le plus ancien), s'il y en a un ; puis « Couper l'événement par ce feed », ou, quand le fil musical est à l'antenne, « Couper le fil musical par ce feed », inactive sans rien à l'antenne ou sans stream actif qui suive le feed ; choisie, elle envoie aussitôt la demande `cut_by_feed` ([§ 4.9](#49-interruption-manuelle)), et la barre d'état l'annonce (« Coupure par le feed « Studio mobile » demandée. »).
- **Streams qui le suivent** : par titre, ou par l'adresse pour un stream sans titre ; ouvrir l'un d'eux ouvre sa fiche.
- **Feed d'entrée audio** ([#623](https://github.com/dascritch/machincast/issues/623), `machincast.interface.input_feeds`) : enregistrer les Paramètres du service avec des entrées changées ([§ 8.11](#811-menu)) donne à chaque entrée nouvelle son feed, et un stream actif qui le suit, du nom de l'entrée ; une entrée renommée renomme son feed ; un nom pris par un autre feed laisse l'entrée sans feed, ou son feed sous son ancien nom, et la barre d'état dit « L'entrée audio « … » n'a pas de feed : un autre feed porte déjà ce nom. ».
	Une entrée retirée garde son feed et son stream : sa fiche avertit en haut « Entrée audio retirée des paramètres du service : ses streams ne jouent plus rien. ».
	La fiche d'un feed d'entrée montre « Entrée audio : » et son périphérique, en lecture seule, sans mémoire tampon ; sa pré-écoute capte l'entrée ; son nom ne s'y change pas, son infobulle dit où ; la liste montre son adresse, `input:` suivi du périphérique.
	La fiche d'un feed refuse une adresse qui commence par `input:` : « Une adresse commençant par « input: » est réservée aux entrées audio des paramètres du service. ».
- **Suppression** : `deletion.question` lève `Prevented` pour un feed qu'un stream suit (la clé étrangère est `ON DELETE RESTRICT`) : la fiche nomme les streams, sans poser de question.
	Sinon, la confirmation habituelle ([§ 8.9](#89-suppression)).

### 8.14 Duplication

Un événement, une séquence ou une banque se duplique pour en faire une variante sans tout ressaisir ([#130](https://github.com/dascritch/machincast/issues/130)).

Mise en œuvre (`Card.copy`, `machincast.interface.card.copy_name`, `MainWindow._duplicate`) :

- **Accès** : le bouton « Dupliquer » au pied de la fiche, actif pour un élément enregistré dont la fiche n'est pas modifiée ; le clic droit sur une ligne des listes Événements, Séquences et Banques, entrée « Dupliquer » (`List.line_menu`, `Source.duplicable`).
	Les sonores et les feeds ne se dupliquent pas.
- **Nouvelle fiche** : la copie s'ouvre dans un nouvel onglet, « Nouvelle séquence, copie de Passage pub », sans rien écrire en base.
	Son nom interne est celui de l'original suivi de « (copie) », ou « (copie 2) », « (copie 3) »… s'il est pris, raccourci pour tenir dans les 255 caractères ; le nom public est le même.
	La fiche est modifiée dès son ouverture : « Enregistrer » crée l'élément, « Annuler les modifications » relit l'original, et fermer l'onglet demande quoi faire de la copie, comme pour toute fiche modifiée.
- **Ce qui est copié** :

| Élément | Copié | Pas copié |
| --- | --- | --- |
| Séquence | nom public, masquage, éléments dans l'ordre | les événements où elle figure |
| Événement | priorité, nom public, masquage, liste de lecture dans l'ordre | début, fin et jours de récurrence : une émission ou un spécial ne s'enregistre pas sans début, et le refus des chevauchements s'applique comme à tout événement |
| Banque | nom public, mode, masquage, « ne pas répéter », crossfades, fade-in et fade-out près d'une crête, durées des sonores, répertoires | la liste des sonores : la prochaine indexation la remplit depuis les répertoires |

- **Original intact** : les lignes d'une liste copiée sont des lignes nouvelles de la copie (`ItemList.load(…, copies=True)`) ; l'enregistrement ne reprend jamais une ligne d'une autre séquence ou d'un autre événement.
	Si l'original est effacé de la base pendant que sa copie est ouverte, « Annuler les modifications » et le rafraîchissement laissent la copie telle quelle, en le disant ; elle s'enregistre toujours.

### 8.15 Onglet API

Les comptes de l'intranet et de l'API ([#537](https://github.com/dascritch/machincast/issues/537), ticket enfant de [#524](https://github.com/dascritch/machincast/issues/524)), dans l'onglet « API », qu'ouvre « Ouvrir l'onglet API » du menu « Affichage » (`machincast.interface.api_tab`).
L'onglet porte la clé, `icons/api.svg`, se ferme, et se rouvre au lancement suivant comme l'onglet Airplay.

- Le tableau des comptes (vue `api-utilisateurs`) donne leur nom, leur rôle, leur état, `actif` ou `désactivé`, et leur date de création.
- « ➕ Nouveau compte… » ouvre la fenêtre d'un compte (`ApiUserDialog`, `ui/api_user.ui`) : nom, mot de passe, confirmation, rôle.
	Elle reste ouverte et dit pourquoi tant que la saisie ne convient pas (`api_tab.refusal`) : nom vide, nom hors des lettres sans accent, chiffres, point, tiret et souligné, nom déjà pris, mot de passe de moins de 12 caractères (`passwords.MINIMUM_LENGTH`), confirmation différente.
- Le compte choisi : « Rôle » le change aussitôt ; « Changer le mot de passe… » rouvre la même fenêtre, sans le nom ni le rôle ; « Désactiver » le désactive, et devient « Réactiver » ; « ❌ Supprimer… » le supprime, après confirmation.
	Changer le mot de passe, comme désactiver le compte, met fin à toutes ses sessions, valides comme à valider, et la barre d'état dit combien ; le réactiver n'en fait revivre aucune : un mot de passe qui a fuité cesse aussitôt de servir ([#548](https://github.com/dascritch/machincast/issues/548), `api_users.end_sessions`).
	Chaque action le dit dans la barre d'état.
- Le mot de passe n'est jamais gardé : seule son empreinte scrypt salée, calculée par la bibliothèque standard (`machincast.shared.passwords`), va en base, et se vérifie en temps constant.
- Sous les comptes, les sessions du compte choisi ([#539](https://github.com/dascritch/machincast/issues/539), vue `api-sessions`) : leur état (`à valider`, `valide`, `invalide`), leur origine (`intranet` ou `pupitre`), leur ouverture, leur limite, l'adresse et le navigateur du poste distant, la plus récente en tête.
	« Invalider la session » coupe la session choisie, déjà invalide grisée ; « ➕ Nouvelle session API… » en génère une, valide aussitôt pour `intranet.session` heures, et montre son jeton une seule fois (`api_tab.show_token`) : la base n'en garde que l'empreinte.

## 9. Configuration

- Format TOML, lu par `tomllib`.
- Le fichier `machincast.toml` se trouve dans le répertoire du projet et est ignoré par `.gitignore`.
	Le modèle versionné, documenté clé par clé, est `machincast.exemple.toml`.
- Sans option, chaque binaire lit le `machincast.toml` du répertoire de MachinCast (dépôt local ou release décompressée), quel que soit le répertoire courant, qu'il soit appelé directement ou par le wrapper.
	Ce répertoire se déduit de l'emplacement du paquet Python, installé en mode éditable ; c'est aussi celui du wrapper, qui appelle les binaires de son `.venv` ([#76](https://github.com/dascritch/machincast/issues/76)).
	L'option `--config <fichier>`, commune à tous les binaires et transmise par le wrapper, permet d'utiliser une autre configuration, notamment pour les tests.
- Les chemins relatifs sont résolus depuis le répertoire du fichier de configuration.
- Toute clé ou section inconnue est refusée.
	Une clé obligatoire manquante, un type invalide ou une valeur hors des choix possibles arrête le binaire avec le code 2 et un message qui nomme le fichier et la clé.
- De nouvelles clés s'ajouteront au fil du projet ; chacune est documentée dans le modèle.
- Sections, clés et valeurs sont en anglais ([#357](https://github.com/dascritch/machincast/issues/357)), comme les commentaires du modèle.
- La section `[intranet]`, facultative ([#538](https://github.com/dascritch/machincast/issues/538)) : `enabled` (faux par défaut), `address` (adresse IP d'écoute, `0.0.0.0` par défaut), `port` (de 1024 à 65535, 8443 par défaut), `validation` (minutes pour valider une connexion au pupitre, de 1 à 1440, 30 par défaut), `certificate` et `key` (un certificat et sa clé, en PEM, l'un avec l'autre) ; voir [§ 13](#13-intranet-et-api).
- La section `[plugins]`, facultative ([#585](https://github.com/dascritch/machincast/issues/585)) : `enabled` (les plugins activés, une liste de noms, chacun une fois), `directory` (le répertoire des plugins, `plugins/` du dépôt par défaut), et une section `[plugins.<nom>]` par plugin, ses réglages, que lit le plugin ; voir [§ 14](#14-plugins).
	Une ancienne section française (`[base]`, `[sorties]`, `[metadonnees]`, `[lecture]`, `[blanc_antenne]`, `[blancs]`, `configuration.OLD_SECTIONS`) est refusée, et le message nomme son nom anglais : pas de compatibilité, les installations se refont de zéro.
	Depuis le passage du code à l'anglais ([#359](https://github.com/dascritch/machincast/issues/359)), le code emploie ces mêmes valeurs : aucune correspondance n'est faite, à la lecture comme à l'écriture des préférences, des suggestions et de la pré-écoute (`preferences.write_audio`).

| Clé | Type | Obligatoire | Rôle |
| --- | --- | --- | --- |
| `database.socket` | texte | oui | Répertoire de la socket Unix de PostgreSQL. |
| `database.production` | texte | oui | Nom de la base de production. |
| `database.test` | texte | oui | Nom de la base de test. Doit différer de `database.production`. |
| `database.retention` | nombre entier de jours, 1 au moins | non | Durée de péremption : `Machin purge` efface de la base l'airplay et le log plus vieux, et les éléments supprimés, ou dont le fichier a disparu, depuis plus longtemps ; 60 par défaut ([#268](https://github.com/dascritch/machincast/issues/268)). Réglable dans les paramètres du service, page « Tâches ». |
| `audio.output` | `alsa`, `pulseaudio`, `pipewire` ou `dummy` | oui | Sortie audio de l'antenne. `dummy`, la sortie factice, ne joue aucun son (tests, essais). |
| `audio.device` | texte | pour diffuser | Périphérique de l'antenne. Absent, `Machin_player` refuse de diffuser (code 2), sauf sur la sortie `dummy`, et l'interface le signale dans sa barre d'état ; il se règle dans les paramètres du service, page « Audio » ([#116](https://github.com/dascritch/machincast/issues/116)). `dummy`, l'entrée « sortie factice » ([#339](https://github.com/dascritch/machincast/issues/339), `configuration.DUMMY`) : l'antenne ne joue sur aucune carte son. Sous PipeWire ou PulseAudio, `Machin_player` la joue, le temps de sa diffusion, sur la carte virtuelle « MachinCast antenne factice » (nœud `machincast_antenne_factice`, `support.null-audio-sink`), créée par un `pw-cli` lié à son processus, qui disparaît avec lui, même tué ; le VU-mètre et la pré-écoute de l'antenne de l'interface l'écoutent comme une vraie carte ([#400](https://github.com/dascritch/machincast/issues/400), `machincast.player.virtual_card`). Sans `pw-cli` ou sans PipeWire joignable, le log le dit (`carte virtuelle « MachinCast antenne factice » non créée (…) : la sortie factice ne joue aucun son`), et, comme sous ALSA, l'antenne ne joue nulle part et son VU-mètre montre un signal de test ; seulement sans service de diffusion installé, et jamais en même temps que la pré-écoute. |
| `audio.preview` | texte | oui | Périphérique de pré-écoute, différent de celui de l'antenne ; la fenêtre de pré-écoute de l'interface le réécrit quand on choisit une autre sortie. `dummy`, l'entrée « sortie factice » ([#339](https://github.com/dascritch/machincast/issues/339)) : la pré-écoute est désactivée, ses boutons et ses entrées de menu grisés. |
| `audio.inputs` | liste de tables en ligne `{ device = "…", name = "…" }` | non | Entrées audio que MachinCast peut passer à l'antenne ([#622](https://github.com/dascritch/machincast/issues/622)) : `device`, le périphérique, `name`, son nom ; ni l'un ni l'autre vide, ni entouré d'espaces, ni pris deux fois ; ni l'antenne ni la pré-écoute. Réglées dans les paramètres du service, page « Audio » ; réservées au service de diffusion quand il est installé. |
| `outputs.csv` | chemin | oui | Airplay CSV (privé), un fichier par jour : la date du jour au format ISO 8601 s'ajoute au nom (`airplay.csv` donne `airplay-2026-10-15.csv`). |
| `outputs.pls` | chemin | oui | Playlist .pls (privé) des 100 derniers fichiers joués. |
| `outputs.html` | chemin | oui | Page HTML (public) du sonore à l'antenne et des 20 précédents. |
| `metadata.hide` | booléen | oui | Masquage par défaut de l'artiste et du titre. |
| `metadata.public_text` | texte, 255 caractères au plus | oui | Texte public affiché à la place de l'artiste et du titre masqués, quand l'événement n'a pas de nom public. |
| `crossfades.granularity` | `second` ou `tenth` | non | Pas des crossfades dans l'interface, à la seconde ou au dixième de seconde ([#145](https://github.com/dascritch/machincast/issues/145)) ; `tenth` par défaut. |
| `crossfades.maximum` | nombre de secondes, strictement positif | non | Crossfade le plus long que l'interface propose ; 10 par défaut ([#223](https://github.com/dascritch/machincast/issues/223)). |
| `crossfades.start`, `crossfades.end` | nombre de secondes, de 0 à `crossfades.maximum` | non | Crossfades d'un sonore qui n'en a pas de paramétré, et que sa banque ne règle pas ; absents, il n'en a pas. |
| `crossfades.fade_in_position`, `crossfades.fade_out_position` | `starts`, `ongoing` ou `ends` | non | Où le fade-in se place par rapport au début détecté, et le fade-out par rapport à la fin détectée, d'un sonore joué sans ses silences, quelle que soit sa banque ([#234](https://github.com/dascritch/machincast/issues/234), [§ 5.1](#51-lecture-audio)) ; `ends` et `starts` par défaut. |
| `crossfades.peak_limit` | nombre de −100 à 0 | non | Crête, en dBFS, au-delà de laquelle la dynamique d'un sonore compte comme un pic : le fade-in finit avant le premier pic, et le fade-out commence après le dernier, sans changer de durée (`machincast.shared.fades.put`), parmi les dix secondes qui suivent le silence du début et précèdent celui de la fin (`properties` → `loudness` → `start_peaks`, `end_peaks`) ; le seuil se compte après le gain qu'un plugin de normalisation range dans les propriétés du sonore (`properties` → `applied_gain`, en dB : la crête jouée est la crête mesurée plus ce gain). Un sonore règle le sien, `properties` → `crossfade_peak_limit` ([#823](https://github.com/dascritch/machincast/issues/823), [§ 5.1](#51-lecture-audio)) ; une banque force (les pics sont ignorés) ou interdit (pas de crossfade) le fade-in ou le fade-out de ses sonores ; −10 par défaut. |
| `silences.threshold` | nombre de dB, de -100 compris à 0 exclu | non | Niveau crête sous lequel le début et la fin d'un sonore sont un silence, mesuré par l'audit complet ; -40 par défaut ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](#61-vérification-des-sonores-existants-hors-streams)). Réglable dans les paramètres du service, page « Ajustements de sonores » ([#324](https://github.com/dascritch/machincast/issues/324)), qui relancent alors l'audit complet ([#401](https://github.com/dascritch/machincast/issues/401)) ; changé à la main, l'audit complet est à lancer soi-même. |
| `dead_air.duration` | nombre de secondes, de 1 à 300 compris | non | Durée pendant laquelle un sonore qui joue doit rester sous `dead_air.threshold` pour présenter un blanc ; 10 par défaut ([#122](https://github.com/dascritch/machincast/issues/122), [§ 5.1](#51-lecture-audio)). Réglable dans les paramètres du service, page « Audio ». |
| `dead_air.threshold` | nombre de dB, de -100 compris à 0 exclu | non | Niveau crête d'un blanc ; -90 par défaut. Réglable de même. |
| `dead_air.fallback` | booléen | non | `true` : un blanc fait passer au sonore suivant, ou au secours d'un stream, qui reprend l'antenne au retour de son son ; `false` par défaut : il est seulement noté. Réglable de même. Machin player prend la section à son prochain démarrage. |
| `interface.icon` | chemin | non | Image SVG, PNG ou JPEG, icône des fenêtres, des raccourcis et de la barre des tâches ; l'icône de MachinCast sans elle, ou si l'image manque ; une autre extension est refusée. Réglable dans les préférences, page « Interface » ([#111](https://github.com/dascritch/machincast/issues/111)). |
| `interface.notes` | chemin | non | Le document « Votre installation », que Aide → « Votre installation… » ouvre ; relatif au fichier de configuration ; sans elle, sur le Bureau du compte, sous un nom de la langue de la session ([#451](https://github.com/dascritch/machincast/issues/451)). Réglable dans les préférences, page « Interface ». |
| `interface.team_link` | adresse web | non | L'adresse de l'équipe, `http://` ou `https://`, qu'ouvre Aide → « Lien de l'équipe… » ; une autre forme est refusée ([#451](https://github.com/dascritch/machincast/issues/451)). Réglable dans les préférences, page « Interface ». |
| `interface.clipping` | booléen | non | Le voyant « Saturation » de la colonne Antenne de l'onglet du même nom est affiché ; `true` par défaut, réglable dans les préférences, page « Audio » ([#191](https://github.com/dascritch/machincast/issues/191)). |
| `interface.next_countdown` | entier ou `"always"` | non | Secondes avant le début du prochain sonore où l'onglet Antenne en montre le décompte, de 0 à 60, 10 par défaut ; `"always"` : toujours ; réglable dans les préférences, page « Interface » ([#793](https://github.com/dascritch/machincast/issues/793)). |
| `interface.waveform_cache` | entier | non | Mo que le cache disque des formes d'onde prend au plus, 200 par défaut ; 0 : pas de cache ; il laisse en plus 10 % d'espace libre à son point de montage ([#945](https://github.com/dascritch/machincast/issues/945)). |
| `blank_cards.event_hiding`, `blank_cards.sequence_hiding`, `blank_cards.bank_hiding` | `inherited`, `hidden` ou `shown` | non | « Artiste et titre » d'un nouvel événement, d'une nouvelle séquence, d'une nouvelle banque : hérité de ce que la fiche appelle, masqué par son nom public, ou affiché ; `inherited` par défaut ([#667](https://github.com/dascritch/machincast/issues/667)). Réglable dans les préférences de l'interface, page « Réglages par défaut ». |
| `blank_cards.event_end_of_list` | `replay`, `background_programming`, `fallback` ou `lend_name` | non | « Fin de la liste » d'un nouvel événement ; `replay` par défaut. |
| `blank_cards.bank_mode` | `sequential`, `sequential_ascending`, `random`, `filename_ascending` ou `filename_descending` | non | « Mode » d'une nouvelle banque ; `sequential` par défaut. |
| `blank_cards.bank_silence_detection`, `blank_cards.sound_silence_detection` | booléen | non | « Détection de silence » d'une nouvelle banque, « Toujours jouer sans les silences en début et en fin » d'un nouveau sonore ; `false` par défaut. |
| `blank_cards.bank_minimum_duration`, `blank_cards.bank_maximum_duration` | nombre de secondes, positif ou nul | non | Durées minimale et maximale des sonores d'une nouvelle banque ; 0 : sans limite. 2 et 0 par défaut. |
| `blank_cards.sound_start_crossfade`, `blank_cards.sound_end_crossfade` | nombre de secondes, positif ou nul | non | Crossfades d'un nouveau sonore, stream créé dans l'interface ou fichier trouvé par Machin indexer ; sans la clé, aucun : il vient de la banque ou de `[crossfades]`. |
| `parameters.key` | texte, 32 caractères au moins | non | La clé qui chiffre les secrets de la table `parameters` ([#123](https://github.com/dascritch/machincast/issues/123), [§ 3.1](#parameters)) ; `./install.sh` en écrit une, au hasard, de 64 caractères, quand elle manque. Sans elle, aucun secret ne s'écrit ni ne se lit. |
| `[parameters.<portée>.<nom>]` | section, et sa sous-section `secret` | non | Un paramètre à importer en base, à l'installation (`machincast.installation parameters`) et au démarrage de Machin player et de Machin interface (`machincast.parameters_file`), s'il est absent de la base ou si sa ligne est plus ancienne que le fichier : ses réglages en clair remplacent ceux de la base, ses secrets s'y ajoutent, chiffrés, puis sont retirés du fichier, chacun remplacé par un commentaire daté, et ses lignes sont marquées à jour. Un programme qui ne peut pas écrire le fichier y laisse les secrets, et son journal dit de lancer `./install.sh` ; au démarrage, sans clé, seuls les réglages en clair s'importent. La portée et le nom sont de lettres, de chiffres, de `_` et de `-`. |
| `player.state_socket` | chemin | non | Socket d'état du binaire lecture, lue par l'interface ([§ 5.4](#54-socket-détat)). Par défaut `/run/machincast/lecture.sock` avec le service de diffusion, sinon `$XDG_RUNTIME_DIR/machincast/lecture.sock`. |
| `schedule.daily` | heure, `"HH:MM"` | non | Heure de la tâche quotidienne, que lance le minuteur d'`install.sh --service` : `Machin purge`, puis l'audit complet ; `"10:00"` par défaut, quand quelqu'un est probablement au studio ([#455](https://github.com/dascritch/machincast/issues/455), [§ 10](#10-installation-et-déploiement)). Réglable dans les paramètres du service, page « Tâches », sans droit d'administrateur. |
| `grid.first_day` | texte | non | Premier jour de la semaine, pour tous les binaires ([#762](https://github.com/dascritch/machincast/issues/762), `machincast.shared.week`) : `"system"` par défaut, celui de la locale du poste (`LC_TIME`, lu par `locale -k first_weekday week-1stday`), le lundi pour la locale `C` ou `POSIX` ; `"monday"` ou `"sunday"` l'imposent ; une autre valeur est refusée. Chaque binaire le règle à son démarrage (`cli.launch`) ; l'interface aussi à la validation des paramètres du service, page « Préférences locales » (`week_group.WeekGroup`). Il ordonne les jours du calendrier de l'interface, de la fiche d'un événement, des listes, de l'agenda de l'intranet et de l'API sans période, de la grille du plugin push et du planning du plugin calendrier ; la rotation du plugin des émissions en alternance garde les semaines ISO 8601, du lundi. |
| `grid.day_start` | entier | non | L'heure où commence un jour du calendrier affiché, dans l'interface et la page `/calendar` de l'intranet : `0` (minuit, par défaut), `2`, `4` ou `6` ; une autre valeur est refusée ([#756](https://github.com/dascritch/machincast/issues/756), [#787](https://github.com/dascritch/machincast/issues/787), `week.DAY_STARTS`). Un jour va de cette heure à la même heure le lendemain. Un réglage d'affichage : la grille, la diffusion et l'API n'en dépendent pas ; l'export du plugin calendrier et la grille horaire du plugin push, si ([#817](https://github.com/dascritch/machincast/issues/817)). Chaque binaire le règle à son démarrage (`cli.launch`, `week.configure_day`) ; l'interface aussi à la validation des paramètres du service, page « Préférences locales » (`week_group.WeekGroup`), sous le premier jour de la semaine. |
| `service.language` | texte | non | Langue de Machin player et de Machin webserver, leurs journaux, leurs messages et le nom de leurs flux dans PipeWire ([#855](https://github.com/dascritch/machincast/issues/855), `service_language.relaunch`) : `"system"` par défaut, la langue de la session qui les lance ; `"en"` ou `"fr"` l'imposent, sans changer la locale globale du poste ; une autre valeur est refusée. Le binaire se relance une fois avec `LANGUAGE` avant de charger ses messages (`cli.launch`), et à son prochain démarrage quand elle change. L'interface garde la langue de sa session ; elle règle celle des services à la validation des paramètres du service, page « Préférences locales » (`language_group.LanguageGroup`), et redémarre la diffusion si elle change. |
| `backup.directory` | chemin | non | Répertoire des sauvegardes de `Machin backup-db` et `Machin maintenance-db` ; relatif au fichier de configuration ; le répertoire personnel du compte par défaut ([#347](https://github.com/dascritch/machincast/issues/347)). Réglable dans les paramètres du service, page « Tâches ». |
| `intranet.enabled` | booléen | non | Allume Machin webserver ([#538](https://github.com/dascritch/machincast/issues/538)) ; `false` par défaut : il refuse de démarrer, code 4. Réglable dans les paramètres du service, page « Intranet », comme `port`, `validation`, `first_login` et `second_factor`. |
| `intranet.address`, `intranet.port` | adresse, entier | non | L'écoute : `0.0.0.0`, toutes les adresses IPv4 du poste, et 8443 par défaut. |
| `intranet.validation`, `intranet.session` | entier | non | Les minutes pour valider une connexion au pupitre, de 1 à 1440, 30 par défaut, et les heures que dure une session valide, de 1 à 720, 12 par défaut ([#539](https://github.com/dascritch/machincast/issues/539)). |
| `intranet.first_login` | `desk_code`, `desk` ou `none` | non | La validation de la première connexion d'un navigateur ([#600](https://github.com/dascritch/machincast/issues/600), [§ 13.2](#132-connexion-validée-au-pupitre)) ; `desk_code` par défaut. |
| `intranet.second_factor` | `none`, `totp` ou `desk` | non | Le second facteur de chaque connexion ([#601](https://github.com/dascritch/machincast/issues/601), [§ 13.2](#132-connexion-validée-au-pupitre)) ; `none` par défaut. |
| `intranet.certificate`, `intranet.key` | chemins | non | Un certificat donné et sa clé, en PEM, les deux ou aucun ; sans eux, un auto-signé ([§ 13.1](#131-serveur-https)). |

## 10. Installation et déploiement

- Cible : Ubuntu 26.04 LTS, et uniquement des versions LTS.
- Installation mono-utilisateur : un seul compte Unix utilise MachinCast, celui qui l'installe, et MachinCast se place dans son répertoire personnel ; seule l'installation du service de diffusion le déplace, avec accord, vers `/opt/machincast` ([#381](https://github.com/dascritch/machincast/issues/381)).
- Livraison : archives `.tar.gz` publiées en releases sur le dépôt git (sur le repository <https://github.com/dascritch/machincast>).
- Chaque archive contient un `install.sh` ([#40](https://github.com/dascritch/machincast/issues/40)), à lancer depuis le répertoire de MachinCast (release décompressée ou dépôt git) avec son propre compte, jamais avec sudo : il demande sudo pour les seules étapes qui l'exigent.
	Relançable, il laisse en place chaque étape déjà faite.
	Il ouvre sur la bannière de `Machin banner` : le logo de MachinCast en ASCII, son losange en orange, et à droite le numéro de version ([#517](https://github.com/dascritch/machincast/issues/517)).
	Sans `--verbose` ni `--simulation`, il cache ses lignes techniques (`info` : liens, opérations SQL, fichiers déjà à jour) et ne montre que les étapes, les annonces (`annonce`, ce qu'il faut lire), les avertissements (`avertissement`, texte en jaune) et les échecs (`echec`, jaune vif sur fond rouge sombre, sur la sortie d'erreur).
	Les couleurs (`choisir_couleurs`) ne viennent que sur un terminal, jamais avec `NO_COLOR`, et `FORCE_COLOR` les impose.
	Une question (`interroger`) s'affiche en blanc et en gras dans le terminal, ou dans une fenêtre `kdialog` quand une session graphique est là, kdialog installé, hors d'une connexion ssh (`graphique`).
	`./install.sh --simulation` affiche les commandes sans rien exécuter, avec toutes les informations ; `./install.sh --verbose` les montre aussi en installant ; `./install.sh --dev` installe en plus les outils du poste de développement (paquets `bats`, `shellcheck`, `desktop-file-utils`, `pipewire` et `wireplumber`, extra `[dev]` de pip, [#77](https://github.com/dascritch/machincast/issues/77)).
	Il :
	- vérifie le système : Ubuntu LTS, la cible étant 26.04 ;
	- vérifie l'accès au réseau ([#376](https://github.com/dascritch/machincast/issues/376)) : une seule des adresses `https://dascritch.net/machincast_test_its_connection`, `https://cpu.pm/machincast_test_its_connection` et `https://google.com` qui répond suffit (`curl --head`, ou le `python3` du système sans curl).
		Sans réseau, une première installation (sans `.venv`) s'arrête ; une mise à jour continue, sans apt ni pip, et le dit ;
	- liste les programmes de MachinCast en cours, sous tous les comptes du poste (`machincast.programs`, bibliothèque standard seulement, lancé par le `python3` du système avant le venv, [#254](https://github.com/dascritch/machincast/issues/254)) : Machin player (service de diffusion, d'après son groupe de contrôle ; diffusion d'essai ; simulation), Machin indexer, Machin interface.
		S'il y en a, il demande de les arrêter pendant l'installation (`--stop-programs`, `--leave-programs` répondent d'avance ; sans terminal, ils continuent) : le service par `systemctl stop`, les autres par `SIGTERM`, puis `SIGKILL` après 15 secondes, avec `sudo` pour un autre compte.
		À la fin, même après un échec (`trap … EXIT`), il relance le service, et, pour son compte, la diffusion d'essai dans un terminal et l'interface, détachées, avec leurs arguments et depuis leur répertoire ; l'état des programmes arrêtés passe par un fichier JSON, jamais par une ligne de commande évaluée.
		Il dit ce qui reste à rouvrir à la main ;
	- installe par apt les seules dépendances système (bibliothèques de compilation de PyGObject, GStreamer et ses plugins, PostgreSQL, autocomplétion bash) ;
	- crée un environnement virtuel Python isolé, **sans** `--system-site-packages`, et y installe toutes les dépendances Python par pip (PySide6, PyGObject, psycopg, yoyo-migrations, python-magic, tomlkit).
		Le projet suit ainsi l'évolution des paquets sans dépendre des versions de la distribution hôte ;
	- copie `machincast.exemple.toml` en `machincast.toml` s'il n'existe pas ;
	- inscrit dans la liste des fichiers créés ([#652](https://github.com/dascritch/machincast/issues/652), ci-dessous) les fichiers qu'une version d'avant la liste a créés, s'ils existent : ceux que la configuration désigne (`machincast.installation created-files` : la configuration, les sorties de `Machin player`, dont le CSV de chaque jour, les sauvegardes de la base, le document de l'installation, `vues.ini`, les certificats et clés de l'intranet, donnés ou générés pour le compte), et ceux qu'il installe (unités, règles, fragments, raccourcis, icône) ; il les énumère (`adopter_les_fichiers`) ;
	- reprend sous leurs nouveaux noms ce que Machin intranet, devenu Machin webserver, avait sur un poste installé avant ([#654](https://github.com/dascritch/machincast/issues/654), `renommer_machin_intranet`) : il arrête et retire `machincast-intranet.service`, renomme le compte et le groupe `machincast-intranet` en `machincast-webserver` (`usermod --login`, `groupmod --new-name`), les rôles PostgreSQL `machincast_intranet` et `machincast-intranet` en `machincast_webserver` et `machincast-webserver` (`ALTER ROLE … RENAME TO`, qui garde leurs droits et appartenances), et déplace `/var/lib/machincast-intranet`, avec le certificat généré, en `/var/lib/machincast-webserver`, et `~/.local/state/machincast/intranet` en `…/webserver` ; dans la liste des fichiers créés ([#652](https://github.com/dascritch/machincast/issues/652)), l'ancienne unité, adoptée comme les autres fichiers installés, sort avec son fichier, et les certificats y passent à leur nouveau chemin ; seul ce qui porte encore l'ancien nom change, et l'ancien journal `Machin_intranet.log` reste ;
	- crée, en tant qu'utilisateur `postgres`, le rôle PostgreSQL du compte courant, **sans aucun droit particulier** (ni `CREATEDB`, ni `CREATEROLE`), les bases de production et de test dont ce compte devient propriétaire, et les quatre rôles de groupe ; le compte applique ensuite le schéma, ce que la propriété des bases lui permet ;
	- quand il vient de créer la base de production, propose, avant le schéma, d'y réimporter une sauvegarde d'une installation précédente ([#347](https://github.com/dascritch/machincast/issues/347), `reimporter_une_sauvegarde`) : « Vous semblez faire une installation neuve de MachinCast. L'aviez-vous déjà fait tourner sur ce poste ou sur un autre ? Faut-il récupérer sa base de données ? ».
		Par kdialog quand une session graphique est là (`DISPLAY` ou `WAYLAND_DISPLAY`, et kdialog installé) : « Oui, importer une sauvegarde » ouvre `kdialog --getopenfilename` sur le répertoire personnel, filtre `*.sql` ; « Non, on repart de zéro » passe.
		Sinon, comme par ssh, dans le terminal : `[o/N]`, puis le chemin, lu par `read -e`, `~` compris ; sans terminal, rien n'est demandé, et il dit que `--restore FICHIER` en réimporte une.
		Il la réimporte par `Machin_restore-db` du venv ; refusée, la question revient.
		`--restore FICHIER` la réimporte sans rien demander, et une sauvegarde refusée arrête install.sh avant le schéma ; `--no-restore` ne propose rien.
		Une base qui existait déjà n'est jamais concernée ;
	- autorise le compte courant à endosser les quatre rôles de MachinCast, en tant qu'utilisateur `postgres` ; un autre compte s'ajoute plus tard de la même façon (voir `INSTALL.md`, [#71](https://github.com/dascritch/machincast/issues/71)) ;
	- importe dans la base de production les paramètres de `machincast.toml`, sections `[parameters.<portée>.<nom>]`, plus récents que leur ligne en base, au rôle de l'interface, puis retire du fichier chacun de leurs secrets, chiffré en base, remplacé par un commentaire daté ; sans clé `parameters.key`, il en écrit d'abord une, au hasard (`machincast.installation parameters`, `importer_parametres`, [#123](https://github.com/dascritch/machincast/issues/123)) : c'est ainsi qu'un déploiement par Ansible pose ses secrets ;
	- ajoute le compte courant au groupe `systemd-journal`, pour suivre les logs du service avec `Machin logs` ;
	- installe en place : `/opt/machincast` est un lien vers le répertoire de MachinCast, `Machin` est relié depuis `/usr/local/bin`, l'autocomplétion depuis `/usr/share/bash-completion/completions` ;
	- vérifie que GStreamer sait décoder chacun des formats de la spec et créer la sortie audio configurée, sans jouer de son, et nomme sinon le paquet manquant (`python -m machincast.installation check`) ; il avertit, sans échouer, si GStreamer ou un de ses greffons est plus ancien que la version vérifiée, 1.28, celle d'Ubuntu 26.04 (`installation.CHECKED_VERSION`, [#284](https://github.com/dascritch/machincast/issues/284)), en nommant le paquet à mettre à jour ;
	- installe le raccourci de l'interface ([#62](https://github.com/dascritch/machincast/issues/62)), rédigé par `machincast.installation shortcut` (`machincast.shortcut`, avec l'icône de `interface.icon` quand elle existe, [#111](https://github.com/dascritch/machincast/issues/111) ; Desktop Entry Specification 1.5, validé par `desktop-file-validate`) : `bin/Machin interface`, lancé depuis le répertoire de MachinCast (clé `Path`), avec l'icône de MachinCast, `src/machincast/interface/machincast.png` : le logo des équipes techniques de la radio qui commissionne le logiciel, un panneau de chantier orange en losange avec un casque audio, PNG carré de 512 pixels aux coins transparents, lisible de 16 à 256 pixels ([#213](https://github.com/dascritch/machincast/issues/213)).
		Il va dans le menu des applications du compte (`$XDG_DATA_HOME/applications`, par défaut `~/.local/share/applications`), sans sudo.
		Il va aussi sur le bureau du compte (`xdg-user-dir DESKTOP`), exécutable, pour que Plasma le lance sans avertissement, si l'administrateur répond oui à la question posée à la première installation, ou avec `--desktop` ; `--no-desktop` ne le dépose pas, et sans terminal la question n'est pas posée.
		Un raccourci déjà sur le bureau est mis à jour à chaque relance.
		Il dépose aussi le document « Votre installation » (`python -m machincast.notes create`, [#451](https://github.com/dascritch/machincast/issues/451)), à l'emplacement de `interface.notes` ou sur le Bureau, depuis son modèle, s'il n'existe pas ; un échec n'arrête pas l'installation, il dit que l'interface le créera.
		L'application Qt porte la même icône, et se réclame du raccourci `machincast` (`setDesktopFileName`), pour que la barre des tâches retrouve son nom et son icône sous Wayland.
- Fichiers créés par MachinCast ([#652](https://github.com/dascritch/machincast/issues/652), `machincast.created_files`) : la liste `fichiers-machincast.txt`, à côté du fichier de configuration, un chemin absolu par ligne, triés, sans doublon.
	Ce sont les seuls fichiers que MachinCast modifie, remplace ou efface, et ceux à sauvegarder pour une reprise d'activité : la configuration et les réglages (`machincast.toml`, `vues.ini`, unités, règles et fragments installés par `install.sh`, raccourcis et icône, réglages des cartes son toujours éveillées), et les données (sorties de `Machin player`, sorties de `Machin player --simulation`, rapports de l'audit complet, exports de l'interface, sauvegardes de la base, document de l'installation, certificats et clés de l'intranet, donnés par `intranet.certificate` et `intranet.key` ou générés par `Machin webserver`).
	N'y sont pas les logs, les fichiers d'exécution (sockets, PID, rapports de plantage, fichiers temporaires, sorties de l'onglet Simulation), le venv et le dépôt.
	Avant de modifier, remplacer ou effacer un de ces fichiers, MachinCast vérifie la liste (`created_files.check`) : un fichier qui existe hors de la liste est refusé, jamais touché (`NotCreatedByMachinCast`, une `PermissionError`), avec le message `<fichier> : pas créé par MachinCast, il n'est pas dans <liste> : MachinCast n'y touche pas` ; une sortie refusée est l'alerte `sortie inaccessible`, un export refusé le dit dans la barre d'état.
	Un fichier qui n'existe pas encore se crée, puis s'inscrit (`record`) ; effacé par MachinCast, il quitte la liste (`forget`).
	La configuration chargée est toujours permise, et s'inscrit à sa première écriture.
	Des réglages des vues hors de la liste ne sont pas touchés : les vues se règlent le temps de la session dans un fichier d'exécution, `machincast-<uid>/machincast/vues.ini` du répertoire temporaire, et le log le dit une fois.
	Chaque binaire tient la liste de sa configuration (`created_files.use`, dans `machincast.cli.launch`) ; `install.sh` l'écrit par le `python3` du système (`python3 -m machincast.created_files --list LISTE add|forget|adopt|check FICHIER…`), avant d'installer ou de retirer un fichier (`verifier_le_fichier`, `inscrire`, `desinscrire`) : un fichier qui existe hors de la liste arrête `install.sh`.
	Avec le service, la liste est au compte de MachinCast et au groupe `machincast`, mode `0660` (`machincast.installation tmpfiles`), que le service écrit aussi ; elle se réécrit en place, sous un verrou (`flock`), et garde ainsi son groupe et son mode.
	Le serveur intranet, sous son compte hors du groupe, ne fait que la lire (ACL `u:machincast-webserver:r--`) : `install.sh --service` y inscrit d'avance le certificat et la clé qu'il génère dans son répertoire d'état, `/var/lib/machincast-webserver` (`CERTIFICATS_INTRANET`), et `record` ne rouvre pas en écriture une liste qui a déjà tous ses fichiers.
- Service de diffusion ([#22](https://github.com/dascritch/machincast/issues/22)), **facultatif**, pour un ordinateur dédié à l'antenne seulement : `./install.sh --service` l'installe, `--remove-service` le retire ; sans lui, `Machin player` se lance à la main, pour essayer l'outil avant de l'installer définitivement.
	Tant que le service n'est pas installé, l'interface d'administration le signale dans sa barre d'état, et lance `Machin player` dans une fenêtre de terminal ([#25](https://github.com/dascritch/machincast/issues/25), [§ 8.11](#811-menu)).
	- Antenne ([#339](https://github.com/dascritch/machincast/issues/339)) : avant tout, `machincast.installation on-air` refuse (code 1, `antenne sur la sortie factice : le service de diffusion ne jouerait aucun son ; choisir une autre carte son dans Machin interface, Fichier → Paramètres du service…, page Audio, puis relancer ./install.sh --service`) une antenne sur la sortie factice, `audio.output` ou l'entrée « Sortie factice » (`Audio.dummy_on_air`), et une antenne sur la sortie PulseAudio, que le service n'a pas (`antenne sur la sortie PulseAudio : le service de diffusion joue par son propre PipeWire ; …`, [#381](https://github.com/dascritch/machincast/issues/381)) : install.sh s'arrête alors sans rien installer du service.
		Une antenne à renseigner n'est qu'un avertissement : le service refusera de démarrer sans elle.
	- Compte du service ([#381](https://github.com/dascritch/machincast/issues/381)) : `machincast`, compte système et groupe du même nom (`installation.SERVICE_ACCOUNT`), sans mot de passe ni shell, répertoire `/var/lib/machincast` ; le compte de MachinCast rejoint le groupe, effectif à sa prochaine connexion.
		Rôle PostgreSQL `machincast`, `LOGIN`, qui n'endosse que `machincast_player`, sans en hériter les droits (`WITH INHERIT FALSE, SET TRUE`).
	- Compte du serveur intranet ([#549](https://github.com/dascritch/machincast/issues/549)) : `machincast-webserver`, compte système et groupe du même nom (`installation.INTRANET_ACCOUNT`), sans mot de passe ni shell ni répertoire, **hors du groupe `machincast`** : il ne lit ni les sonores, ni le PipeWire du service, ni ses logs.
		Rôle PostgreSQL `machincast-webserver`, `LOGIN`, qui n'endosse que `machincast_webserver`, sans en hériter les droits ; `--remove-service` retire le rôle et le compte.
		Le service ne lit jamais un répertoire personnel, dont les droits ne changent jamais : avant tout, install.sh dit que le poste devient dédié à l'antenne, la carte de l'antenne réservée, et demande de l'accepter (`--dedicated` sans question) ; MachinCast dans un répertoire personnel se déplace, avec accord, vers `/opt/machincast`, un lien prenant sa place, puis install.sh reprend depuis là et refait l'environnement virtuel.
		Le répertoire d'accueil des sonores, `/home/machincast` (`machincast.access.WELCOME`), est au compte de MachinCast et au groupe `machincast`, mode `2750`.
		Les répertoires de banque et fichiers ajoutés de la base dans un répertoire personnel, que le service ne lit pas (`installation personal-sounds`, `machincast.personal` ; ceux qu'il lit déjà restent en place), s'y déplacent (`move-personal-sounds`), la base suivant en une transaction, ou se retirent de la base (`forget-personal-sounds`), ou restent, sans passer à l'antenne, au choix de l'administrateur ; le déplacement est la seule exception à [#96](https://github.com/dascritch/machincast/issues/96), justifiée dans le code par `sonore déplacé avec accord :` (`protection.CONSENT_MARK`).
	- Répertoires (`/etc/tmpfiles.d/machincast.conf`, `machincast.installation tmpfiles`) : la liste des fichiers créés, au compte de MachinCast et au groupe `machincast`, mode `0660` ([#652](https://github.com/dascritch/machincast/issues/652)) ; `/run/machincast`, `/var/log/machincast` et `/var/log/machincast/crash-dump`, au compte et au groupe `machincast`, mode `2770`, recréés à chaque démarrage ; le journal du serveur intranet, `Machin_webserver.log`, et le droit de son compte de traverser `/var/log/machincast` ([#578](https://github.com/dascritch/machincast/issues/578)).
		Rotation des logs (`/etc/logrotate.d/machincast`, `logrotate`) : chaque semaine, 8 gardées, compressées, par copie puis troncature, qui laisse valables les fichiers ouverts par les binaires.
	- PipeWire du service : unités `machincast-pipewire.service` (`/usr/bin/pipewire`) et `machincast-wireplumber.service` (`/usr/bin/wireplumber`, lié au premier par `BindsTo`), rédigées par `pipewire-unit` et `wireplumber-unit`, sous `machincast`, groupe supplémentaire `audio` (les cartes son hors session), `UMask=0007`, `HOME=/var/lib/machincast` (`StateDirectory`), `XDG_RUNTIME_DIR` et `PIPEWIRE_RUNTIME_DIR` à `/run/machincast` : la socket `pipewire-0` y est au groupe.
		WirePlumber ne lit que `/etc/machincast/wireplumber` et `/usr/share/wireplumber` (`WIREPLUMBER_CONFIG_DIR`) : son fragment `50-machincast.conf` (`wireplumber-service`) écarte Bluetooth et les caméras.
		Le fragment `/etc/wireplumber/wireplumber.conf.d/50-machincast.conf` (`wireplumber-desktop`) désactive dans les sessions du poste le nœud de l'antenne (`node.name` = `audio.device`, sortie PipeWire), et ceux des entrées audio (`audio.inputs`, [#622](https://github.com/dascritch/machincast/issues/622)) : deux PipeWire n'ouvrent pas la même carte en même temps. install.sh relance le WirePlumber de la session quand il change ; un changement de carte d'antenne demande de relancer `./install.sh --service` ; un changement d'entrées, non : les paramètres du service le réécrivent aussitôt (`machincast.input_reservation`).
	- Unité `/etc/systemd/system/machincast.service`, rédigée par `machincast.installation unit` : `bin/Machin player` sous le compte `machincast`, avec le même environnement que son PipeWire, qu'elle requiert et suit (`Requires`, `After`) ; `Restart=on-failure` après 5 secondes, sauf après le code 2, une configuration ou un appel invalide, que relancer ne corrige pas (`RestartPreventExitStatus=2`, [#376](https://github.com/dascritch/machincast/issues/376)) : le service passe alors en échec ; arrêt par `SIGTERM`, qui termine proprement le passage en cours, 15 secondes au plus ; messages dans journald, sous l'identifiant `machincast`, et dans `/var/log/machincast` ; après le réseau, PostgreSQL et le son ; activée pour `multi-user.target`, comme le PipeWire du service.
	- Priorités ([#514](https://github.com/dascritch/machincast/issues/514), `machincast.installation.ON_AIR_PRIORITY`, `BACKGROUND_PRIORITY`) : `machincast.service` et `machincast-pipewire.service` ont `Nice=-10`, `IOSchedulingClass=best-effort`, `IOSchedulingPriority=0`, `CPUWeight=1000` et `IOWeight=1000` ; `machincast-indexing.service` et `machincast-tasks.service`, `Nice=10`, `IOSchedulingClass=idle`, `CPUWeight=20` et `IOWeight=20`.
		La gentillesse départage les processus d'une même unité, les poids les unités entre elles ; aucun ordonnancement temps réel.
		Hors de systemd, `Machin indexer` lancé en commande s'efface lui-même (`machincast.priority.to_background`) : gentillesse portée à 10 au moins, jamais baissée, et classe d'entrées-sorties `idle` (`ioprio_set`), avant tout fil ; ainsi les analyses que lance `Machin player` n'héritent pas de sa priorité.
	- Tâches ([#268](https://github.com/dascritch/machincast/issues/268), [#455](https://github.com/dascritch/machincast/issues/455)), sous le compte de MachinCast et son groupe, propriétaire de la base, après PostgreSQL, sauf avec `--no-timers` :
		l'indexation rapide, unité `machincast-indexing.service` (`machincast.installation indexing-unit`), `Type=oneshot`, `bin/Machin indexer`, identifiant `machincast-indexing`, et son minuteur `machincast-indexing.timer` (`indexing-timer`), `OnCalendar=hourly`, `Persistent=true` ;
		les tâches régulières, unité `machincast-tasks.service` (`tasks-unit`), `Type=oneshot`, `StateDirectory=machincast-tasks`, `bin/Machin tasks`, identifiant `machincast-tasks`, et son minuteur `machincast-tasks.timer` (`tasks-timer`), `OnCalendar=*:0/15` ; ce que fait chaque passage est dans le wrapper ([§ 7](#7-wrapper-machin)) : aujourd'hui la tâche quotidienne, la purge puis l'audit complet, à l'heure de `schedule.daily`, qui remplace la purge de midi.
		`machincast.schedule` dit la tâche due quand l'heure de `schedule.daily` de sa dernière occurrence passée n'a pas été servie, et la réserve en notant son passage dans le répertoire d'état, avant la tâche : une tâche en échec ne se relance pas tous les quarts d'heure ; une tâche manquée, poste éteint, passe au quart d'heure qui suit son démarrage ; l'heure changée, sans droit d'administrateur, vaut dès le jour même.
		Le code 3 de l'indexeur, une indexation du même mode déjà en cours, n'est pas un échec (`SuccessExitStatus=3` pour l'indexation rapide, `Machin tasks` pour l'audit complet) ; les unités n'ont pas de section `Install`, leurs minuteurs sont activés pour `timers.target`.
		Ils remplacent le minuteur de la purge à midi, `machincast-purge.timer`, qu'`install.sh` retire avec son unité, à la mise à jour comme au retrait.
		Sans `--service`, une mise à jour ne vérifie les minuteurs que s'ils sont installés : le choix de `--no-timers` tient.
		La surveillance des répertoires des banques par des unités `.path` est écartée : inotify ne suit ni les sous-répertoires, ni les disques réseau, et leur liste changerait à chaque banque.
		`--remove-service` désactive les minuteurs et retire leurs fichiers ; il retire aussi le PipeWire du service, ses configurations, le rôle et le compte `machincast` ; les logs restent, et `/home/machincast` aussi.
		Il ne retire un répertoire que par `retirer_repertoires` ([#430](https://github.com/dascritch/machincast/issues/430)), qui garde le répertoire d'accueil des sonores, même vide, et tout répertoire qui contient un fichier sonore, quelle que soit la casse de son extension, et le dit.
	- Règle `/etc/polkit-1/rules.d/50-machincast.rules`, rédigée par `machincast.installation rule` : sur `machincast.service` seulement, les verbes `start`, `stop` et `restart` de `org.freedesktop.systemd1.manage-units`, pour le seul compte de MachinCast, avec l'authentification d'un administrateur (mot de passe, ou empreinte si PAM la propose) ; elle ne décide de rien d'autre.
		Un compte administrateur, des groupes `sudo` ou `admin` (`installation.ADMINISTRATOR_GROUPS`), s'authentifie avec son propre mot de passe, que polkit garde quelques minutes (`AUTH_SELF_KEEP`) ; un autre compte, avec celui d'un administrateur (`AUTH_ADMIN`), au choix de l'agent quand il y en a plusieurs ([#558](https://github.com/dascritch/machincast/issues/558)).
		Jamais de `sudo` pour piloter la diffusion.
		La même règle protège le poste d'antenne ([#448](https://github.com/dascritch/machincast/issues/448), `installation.POWER_ACTIONS`) : les actions `power-off`, `reboot`, `halt`, `suspend` et `hibernate` de `org.freedesktop.login1`, et leurs variantes `-multiple-sessions` et `-ignore-inhibit`, demandent l'authentification d'un administrateur à tout compte, la sienne pour un administrateur (`AUTH_SELF_KEEP`, sinon `AUTH_ADMIN`), écran de connexion compris, quand Ubuntu les permet à toute session active (`allow_active` à `yes`).
		Elle est écrite en ES5, comme Duktape, le moteur de polkitd ; ses scénarios l'exécutent par `dukpy` ([#470](https://github.com/dascritch/machincast/issues/470)).
	- Protection du poste ([#448](https://github.com/dascritch/machincast/issues/448)) : le fragment `/etc/systemd/logind.conf.d/50-machincast.conf`, rédigé par `machincast.installation logind`, ignore les touches d'alimentation, de redémarrage, de veille et d'hibernation, leur appui long, et le capot (`installation.LOGIND_KEYS`), que logind traiterait sans polkit ; install.sh le relit par `systemctl reload systemd-logind`, sans fermer les sessions.
		Dans une session, le bureau garde la main sur la touche, et passe par logind, donc par la règle ; un appui long sur le bouton d'alimentation, que le matériel traite seul, éteint toujours.
		Le fragment `/etc/systemd/system.conf.d/50-machincast.conf`, rédigé par `machincast.installation system-conf`, annule la rafale de Ctrl+Alt+Suppr en console (`CtrlAltDelBurstAction=none`), relu par `systemctl daemon-reexec` ; install.sh masque `ctrl-alt-del.target`, s'il ne l'est pas.
		`--remove-service` retire les deux fragments, démasque `ctrl-alt-del.target` s'il est masqué, et relit logind et systemd : la politique d'Ubuntu revient.
	- Cartes son toujours éveillées ([#499](https://github.com/dascritch/machincast/issues/499), `machincast.power_save`) : `/etc/modprobe.d/machincast.conf` (`options snd_hda_intel power_save=0`, `machincast.installation power-save`) ôte l'économie d'énergie des cartes son intégrées, et `/etc/udev/rules.d/50-machincast-usb.rules` (`usb-power`) laisse éveillés les périphériques USB, cartes son USB comprises (`power/control` à `on`).
		install.sh les installe avec le service (`garder_les_cartes_eveillees`), les tient à jour, puis lance `python -m machincast.power_save wake`, qui les applique aussitôt : 0 dans `/sys/module/snd_hda_intel/parameters/power_save` si le module est chargé, puis `udevadm control --reload` et `udevadm trigger --subsystem-match=usb --action=change`.
		`--remove-service` les retire et relit udev : l'économie d'énergie revient au prochain redémarrage.
		Sans service, `python -m machincast.power_save enable` les installe et les applique, `disable` les retire ; `--root` désigne une autre racine, celle des scénarios.

## 11. Développements ultérieurs

| Sujet | Contenu | Raison du report |
| --- | --- | --- |
| Anomalie multi-banques | Signaler comme anomalie non bloquante un sonore présent dans plusieurs banques. | Non bloquant. |
| Traitement du son au départ antenne | Après le mélange : normalisation, compression, limitation ([#647](https://github.com/dascritch/machincast/issues/647)). Le niveau de chaque fichier est déjà normalisé par le plugin `loudness_normalization` ([#43](https://github.com/dascritch/machincast/issues/43)). | Un compresseur de dynamique matériel est déjà branché avant les départs antenne. |
| Déclarations SACEM | ISRC, label, compositeur sur les sonores. | En attente de l'équipe juridique : la radio relève d'une catégorie spécifique avec un accord propre avec la SACEM. |
| Quotas | Propriétés « francophone » et « nouveauté », attribuables au niveau du sonore ou de la banque. La « nouveauté » aura une durée maximale par sonore, comptée à partir de son indexation. | La radio a des accords spécifiques sur les quotas. |
| Séquences imbriquées | Une séquence qui en contient une autre, avec un refus des appels cycliques. | Écarté avec les séquences ([#99](https://github.com/dascritch/machincast/issues/99)) : une séquence ne contient que des sonores et des banques. |

## 12. Points à confirmer

Aucun point en attente.

### Points tranchés

- **Durée diffusée** : une ligne d'airplay par passage, `started_at` et `ended_at`, qui porte à sa fin la durée effectivement diffusée ([#48](https://github.com/dascritch/machincast/issues/48), [#674](https://github.com/dascritch/machincast/issues/674), voir [§ 3.1](#airplay)).
- **Affichage public masqué** : nom public de l'événement, sinon texte public par défaut de la configuration ([#49](https://github.com/dascritch/machincast/issues/49), voir [§ 4.8](#48-métadonnées-publiques-et-masquage)).
- **Droits sur les feeds** : modifiables par l'interface seule ; le binaire lecture les lit, l'indexeur n'y accède pas ([#50](https://github.com/dascritch/machincast/issues/50), voir [§ 3.2](#32-rôles-et-droits)).
- **Banque « ne pas répéter »** : un élément qui rappellerait une banque marquée « ne pas répéter » juste après elle est sauté, même d'un événement à l'autre ; s'il ne reste rien d'autre de jouable, l'événement se termine et l'événement inférieur prend le relais ([#63](https://github.com/dascritch/machincast/issues/63), voir [§ 4.4](#44-choix-dun-sonore-dans-une-banque)).
- **État d'un sonore** : le booléen `active` devient un état `active`, `disabled`, `expired`, `corrupt` ou `missing` ; seul l'indexeur rétablit automatiquement un sonore, quand il l'avait lui-même déclaré `corrupt` ([#66](https://github.com/dascritch/machincast/issues/66), voir [§ 3.1](#sounds)), ou `missing` ([#563](https://github.com/dascritch/machincast/issues/563)).
- **Durées d'une banque** : l'indexation, rapide ou complète, retire d'une banque les sonores de durée connue qui sortent de ses durées, même ajoutés à la main, et n'y rattache pas un sonore connu hors de ses durées ([#195](https://github.com/dascritch/machincast/issues/195), voir [§ 6.2](#62-indexation-des-répertoires-de-banques)).
- **Indexation rapide** : par défaut, l'indexeur ne décode que les nouveaux fichiers, à l'état `preview`, et ceux dont la date ou la taille a changé ([#10](https://github.com/dascritch/machincast/issues/10)), et repère les fichiers disparus ; l'audit complet (`--full-audit`) décode ce qui n'a pas encore été audité à ce seuil de silence, ou a changé depuis, et `--force` tout ([#69](https://github.com/dascritch/machincast/issues/69), [#206](https://github.com/dascritch/machincast/issues/206), voir [§ 6.0](#60-modes-dindexation)).
- **Détection de silence** : mesurée par l'audit complet seulement, au seuil `silences.threshold` (-40 dB par défaut) ; la fin détectée se compte depuis la fin du fichier ; appliquée à un sonore qui l'active ou fourni par une banque qui l'active, jamais par défaut ; un sonore sans silence détecté est joué en entier ([#146](https://github.com/dascritch/machincast/issues/146), voir [§ 5.1](#51-lecture-audio) et [§ 6.1](#61-vérification-des-sonores-existants-hors-streams)).
- **Environnement virtuel** : isolé des paquets système, toutes les dépendances Python passent par pip ([#51](https://github.com/dascritch/machincast/issues/51), voir [§ 10](#10-installation-et-déploiement)).

## 13. Intranet et API

MachinCast fonctionne hors ligne ; un serveur intranet et son API s'ouvrent à la demande ([#524](https://github.com/dascritch/machincast/issues/524)), découpé en tickets enfants.

### 13.1 Serveur HTTPS

`Machin_webserver` ([#538](https://github.com/dascritch/machincast/issues/538), `machincast.webserver`) sert une application ASGI, sans framework (`machincast.webserver.app`), par Hypercorn, dépendance d'exécution.

- **Éteint par défaut**, pour d'évidentes raisons de sécurité : tant que `intranet.enabled` n'est pas vrai, il refuse de démarrer, code 4 (`DISABLED_CODE`), qui n'est pas celui d'une configuration invalide, 2.
- **HTTPS seulement**, même joint par une simple adresse IP de sous-réseau : Hypercorn n'a aucune adresse en clair, et une connexion en clair n'obtient aucune réponse HTTP.
	Chaque réponse porte `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` (pas `no-referrer`, sous lequel le navigateur envoie « Origin: null » même vers l'intranet lui-même, [#571](https://github.com/dascritch/machincast/issues/571)), une `Content-Security-Policy` qui n'accepte que l'intranet lui-même, et `Cache-Control: no-store` ; aucun en-tête `Server`.
	Un autre chemin donne 404, une autre méthode que GET et HEAD 405.
- **Certificat** (`machincast.webserver.certificate`) : un certificat donné, `intranet.certificate` et `intranet.key`, n'est jamais touché.
	Sans lui, Machin webserver en génère un auto-signé, par la commande `openssl` du système : clé EC P-256, lisible du seul compte, valable 825 jours, certificat de serveur (`CA:FALSE`, `serverAuth`), au nom du poste, de son nom de domaine interne s'il en a un, de `localhost`, et de chacune de ses adresses IP (`machincast.webserver.network`, par `ip -json address`, ou devinées sans iproute2).
	Il le refait quand il ne couvre plus une adresse du poste, après un changement d'adresse en DHCP, ou à moins de 30 jours de son expiration.
	Il le garde dans son répertoire d'état : `STATE_DIRECTORY` sous systemd, `/var/lib/machincast-webserver`, ou `~/.local/state/machincast/webserver`.
	Son journal donne, au démarrage, l'adresse à donner et l'empreinte SHA-256 du certificat, à comparer à celle qu'affiche le navigateur à la première connexion.
- **Adresse à donner** (`network.to_give`) : celle d'écoute ; sur toutes les adresses, `0.0.0.0`, le nom de domaine interne du poste, s'il en a un, puis chacune de ses adresses IP, `https://10.0.0.12:8443/` par exemple.
- **Service** : `install.sh --service` installe et active l'unité `machincast-webserver.service` (`installation.intranet_unit`), sous son propre compte, `machincast-webserver`, hors du groupe du service de diffusion, qui n'endosse que le rôle `machincast_webserver` ([#549](https://github.com/dascritch/machincast/issues/549)) ; elle démarre avec le poste et s'arrête aussitôt tant que l'intranet est éteint, sans que systemd la relance (`SuccessExitStatus` et `RestartPreventExitStatus` 4).
	La règle polkit permet au compte de MachinCast de la démarrer, l'arrêter et la redémarrer, avec le mot de passe d'un administrateur, comme le service de diffusion ; `install.sh --remove-service` la retire.
- **Paramètres du service** ([#603](https://github.com/dascritch/machincast/issues/603)) : `install.sh --service` installe aussi la politique polkit de l'action `org.machincast.service-settings`, `/usr/share/polkit-1/actions/org.machincast.service-settings.policy` (`machincast.installation policy`), le seul répertoire où polkit lit les actions, sans toucher aux droits de l'arborescence : `auth_admin_keep` pour toute session ; la règle la donne au compte de MachinCast comme ses services, `auth_self_keep` pour un administrateur.
- **Révéler un secret** ([#797](https://github.com/dascritch/machincast/issues/797)) : la même politique déclare l'action `org.machincast.reveal-secret`, `auth_self` pour toute session, à chaque fois : l'œil du mot de passe d'une destination de stream, dans sa fiche (plugin `streaming`), la vérifie par `pkcheck` (`machincast.interface.administrator`), après une fenêtre qui explique que c'est le mot de passe de la session, pas celui du stream ; sans le service installé, le mot de passe se révèle sans rien demander.
	`install.sh --remove-service` la retire.
	Exposée au réseau, l'unité est durcie (`installation.INTRANET_HARDENING`) : tout le système en lecture seule (`ProtectSystem=strict`), le dépôt et `machincast.toml` compris, sauf son répertoire d'état ; aucun répertoire personnel (`ProtectHome`) ; dans `/proc`, seuls ses processus (`ProtectProc=invisible`, `ProcSubset=pid`, [#556](https://github.com/dascritch/machincast/issues/556)) ; aucune capacité ; seules les sockets Unix, IP et netlink (`ip address`, pour les adresses du poste) ; les appels système d'un service (`SystemCallFilter=@system-service`), sans les appels privilégiés ni le réglage des ressources, sauf `capset`, que `ip` appelle pour lâcher ses capacités ([#556](https://github.com/dascritch/machincast/issues/556)), sans mémoire à la fois écrite et exécutée.
	Ses messages vont dans le journal du système, `journalctl -u machincast-webserver`, et dans `/var/log/machincast/Machin_webserver.log` ([#578](https://github.com/dascritch/machincast/issues/578), `installation.INTRANET_LOG`), pour un analyseur de journal.
	tmpfiles.d le prépare, au compte `machincast-webserver` et au groupe `machincast`, en `0660`, et ne donne au compte que de traverser `/var/log/machincast` (ACL `u:machincast-webserver:--x`), sans le lister ni lire les autres journaux ; l'unité n'ouvre en écriture que ce fichier (`ReadWritePaths=-…`, et démarre sans lui) ; logrotate le fait tourner avec les autres.
	Un fichier de log déjà là, qui s'écrit, sert même dans un répertoire que l'exécutable ne peut pas écrire (`log._writable`).
- **Journal des connexions** (`machincast.webserver.portal`, [#578](https://github.com/dascritch/machincast/issues/578)) : chaque connexion, acceptée ou refusée, et chaque code de validation laissent une ligne, l'adresse du client entre crochets en tête du message, puis le nom saisi, jamais le mot de passe ni le code ; un refus en `WARNING`, le reste en `INFO`.
	`2026-11-21T18:52:01+01:00 WARNING [10.0.0.31] connexion à l'intranet refusée, compte « regie » : nom inconnu, compte désactivé ou mot de passe faux`.
	L'adresse vient avant tout ce que saisit le client, et chaque traduction la garde en tête : un analyseur la trouve à la même place dans toutes les langues.
	Le nom saisi est coupé à 64 caractères, et ses caractères de contrôle, sauts de ligne compris, remplacés par `�` (`portal.shown`) : il ne peut pas contrefaire une ligne.
	Elle lit l'état de Machin player sur la socket qu'il lui réserve ([§ 5.4](#54-socket-détat)) ; sans le service, Machin webserver lit celle de son Machin player, à côté de sa socket d'état.
	Sans le service, `Machin webserver` se lance à la main, ou par la page « Intranet » ci-dessous ([#544](https://github.com/dascritch/machincast/issues/544)).
- **PID** (`machincast.webserver.process`) : tant qu'il sert, Machin webserver note son PID dans son répertoire d'état, `machincast-webserver.pid`, et l'efface en s'arrêtant.
	Un PID resté d'un arrêt brutal, ou repris par un programme qui n'est pas Machin webserver, ne compte pas ([#550](https://github.com/dascritch/machincast/issues/550)) : seul compte un processus du même compte, dont un argument est l'exécutable `Machin_webserver`, ou `-m machincast.webserver`, élément par élément de `/proc/<pid>/cmdline` et jamais par sous-chaîne, et qui a démarré avant l'écriture du fichier (`starttime` de `/proc/<pid>/stat`, à 2 secondes près).
- **`--keep-open`** : un arrêt sur une erreur garde le terminal ouvert sur sa raison, jusqu'à sa fermeture ; pour la fenêtre qu'ouvre l'interface.
- **Paramètres du service**, page « Intranet » (`preferences.ui`, `PreferencesWindow._show_intranet`) : « Allumer le serveur intranet, en HTTPS seulement », le port et le délai de validation, grisés serveur éteint, et les adresses à donner aux autres postes, pour l'intranet et son API : une liste à puces, chacune en lien, qui s'ouvre dans le navigateur (`preferences.address_list`, [#604](https://github.com/dascritch/machincast/issues/604)).
	« OK » écrit `enabled`, `port` et `validation` (`preferences._write_intranet` ; une section absente ne reçoit pas les valeurs par défaut) ; l'adresse d'écoute et le certificat restent ceux du fichier.
	Un réglage changé redémarre l'unité, ou l'arrête, l'intranet éteint (`machincast.interface.intranet_switch`) ; la barre d'état et une alerte (`dialogs.warn_intranet`) disent la réponse de systemctl s'il refuse, avec ce que devient le réglage enregistré : le serveur démarrera, ou non, avec le poste ([#558](https://github.com/dascritch/machincast/issues/558)).
	L'authentification se demande comme pour le service de diffusion ([§ 8.11](#811-menu)) : systemctl dans sa propre session, sinon dans une fenêtre de terminal, sinon une alerte donne la commande `sudo systemctl …` à lancer.
	Sous la case, la page dit l'état réel du serveur, « Serveur intranet : en marche. » ou « arrêté. » (`intranet_switch.running` : l'unité avec le service, le PID noté sans lui), quel que soit le réglage.
	systemctl réussit dès que Machin webserver est lancé : l'unité est suivie quelques secondes, comme celle de Machin player ([§ 8.11](#811-menu)), et « Serveur intranet allumé » ne s'annonce, avec l'adresse, que si elle tourne encore ; sinon, son code de sortie, ce qu'il veut dire, et la dernière ligne de son journal ([#544](https://github.com/dascritch/machincast/issues/544)), dans la barre d'état et dans une alerte.
	Sans le service, un réglage changé arrête le Machin webserver qui tourne, par SIGTERM comme <kbd>Ctrl</kbd>+<kbd>C</kbd>, retrouvé par son PID ; puis, l'intranet allumé, le relance dans un terminal, comme la diffusion d'essai : `bin/Machin --config <configuration de l'interface> webserver --keep-open`.
	La barre d'état dit l'adresse à donner, ou qu'aucun terminal n'est trouvé, ou que Machin webserver tourne encore après 10 secondes.

### 13.2 Connexion validée au pupitre

([#539](https://github.com/dascritch/machincast/issues/539), `machincast.webserver.portal`, `machincast.webserver.sessions`)

1. **Mire** (`GET /login`) : nom d'utilisateur et mot de passe, sans récupération de mot de passe.
	`POST /login` vérifie un compte actif ; un nom inconnu, un compte désactivé ou un mot de passe faux donnent la même réponse, 401, dans le même temps (une empreinte leurre est vérifiée pour un nom inconnu).
	Cinq échecs d'une même adresse en un quart d'heure la font attendre un quart d'heure, 429 (`portal.Throttle`, en mémoire).
	Cinq codes faux d'une même adresse, ou d'un même compte, font aussi attendre un quart d'heure, avant même que le mot de passe soit lu : la réponse ne dit pas s'il était bon ([#547](https://github.com/dascritch/machincast/issues/547), `Portal.codes`).
	Une connexion réussie efface les mots de passe refusés de l'adresse, mais pas ses codes faux : seule une session validée au pupitre les efface.
- **Navigateur connu** ([#601](https://github.com/dascritch/machincast/issues/601)) : une session devenue valide fait retenir son navigateur pour son compte, par le cookie `machincast_browser` (`Secure`, `HttpOnly`, `SameSite=Strict`, 400 jours), dont `api_browsers` ne garde que l'empreinte ; le cookie d'un autre compte ne compte pas.
	La première connexion, ci-dessous, ne vaut que pour un navigateur inconnu du compte ; un navigateur connu ne passe que le second facteur.
- **Second facteur** (`intranet.second_factor`, [#601](https://github.com/dascritch/machincast/issues/601)), réglé dans la page « Intranet », « Second facteur », pour chaque connexion, même d'un navigateur connu :
	`none`, par défaut, « Aucun » : un navigateur connu entre avec le mot de passe seul, et le journal le dit en `INFO` ;
	`desk`, « Validation au pupitre » : la session attend l'acceptation au pupitre, sans code, comme la première connexion `desk` ;
	`totp`, « Application d'authentification » : la session attend le code à 6 chiffres de l'application d'authentification du compte (`machincast.shared.totp`, RFC 6238 : HMAC-SHA1, pas de 30 secondes, un pas d'avance ou de retard accepté), après le pupitre pour une première connexion ; un code accepté ne sert pas deux fois au même compte (`Portal.used`) ; un code faux compte comme celui du pupitre ; un compte sans application d'authentification ne se connecte pas, 403.
	La clé se règle dans l'onglet « API » ([§ 8.15](#815-onglet-api)), montrée une seule fois avec son adresse `otpauth://totp/MachinCast <radio>:<compte>?secret=…&issuer=…`.
- **Sécurité de la première connexion** (`intranet.first_login`, [#600](https://github.com/dascritch/machincast/issues/600)), réglée dans la page « Intranet » des paramètres du service, « Première connexion » :
	`desk_code`, par défaut, « Validation au pupitre, avec un code », les étapes ci-dessous ;
	`desk`, « Validation au pupitre », la session à valider n'a pas de code : « Accepter », au pupitre, suffit, et la page `/validation`, qui se relit toutes les 5 secondes (`<meta http-equiv="refresh">`, la Content-Security-Policy n'acceptant aucun script dans la page), la rend valide et mène à l'accueil ; un code envoyé n'est pas lu ;
	`none`, « Aucune validation », des identifiants valides ouvrent aussitôt une session valide, et le journal le dit en `WARNING` (`sessions.open_valid`).
	En production, le serveur intranet installé en service (`service.INTRANET_UNIT_FILE`), `none` est impossible : la page « Intranet » la grise, avec son infobulle, et Machin webserver, lancé ainsi, demande `desk_code`, et le dit à son journal (`__main__.guarded`).
	Changer ce réglage fait rallumer le serveur intranet.
2. **Session à valider** : des identifiants valides ouvrent une session `pending`, si le compte n'en a pas déjà deux (`sessions.MAXIMUM_PENDING`, 429 sinon ; se reconnecter du même navigateur remplace sa session d'avant), un jeton aléatoire de 32 octets dans le cookie `machincast_session` (`Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`), dont la base ne garde que l'empreinte SHA-256, et un code à 6 chiffres ; la réponse mène à `/validation`, qui dit qu'une action doit être faite au pupitre.
3. **Au pupitre** : l'interface relit toutes les 3 secondes les connexions à valider (`machincast.interface.remote_connections`) ; un bandeau orange, au-dessus des onglets, nomme le compte, l'adresse IP source, le navigateur et l'heure limite.
	« Accepter » montre le code à donner, en deux groupes de trois chiffres ([#547](https://github.com/dascritch/machincast/issues/547), `api_users.accept`) : le studio décide qui il laisse entrer avant de donner un code.
	« Refuser » rend la session invalide, acceptée ou non.
	Une session qui a déjà reçu des codes faux le dit, « 3 codes faux déjà saisis » : peut-être quelqu'un qui essaie de deviner.
	Le délai est `intranet.validation` minutes, 30 par défaut.
4. **Code** (`POST /validation`) : avant que le pupitre accepte la connexion, aucun code n'est essayé, pas même le bon, ni compté, 409 ; ensuite, le code exact, espaces ignorées, rend la session valide pour `intranet.session` heures, 12 par défaut, et mène à l'accueil ; un code faux le redemande, 400 ; au cinquième (`sessions.ATTEMPTS`), comme le délai passé, la session est invalide, 401, et il faut se reconnecter.
	Une adresse ou un compte qui a saisi cinq codes faux en un quart d'heure n'essaie plus aucun code, pas même le bon, avant un quart d'heure, 429 : un mot de passe volé ne suffit pas à forcer le code, qui demanderait des années à ce rythme.
5. **Session valide** : le même jeton sert l'intranet et l'API, en cookie ou en `Authorization: Bearer` (`portal.bearer`) ; un compte désactivé, ou dont le mot de passe change, perd toutes ses sessions, que sa réactivation ne fait pas revivre ([#548](https://github.com/dascritch/machincast/issues/548)).
	`POST /logout` rend la session invalide et efface le cookie.
- Un formulaire envoyé d'une autre origine est refusé, 403 (`Request.same_origin`, [#571](https://github.com/dascritch/machincast/issues/571)) : d'abord d'après `Sec-Fetch-Site`, que le navigateur pose et qu'aucun script ne peut falsifier, seul `same-origin` accepté ; sans lui, d'après `Origin`, d'un autre hôte ou `null` ; un corps de plus de 64 Kio, 413.
- Une connexion TLS que le navigateur a déjà fermée, mais où il envoie encore des données (`APPLICATION_DATA_AFTER_CLOSE_NOTIFY`), ne laisse pas de traceback au journal (`__main__.exception_handler`, [#572](https://github.com/dascritch/machincast/issues/572)) : Hypercorn ne rattrape pas cette erreur en fermant la connexion, déjà finie ; toute autre exception de la boucle d'asyncio y reste écrite.
- Un en-tête répété se joint, par « , » (RFC 9110 § 5.3), et les en-têtes `Cookie` par « ; » : en HTTP/2, qu'Hypercorn négocie, un navigateur peut envoyer chaque cookie dans son propre en-tête, et un autre service du même poste partage les cookies de l'hôte ([#551](https://github.com/dascritch/machincast/issues/551)).
- Les heures sont celles de la base (`clock_timestamp()`) ; un délai passé se juge à la lecture, sans rien écrire : seules la connexion, la validation et le pupitre écrivent les sessions ([#553](https://github.com/dascritch/machincast/issues/553)).
- Le serveur lit la base de production au rôle `machincast_webserver`, une connexion par requête, hors de la boucle du serveur (`asyncio.to_thread`).

### 13.3 API REST v1

([#540](https://github.com/dascritch/machincast/issues/540), `machincast.webserver.api`)

Sous `/api/v1`, en GET seulement, pour une session valide, quel que soit le rôle du compte : son jeton en cookie, ou en `Authorization: Bearer`.
Sans session valide, 401, avec `WWW-Authenticate: Bearer` ; une autre méthode, 405 ; un chemin ou un élément inconnu, 404.
Les réponses sont en JSON, en UTF-8 (`api.dumps`) : dates en ISO 8601, durées en secondes, une erreur `{"error": "…"}`.

| Chemin | Réponse |
| --- | --- |
| `/api/v1/live` | L'antenne (`machincast.webserver.live`) : `time` ; `state` (`playing`, `dead_air` ou `stopped`) ; `public_text` ; `current`, le sonore en cours, et sa `position` ; `next`, les 5 suivants, prochain compris ; `previous`, les 5 derniers passages terminés, le plus récent en tête ; `events`, l'événement `previous`, `current` et `next`, avec `id`, `name`, `priority`, `start` et `end`, avec leur décalage horaire. |
| `/api/v1/calendar` | Le calendrier des jours `?from=<date>&to=<date>`, `to` exclu, la semaine en cours par défaut, 62 jours au plus ([§ 13.5](#135-calendrier-et-documentation)) : `from`, `to`, et `events`, les occurrences dans l'ordre de leur début. Avec `?format=html`, en HTML hCalendar. |
| `/api/v1/incidents` | `incidents` : les 100 derniers incidents du log, niveau `incident` seulement, avec le sonore, la banque et l'événement concernés. |
| `/api/v1/openapi.json` | Le schéma OpenAPI 3.1 de l'API, `MachinCast API`, de la version installée ([#602](https://github.com/dascritch/machincast/issues/602), `machincast.webserver.openapi`) : chaque chemin ci-dessous, ses paramètres et ses réponses ; puis les routes des plugins activés, chacune avec son plugin en étiquette (`tags`), le rôle qu'elle demande (`description` et `x-machincast-role`), et le résumé que le plugin lui donne (`Endpoint.summary`) ; le jeton en `Authorization: Bearer` ou dans le cookie de la session. La page « Documentation » de l'intranet y mène. |
| `/api/v1/events`, `/sequences`, `/banks`, `/sounds` | Une page de la liste, sans les éléments supprimés, par identifiant : `?after=<id>&limit=<n>` (100 par défaut, 1000 au plus) ; `next`, l'identifiant à passer en `after` pour la page suivante, ou `null`. |
| `/api/v1/<liste>/<id>` | La fiche d'un élément, même supprimé, `deleted_at` renseigné ; ses `items` (événement, séquence) ou ses sonores (`items` d'une banque, et ses `directories`). |

- Les sonores en cours et à venir viennent de la socket d'état de Machin player ([§ 5.4](#54-socket-détat)), que le compte de MachinCast lit ; sans Machin player, `state` vaut `stopped`, sans sonore.
- Les événements viennent de la grille (`shared.grid.plan`), sur la semaine d'avant et la semaine d'après : un événement avancé ou terminé à la main, que seul Machin player connaît, ne l'est pas ici ; une heure hors de cette période vaut `null`.
- Les sessions de rôle `consult` et `actions` lisent toutes l'API ; les actions viendront dans une version suivante.
- Un nouveau chemin de `/api/v1` garde les autres tels quels ; un changement de sens ou de forme ouvre `/api/v2`.

### 13.4 Gabarit « Machin webserver » et accueil en direct

([#541](https://github.com/dascritch/machincast/issues/541), `machincast.webserver.template`, `machincast.webserver.home`)

Chaque page de l'intranet, une fois connecté, a le même gabarit minimaliste : un bandeau avec le nom de la radio (`metadata.public_text`), « Machin webserver », l'état de la diffusion, les liens vers les pages de l'intranet, la page en cours marquée, le compte connecté et **Se déconnecter**.
Ses feuilles de style et son script sont servis par l'intranet lui-même, sous `/static/` : la Content-Security-Policy n'accepte aucune ressource d'ailleurs, ni style ou script dans la page.
Sous `/static/`, seuls les fichiers de `template.STATIC` sont servis ; tout autre chemin répond 404.
L'icône de l'intranet, `GET /favicon`, sans session, est celle de l'application, choisie dans l'interface (`interface.icon`), ou celle de MachinCast sans elle, ou si elle ne se lit pas ([#598](https://github.com/dascritch/machincast/issues/598)) ; chaque page la déclare.
Les décomptes des sonores, le temps restant du sonore en cours et l'attente du prochain, s'écrivent aussi grand que l'heure.

**Style** ([#727](https://github.com/dascritch/machincast/issues/727)) : les pages, la connexion et sa validation comprises, ressemblent à l'interface sous KDE : la navigation en onglets, un titre suivi d'un trait pour chaque partie, et les couleurs de Breeze, claires ou sombres selon le thème de l'appareil qui les montre.
- La structure des boutons, des champs, des menus et des tableaux vient de [Pure](https://github.com/pure-css/pure) 3.1.0, un framework CSS sous licence BSD : le fichier `pure-min.css` du paquet npm `purecss`, livré sans aucune modification avec sa licence, `PURE-LICENSE.txt`.
- `intranet.css` charge Pure dans une couche CSS à part (`@import … layer(pure)`) : une règle de MachinCast l'emporte toujours sur les siennes, quel que soit leur sélecteur.
	La feuille lui ajoute ce qu'il n'a pas : le thème sombre, un contour visible sur l'élément qui a le focus, et des boutons plus hauts sur un écran tactile.
- Les couleurs sont des variables, au début d'`intranet.css` : une page ou un plugin n'en écrit pas d'autre, sauf celle que l'utilisateur choisit, comme celle d'un bouton du cartouchier.
	Chaque couleur de texte a un contraste d'au moins 4,5 sur les fonds où elle s'écrit, dans les deux thèmes.
- La grille horaire a sa feuille, `grille.css`, que toutes les pages chargent, et que reprend un document autonome ([§ 13.5](#135-calendrier-et-documentation)).

**Gabarits** ([#597](https://github.com/dascritch/machincast/issues/597), `machincast.webserver.rendering`) : chaque page vient d'un gabarit Jinja2 de `machincast/webserver/templates/` : `page.html.jinja`, la page HTML ; `layout.html.jinja`, qui l'étend du bandeau (`banner.html.jinja`) ; puis `home.html.jinja` et l'antenne en direct (`live.html.jinja`), `calendar.html.jinja`, `documentation.html.jinja`, `login.html.jinja`, `validation.html.jinja`, `forbidden.html.jinja`.
- Un plugin chargé par Machin webserver surcharge un gabarit en fournissant, dans son `templates/`, un fichier du même nom ; le premier plugin, dans l'ordre de `[plugins] enabled`, l'emporte ; l'original reste joignable sous `machincast/<nom>`, pour l'étendre.
- L'échappement HTML est automatique ; une variable absente est une erreur (`StrictUndefined`).
- Les textes passent par `_()`, celui de MachinCast : `machincast.catalog` relève les `_("…")` des gabarits, comme ceux du code.
- La page et ses routes d'un plugin rendent ses gabarits, ou ceux de l'intranet, par `Tools.render`.
- La grille horaire du calendrier et sa liste hCalendar en viennent aussi ([#736](https://github.com/dascritch/machincast/issues/736)) : `hour_grid.html.jinja`, `hour_grid_document.html.jinja`, `hcalendar.html.jinja`, `vcalendar.html.jinja` et `metadata.html.jinja`.
- Les documents autonomes de MachinCast, hors de l'intranet, viennent de `machincast/templates/`, réglés de même (`machincast.templating`) : la page publique de la diffusion, la simulation, l'audit de l'indexation et l'export de l'onglet Airplay, qui étendent tous `document.html.jinja`.

L'accueil, `GET /`, titré « MachinCast - » et le nom de la radio, et non « Accueil » ([#598](https://github.com/dascritch/machincast/issues/598)), montre l'antenne en direct, dans cet ordre :

1. l'heure ;
2. le texte public en cours, à droite de l'heure, sur la même ligne, à la ligne sur un écran étroit ;
3. l'événement en cours : son nom, son début, sa fin et le temps restant ;
4. l'événement suivant : son nom, son début et sa fin ;
5. le sonore en cours : son nom, sa durée et le temps restant ;
6. le sonore suivant : son nom, sa durée et le temps avant son début ;
7. les derniers sonores diffusés, avec leur heure de début.

- L'événement en cours et le suivant sont côte à côte, le sonore en cours et le suivant aussi ; sur un écran étroit, l'un passe sous l'autre ([#579](https://github.com/dascritch/machincast/issues/579)).
- Durées et décomptes s'écrivent `HH:MM:SS`, sans les fractions de seconde, les heures au-delà de 24 comprises ; un décompte écoulé reste à `00:00:00`.
- L'heure et les décomptes s'écrivent dans la police des horloges, DSEG7 Classic en italique et en gras ([#732](https://github.com/dascritch/machincast/issues/732), `machincast.counter_font`), qu'une feuille à part, `/static/compteurs.css`, charge de `/static/DSEG7Classic-Italic.woff2` et `/static/DSEG7Classic-BoldItalic.woff2` ; un document exporté par un plugin, qui reprend `grille.css`, ne la cherche pas.
- Le serveur écrit la page telle qu'est l'antenne à son chargement, d'après les mêmes sources que `/api/v1/live` ; sans JavaScript, elle reste lisible.
- Le script relit `/api/v1/live` toutes les 5 secondes, et tient les décomptes, à la seconde, à l'heure du serveur ; une session devenue invalide le ramène à la mire.
- Les heures sont celles du poste de diffusion ; l'API les donne avec leur décalage horaire.
- Sans session, l'accueil mène à la mire ; une session à valider, à la page de validation.

### 13.5 Calendrier et documentation

([#542](https://github.com/dascritch/machincast/issues/542), `machincast.webserver.calendar`, `machincast.webserver.pages`)

Le calendrier vient de la grille (`shared.grid.plan`), comme celui de l'interface ([§ 8.2](#82-recherche-et-navigation)) : les occurrences des événements d'une période, passées comme à venir, même celles d'un événement supprimé d'avant sa suppression.
Il donne aussi les occurrences qu'un événement de priorité plus haute couvre, comme une émission sous un spécial.

- Chaque occurrence a `id`, `name`, `priority`, `start` et `end`, ses heures dessinées, et `on_air`, les moments où elle serait à l'antenne.
- `covered` : couverte entièrement par d'autres, `on_air` vide ; `skipped` : une session sautée, qui ne joue rien ; `deleted` : d'un événement supprimé ; `defined` : à l'horaire défini, ni un fil musical permanent, ni une occurrence sans fin, ni un secours ([#599](https://github.com/dascritch/machincast/issues/599)).
- `colour` : la couleur qu'un plugin donne à l'événement ou à sa priorité (`grid.event_colour`, [#635](https://github.com/dascritch/machincast/issues/635)), `#rrggbb`, ou `null` ; la grille la dessine par les attributs de ses blocs.
- En HTML hCalendar, chaque occurrence est un `vevent` (et `h-event`) : son nom en `summary`, ses heures en `dtstart` et `dtend`, sa priorité en `category`.
- La page `/calendar` montre une semaine en grille horaire, comme le calendrier de l'interface ([#580](https://github.com/dascritch/machincast/issues/580), `machincast.webserver.hour_grid`) : une colonne par jour, du premier jour de la semaine au dernier, lundi ou dimanche selon `grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762)), de 0 h à 24 h, ou de `grid.day_start` à la même heure le lendemain ([#787](https://github.com/dascritch/machincast/issues/787), `entries(…, day_start)`, `hour_grid.week(…, day_start)`), les heures à gauche, depuis ce début ; aujourd'hui en gras, l'heure actuelle d'un trait rouge, et la semaine d'aujourd'hui, ceux du jour du calendrier : à 2 h 30 un lundi, quand un jour commence à 4 h, c'est encore le dimanche.
	Un bloc garde ses heures, en hCalendar comme dans son infobulle ; l'API garde des jours de minuit à minuit.
  La grille montre 12 heures dans sa hauteur, défile, et s'ouvre à 07:00 ; le nom des jours reste en haut.
  Chaque jour est une section à lui, un seul `<svg>` de blocs placés en pourcentages de sa colonne ([#758](https://github.com/dascritch/machincast/issues/758)) : la feuille de style `grille.css`, sans script ni attribut style, les range côte à côte, et n'en montre qu'un sous 40 rem, aujourd'hui, ou le premier jour d'une semaine où il n'est pas.
  Une ancre de l'adresse, `#jour-3`, montre ce seul jour à toute largeur, avec ses liens « Jour précédent » et « Jour suivant » (l'ancre d'un autre jour, ou la semaine voisine au bord de la semaine, avec `#jour-7` ou `#jour-1`), et « Toute la semaine » ramène aux colonnes : tout cela se règle dans le navigateur, sans nouvelle requête.
  Chaque heure de chaque jour a son ancre, `#jour-3-heure-07`, qui montre ce jour et y fait défiler la grille ([#887](https://github.com/dascritch/machincast/issues/887)) ; chaque jour a sa frise des heures, que la feuille de style n'en montre qu'une quand les jours sont côte à côte.
  Sous 40 rem, deux liens au-dessus de la grille, « Aujourd'hui » (« Premier jour » dans une semaine sans aujourd'hui) et « Toute la semaine », ce dernier, `#semaine`, empilant les sept jours, chacun avec sa frise, son nom (lien vers son ancre) et sa bande de la journée entière, la page défilant.
  Les documents autonomes des plugins `calendar` et `push` gardent la semaine entière à l'impression ; à l'écran, ils ont le même `viewport` que l'intranet et basculent comme lui, un téléphone sans lui les dessinant à 980 px ([#889](https://github.com/dascritch/machincast/issues/889)).
  Dans la frise des heures, le milieu de chaque heure est sur sa ligne ; « 00:00 », au bord du haut, pend sous la sienne ([#717](https://github.com/dascritch/machincast/issues/717)).
  `?week=<un jour de la semaine>` choisit la semaine ; la page mène à la précédente, à celle d'aujourd'hui et à la suivante.
  Un bloc ne dit que son nom, ses mentions et ses détails ; `?details=1` y ajoute ses heures et sa priorité, que l'infobulle donne toujours, et la page mène de l'une à l'autre vue, « Montrer les heures et les priorités » ou « Cacher les heures et les priorités », les liens des semaines gardant ce choix ([#717](https://github.com/dascritch/machincast/issues/717)).
- La page montre l'**agenda** ([#599](https://github.com/dascritch/machincast/issues/599), `machincast.webserver.agenda`) : une seule couche, ce qui passera à l'antenne ; l'API, elle, garde le calendrier entier.
  Seules les occurrences à l'horaire défini (`defined`) y sont, sans session sautée ni événement supprimé, et seulement aux moments où elles sont à l'antenne : une émission qu'une spéciale remplace n'apparaît pas ; celle qu'une spéciale coupe apparaît avant et après elle, en deux blocs.
  Seul ce qui finit après maintenant y est : l'en cours et l'à venir.
  Chaque morceau est un bloc à ses heures, de la couleur de sa priorité, comme dans l'interface ; les morceaux ne se chevauchent jamais.
- L'agenda est un élément réutilisable : `agenda.items` et `agenda.week` donnent ses morceaux, `agenda.render` son HTML (`agenda.html.jinja`, une `<section class="agenda">` en grille horaire), que la page inclut ; un plugin le reprend à un autre usage, un export en PDF par exemple, par `Tools.agenda`.
  Le survol d'un bloc donne son nom, sa priorité, ses heures et ce qui en joue.
- La grille horaire se reprend hors de l'intranet, dans un document autonome ([#715](https://github.com/dascritch/machincast/issues/715), `hour_grid.document`) : le planning exporté du plugin « calendrier » ([§ 14.16](#1416-le-calendrier)) et la grille que pousse le plugin « push » ([§ 14.14](#1414-le-push-des-informations-de-lantenne)).
  Chaque session y est une `hour_grid.Exported` (son événement, son nom avec ses mentions, sa priorité, ses heures, sa couleur, annulée hachurée, et ses détails, les métadonnées, en HTML sous son nom, `hour_grid.metadata_html`, et l'adresse de sa page, `link`, dont son bloc entier est le lien, `<a class="lien" aria-label="<nom>">`, son cadre épaissi au survol et au focus, une valeur qui n'est pas une adresse `http://` ou `https://` ignorée, `hour_grid.web_address`, [#761](https://github.com/dascritch/machincast/issues/761)) ; `hour_grid.weeks` en fait les semaines, du premier jour de la semaine au dernier, sans jour en gras ni trait de l'heure actuelle, les jours commençant à `grid.day_start` ([#817](https://github.com/dascritch/machincast/issues/817)) ; `hour_grid.typical_week` en fait une semaine type, sans dates.
  Le document est sans script, sa feuille de style incluse (`hour_grid.stylesheet`) : celle de la grille, `grille.css`, puis `document.css`, qui n'est jamais servie, avec ses propres couleurs, neutres, pour un site ou pour le papier ; la journée entière, sans défilement ; à l'impression, une semaine par page, A4 à l'italienne.
- Un bloc coloré par un plugin écrit son nom en blanc (`texte-clair`) sur une couleur trop sombre : celle de l'antenne quand il y est en haut du bloc, sinon son fond estompé ([#715](https://github.com/dascritch/machincast/issues/715)).
- La grille est en SVG, sans script ni attribut `style`, que la Content-Security-Policy refuse : chaque bloc se place par les attributs de son SVG, et son texte reste en hCalendar.
  Le script ne fait que l'ouvrir à 07:00 ; sans lui, elle s'ouvre à 0 h.
- La page `/documentation` mène au guide de l'antenne et à cette spécification de l'intranet, à la version installée : celle du tag de la release, ou `main` (`interface.version.documentation`).

## 14. Plugins

Une fonction s'ajoute à MachinCast par un plugin, sans toucher au cœur ni rejouer toute sa suite de tests ([#348](https://github.com/dascritch/machincast/issues/348)), découpé en tickets enfants.
Guide du développeur : [Écrire un plugin](developpement/plugins.md).

### 14.1 Le socle

([#585](https://github.com/dascritch/machincast/issues/585), `machincast.plugins`)

- **Répertoire** : un plugin est un répertoire de `plugins/`, à la racine du dépôt (ou de `[plugins] directory`), au nom de lettres, de chiffres, `_` et `-` ; il contient `README.md`, `manifest.json`, `check.py` (facultatif), `install.sh`, `src/machincast_<nom>/`, `tests/`, `bin/` et `doc/`.
- **Manifest** (`machincast.plugins.manifest`) : nom, version PEP 440, description courte en anglais (200 caractères au plus), versions de MachinCast acceptées, binaires où il s'accroche, plugins, modules Python, programmes et tables demandés, nom et description par langue.
	Une clé inconnue, un nom qui n'est pas celui du répertoire, un binaire inconnu, une version ou un spécificateur illisibles le refusent, avec leur raison.
- **Activation** : `machincast.toml`, section `[plugins]`, `enabled = [...]`, chaque nom une fois ; ses réglages dans `[plugins.<nom>]`.
	Chaque binaire charge au démarrage (`cli.launch`, `plugins.load`) les plugins activés qui s'accrochent à lui.
- **Vérification** (`availability`) : version de MachinCast, plugins demandés activés et dans leurs versions, modules Python importables, programmes du `PATH`, ses migrations appliquées (`pending_migrations`, sinon « ses tables ne sont pas créées : activez-le dans les paramètres du service de Machin interface, qui l'installe, ou lancez …/install.sh », sauf pour l'onglet « Plugins », `installing`), les tables qu'il demande en base (au rôle du binaire, `to_regclass` ; une qui manque dit de lancer son `install.sh`), puis `check(context)` de son `check.py`, qui rend ses raisons.
	Un plugin écarté l'est au journal, avec ses raisons ; un plugin dont `register` lève une exception aussi ; le binaire démarre quand même.
- **Plugins demandés** ([#374](https://github.com/dascritch/machincast/issues/374), `PluginsPage._follow`) : dans l'onglet « Plugins », un plugin dont les plugins demandés existent a sa case, même s'ils ne sont pas encore activés ; le cocher coche aussi ceux qu'il demande, et décocher un plugin décoche ceux qui le demandent.
- **Ordre** : un plugin est chargé après ceux qu'il demande ; des plugins qui se demandent en cercle sont écartés.
- **Chargement** : le binaire importe `machincast_<nom>` depuis `src/` du plugin, et appelle `register(plugin)` ; `plugin.context` donne la version de MachinCast, le binaire, la configuration, les plugins chargés et leurs versions, les réglages du plugin, et le dernier état de l'antenne quand le binaire le connaît (`playing`).
- **Points d'extension** (`machincast.plugins.points`) : un point a un nom ; ceux du cœur sont dans `points.CORE`, ceux d'un plugin sont préfixés de son nom (`plugin.declare`).
	Un plugin s'abonne à un point déclaré (`plugin.on`), sinon l'abonnement est refusé.
	Un point **notifié** n'est pas attendu : chaque abonné est appelé dans le fil des plugins, dans l'ordre des notifications, que le binaire attend 5 secondes au plus à sa fermeture.
	Un point **demandé** rend la réponse de chaque abonné, dans l'ordre de chargement des plugins.
	L'exception d'un abonné est consignée avec le plugin et le point, et n'arrête ni l'appelant ni les autres abonnés.
- **Tests** : ceux d'un plugin sont dans son `tests/` ; `Machin dev-test` lance, après ceux du cœur, un `mypy --strict` et un `pytest` par plugin qui a des tests ; avec `--scenarios`, seulement pour le nom `plugins`, qui lance aussi `plugins.feature`.

- **Fiche d'un événement** ([#611](https://github.com/dascritch/machincast/issues/611), `machincast.interface.card.CardSection`) : à l'ouverture de la fiche, le point « interface.event_card » rend la section de chaque plugin, montrée à côté de la liste de lecture.
	Elle lit l'événement avec la fiche, la rend modifiée à chaque changement, s'écrit dans la même transaction que l'événement, et peut refuser l'enregistrement ; elle peut cacher la liste, qu'elle remplace, placer un widget, sa case par exemple, sous les jours de la récurrence (`grid_widget`), mettre son propre encadré à la place de celui de la grille (`grid_replacement`, `replaces_grid`), suivre les jours de la récurrence cochés (`days_changed`) et ouvrir la fiche d'un autre élément (`opens`, [#609](https://github.com/dascritch/machincast/issues/609)).
	Elle peut aussi fixer les réglages de l'événement (`replaces_settings`, [#693](https://github.com/dascritch/machincast/issues/693)) : la fiche cache alors les lignes de son formulaire, sauf le nom interne (nom public, priorité, artiste et titre, fin de liste et secours, et celles des plugins), sa liste, et les sections des autres plugins, avec ce qu'elles placent sous les jours ou à la place de l'encadré de la grille ; ces sections ne s'écrivent plus, ni ne refusent l'enregistrement, et les réglages cachés gardent leur valeur.
	Rendus, ils reviennent tels qu'ils étaient.
	Une réponse d'un autre type est consignée, et laissée.

### 14.2 Le schéma d'un plugin et son installation

([#586](https://github.com/dascritch/machincast/issues/586), `machincast.plugins.schema`, `machincast.plugins.installation`)

- Les migrations d'un plugin sont dans son `migrations/`, au format yoyo du cœur, préfixées de son nom : `<nom>.NNNN.<sujet>.sql` et son annulation `.rollback.sql` ; leurs identifiants ne croisent jamais ceux du cœur dans `_yoyo_migration`, ni ceux d'un autre plugin.
- Chaque table, vue, séquence ou type qu'il crée commence par son nom, son tiret changé en `_`, puis `__` (`cartwall__buttons`, `schema.prefix`) ; sinon l'installation est refusée.
- Une table d'un plugin ne désigne que celles du cœur, jamais l'inverse ; ses `GRANT` ne donnent qu'aux rôles des binaires où il s'accroche (`plugins.ROLES`), sinon l'installation est refusée.
- `plugins/<nom>/install.sh` lance `python -m machincast.plugins.installation <répertoire>` : sans option, il applique ses migrations qui manquent, sur la base de production, après une sauvegarde (`maintenance.back_up`) ; `--remove` les annule, après une sauvegarde, sans toucher aux tables du cœur ni aux fichiers ; `--simulation` dit ce qui serait fait.
	Un manifest invalide, des migrations mal nommées, sans annulation, qui créent une table sans le préfixe, qui donnent au mauvais rôle, ou sans `install.sh` : code 2, rien n'est fait ; une sauvegarde ou une base en échec : code 1.
- Ses tables ne sont créées que par son `install.sh`, qui lance le cœur (`machincast.plugins.installation`) : à la validation des paramètres du service, chaque plugin qu'ils activent lance son `install.sh`, avec `--backups` (le répertoire des sauvegardes) et `--config` (la configuration de l'interface), sans terminal, l'un après l'autre (`plugins_page.Installer`, [#587](https://github.com/dascritch/machincast/issues/587)) ; la barre d'état dit « plugin « cartwall » installé », ou l'échec, son code et sa dernière ligne ; désactiver un plugin ne retire pas ses tables.
- `./install.sh` relance l'`install.sh` de chaque plugin activé qui en a un, dans l'ordre de `[plugins] enabled`, après la base et ses rôles (`python -m machincast.installation plugins`, étape « Plugins ») ; avec `--simulation`, il le lui transmet ; un `install.sh` en échec arrête l'installation.
- `Machin maintenance-db` n'applique que les migrations du cœur, jamais celles d'un plugin.
- Un plugin activé après le démarrage de Machin interface se charge à l'ouverture de sa fenêtre, menu « Plugins » (`plugins.load_late`) ; s'il ne le peut pas, sa fenêtre dit pourquoi, à la place de ses réglages.
- À chaque ouverture du menu « Plugins », chaque plugin activé y signale ce qui demande d'agir dans sa fenêtre, au point « interface.plugin_notice » ([#781](https://github.com/dascritch/machincast/issues/781), `plugins_page.notice`) : son entrée montre ce court texte après son nom, « Push… — implant PHP à regénérer : site », avec l'icône d'avertissement, et ouvre toujours sa fenêtre.
- Les scénarios du cœur ne comptent que ses migrations à lui, qui commencent par un chiffre (`database_fixtures.purge_database`).

### 14.3 Les pages et les routes d'un plugin dans l'intranet

([#588](https://github.com/dascritch/machincast/issues/588), `machincast.webserver.extensions`)

- Au démarrage, Machin webserver demande le point `intranet.extensions` : chaque plugin abonné répond une `Extension`, ses pages, ses routes d'API et le répertoire de ses fichiers statiques ; une autre réponse est consignée au journal et ignorée.
- **Pages** (`Page`) : en GET, sous `/plugins/<nom>/<chemin>` (`/plugins/<nom>` pour un chemin vide), dans le gabarit « Machin webserver » (§ 13.4) ; leur fonction rend le corps HTML.
	Une page qui a un libellé (`navigation`) entre au bandeau, après les pages de l'intranet, sur toutes les pages.
	Ses feuilles de style et ses scripts (`assets`) sont pris parmi ses fichiers statiques : la politique de contenu (`default-src 'self'`) refuse les styles et les scripts écrits dans la page.
	Sans session, ou avec une session à valider, elle mène à `/login` ou à `/validation` ; un compte sans le rôle qu'elle demande reçoit une page 403.
- **Routes d'API** (`Endpoint`) : en GET ou en POST, sous `/api/v1/plugins/<nom>/<chemin>`, en JSON, pour une session valide, en cookie ou en `Authorization: Bearer`, sinon 401 ; un compte sans le rôle demandé reçoit 403.
	Un POST d'un autre site est refusé, comme pour tout l'intranet.
- **Rôles** : `consult` (par défaut) ou `actions` ; un compte « actions API » peut aussi tout ce que peut un compte « consulter ».
- **Sections de l'accueil** (`HomeSection`) : leur HTML, une `<section>`, sous l'antenne en direct de l'accueil, dans l'ordre de chargement des plugins, pour un compte du rôle qu'elles demandent, avec leurs feuilles de style et leurs scripts (`assets`) ; une section vide n'ajoute rien, une section en échec est consignée, et l'accueil s'affiche sans elle ([#512](https://github.com/dascritch/machincast/issues/512)).
- **Fichiers statiques** : ceux d'un seul répertoire, sans sous-répertoire ni fichier caché, sous `/plugins/<nom>/static/<fichier>`, aux types `.css`, `.js`, `.svg`, `.png`, `.woff2` et `.json` ; tout autre fichier répond 404.
- Une page ou une route au chemin invalide (autre chose que des minuscules, chiffres, `_`, `-` et `/`) n'est pas ajoutée, et c'est consigné.
- La fonction d'une page ou d'une route reçoit un `Tools` : la session, la base au rôle `machincast_webserver` (`database`), le dernier état de l'antenne (`state`), et les demandes à Machin player au nom du compte de la session, avec leur réponse (`ask`, § 5.4).

### 14.4 Le cartouchier

([#512](https://github.com/dascritch/machincast/issues/512), `plugins/cartwall`, guide : [plugins/cartwall/doc/cartouchier.md](../../plugins/cartwall/doc/cartouchier.md))

- Premier plugin : il s'accroche à `Machin_webserver` et à `Machin_interface`, et sa migration crée, à son installation, sa table `cartwall__buttons`, les boutons de chaque compte de l'API (`api_user_id`, en cascade), dans l'ordre (`position`), avec leur intitulé, leur couleur `#rrggbb`, leur action, ce qu'elle vise (séquence, banque, secours ou feed, en cascade) et, pour une insertion, son blanc ; l'intranet la lit, l'interface la règle.
- Sur l'accueil, sous l'antenne en direct (§ 13.4), la section « Cartouchier » : les boutons du compte, sans page à part ni entrée au bandeau (`HomeSection`) ; un compte sans bouton garde l'accueil tel quel ; les boutons sont grisés pour un compte « consulter », ou quand une banque « ne pas répéter » a donné le sonore à l'antenne, ou que leur cible est supprimée ; sa couleur, chaque bouton la reçoit du script, la politique de contenu refusant un style dans la page.
- `GET /api/v1/plugins/cartwall/buttons` donne les boutons du compte, utilisables ou non ; `POST /api/v1/plugins/cartwall/press`, `{"button": N}`, au rôle « actions API », envoie la demande du bouton à Machin player, au nom du compte (`Tools.ask`, § 5.4), qui la consigne avec lui : 200 faite, 409 refusée avec sa raison, 404 pour le bouton d'un autre compte, 400 sans bouton lisible.
- Les actions sont celles du menu « Diffusion » qui agissent sur l'antenne, sauf démarrer et arrêter : sauter au sonore suivant, après la séquence, couper l'événement par le fil musical, revenir au début du sonore, de l'événement ou de la séquence, avancer l'événement suivant publié (`next_event`), couper par un secours ou par un feed, insérer une séquence ou un sonore d'une banque, avec un blanc de 5 secondes (§ 4.9).
- Dans l'interface, la fenêtre du plugin, menu « Plugins », règle les boutons de chaque compte : ajouter, remplacer, monter, descendre, retirer, enregistrés aussitôt ; tant que l'intitulé (128 caractères au plus) n'est pas écrit, il se remplit du nom de l'action et de sa cible.
- Ses textes ont leur propre traduction (`machincast_cartwall.texts`) ; ses scénarios, dans `plugins/cartwall/tests/`, reprennent les fixtures du cœur, et annulent ses migrations sur la base de test à la fin de leur session.

### 14.5 Les émissions en alternance

([#609](https://github.com/dascritch/machincast/issues/609), ticket enfant de [#606](https://github.com/dascritch/machincast/issues/606), `plugins/alternation`, guide : [plugins/alternation/doc/alternance.md](../../plugins/alternation/doc/alternance.md))

- Il s'accroche à `Machin_player`, `Machin_interface` et `Machin_webserver`, les binaires qui lisent la grille, sans table ni colonne : l'alternance d'un événement méta est dans sa colonne `properties`, sous la clé `alternation` ([#607](https://github.com/dascritch/machincast/issues/607)) : `mode`, le rythme, `monthly` par défaut, `fortnightly`, `three_weekly` ou `four_weekly` ; `candidates`, les émissions qui se partagent le créneau ; `rotation`, par mois de `1` à `5`, celle de la n-ième occurrence du jour dans le mois (`rotation.week`, du 1er au 7 la 1re, du 8 au 14 la 2e…), par quinzaine de `1` à `2`, une semaine sur trois de `1` à `3`, une semaine sur quatre de `1` à `4`, depuis la semaine de la première occurrence de l'événement, d'un mois à l'autre (`rotation.cycle`), ou `null` ; `choices`, une émission pour une date, à la place de la rotation.
- Au point « grid.substitutions » ([#608](https://github.com/dascritch/machincast/issues/608)), il rend les `candidates` de chaque événement méta, hors grille, et l'émission qui joue chacune de ses occurrences : le choix de la date, sinon la rotation ; une émission qui n'est pas parmi les `candidates` est ignorée ; sans émission, l'événement méta joue lui-même.
	L'antenne, le calendrier, l'intranet et l'affichage public jouent et montrent ainsi l'émission de la semaine, sous son nom, avec sa liste ; changer l'alternance change l'empreinte de la grille de Machin player, qui recalcule les sonores à venir.
- Au point « interface.event_card » ([#611](https://github.com/dascritch/machincast/issues/611)), sa section de la fiche place sous les jours de la récurrence deux listes ([#661](https://github.com/dascritch/machincast/issues/661)) : le rythme, **Hebdomadaire** (sans le plugin), **Créneau en alternance**, **Quinzomadaire**, **Toutes les 3 semaines**, **Toutes les 4 semaines** ou **Mensuel**, et la semaine, grisée chaque semaine et en alternance ; le rythme ne se choisit qu'une fois un jour de la semaine coché (`days_changed` ; sans jour, un rythme choisi revient à « Hebdomadaire », mais ne s'enregistre pas).
	**Créneau en alternance** remplace la liste de lecture ; les émissions et spéciaux non supprimés à cocher, sauf les créneaux en alternance eux-mêmes, qui en font déjà jouer d'autres, le rythme, la rotation, par mois des cinq semaines, nommées d'après le jour de l'événement (« 1er mercredi du mois ») ou, s'il revient plusieurs jours, « 1re semaine du mois », par quinzaine des deux semaines, une semaine sur trois ou sur quatre des trois ou quatre, chacune avec son prochain passage (« 1re semaine de la quinzaine, dont le 16/12/2026 », « 1re semaine sur 3, dont le 23/12/2026 »), et les 8 prochains passages, chacun « Selon la rotation : … » ou choisi ; un choix d'une date passée est oublié à l'enregistrement.
	La liste vide d'un créneau en alternance n'est pas en anomalie, ni dans la fiche, ni dans l'onglet Événements.
	Sans émission cochée, l'enregistrement est refusé ; revenue à « Hebdomadaire », l'alternance est retirée.
	**Quinzomadaire**, **Toutes les 3 semaines**, **Toutes les 4 semaines** et **Mensuel** espacent l'événement lui-même, sans autre émission : sous la clé `alternation`, `{"frequency": "fortnightly", "week": 2}`, ou `three_weekly`, `four_weekly`, `monthly` ; la semaine, par le numéro ISO de la semaine, `((semaine ISO - 1) mod période) + 1` (par quinzaine, « Semaine impaire », `1`, et « Semaine paire », `2`), par mois la n-ième occurrence du jour (« 3e mercredi du mois ») ; la semaine proposée est celle du début de l'événement, sinon d'aujourd'hui.
	Une année de 53 semaines ISO, comme 2026, fait suivre la semaine 53 de la semaine 1 : deux semaines impaires de suite, l'espacement d'une semaine sur trois ou quatre décalé d'autant.
	Au point « grid.substitutions », `occurs` ne fait jouer l'événement que ces semaines-là ; les autres, son créneau revient à ce qui est en dessous.
	Un tableau des 12 semaines à venir, depuis le premier jour de cette semaine ([#762](https://github.com/dascritch/machincast/issues/762) ; la rotation, elle, compte les semaines ISO 8601, du lundi, quel que soit ce réglage), montre chaque passage : « Joue », « Ne joue pas », « Annulée » ou « Pas de session » ; son clic droit propose « Annuler cette session » sur un passage qui joue, « Rétablir cette session » sur un passage annulé, et « Programmer une session » sur une semaine où il ne joue pas : une copie ponctuelle de l'événement, à son horaire ce jour-là, nommée « Nom (session programmée le 23/12) », que la barre d'état annonce, comme une session annulée (`modified_grid`).
	À côté de « Émissions qui se partagent le créneau », le bouton « Créer une émission sur ce créneau partagé » demande un nom et ajoute l'émission, « Nom (à créer) », cochée ; un nom vide, déjà pris par un événement non supprimé ou par une autre émission à créer, est refusé, sous la liste.
	Elle n'est créée qu'à l'enregistrement de l'événement méta, dans sa transaction, pour ne jamais être seule sur la grille : une émission aux dates de début et de fin de l'événement méta, sans jour de récurrence, à la place de son identifiant provisoire dans l'alternance ; décochée, elle n'est pas créée.
	Une émission créée remplit le premier choix vide des prochains passages ([#661](https://github.com/dascritch/machincast/issues/661)).
	Son nom est aussi son nom public ; elle hérite de l'événement méta, tel que sa fiche vient de l'écrire, de son masquage (« Artiste et titre »), de sa fin de liste et de ses secours de fin de liste et de stream tombé ([#609](https://github.com/dascritch/machincast/issues/609)).
- Dans la fiche d'une émission qu'une alternance fait jouer, la section met à la place de l'encadré de la grille son encadré « Créneau partagé » (`grid_replacement`, `replaces_grid`, `machincast_alternation.sharing`) : « Cette émission partage le créneau « Mercredi soir », le mercredi de 20h à 21h. », dont le nom est un lien qui ouvre sa fiche ([#661](https://github.com/dascritch/machincast/issues/661)) ; les jours de récurrence de l'événement méta, ou la date de sa seule occurrence.
	Dessous, un tableau des émissions de l'alternance, par prochain passage, celle de la fiche affichée comprise, en gras : la règle de rotation qui les fait jouer (« 1er et 5e mercredi du mois », « Choisie à la main », « Hors de la rotation »), leur prochain passage d'ici six mois, et leur nom ; un double clic sur la ligne d'une autre émission ouvre sa fiche (`opens`).
- Au point « interface.events_list » ([#661](https://github.com/dascritch/machincast/issues/661)), l'onglet Événements montre, dans la colonne Récurrence, le rythme d'un événement espacé (« mardi, 1er mardi du mois ») et, pour une émission qu'une alternance fait jouer, son créneau et sa règle (« « Mercredi soir » : 2e et 4e mercredi du mois ») ; la liste vide d'un créneau en alternance n'y est pas une anomalie.
- Ses textes ont leur propre traduction (`machincast_alternation.texts`) ; ses scénarios, dans `plugins/alternation/tests/`, reprennent les fixtures du cœur.

### 14.6 Les points d'extension de Machin player

([#589](https://github.com/dascritch/machincast/issues/589), `machincast.player.plugin_points`)

- La diffusion prévient les plugins de ce qu'elle joue, par des points **notifiés** : elle ne les attend jamais, et l'erreur d'un plugin est consignée sans arrêter l'antenne.
- `player.service_start` et `player.service_stop` : le démarrage et l'arrêt de la diffusion, avec l'instant ; l'arrêt sur une erreur la donne (`error`).
- `player.grid_reread` ([#303](https://github.com/dascritch/machincast/issues/303)) : l'interface a demandé de relire la grille, après un événement ou une session créés, modifiés, annulés ou décalés, avec l'instant.
- `player.event_start` et `player.event_stop` : l'événement à l'antenne qui change, celui qui prête son nom compris (`playing` dit alors celui qu'il fait jouer), avec ses noms interne et public, sa priorité, et les heures de début et de fin de l'occurrence.
- `player.sequence_start` et `player.sequence_stop` : la séquence qui commence ou finit, avec ses noms et son événement.
- `player.sound_start` et `player.sound_stop` : le passage d'un sonore, avec son artiste, son titre, son chemin, sa durée, son événement, sa séquence et sa banque ; sa fin dit le temps joué, s'il est coupé, son erreur, et ses positions de départ et de fin réelles dans le fichier, en secondes (aucune pour un stream).
- `player.sound_start` donne aussi `public_text`, ce que la page publique affiche du passage, masquage appliqué ([#123](https://github.com/dascritch/machincast/issues/123)).
- Les heures sont en ISO 8601, avec leur décalage ; les durées et positions en secondes.
- Une fin redonne les données de son début, à l'instant de la fin.
- Dans Machin player, `Context.playing` est le dernier état publié, tel que la socket d'état le donne ([§ 5.4](#54-socket-détat), [#123](https://github.com/dascritch/machincast/issues/123), `Broadcast.live`), même sans socket : un plugin y lit le prochain sonore, les sonores à venir et l'événement suivant ; rien en simulation.
- Les données d'un point ne sont lues que si un plugin y est abonné.
- En simulation, aucun de ces points notifiés n'est appelé.
- `player.sound_gain` ([#643](https://github.com/dascritch/machincast/issues/643), `plugin_points.sound_gain`) est **demandé** avant de jouer un fichier, jamais un stream ni en simulation, avec la connexion, le sonore, sa banque, son événement et ses `properties`, sa mesure `loudness` comprise : le premier nombre répondu est le gain du sonore, en dB, borné à +20, appliqué à sa voie par un élément `volume` (« gain ») entre la mesure des blancs et l'enveloppe de volume ; sans réponse, il joue tel quel.
- `player.sound_effects` ([#644](https://github.com/dascritch/machincast/issues/644), `plugin_points.sound_effects`) est **demandé** avant de jouer un sonore, fichier ou stream, jamais en simulation, avec les données de `player.sound_gain` et `stream` : chaque description d'éléments GStreamer répondue, dans l'ordre de chargement des plugins, s'enchaîne aux autres, et le tout (`Gst.parse_bin_from_description`) s'insère dans la voie entre son gain et son enveloppe de volume (`Track.effects`) ; une description invalide est consignée (« effets du sonore « … » refusés »), et le sonore joue sans effet.
- `player.before_choice` ([#640](https://github.com/dascritch/machincast/issues/640), `machincast.player.rundown`) est **demandé** avant chaque sonore choisi dans la liste de l'événement actif, prévision des sonores à venir et simulation comprises, avec l'instant, la connexion, l'événement, sa priorité, le candidat, sa banque, sa séquence, sa durée, et `last_play`, le début du dernier passage d'un ensemble de banques, passages prévus compris.
	La première banque répondue qui fournit un sonore jouable le fait passer avant le candidat, comme un sonore inséré : la liste n'avance pas, et le candidat est choisi de nouveau au tour suivant.
	Ni la suite d'une séquence, ni un sonore inséré à la main, ni le stream d'un feed qui coupe l'antenne ne le demandent.

### 14.7 Les points d'extension de Machin indexer

([#590](https://github.com/dascritch/machincast/issues/590), `machincast.indexer.plugin_points`)

- L'indexation prévient les plugins de ce qu'elle trouve, par des points **notifiés** : l'erreur d'un plugin est consignée, et n'arrête ni le parcours ni la vérification.
- `indexer.sound_spotted` : le parcours vient d'enregistrer un nouveau fichier, en aperçu ; avec le sonore, son chemin, et la banque dont le répertoire l'a fait trouver.
- `indexer.sound_detailed` : la vérification vient d'écrire ce qu'elle a trouvé d'un sonore ; avec son état avant et après, sa durée, son artiste, son titre, ses métadonnées, le type du fichier, les silences détectés au début et à la fin, s'il a été audité, et son problème.
- Un sonore inchangé, qui n'est pas décodé de nouveau, n'en dit rien.

### 14.8 log_incident, l'avertissement d'un incident grave

([#592](https://github.com/dascritch/machincast/issues/592), `machincast.plugins.incidents`)

- Dans chaque binaire, le point **notifié** `log_incident` prévient les plugins de chaque incident sérieux consigné, sans les attendre :
	- une entrée du log de niveau « incident » (`machincast.player.saving.record`), avec sa nature, son message traduits et ce qu'elle concerne (sonore, banque, événement), et d'où vient la demande (`origin`) ;
	- une erreur du journal du binaire, de niveau ERROR ou CRITICAL, quel que soit le module qui la consigne : sa nature est le nom du module.
- Ses données : le binaire (`executable`), l'instant, le niveau (`incident`, `error` ou `critical`), la nature, le message, ce qu'il concerne (`references`) et `origin`.
- Une alerte, une information ou un avertissement n'en est pas un.
- Un plugin qui échoue à prévenir ne crée pas d'incident à son tour : ce que le journal consigne pendant qu'un abonné de `log_incident` est appelé, son échec compris, est laissé (`points.calling`).

### 14.9 Les points d'extension des fiches et des menus de l'interface

([#591](https://github.com/dascritch/machincast/issues/591), `machincast.interface.card`)

- **Sections** : chaque fiche demande, à sa première lecture, le point « interface.<genre>_card » (`event`, `bank`, `sequence`, `sound`, `feed`) ; chaque section (`CardSection`) se place au-dessus des boutons de la fiche, ou à côté de la liste de lecture de celle d'un événement (§ 14.1).
	Elle lit l'élément après la fiche, dans une transaction, la rend modifiée à chaque changement, et s'écrit dans la transaction de son enregistrement, qu'elle peut refuser.
- **Lecture** : `interface.load_<genre>` est notifié quand la fiche a lu l'élément, avec son genre, son identifiant (aucun pour un nouvel élément) et s'il est une copie.
- **Vérification** : `interface.presave_<genre>` est demandé quand la fiche est écrite, avant que l'enregistrement ne soit validé, avec sa ligne en JSON, telle qu'écrite, la fiche et sa connexion ; la première chaîne non vide d'un plugin le refuse : la fiche la signale, et rien n'est écrit.
- **Enregistrement** : `interface.save_<genre>` est notifié une fois l'élément enregistré, avec sa ligne.
	La ligne n'est lue que si un plugin est abonné à l'un de ces deux points.
- **Menu général** : `interface.menu` est demandé à l'ouverture de la fenêtre ; chaque `QMenu` ou `QAction` qu'un plugin rend se place dans la barre de menus, avant « Aide ».
- **Menu contextuel** : `interface.context_menu` est demandé au clic droit sur une ligne d'une liste de la fenêtre, avec le menu, le genre, la sélection et la ligne cliquée ; le plugin y ajoute ses entrées.
	Une liste sans autre action propose ce menu dès qu'un plugin y est abonné.
- **Colonnes d'une liste** ([#711](https://github.com/dascritch/machincast/issues/711)) : `interface.list_columns` est demandé à la construction d'une liste, avec son genre ; chaque `ListColumn` qu'un plugin rend, son titre et ses valeurs par identifiant d'élément, s'ajoute après les colonnes de la liste, sauf dans la liste des sonores, lue par pages.
	Ses valeurs se lisent à chaque lecture de la liste, dans une transaction ; leur erreur est consignée, et la colonne reste vide.
- Une réponse d'un autre type est consignée, et laissée.
- À la création de chaque plugin, la liste des points d'entrée qu'il propose est revue ([Les points d'entrée d'un nouveau plugin](developpement/plugins.md#les-points-dentrée-dun-nouveau-plugin)).

### 14.10 Les couleurs des émissions

([#628](https://github.com/dascritch/machincast/issues/628), `plugins/color_the_shows`, guide : [plugins/color_the_shows/doc/couleurs.md](../../plugins/color_the_shows/doc/couleurs.md))

- Il s'accroche à `Machin_interface`, `Machin_webserver` et `Machin_player`, et sa migration crée, à son installation, la table `color_the_shows__genres`, chaque genre avec son nom unique (64 caractères au plus) et sa couleur `#rrggbb`, d'abord « talk », « jazz », « metal » et « reggae », et la table `color_the_shows__priorities`, la couleur des spéciaux (rouge), des émissions (vert) et des fils musicaux (gris) ; sa fenêtre les nomme comme les cases du calendrier ([#981](https://github.com/dascritch/machincast/issues/981)).
- Le genre d'un événement, un au plus, est dans sa colonne `properties`, sous la clé `color_the_shows` : `{"color_the_shows": {"genre": <identifiant>}}` ; sans genre, la clé en est retirée.
- Au point « grid.event_colour » ([#635](https://github.com/dascritch/machincast/issues/635)), il répond la couleur du genre de l'événement, sinon celle de sa priorité ; rien pour un imprévu ou un secours, ni pour un événement sans genre dans un tableau d'airplay, qui ne donne pas sa priorité.
	Dans Machin player, il répond pour la grille que publie le plugin « push » ([§ 14.14](#1414-le-push-des-informations-de-lantenne), [#303](https://github.com/dascritch/machincast/issues/303)) : sa deuxième migration donne au rôle de la lecture le droit de lire ses deux tables, sans les modifier.
	Il répond de mémoire (`machincast_color_the_shows.palette`), et relit la base au plus toutes les 30 secondes, ou aussitôt après l'écriture du genre d'un événement par sa section, ou de ses réglages ; une base injoignable lui laisse sa palette.
- Au point « interface.event_card », sa section « Genre » de la fiche d'un événement, une ligne du formulaire sous « Secours d'un stream tombé », la section elle-même cachée, pour ne pas décaler la liste de lecture : « aucun genre », puis les genres par nom, chacun avec un carré de sa couleur ; elle s'enregistre avec l'événement.
- Au point « interface.list_columns » ([#711](https://github.com/dascritch/machincast/issues/711)), l'onglet Événements a, en dernière colonne, « Genre » : le nom du genre de chaque événement, vide sans genre, relu avec la liste (`machincast_color_the_shows.column`).
- La fenêtre du plugin, menu « Plugins », règle les genres, leur nom, qui s'écrit, et leur couleur, choisie dans le sélecteur de couleur qu'ouvre un clic sur sa cellule, ou Entrée ou Espace, et les couleurs des événements sans genre ; « Enregistrer » refuse un nom vide ou en double, sans tenir compte de la casse, et une couleur qui n'est pas `#rrggbb`, puis écrit tout dans une transaction : un genre retiré quitte les événements qui l'avaient.
- Ses textes ont leur propre traduction (`machincast_color_the_shows.texts`) ; ses scénarios, dans `plugins/color_the_shows/tests/`, reprennent les fixtures du cœur, et appliquent ses migrations sur la base de test à chaque scénario qui les demande, pour repartir de ses valeurs par défaut.

### 14.11 Un emoji pour une banque

([#505](https://github.com/dascritch/machincast/issues/505), `plugins/bank_as_an_emoji`, guide : [plugins/bank_as_an_emoji/doc/banque-emoji.md](../../plugins/bank_as_an_emoji/doc/banque-emoji.md))

- Il s'accroche à `Machin_interface`, sans table ni colonne : l'emoji d'une banque est dans les premiers caractères de son nom interne, suivi d'une espace, « 🌟 Publicités » ; les tableaux d'airplay et des sonores à venir, qui montrent le nom interne, le montrent avec lui.
- Un emoji est une suite de pictogrammes, avec leurs sélecteurs de variante, leurs teintes de peau, leurs liants et leurs étiquettes (`names.split`) ; un nom qui ne commence pas par un emoji suivi d'une espace n'en a pas.
- Au point « interface.bank_card », sa section remplace, dans la ligne « Nom interne » de la fiche, le champ du nom interne par le bouton de l'emoji (« Emoji… » sans emoji), « ✕ » qui le retire, puis le nom sans son emoji ; le champ de la fiche, caché, garde le nom complet, que la fiche vérifie, copie et enregistre comme avant, et son libellé, son raccourci et ses signalements d'erreur passent au nom sans emoji.
- Le bouton lance, détaché, le sélecteur d'emojis de KDE, `plasma-emojier`, qui copie l'emoji choisi dans le presse-papiers et reste ouvert : pendant dix minutes, ou jusqu'au choix suivant, chaque emoji copié devient celui de la banque (`picker.KdePicker`) ; sous Wayland, il arrive quand la fiche retrouve le focus.
	Sans `plasma-emojier`, ou s'il ne se lance pas, une grille des emojis proposés s'ouvre sous le bouton, avec un champ où coller tout autre emoji, validé par Entrée (`picker.EmojiGrid`).
	Ce qui n'est pas un emoji, copié hors d'un choix ou collé, est ignoré.
- Un emoji sans nom laisse le nom interne vide, que la fiche refuse.
- Ses textes ont leur propre traduction (`machincast_bank_as_an_emoji.texts`) ; ses scénarios, dans `plugins/bank_as_an_emoji/tests/`, reprennent les fixtures du cœur.

### 14.12 Le station ID régulier

([#460](https://github.com/dascritch/machincast/issues/460), `plugins/timely_station_id`, guide : [plugins/timely_station_id/doc/station-id.md](../../plugins/timely_station_id/doc/station-id.md))

- Il s'accroche à `Machin_player` et à `Machin_interface`, sans table ni colonne : ses réglages sont la section `[plugins.timely_station_id]` de `machincast.toml`, `bank`, la banque des station ID, `watched`, les autres identifiants de la station, des banques dont un passage compte comme un station ID, `minimum` et `maximum`, en minutes (12 et 18 par défaut), et `placement`, `before` (par défaut) ou `after` ; des réglages refusés sont consignés, et aucun station ID n'est inséré.
- Au point « player.before_choice » ([#640](https://github.com/dascritch/machincast/issues/640)), dans un événement dont la colonne `properties` a `{"timely_station_id": true}`, il répond la banque des station ID quand le dernier passage de l'une des banques, prévus compris, date du maximum ou plus, ou, avec `before`, du minimum ou plus et que le candidat ferait dépasser le maximum ; sans passage connu, aussitôt.
	Un candidat fourni par l'une de ces banques passe tel quel ; une banque introuvable est consignée une fois.
- Au point « interface.event_card », la case « Station ID régulier » de la fiche d'un événement, une ligne du formulaire sous « Secours d'un stream tombé », la section elle-même cachée ; son infobulle dit la banque et l'écart réglés.
- Au point « interface.plugin_window », sa fenêtre, menu « Plugins » (`machincast_timely_station_id.settings`) : la banque des station ID, parmi les banques non supprimées (une banque réglée introuvable reste proposée), les autres identifiants de la station, cochés, le minimum et le maximum, en minutes, de 1 à 120, et le placement ; « Enregistrer » refuse des réglages invalides, puis remplace la section `[plugins.timely_station_id]` du fichier de configuration, qui garde ses commentaires et ses autres sections.
	La prochaine simulation les prend aussitôt (elle est lancée par `Machin player --simulation`, qui charge le plugin et ses réglages), comme l'infobulle de la fiche ; Machin player à son prochain démarrage.
- Ses textes ont leur propre traduction (`machincast_timely_station_id.texts`) ; ses scénarios, dans `plugins/timely_station_id/tests/`, reprennent les fixtures du cœur.

### 14.13 La normalisation du niveau

([#43](https://github.com/dascritch/machincast/issues/43), `plugins/loudness_normalization`, guide : [plugins/loudness_normalization/doc/normalisation.md](../../plugins/loudness_normalization/doc/normalisation.md))

- Il s'accroche à `Machin_player`, `Machin_indexer` et `Machin_interface`, sans table ni colonne : ses réglages sont la section `[plugins.loudness_normalization]` de `machincast.toml`, `target`, la sonie visée en LUFS, de −40 à −5 (−23 par défaut), et `ceiling`, le plafond de crête en dBFS, de −12 à 0 (−1 par défaut) ; des réglages refusés sont consignés, et aucun gain n'est appliqué.
	`mode = "peak"`, le « maximum de dynamique » ([#677](https://github.com/dascritch/machincast/issues/677), `mode`, « loudness » par défaut) : sans sonie visée, le gain d'un sonore est le plafond moins sa crête mesurée, 0 sans crête mesurée ; une banque qui a sa propre cible la garde.
- Le gain d'un sonore est la cible moins sa sonie intégrée (`properties` → `loudness`, [#642](https://github.com/dascritch/machincast/issues/642)), 0 sans sonie mesurée, plus son ajustement manuel (`properties` → `loudness_normalization` → `gain`, en dB), borné pour que sa crête mesurée, gain compris, reste sous le plafond ; sans crête mesurée, rien ne le borne.
- Au point « player.sound_gain » ([#643](https://github.com/dascritch/machincast/issues/643)), il répond ce gain ; sans le plugin, Machin player joue les sonores tels quels.
- Au point « indexer.sound_detailed », après un audit complet qui a mesuré le sonore : un ajustement manuel au-delà de la plus forte valeur qui garde la crête sous le plafond y est ramené, au demi-décibel inférieur, le pas du curseur de la fiche, dans la propre connexion du plugin, au rôle de l'indexation, et une ligne « incident », « niveau ajusté », le dit au log, au nom du sonore.
- Une banque peut avoir sa propre cible et son propre plafond, chacun activable (`properties` → `loudness_normalization` → `target`, `ceiling`) : ils remplacent ceux du plugin pour les sonores qu'elle fournit, à l'antenne ; l'ajustement manuel d'un sonore est borné par le plafond le plus strict, celui du plugin ou de chaque banque qui le contient, dans sa fiche comme dans Machin indexer.
- Au point « interface.sound_card », l'encart « Niveau » de la fiche d'un sonore, dépliable comme ses autres encarts, et retenu déplié ou replié avec eux, juste sous l'encart « Fichier » ; la section elle-même est cachée, et un stream n'a pas d'encart « Niveau », comme pas d'encart « Fichier » : sa mesure, ou « Pas encore mesuré », son ajustement manuel, une case « Ajustement manuel » et un curseur de −20 à +20 dB par demi-décibel, au plus la valeur qui garde la crête sous le plafond, arrondie au demi-décibel inférieur, grisé quand la case est décochée, et le gain appliqué, puis celui de chaque banque qui a ses propres réglages ; l'ajustement s'enregistre avec le sonore, la case décochée ou 0 retirant la clé du plugin.
- Au point « interface.bank_card », l'encart « Niveau » de la fiche d'une banque, déplié par défaut, qui se replie d'un clic sur son titre et reste replié pour le compte, dans les réglages des vues (`fiche-banque/encarts-replies`) : « Sonie visée propre à la banque » et « Plafond de crête propre à la banque », chacun avec sa case et son curseur, grisé sur le réglage du plugin quand la case est décochée ; ils s'enregistrent avec la banque, la clé du plugin retirée sans l'un ni l'autre.
- Au point « interface.plugin_window », sa fenêtre : la sonie visée et le plafond de crête, chacun par un curseur au demi-décibel, écrits dans `[plugins.loudness_normalization]` ; la fiche les prend aussitôt, Machin player et Machin indexer à leur prochain démarrage.
	Une liste « Préréglage » les remplit ([#677](https://github.com/dascritch/machincast/issues/677), `settings.PRESETS`) : « UER/EBU R128 : sonie −23 LUFS, plafond −1 dBFS », « Maximum de dynamique : crête au plafond de −1 dBFS, sans sonie visée », ou « Personnalisé », qu'elle montre dès que les réglages s'écartent d'un préréglage ; la case « Sonie visée », décochée, est le maximum de dynamique, écrit `mode = "peak"`.
	« Enregistrer » écrit les réglages dans `machincast.toml`, puis met à jour le gain rangé de chaque sonore mesuré dans un fil de travail (`machincast_loudness_normalization.regain`), sans figer l'interface ([#959](https://github.com/dascritch/machincast/issues/959)).
	La mise à jour se fait par lots de 500 sonores (`gain.BATCH`), chacun dans sa transaction, qui n'attend un verrou tenu par une autre transaction que 2 secondes (`gain.LOCK_TIMEOUT`) : l'antenne n'attend jamais plus longtemps, et ne dépend pas de cette mise à jour.
	Seuls les sonores dont le gain change sont réécrits.
	La fenêtre montre « Changements dans les paramètres des Sonores » et une barre de progression de l'avancée en base, puis se ferme à la fin.
	À la fin d'un enregistrement réussi, la barre d'état de la fenêtre principale garde le rappel de relancer la diffusion et l'indexation.
	Si la base est injoignable ou qu'un verrou dépasse son délai, elle reste ouverte, dit « Les gains ne peuvent être mis à jour : » et pourquoi, et « Enregistrer » redevient disponible ; les réglages, déjà écrits dans `machincast.toml`, restent écrits.
- Ses textes ont leur propre traduction (`machincast_loudness_normalization.texts`) ; ses scénarios, dans `plugins/loudness_normalization/tests/`, reprennent les fixtures du cœur.

### 14.14 Le push des informations de l'antenne

([#123](https://github.com/dascritch/machincast/issues/123), [#665](https://github.com/dascritch/machincast/issues/665), `plugins/push`, guide : [plugins/push/doc/push.md](../../plugins/push/doc/push.md))

- Il s'accroche à `Machin_player` et à `Machin_interface`, sans table ni colonne à lui : destinations et publications sont des paramètres de la table `parameters` ([§ 3.1](#parameters)), portées `push_destination` et `push_publication` (`machincast_push.model`).
	Un réglage absent ou invalide prend sa valeur par défaut.
- Une destination dit où et comment envoyer : `label`, son nom, `transport` (`http`, `implant`, ou `local`, le test local, qui écrit les documents dans `/tmp/machincast-push-<compte>/<destination>`, un répertoire par compte, d'un coup, par un renommage, sans rien envoyer, pour les essais du technicien et des scénarios ; un nom de fichier qui en sortirait est refusé), `url`, `method` (`POST` ou `PUT`), `authentication` (`none`, `basic`, `bearer` ou `headers`), `username`, `headers` (les noms des en-têtes libres), `attempts` (de 1 à 10, 3 par défaut), `delay` (l'attente entre deux tentatives, de 0 à 300 secondes, 10 par défaut), `implant` et `public_key` ; ses secrets, chiffrés : `password`, `token`, `headers` (la valeur de chaque en-tête libre), `private_key` et `implant_token`.
- Une publication dit quoi envoyer, quand, et à qui : `enabled`, `trigger` (`on_air`, à chaque changement d'événement ou de titre ; `grid`, à chaque changement de la grille, et chaque heure, [#303](https://github.com/dascritch/machincast/issues/303)), `destinations` (leurs noms) et `documents`, chacun `filename`, `template`, `source` (`template`, le document rendu, ou `file`, le chemin absolu d'un fichier du poste que donne le template, lu tel quel, 10 Mio au plus, comme l'image de l'émission en cours), `content_type` et `encoding` (`utf-8`, `iso-8859-15`, `iso-8859-1`, `windows-1252` ou `ascii`).
	Une destination sert à plusieurs publications, et une publication pousse plusieurs documents à plusieurs destinations, à chaque déclenchement.
- Aux points « player.event_start » et « player.sound_start », Machin player attend 2 secondes, le temps de publier son nouvel état, puis lit destinations, publications et antenne (`machincast_push.antenna`) : le titre en cours et les titres passés de l'airplay, avec le texte de la page publique, masquage appliqué ; le prochain sonore, les sonores à venir et l'événement suivant, de `Context.playing`, masqués comme la page publique les masquerait ; les événements passés, de l'airplay.
	Les changements rapprochés ne font qu'un envoi.
- Il rend les documents de chaque publication active déclenchée par l'antenne, dans un bac à sable (`jinja2.sandbox`), une variable inconnue étant une erreur ; vers chacune de ses destinations ne partent que les documents qui ont changé depuis leur dernier envoi réussi à cette destination.
	Balises : `event(rang)` et `title(rang)`, 0 pour celui en cours, -1 pour le suivant, 1 pour le précédent, chacun avec `name`, `public_name`, `internal_name`, `artist`, `title`, `start`, `end` et `duration`, vide pour un rang inconnu ; `now` ; `channel`, le nom de la publication.
	Filtres, en plus de ceux de Jinja2 : `xml`, `json`, `charset("iso-8859-15")`, `hour`, `iso` et `date`.
	Un document qui ne se rend pas est un incident de sa publication ; les autres partent.
- La grille antenne ([#303](https://github.com/dascritch/machincast/issues/303)) : les publications déclenchées par `grid` se rendent au point « player.service_start », au point « player.grid_reread », 2 secondes après, et chaque heure, pour suivre les jours qui passent ; comme les autres, elles ne partent que si elles ont changé.
	Leurs templates ont `hour_grid()`, la grille en grille horaire, comme l'agenda de l'intranet ([#715](https://github.com/dascritch/machincast/issues/715), [§ 13](#13-intranet-et-api)) : un document HTML autonome, aux couleurs des émissions, des semaines entières, du premier jour de la semaine au dernier ([#762](https://github.com/dascritch/machincast/issues/762)), de la semaine en cours à celle du dernier jour publié, les jours passés de la semaine en cours gardant leurs émissions ([#760](https://github.com/dascritch/machincast/issues/760), `antenna.week_shows`, `Antenna.week_shows`) : les jours publiés disent jusqu'où va la grille, pas d'où elle part, et `grid()` ne change pas, « (rediffusion du 02/12/2026) » après le nom d'une rediffusion signalée, et, sous le nom, la valeur des champs de métadonnées donnés, `hour_grid("podcast")`, et, avec `details=True`, les heures et la priorité dans chaque bloc ([#717](https://github.com/dascritch/machincast/issues/717)), et, avec `link="site"`, le nom d'un champ de métadonnées, le bloc entier d'une émission dont ce champ a une adresse `http://` ou `https://` en est le lien, `<a class="lien">` au nom de l'émission, ses métadonnées en texte, une autre valeur ignorée sans erreur ([#761](https://github.com/dascritch/machincast/issues/761), `hour_grid.web_address`) ; le modèle « Grille, en grille horaire (HTML) » l'écrit dans `grille_horaire.html`, avec `link="site"`.
	Leurs templates ont `grid()`, les émissions et les spéciaux de la grille (`antenna.grid_shows`), du premier jour de la semaine en cours, lundi ou dimanche ([#762](https://github.com/dascritch/machincast/issues/762)), ce qui a déjà été diffusé compris, au dernier des jours à venir que règle la publication, `days`, de 1 à 92, 14 par défaut, du début du jour ([#760](https://github.com/dascritch/machincast/issues/760)) : une session finie avant ce lundi n'y est pas ; ils sont triés par début, sans les sessions annulées ni le fil musical, une session décalée à sa nouvelle heure ; chacun avec `name` (son nom public, sinon son nom interne), `public_name`, `internal_name`, `priority` (`show` ou `special`), `start`, `end`, `event` (son identifiant), `uid`, l'identifiant stable de la session, `<événement>-<début en UTC>@machincast`, `colour`, la couleur « #rrggbb » que donne un plugin au point « grid.event_colour » ([§ 14.10](#1410-les-couleurs-des-émissions)), et `text_colour`, le texte noir ou blanc le plus lisible dessus, tous deux vides sans plugin qui réponde.
	La fenêtre ne montre « Grille publiée », le nombre de jours, que pour le déclencheur de la grille ; le modèle « Grille, en HTML » colore chaque ligne de la couleur de son émission.
	Une publication de la grille peut signaler les rediffusions (`reruns`, décoché par défaut, « Signaler les rediffusions » dans la fenêtre, [#664](https://github.com/dascritch/machincast/issues/664)) : `show.rerun` est alors, pour une rediffusion, le début de la session rejouée (`Event.replaying`), vide sinon ; les modèles « Grille, en iCalendar » et « Grille, en HTML » écrivent « (rediffusion du 02/12/2026) » après son nom, celui de l'émission rediffusée, celle qu'un créneau en alternance y a fait jouer.
	`show.metadata` et `event(rang).metadata` sont les métadonnées de l'événement, que donne un plugin au point « grid.event_metadata » ([§ 14.17](#1417-les-métadonnées), [#649](https://github.com/dascritch/machincast/issues/649)), un champ sans valeur vide ; l'antenne d'exemple a les valeurs de la radio.
	Filtres de la grille : `short_date`, le jour dans la langue de MachinCast, `ics`, le texte échappé pour iCalendar (`\`, `;`, `,` et les retours à la ligne), et `ics_date`, l'heure iCalendar en UTC, `20261201T060000Z`.
	Un document de type `text/calendar` a ses lignes finies par CRLF, sans ligne vide, et pliées à 75 octets, comme le veut la RFC 5545 (`rendering.fold`).
	Un agenda d'ordiphone, Nextcloud ou Google Agenda s'abonnent au calendrier par l'adresse où une destination le publie.
- Chaque destination envoie dans son propre fil, l'un après l'autre : rien n'attend l'antenne ni les autres destinations.
	En HTTP, une tentative fait une demande par document, à l'adresse où `{filename}` devient le nom du fichier, par la méthode de la destination, avec le type de contenu du document et l'authentification, 10 secondes au plus chacune, jusqu'à la première réponse qui n'est pas 2xx.
	Après ses tentatives, un envoi abandonné est un incident au log, `push failed`, « “rds”: onair: onair.xml: HTTP 503 », une fois par heure au plus et par destination tant qu'elle échoue ; un envoi réussi la remet à zéro, et les documents d'un envoi abandonné repartent au déclenchement suivant.
	« player.service_stop » arrête les fils, sans nouvelle tentative.
	Une destination enregistrée dans l'interface vaut sans redémarrer Machin player ([#788](https://github.com/dascritch/machincast/issues/788), `Pusher.deliver_queued`, `Pusher.current`) : un envoi de la file relit sa destination en base avant chaque tentative, et part à l'adresse, par l'implant et avec les secrets enregistrés à ce moment ; supprimée, l'envoi est abandonné, sans incident.
	La file d'une destination garde un envoi par publication : un envoi plus récent s'y fond, le plus récent de chaque fichier (`pushing.merged`) ; une destination qui échoue n'accumule pas d'envois vers une adresse périmée.
	Ce qui est envoyé se retient avec la destination telle qu'elle était (`Pusher.sent`) : une destination modifiée reçoit de nouveau tous les documents de ses publications au déclenchement suivant, même ceux qui n'ont pas changé.
- Au point « interface.plugin_window », sa fenêtre (`machincast_push.window`), en deux onglets, les destinations d'abord, puis les publications qui les choisissent.
	Chaque onglet cache son formulaire, et dit de créer ou de choisir une destination ou une publication, tant qu'aucune n'est choisie : rien ne se règle avant.
	Une destination a le nom que l'équipe lui donne, `label`, « site web », d'où se tire sa clé en base, `site_web` (`model.slug`) ; les listes la montrent sous ce nom.
	« ❌ Supprimer » demande confirmation ([#983](https://github.com/dascritch/machincast/issues/983)) : pour une destination, la question dit les publications qui lui envoient leurs documents (`model.senders`) ; pour une publication, que ses documents et leurs templates sont supprimés avec elle.
	« Générer l'implant PHP… » n'est actif qu'avec une destination choisie, relit la clé des secrets de `machincast.toml`, que `./install.sh` a pu écrire après l'ouverture de l'interface, et dit dans une fenêtre où le script est écrit, ou pourquoi il ne l'est pas.
	« Publications » (`publications_tab`) : les publications, leur déclencheur, leurs destinations cochées, leurs documents, chacun ajouté vide ou d'un modèle (`examples`) : l'antenne en XML, la grille en iCalendar ou en HTML, et le template du document choisi, éditable dans la fenêtre ou dans l'éditeur de texte du poste, par un fichier temporaire que la fenêtre relit ; « Tester les documents » les rend sur une antenne d'exemple, et montre celui qui est choisi, ou l'erreur, son document et sa ligne ; « Tester l'envoi » envoie ces documents d'exemple, et « Refaire l'envoi » ceux de l'antenne du moment (la base, et la première ligne de la socket d'état si Machin player diffuse ; la grille pour une publication de la grille), à chaque destination cochée, une seule tentative chacune, dans un fil, même pour une publication désactivée ; « Enregistrer » refuse un nom de fichier vide, en double, ou que l'implant d'une destination cochée refuserait.
	« Destinations » (`destinations_tab`) : « Tester la destination » envoie à la destination telle qu'elle est montrée le document d'essai `machincast_test.json`, `{"machincast": "test", "time": …}`, une seule tentative, dans un fil, et dit dans une fenêtre si la communication passe ; les destinations et leurs réglages, dont seuls ceux du mode d'envoi et de l'authentification choisis sont montrés, les autres masqués (un implant PHP n'a ni méthode, ni authentification, ni mot de passe, ni jeton, ni en-têtes) ; un secret enregistré n'est jamais réaffiché, son champ vide le garde ; « Enregistrer » refuse un secret sans clé.
	Un document lu d'un fichier du poste ne montre pas d'encodage.
- L'implant PHP ([#665](https://github.com/dascritch/machincast/issues/665), `machincast_push.implant`) : une destination au mode d'envoi `transport = "implant"` dépose les documents, sous leurs noms de fichier, à côté d'un script PHP d'un seul fichier, que génère « Générer l'implant PHP… », `implant_machincast_XXXX.php`, `XXXX` étant 4 caractères `\w` au hasard ; tous les documents d'une publication partent dans un seul envoi.
	La génération crée une paire de clés Ed25519 (bibliothèque Python `cryptography`) et un jeton de 8 caractères `\w` : la clé privée et le jeton sont des secrets de la destination, `private_key` et `implant_token` ; la clé publique et le nom du script, `public_key` et `implant`, ses réglages en clair ; le script embarque la clé publique et le jeton, et s'écrit dans le répertoire choisi, inscrit à la liste des fichiers de MachinCast.
	Générer de nouveau change la clé et le jeton : l'ancien script n'accepte plus rien.
	Le script porte sa version, `implant.VERSION`, 2 ([#781](https://github.com/dascritch/machincast/issues/781)), qui ne change qu'avec lui, `implant.CHANGES` disant pourquoi, et dont `push.feature` garde l'empreinte SHA-256 du modèle : changer le script sans changer de version fait échouer ce scénario ; il la donne dans l'en-tête `X-MachinCast-Implant-Version` de sa réponse à un envoi authentifié réussi, et à lui seul ; un implant qui ne la donne pas est de la version 1, `implant.FIRST_VERSION`.
	La destination garde la version de l'implant généré pour elle, `implant_version`, réglage en clair ; une destination enregistrée sans elle, avec un implant, est de la version 1.
	Un implant plus ancien que `implant.VERSION` (`Destination.outdated`) se signale au point « interface.plugin_notice », « implant PHP à regénérer : <destinations> » (`machincast_push.notice`), et dans l'onglet, dont la note dit sa version, celle du plugin et ce qu'apportent les versions venues depuis, et dont le bouton devient « Regénérer l'implant PHP… ».
	« Tester la destination » dit la version que donne l'implant posé, « implant PHP version 2 », ou de le regénérer et de le remplacer s'il est plus ancien.
	L'onglet montre le nom du script, sélectionnable, et « Copier le nom du script » le met dans le presse-papiers, pour le coller à la fin de l'adresse ; « Tester la destination » d'un implant qui répond 404, à une adresse qui ne finit pas par ce nom, dit de l'y ajouter.
	Un envoi est un POST à l'adresse du script, son jeton pour seul argument, `?XXXXXXXX`, au corps JSON `{"files": {"onair.xml": "<base64>"}}`, avec `X-MachinCast-Time`, l'heure de l'envoi en secondes Unix, et `X-MachinCast-Signature`, la signature Ed25519, en base64, de « heure, saut de ligne, corps ».
	Le script répond 405 à une autre méthode ; 403 à un autre argument, un autre jeton, une signature fausse ou à plus de 300 secondes de son horloge ; 413 à un corps de plus de 10 Mio ; 400 à un corps sans fichier, ou à un nom de fichier qui ne suit pas `\w{4,16}\.(xml|json|html|svg|csv|jpg|ics)` : il n'écrit rien tant que tout n'est pas valide, puis remplace chaque fichier d'un coup, par un renommage, dans son propre répertoire, et répond 200.
- Les autres modes d'envoi ont leurs tickets : sftp ([#679](https://github.com/dascritch/machincast/issues/679)), Samba ([#680](https://github.com/dascritch/machincast/issues/680)), NFS ([#681](https://github.com/dascritch/machincast/issues/681)), AWS S3 ([#682](https://github.com/dascritch/machincast/issues/682)), e-mail ([#683](https://github.com/dascritch/machincast/issues/683)), BlueSky ([#684](https://github.com/dascritch/machincast/issues/684)), Mastodon ([#685](https://github.com/dascritch/machincast/issues/685)) et Signal ([#686](https://github.com/dascritch/machincast/issues/686)) ; les incidents par e-mail ([#687](https://github.com/dascritch/machincast/issues/687), [#688](https://github.com/dascritch/machincast/issues/688)).
- Ses textes ont leur propre traduction (`machincast_push.texts`) ; ses scénarios, dans `plugins/push/tests/`, reprennent les fixtures du cœur, et envoient à un serveur HTTP local.

### 14.15 Les rediffusions

([#664](https://github.com/dascritch/machincast/issues/664), `plugins/rerun`, guide : [plugins/rerun/doc/rediffusion.md](../../plugins/rerun/doc/rediffusion.md))

- Il s'accroche à `Machin_player`, `Machin_interface` et `Machin_webserver`, les binaires qui lisent la grille, sans table ni colonne : une rediffusion est un événement, sa colonne `properties` a, sous la clé `rerun`, `source`, l'émission ou le spécial rediffusé, `offset`, de `0` (le même jour) à `15` jours après la session rejouée, et `sounds`, s'il en rejoue les mêmes sonores, `true`, ou la liste, `false`.
- Au point « grid.substitutions », son occurrence qui commence un jour rejoue la session de sa source qui a commencé `offset` jours avant (`Substitution.replaying`, [#691](https://github.com/dascritch/machincast/issues/691)) : jouée par ce qui l'a jouée, l'émission qu'un créneau en alternance y a fait jouer ([§ 14.5](#145-les-émissions-en-alternance)), sous son nom, avec ses réglages ; elle ne joue pas après une session sautée, ou un jour que sa source, espacée, ne joue pas ; avec `sounds`, les mêmes fichiers, dans le même ordre ([§ 4.3](#43-liste-de-lecture-dun-événement), [#692](https://github.com/dascritch/machincast/issues/692)).
- Au point « interface.event_card », sa section « Rediffusions » de la fiche d'un événement (`machincast_rerun.section`) : une ligne par rediffusion, le jour, de « Le même jour » à « J+15 (mardi) », nommé d'après le jour de la source quand elle n'en a qu'un, l'heure, « Ses mêmes sonores » ou « Sa liste, tirée de nouveau », et « Après chaque session » ou « Une seule fois, après la session du … », l'une de ses huit prochaines sessions non sautées.
	À l'enregistrement de la source, dans sa transaction, chaque ligne crée ou met à jour son événement : « Matinale ® J+1 », toujours marqué « ® » ([#701](https://github.com/dascritch/machincast/issues/701)), « Matinale ® J+1 2 » pour une seconde du même décalage, de la priorité de la source, sans nom public ni liste, au jour de la première session de la source, ou de la session choisie, décalé, à son heure, de la durée d'une session de la source, aux jours de la source décalés, ou sans jour ; une ligne retirée supprime le sien.
	Seule une émission ou un spécial, avec un début, se rediffuse ; l'enregistrement est refusé si une rediffusion chevauche, sur les douze semaines à venir, un événement de même priorité ou plus haute, sa source et les autres rediffusions comprises (`machincast_rerun.checking`), « La rediffusion du 08/12/2026 à 21:00 chevauche « Journal », de même priorité ou plus haute. ».
- Dans la fiche d'une rediffusion, la section fixe ses réglages (`replaces_settings`, [#693](https://github.com/dascritch/machincast/issues/693)) et dit « Rediffusion de « Matinale », J+1 (mardi) : ses mêmes sonores. Ses réglages sont ceux de la session rejouée. », le nom de la source un lien qui ouvre sa fiche.
- Au point « interface.events_list », l'onglet Événements donne la récurrence d'une rediffusion, « Rediffusion de « Matinale », J+1 », et sa liste vide n'y est pas une anomalie.
- Ses textes ont leur propre traduction (`machincast_rerun.texts`) ; ses scénarios, dans `plugins/rerun/tests/`, reprennent les fixtures du cœur, et chargent le plugin `alternation` pour un créneau en alternance.

### 14.16 Le calendrier

([#662](https://github.com/dascritch/machincast/issues/662), `plugins/calendar`, guide : [plugins/calendar/doc/calendrier.md](../../plugins/calendar/doc/calendrier.md))

- Il s'accroche à `Machin_interface` seul, sans table ni colonne : au point « interface.plugin_window », sa fenêtre (`machincast_calendar.window`) exporte le planning des émissions et des spéciaux, sans fil musical ni secours, lu dans la grille au rôle de l'interface (`machincast_calendar.planning`), les événements supprimés compris pour leurs sessions d'avant leur suppression.
- Elle demande la présentation, « Par semaine » (une colonne par jour, du premier jour de la semaine au dernier, [#762](https://github.com/dascritch/machincast/issues/762), chaque semaine sur sa page en PDF) « Par jour » (un tableau par jour : début, fin, émission) ou « Semaine type » ([#817](https://github.com/dascritch/machincast/issues/817), voir plus bas) ; les noms, « Noms publics » (le nom public, sinon le nom interne) ou « Noms internes » ; « Inclure les sessions annulées », décochée, chacune marquée « (annulée) » ; « Indiquer les rediffusions », cochée, « (rediffusion du 02/12/2026) » ; « Couleurs des émissions », cochée ; les dates, « Du » et « Au » ; et le format, PDF, HTML ou CSV.
- Les dates proposées sont les quatre semaines qui commencent le premier jour de la semaine en cours, lundi ou dimanche ([#762](https://github.com/dascritch/machincast/issues/762)) ; les dates possibles vont du jour le plus ancien que garde la base, `database.retention` jours en comptant aujourd'hui, à autant de jours après aujourd'hui.
- Le planning est celui que joue la grille : un créneau en alternance ([§ 14.5](#145-les-émissions-en-alternance)) a les noms de l'émission que la rotation y fait jouer, une rediffusion ([§ 14.15](#1415-les-rediffusions)) ceux de l'émission rediffusée et le début de la session rejouée (`Event.replaying`) ; la couleur d'une session est celle qu'un plugin donne au point « grid.event_colour » ([§ 14.10](#1410-les-couleurs-des-émissions)), avec le texte noir ou blanc le plus lisible dessus.
- « Par semaine », le HTML est la grille horaire de l'agenda de l'intranet ([#715](https://github.com/dascritch/machincast/issues/715), `hour_grid.document`), les options comprises : les noms choisis, une session annulée hachurée et marquée « (annulée) », les rediffusions marquées, les couleurs, les métadonnées sous le nom, et, avec « Heures et priorité dans les blocs, par semaine », décochée par défaut et gardée avec les réglages, les heures et la priorité de chaque bloc ([#717](https://github.com/dascritch/machincast/issues/717)) ; son PDF est cette page, imprimée par le moteur web de Qt (`QWebEnginePage.printToPdf`, `machincast_calendar.printing`), une semaine par page, A4 à l'italienne.
- Un jour du calendrier commence à l'heure de `grid.day_start` ([#817](https://github.com/dascritch/machincast/issues/817), `week.day_start`) : les sessions de la période sont celles qui commencent du début du premier jour à celui qui suit le dernier (`planning.sessions`, `plan(…, day_start)`) ; la grille horaire commence à cette heure (`hour_grid.weeks`), « Par jour » regroupe les sessions par jour du calendrier (`week.grid_day`), et la colonne « Jour » du CSV dit ce jour, les heures restant celles de l'horloge : à 4 h, une session du lundi à 2 h est du dimanche.
- « Semaine type » ([#817](https://github.com/dascritch/machincast/issues/817)) est la vue du même nom du calendrier de l'interface ([#757](https://github.com/dascritch/machincast/issues/757)) : les blocs de `interface.calendar.typical_blocks` sur les sept jours d'une semaine sans dates (`planning.typical_days`), émissions et spéciaux seulement (`planning.typical_sessions`), en une seule grille horaire (`hour_grid.typical_week`, jours sans dates : « lundi »), au titre « Semaine type ».
	Un bloc seul sur son créneau prend la part de la largeur de la case de son jour que lui donne un plugin, la moitié pour 0.5 ([#856](https://github.com/dascritch/machincast/issues/856), `EventNote.share` et `slots_share`, `Exported.share`) : le cœur n'a pas de règle, celle de « une fois toutes les 4 semaines » est au plugin d'alternance (`machincast_alternation.notes`).
	Un bloc qui en côtoie déjà un autre garde sa place.
	En PDF, la police du texte des blocs est réduite (`@media print` de `document.css`) : le nom, ses heures, sa récurrence et ses métadonnées.
	Un bloc dit sa récurrence sous son nom quand ce n'est pas « Chaque semaine ».
	Elle s'exporte en HTML et en PDF, comme « Par semaine », options comprises, mais pas en CSV ; les dates de la fenêtre ne se choisissent pas, et le fichier proposé est `planning-typical-week`.
- « Par jour », le PDF est le HTML imprimé par Qt (`QTextDocument`, `QPdfWriter`), en A4, à la française ; le CSV a une session par ligne, séparée par des points-virgules : `Jour;Début;Fin;Émission;Priorité;Rediffusion du;Annulée;Couleur`, sans présentation à choisir.
- « Métadonnées à montrer » ([#649](https://github.com/dascritch/machincast/issues/649)) : une case par champ que donne un plugin au point « grid.event_metadata » ([§ 14.17](#1417-les-métadonnées)), sans case sans plugin ; en HTML et en PDF, sous le nom, la valeur de chaque champ coché, un lien cliquable (`http://`, `https://`), une adresse e-mail (`mailto:`), une image du poste (un chemin absolu d'une image, de 32 pixels de haut) ou un texte ; en CSV, une colonne par champ coché, sous son nom.
- « Garder ces réglages pour les prochains exports », cochée par défaut, garde à chaque export réussi la présentation, les noms, les sessions annulées, les rediffusions, les couleurs, les métadonnées montrées, le format et la durée de la période, en jours, dans la table `parameters` ([§ 3.1](#parameters)), portée `calendar`, nom `export`, sans secret (`machincast_calendar.settings`) ; la fenêtre les reprend à son ouverture, la période repartant du premier jour de la semaine en cours, que dit l'infobulle de la case.
	Décochée, seul ce refus est gardé, `{"keep": false}`, et la fenêtre propose de nouveau les réglages par défaut.
	Un réglage absent ou invalide prend sa valeur par défaut.
- « Exporter… » demande où écrire le fichier, dont l'extension suit le format ; il s'inscrit à la liste des fichiers de MachinCast, et un fichier du même nom qui n'y est pas n'est pas remplacé.
- Ses textes ont leur propre traduction (`machincast_calendar.texts`) ; ses scénarios, dans `plugins/calendar/tests/`, chargent aussi les plugins `alternation` et `rerun`.

### 14.17 Les métadonnées

([#649](https://github.com/dascritch/machincast/issues/649), `plugins/metadata`, guide : [plugins/metadata/doc/metadonnees.md](../../plugins/metadata/doc/metadonnees.md))

- Il s'accroche à `Machin_interface` et à `Machin_player`, sans table ni colonne à lui : chaque champ est un paramètre de la table `parameters` ([§ 3.1](#parameters)), portée `metadata_field`, nommé de son nom interne, avec `kind` (`url`, `text`, `image` ou `email`), `inherit`, s'il prend la valeur de la radio quand une émission n'a pas la sienne, `value`, la valeur de la radio, et `position`, son rang ; le répertoire des documents est le paramètre `directory` de la portée `metadata_settings`, `path` (`machincast_metadata.fields`).
	Un nom interne n'a que des lettres minuscules sans accent, des chiffres et `_`, et commence par une lettre ; un lien commence par `http://` ou `https://` ; une adresse e-mail a un `@` et un domaine.
- Les valeurs d'une émission ou d'un spécial sont dans sa colonne `properties`, sous la clé `metadata` : `{"metadata": {"podcast": "https://…"}}` ; sans valeur, la clé en est retirée.
- Au point « grid.event_metadata » (`machincast.shared.metadata`, [#649](https://github.com/dascritch/machincast/issues/649)), il répond de mémoire (`machincast_metadata.catalogue`), relu au plus toutes les 30 secondes, ou aussitôt après un enregistrement de la fiche ou de la fenêtre : sans événement, chaque champ et la valeur de la radio ; pour une émission ou un spécial non supprimé, la valeur de chaque champ, sinon celle de la radio pour un champ qui la prend ; rien pour un autre événement.
- Au point « interface.event_card », l'encadré « Métadonnées » de la fiche d'un événement (`machincast_metadata.section`), une ligne du formulaire sous « Secours d'un stream tombé », la section elle-même cachée, montré pour une émission ou un spécial qui a des champs : un champ de saisie par champ, la valeur de la radio en texte d'aide grisé pour un champ qui la prend ; « Choisir l'image… » pour une image.
	À l'enregistrement, un lien ou une adresse invalide refuse la fiche ; une image choisie est copiée dans le répertoire des documents, sous `<champ>-<événement><extension>` (`machincast_metadata.documents`), après `protection.check_writing` et `created_files.check`, et inscrite à la liste des fichiers de MachinCast ; l'ancienne copie, d'une autre extension, est effacée par `created_files.delete` si elle y est ; sans répertoire, l'image est refusée.
	L'original n'est jamais touché.
- Au point « interface.plugin_window », sa fenêtre (`machincast_metadata.settings`) : le tableau des champs, nom interne, type, « Valeur de la radio si manquante » et valeur de la radio, « ➕ Ajouter un champ », « ➖ Retirer le champ », « Choisir l'image… » pour la valeur de la radio d'un champ image, copiée sous `<champ>-radio<extension>`, et « Répertoire des documents » ; « Enregistrer » refuse un nom interne invalide ou en double et une valeur de la radio invalide, puis écrit tout dans une transaction : un champ retiré quitte les émissions qui avaient une valeur pour lui.
- Le push ([§ 14.14](#1414-le-push-des-informations-de-lantenne)) les écrit par `event(0).metadata.podcast` et `show.metadata.podcast`, le calendrier ([§ 14.16](#1416-le-calendrier)) les exporte, champ par champ.
- Ses textes ont leur propre traduction (`machincast_metadata.texts`) ; ses scénarios, dans `plugins/metadata/tests/`, reprennent les fixtures du cœur.

### 14.18 Le spectre coloré

([#807](https://github.com/dascritch/machincast/issues/807), `plugins/spectrum_wave`, guide : [plugins/spectrum_wave/doc/arc-en-ciel.md](../../plugins/spectrum_wave/doc/arc-en-ciel.md))

- Le point du cœur « interface.wave_tint » est demandé, sans donnée, à la construction de chaque forme d'onde de Machin interface (`machincast.interface.timeline.WaveShape` : la pré-écoute, la fiche d'un sonore et l'onglet Antenne).
	Le plugin répond une `machincast.interface.wave_tint.WaveTint` : ses bandes de fréquences, en hertz, de la borne basse comprise à la borne haute exclue, et la couleur qu'il donne à une colonne de la frise d'après le niveau de chaque bande et la couleur du texte.
	La première réponse valide l'emporte ; une autre est consignée, et laissée.
- Avec une teinte, la forme d'onde mesure, en plus de ses crêtes et de son niveau moyen, le niveau de chaque bande de chaque mesure, par FFT : l'élément `spectrum` de GStreamer, à 48 kHz et 385 bandes, soit 62,5 Hz par bande, dans le même pipeline que le niveau, qui reste mesuré avant le rééchantillonnage.
	Le niveau d'une bande est la racine de la puissance des bandes du spectre dont la fréquence centrale y tombe, sans celle du seuil de mesure (`WaveShape.bands`).
	Sans réponse au point, la forme d'onde ne mesure aucune bande, et la frise la dessine comme avant, en gris.
- La frise colore chaque colonne de la couleur du plugin, d'après la moyenne des niveaux des mesures qui y tombent (`timeline.tinted_columns`), avec les opacités des deux courbes, crêtes puis niveau moyen par-dessus : la hauteur et la luminosité ne changent pas.
	Une colonne sans mesure de bande prend la couleur du texte ; un plugin dont la couleur échoue est consigné, et la forme d'onde redevient grise.
- Le plugin s'accroche à `Machin_interface`, sans table, colonne ni réglage.
	Il demande trois bandes, de 0 à 100 Hz, de 100 Hz à 1 kHz et de 1 à 20 kHz, dont les niveaux sont le rouge, le vert et le bleu d'une couleur, rapportés au plus fort (`machincast_spectrum_wave.colours`).
	La teinte est celle de cette couleur ; la saturation est ce que le plus faible des trois laisse au plus fort ; la colonne est la couleur pleine de cette teinte, mêlée à celle du texte selon la saturation.
	Une colonne silencieuse, ou aux trois niveaux égaux, garde la couleur du texte.
- Ses scénarios, dans `plugins/spectrum_wave/tests/`, reprennent les fixtures du cœur ; ceux du point, dans `tests/features/wave_tint.feature`.

### 14.19 Les plugins virtuels

([#374](https://github.com/dascritch/machincast/issues/374), guide : [doc/fr/developpement/plugins.md](developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur))

- Un plugin virtuel est un répertoire de `plugins/` dont le manifest dit `"virtual": true` : il n'a ni `src/` ni `register`, et son état est lu par le cœur (`plugins.active().enabled(nom)`).
	La fonction reste dans le cœur ; la structure de la base ne change pas, et la documentation de la fonction reste liée à la documentation générale.
- Il est désactivé par défaut, et s'active comme les autres : onglet « Plugins » des paramètres du service, ou `[plugins] enabled`.
	La fonction masque ses éléments d'interface tant qu'il n'est pas activé.

### 14.20 Le plugin virtuel « feed »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/feed`, guide : [plugins/feed/doc/feed.md](../../plugins/feed/doc/feed.md))

- Le plugin « feed » est un plugin virtuel ([§ 14.19](#1419-les-plugins-virtuels)) qui s'accroche à `Machin_interface` ; il n'a ni fenêtre de réglages, ni table, ni colonne.
- Sans lui, et sans aucun feed en base, Machin interface n'ouvre ni l'onglet « Feeds » ni l'entrée « Ouvrir l'onglet Feeds » du menu « Affichage » (`MainWindow.feeds_offered`) ; un onglet « Feeds » retenu d'un lancement à l'autre n'est pas rouvert.
	Les boutons d'ajout de feeds des fiches se masquent déjà sans feed en base ([#737](https://github.com/dascritch/machincast/issues/737)).
- Avec lui, ou avec un feed en base, la fonction est offerte comme avant : une installation qui a des feeds ne perd rien, sans rien cocher ni écrire dans `machincast.toml`.
- Ses scénarios, dans `plugins/feed/tests/`, reprennent les fixtures du cœur ; ceux des fiches et des entrées audio, déplacés du cœur, activent le plugin dans leur contexte (`Context.feed_plugin`).

### 14.21 Le plugin virtuel « api »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/api`, guide : [plugins/api/doc/api.md](../../plugins/api/doc/api.md))

- Le plugin « api » est un plugin virtuel ([§ 14.19](#1419-les-plugins-virtuels)) qui s'accroche à `Machin_interface` ; il n'a ni fenêtre de réglages, ni table, ni colonne.
- Sans lui, sans compte API en base et sans `intranet.enabled` vrai dans `machincast.toml`, Machin interface n'a ni l'entrée « Ouvrir l'onglet API » du menu « Affichage » (`MainWindow.api_offered`), ni la page « Intranet » des paramètres du service ; un onglet « API » retenu d'un lancement à l'autre n'est pas rouvert.
	Les valeurs de la page masquée restent celles du fichier.
- L'API, Machin webserver et l'espace web ne changent pas : ils restent dans le cœur.
- Avec lui, avec un compte en base ou avec l'intranet déjà allumé, la fonction est offerte comme avant : une installation qui l'utilise ne perd rien, sans rien cocher ni écrire dans `machincast.toml`.
- Ses scénarios, dans `plugins/api/tests/`, reprennent les fixtures du cœur ; ceux des comptes, déplacés du cœur, activent le plugin dans leur contexte (`Context.api_plugin`).

### 14.22 Le plugin virtuel « web_space »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/web_space`, guide : [plugins/web_space/doc/web-space.md](../../plugins/web_space/doc/web-space.md))

- Le plugin « web_space » est un plugin virtuel ([§ 14.19](#1419-les-plugins-virtuels)) qui s'accroche à `Machin_webserver` ; il demande le plugin « api », qui s'y accroche donc aussi, et le cocher coche « api » ([§ 14.1](#141-le-socle)).
- Sans lui et sans navigateur déjà connecté (une session d'origine `intranet` dans `api_sessions`), Machin webserver ne sert ni l'accueil, ni le calendrier, ni la documentation de l'intranet.
	La connexion, ses fichiers statiques et l'API restent servis.
- Avec lui, ou avec un navigateur déjà connecté, les pages sont servies comme avant : une installation qui l'utilise ne perd rien, sans rien cocher ni écrire dans `machincast.toml`.
- Si la base est illisible, les pages sont servies et l'erreur est journalisée.
- Ses scénarios sont dans `plugins/web_space/tests/`.

### 14.23 Le plugin virtuel « simulation »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/simulation`, guide : [plugins/simulation/doc/simulation.md](../../plugins/simulation/doc/simulation.md))

- Le plugin « simulation » est un plugin virtuel ([§ 14.19](#1419-les-plugins-virtuels)) qui s'accroche à `Machin_interface` ; il n'a ni fenêtre de réglages, ni table, ni colonne.
- Aucune donnée ne prouve que la simulation sert : il est désactivé par défaut, et à cocher ; une installation qui l'utilise le coche.
- Sans lui, Machin interface n'a pas l'entrée « Ouvrir l'onglet Simulation » du menu « Affichage » (`MainWindow.simulation_offered`) ; un onglet « Simulation » retenu d'un lancement à l'autre n'est pas rouvert.
- La simulation de Machin player (`--simulation`) ne change pas : elle reste dans le cœur.
- Ses scénarios, dans `plugins/simulation/tests/`, reprennent les fixtures du cœur ; ceux de l'onglet, déplacés du cœur, activent le plugin dans leur contexte (`Context.simulation_plugin`).

### 14.24 Le plugin virtuel « public_title »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/public_title`, guide : [plugins/public_title/doc/titrage-public.md](../../plugins/public_title/doc/titrage-public.md))

- Le plugin « public_title » est un plugin virtuel ([§ 14.19](#1419-les-plugins-virtuels)) qui s'accroche à `Machin_interface` ; il n'a ni fenêtre de réglages, ni table, ni colonne.
- Aucune donnée ne prouve que le titrage public sert : il est désactivé par défaut, et à cocher.
- Sans lui, les fiches de sonore, de banque, de séquence et d'événement n'ont plus le choix du masquage de l'artiste et du titre, et celles de banque, de séquence et d'événement, plus le nom public (`public_title.conceal`).
	Les valeurs déjà saisies sont conservées et réécrites telles quelles ; la diffusion les applique toujours ([§ 4.8](#48-métadonnées-publiques-et-masquage)), ainsi que le texte public par défaut de la configuration.
- Ses scénarios, dans `plugins/public_title/tests/`, reprennent les fixtures du cœur ; ceux des fiches, qui y touchent, activent le plugin dans leur contexte (`Context.public_title_plugin`).

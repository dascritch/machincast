# 7. Wrapper Machin

Script bash `Machin` ([#6](https://github.com/dascritch/machincast/issues/6)) :

```
Machin [--config FICHIER] BINAIRE [OPTIONS…]
Machin logs [OPTIONS DE journalctl…]
Machin [--config FICHIER] tasks
Machin [--config FICHIER] demo | trial
Machin dev | dev-test [--failed | [--coverage] [--scenarios NOM…]] | dev-screenshots [REPERTOIRE]
Machin -h | --help | --binaries
```

- `Machin BINAIRE` appelle `Machin_BINAIRE` (`player`, `cast`, `indexer`, `interface`, `maintenance-db`, `backup-db`, `restore-db`, `purge`, `grant-read`, `status`, `webserver` ou `prepare` ; noms anglais depuis [#356](https://github.com/dascritch/machincast/issues/356), sans compatibilité avec `lecture` ni `indexation`, ni avec `intranet`, devenu `webserver` depuis [#654](https://github.com/dascritch/machincast/issues/654)) en lui transmettant toutes les options qui suivent, intactes, et se termine avec son code de sortie.
	Le binaire est cherché d'abord dans le venv du projet (`.venv`, à côté du répertoire `bin/` du wrapper, même appelé par un lien symbolique), puis dans le `PATH` : le wrapper prépare ainsi l'environnement, sans qu'il soit besoin d'activer le venv.
- `--config FICHIER` (ou `--config=FICHIER`), placé avant le binaire, lui est transmis, notamment pour les tests.
	Placé après le binaire, il est transmis tel quel.
- `-h` affiche une aide minimale de deux lignes, `--help` l'aide complète.
- `Machin prepare` ([#372](https://github.com/dascritch/machincast/issues/372), `machincast.prepare`) est la prise en main d'une installation neuve : une application graphique indépendante de l'interface, qui écrit dans `machincast.toml` (`created_files`) et, pour les scénarios qui ont des banques, dans la base de production.
	Son assistant commence par trois pages : la langue des services (`service.language`), le nom de la radio (`metadata.public_text`, obligatoire), puis le scénario d'usage ; les suivantes dépendent du scénario.
	Un scénario qui a des banques a une page pour leurs répertoires, un par banque, qui doivent tous exister.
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
	La page d'options de ces deux scénarios et de la syndication propose aussi d'être prévenu d'un incident de diffusion par e-mail, par Signal ou dans un canal Slack ([#395](https://github.com/dascritch/machincast/issues/395)), décochés : un canal coché active `push` et son plugin, `push_email`, `push_signal` ou `push_slack`, et écrit `[plugins.push] alerts = true`.
	Les adresses et les secrets se donnent au lancement de Machin interface ([§ 14.14](14-plugins/14.14-push.md)) : l'assistant ne peut ni chiffrer un secret en base, ni essayer un envoi.
	La « Syndication de radio ou modulation d'émetteur » active `feed`, `loudness_normalization`, `public_title` et `timely_station_id`.
	Après la page d'options, une page des feeds demande l'adresse de chacun, avec son protocole (`http://`…).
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
	L'aide d'un binaire s'obtient par `Machin BINAIRE --help`.
- `Machin logs` suit en direct le journal du service de lecture, `machincast.service`, et celui de ses envois, `machincast-cast.service` (`journalctl --unit=… --unit=… --follow`).
	Les options qui suivent sont transmises à `journalctl`, par exemple `--since "1 hour ago"`.
	Le journal d'un service système n'est lisible que par les groupes `adm` (dont fait partie le premier compte créé à l'installation d'Ubuntu) et `systemd-journal` : le compte qui utilise MachinCast doit pouvoir le lire, `install.sh` l'ajoute donc au groupe `systemd-journal`, qui donne la lecture du journal sans les droits d'administration de `adm` (voir [§ 10](10-installation.md)).
- `Machin tasks` ([#455](https://github.com/dascritch/machincast/issues/455)) lance les tâches régulières dues, l'une après l'autre ; le minuteur `machincast-tasks.timer` du service le lance tous les quarts d'heure (voir [§ 10](10-installation.md)).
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
	Après le bilan, il donne la liste des tests échoués ([#1024](https://github.com/dascritch/machincast/issues/1024)), un par ligne : le nom que pytest leur donne, pour MachinCast et ses plugins, et `bats: ` suivi du titre pour bats.
	Elle est gardée dans `tests-echoues.txt`, dans le répertoire de MachinCast, non versionné : `tests/conftest.py` y inscrit chaque test dès son échec, dans le fichier que nomme `MACHINCAST_FAILED_TESTS`.
	`Machin dev-test --failed`, sans autre argument, ne relance que ces tests, sans ruff, mypy ni shellcheck, puis garde ceux qui échouent encore, et ceux que pytest refuse de lancer ; interrompu, il laisse la liste telle quelle.
	Sans test échoué, il le dit et se termine avec le code 0.
	`Machin dev-screenshots [REPERTOIRE]` ([#128](https://github.com/dascritch/machincast/issues/128)) refait les captures d'écran du guide de l'antenne dans chacune de ses langues ([#766](https://github.com/dascritch/machincast/issues/766)), dans `doc/fr/captures` et `doc/en/captures`, ou dans les sous-répertoires `fr` et `en` du répertoire donné : `tests/screenshots.py`, lancé par le Python du venv depuis le répertoire de MachinCast, remplit la base de test d'une démonstration dans la langue des captures, ouvre l'interface hors de l'écran à une heure fixe, et enregistre chaque écran en PNG ; dans chaque langue, il refait aussi les captures des plugins ([#940](https://github.com/dascritch/machincast/issues/940), [§ 14.1](14-plugins/14.1-socle.md)), dans leur `illustrations/`, ou dans le sous-répertoire `plugins` du répertoire donné ; il refuse `--config`, et n'ouvre jamais la base de production.
- Codes de sortie : celui du binaire, de `journalctl` ou du sous-shell de `dev` ; pour `tasks`, 0 si rien n'était dû ou si tout a réussi, le code 3 de l'indexeur (un audit déjà en cours) compris, sinon celui de la première tâche en échec, ou de `machincast.schedule` (2 sans répertoire d'état) ; 1 pour `dev-test` si un outil a échoué ou manque ; 2 pour un appel incorrect du wrapper (binaire ou option inconnus, `--config` sans fichier, argument donné à `dev` ou à `tasks`, à `dev-test` autre que `--coverage`, `--failed` et `--scenarios`, un argument après `--failed`, `--scenarios` sans nom ou avec une fonctionnalité inconnue, plus d'un à `dev-screenshots`, `--config` avec `dev-screenshots`) ; 127 si le binaire, `journalctl` ou le venv est introuvable.

- `Machin maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127), `machincast.maintenance`) entretient la base de production, avec le compte propriétaire de la base, sans endosser de rôle : sauvegarde par `pg_dump --format=plain --no-owner`, en SQL texte ([#922](https://github.com/dascritch/machincast/issues/922)), dans un fichier daté du répertoire des sauvegardes, en `0600`, puisqu'elle garde les empreintes des mots de passe de l'intranet ([#553](https://github.com/dascritch/machincast/issues/553)) (`backup.directory`, le répertoire personnel du compte par défaut, [#347](https://github.com/dascritch/machincast/issues/347) ; ou `--backups`), qui arrête tout si elle échoue ; migrations manquantes, puis vérification que chaque rôle est endossable (`pg_has_role(…, 'SET')`), un rôle manquant étant signalé avec les commandes qui l'autorisent ; `VACUUM (ANALYZE)`.
	`--keep-open` garde le terminal ouvert une fois la maintenance finie : le programme lit l'entrée standard jusqu'à sa fin (fermeture du terminal, `Ctrl-D`) ou `Ctrl-C`, sans réagir à Entrée.
	Code 0 si tout est fait, 1 sinon.
	Aucune sauvegarde n'est effacée.
	La maintenance n'efface rien de la base : c'est le rôle de `Machin purge`.
- `Machin backup-db` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) fait la seule sauvegarde de la maintenance, `maintenance.back_up`, dans le répertoire des sauvegardes ou celui de `--backups` ; code 0 si elle est faite, 1 sinon.
	Avec `--external SUPPORT` ([#828](https://github.com/dascritch/machincast/issues/828), `machincast.external_backup`), elle va dans un nouveau dossier daté du support, avec le fichier de paramètres et le document « Votre installation ».
	Ce dossier s'appelle « … (en cours) » jusqu'à ce que tout soit écrit sur le support (`sync --file-system`), puis prend son nom ; un échec le laisse là, et dit de l'effacer.
- `Machin restore-db FICHIER` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) réimporte une sauvegarde dans la base de production, avec le compte propriétaire de la base, après trois vérifications, qui la refusent avec le code 1, sans rien modifier :
	un fichier présent, en SQL texte, dont le script crée les tables `_yoyo_migration`, `sounds` et `events` (`backup.recorded_migrations`), qu'il ait été édité ou non ;
	aucune migration inconnue de cette version parmi celles du registre de la sauvegarde, lues dans le `COPY` de cette table : sinon, une version plus récente de MachinCast ;
	une base de production vide, sans relation dans son schéma `public` : une base n'est jamais écrasée.
	Puis le script est rejoué, traduit ligne à ligne, par `psql --single-transaction --set=ON_ERROR_STOP=1` : un échec laisse la base vide ; les objets reviennent au compte, avec les droits donnés aux rôles de MachinCast, qui doivent exister sur le serveur.
	Une sauvegarde d'avant le renommage de Machin intranet en Machin webserver ([#654](https://github.com/dascritch/machincast/issues/654)) donne ses droits à `machincast_intranet` : seules ses lignes de droits (`GRANT`, `REVOKE`, `ALTER DEFAULT PRIVILEGES`) passent à `machincast_webserver` (`backup.Translation`, `admin_queries.FORMER_ROLES`), jamais les données de ses `COPY`.
	Les migrations qui manquent à une sauvegarde plus ancienne sont ensuite appliquées (`maintenance.update_schema`).
	Code 0 si tout est fait, 1 sinon.
- `Machin purge` ([#268](https://github.com/dascritch/machincast/issues/268), `machincast.purge`) efface de la base de production, avec le compte propriétaire de la base, sans endosser de rôle, ce qui précède la limite : l'heure du lancement moins `database.retention` jours.
	Les passages de l'airplay finis avant la limite, ou commencés avant elle et jamais finis, une ligne par passage ([#674](https://github.com/dascritch/machincast/issues/674)) ; un passage à cheval reste ; les lignes du log ; les sonores, banques, séquences et événements dont `deleted_at` la précède ; les sonores à l'état `missing` dont `missing_at` la précède ; les sessions sautées d'un jour qui la précède ([#273](https://github.com/dascritch/machincast/issues/273)), sans les compter dans le bilan.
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
- `Machin demo` ([#1117](https://github.com/dascritch/machincast/issues/1117)) lance ensemble `Machin player`, `Machin cast`, `Machin webserver` et `Machin interface`, avec la même configuration, dans un seul terminal, pour essayer MachinCast sans son service.
	Il refuse, code 1, sans rien lancer, quand systemd connaît l'unité `machincast.service`, qu'elle tourne ou non.
	Chaque message est précédé du nom de son programme (« player │ … »), et la fin de chacun est dite avec son code (« arrêté, code 4 »).
	Le player, ses envois ou le webserver qui s'arrête seul n'arrête pas les autres : l'intranet éteint, son défaut, ou la carte de l'antenne non choisie laissent essayer le reste.
	Il donne son processus à l'interface, dans `MACHINCAST_DEMO` : à la validation de paramètres du service changés, elle lui envoie SIGUSR1, et il relance le player et ses envois ([#1171](https://github.com/dascritch/machincast/issues/1171)).
	Un programme en échec est relancé aussi ; un programme terminé sans erreur a été arrêté exprès, et le reste.
	Fermer l'interface arrête les autres, par SIGTERM ; le code de sortie est le sien.
	`Ctrl-C`, SIGTERM ou la fermeture du terminal ne vont qu'au wrapper, qui demande à l'interface de se fermer : une fiche modifiée pose sa question, et la garder ouverte laisse tout en marche.
- `Machin trial` ([#1122](https://github.com/dascritch/machincast/issues/1122)) lance de même `Machin player` et `Machin cast` : la diffusion d'essai, avec ses envois, telle que la lance l'interface ([§ 8.11](8-interface-graphique/8.11-menu.md)).
	La fin du player arrête les envois, et donne le code de sortie.
	Les options sont celles de la configuration, avant ou après son nom.
- `Machin status` ([#518](https://github.com/dascritch/machincast/issues/518), `machincast.status`) répond par une ligne sur la sortie standard, pour un script, une barre d'état ou une supervision.
	`Machin status`, seul, ou `Machin status player`, dit l'état de Machin player : « running » quand une diffusion tourne, sous un compte quelconque, « stopped » sinon ; une simulation n'est pas une diffusion.
	Le code de sortie est 0 s'il tourne, 1 sinon.
	`Machin status summary` ([#517](https://github.com/dascritch/machincast/issues/517)) donne, pour la bannière, une ligne « clé, tabulation, valeur » par réponse : `server`, `radio`, `player` et, quand Machin player diffuse, `now` et `next` ; la base injoignable n'enlève que ces deux dernières.
	`Machin status server` dit « service » quand le service de diffusion est installé, « test » sinon.
	`Machin status radio` donne le nom de la radio, `metadata.public_text`.
	`Machin status event --now`, ou `Machin status event` seul, et `Machin status event --next` donnent l'événement actuel et le suivant, « {début} → {fin} : {nom privé} », aux heures du poste au format `HH:MM`.
	`Machin status antenna` ([#1093](https://github.com/dascritch/machincast/issues/1093)) écrit en JSON le dernier état que publie Machin player ([§ 5.4](5-binaire-lecture.md#54-socket-détat)), pour le dépannage : code 1 si aucun ne se lit, et la raison au journal.
	Elle n'envoie rien à Machin player.
	Un fil musical permanent n'a ni début ni fin : l'heure de début est celle où il a pris l'antenne, quand l'événement d'avant s'est terminé, et l'heure de fin celle où il sera interrompu, par le début du suivant ([#518](https://github.com/dascritch/machincast/issues/518)).
	Elles se cherchent dans la semaine d'avant et la semaine d'après ; « `--:--` » dit celle qui n'y est pas.
	Les événements viennent de la grille de la base de production, lue avec le rôle `machincast_interface` : une session sautée est sautée, mais un événement avancé ou terminé à la main, que seul le service de lecture connaît, ne l'est pas.
	Sans événement, rien n'est écrit et le code de sortie est 1 ; 3 si la base est injoignable ; 2 pour un appel incorrect.

Autocomplétion bash (`bash-completion/Machin`) : binaires, `logs`, `demo`, `trial`, `dev` et `dev-test`, `--failed`, `--coverage` et `--scenarios` après `dev-test`, puis, après `--scenarios`, les fonctionnalités de `tests/features` et `wrapper`, options du wrapper, fichiers après `--config`, options d'un binaire lues dans son aide, options courantes de `journalctl` après `logs`.

Le wrapper n'est pas copié dans le venv : en développement, il s'appelle par `bin/Machin`.
`install.sh` installe le wrapper et l'autocomplétion pour tout le système (voir [§ 10](10-installation.md)).

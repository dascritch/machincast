# Règles — Binaire lecture

À lire avant de toucher à `Machin_player`.
Comportement complet : [spec § 4](../spec/4-ordonnancement.md) et [§ 5](../spec/5-binaire-lecture.md).

## Rôle

Lire les événements et les jouer, rien d'autre.
Le binaire tourne comme service systemd.

## Règles à ne jamais enfreindre

- Le binaire lecture ne fait que lire les fichiers sonores ([#96](https://github.com/dascritch/machincast/issues/96)) : ses sorties et sa socket d'état passent par `check_writing`, les fichiers de la simulation ont toujours l'extension `.csv`, `.pls` ou `.html`, et un sonore expiré ou introuvable ne change que la base.
	Voir [fichiers.md](fichiers.md#fichiers-sonores).
- Le début d'un événement coupe **net** le sonore en cours.
- Une banque jouée fait jouer **un seul** sonore.
- L'ordre ascendant du tableau suit le séquentiel en remontant les positions ([#535](https://github.com/dascritch/machincast/issues/535), `banks.TABLE_ASCENDING`).
- Les modes A→Z et Z→A du nom de fichier suivent le séquentiel, dans l'ordre du nom de fichier, recalculé à chaque choix ([#454](https://github.com/dascritch/machincast/issues/454)).
- Le mode aléatoire est contrôlé : pas de répétition dans une banque avant d'avoir joué tous ses sonores.
	Le cycle est propre à chaque banque.
- Une banque marquée « ne pas répéter » ne passe jamais deux fois de suite, même d'un événement à l'autre : l'élément est sauté, et l'événement se termine s'il ne reste rien d'autre de jouable ([#63](https://github.com/dascritch/machincast/issues/63)).
- Seuls les sonores jouables sont candidats : à l'état `active`, dans leur période de diffusion, sous leur maximum de lectures.
- Artiste et titre sont masqués selon la priorité Événement > Séquence > Banque > Sonore > configuration ; masqués, ils laissent la place au premier nom public fixe, Événement > Séquence > Banque, sinon au texte public ; affichés, un nom public qui cite `{artiste}` ou `{titre}` les met en forme, ou sinon le format général, lu avec eux ([#170](https://github.com/dascritch/machincast/issues/170), `machincast.shared.public_text`).
	Les sorties privées affichent tout, les sorties publiques appliquent le masquage.
- Jamais de diffusion sur un périphérique implicite : sans `audio.device`, `Machin_player` refuse de diffuser (code 2), sauf sur la sortie factice, `dummy` ([#116](https://github.com/dascritch/machincast/issues/116)).
- Jamais de blanc non signalé : si rien n'est jouable, laisser un blanc et lever une alerte dans le log.

## Grille et événement actif

- `machincast.shared.grid.active_event(events, instant, finished_list)` donne l'occurrence active ; c'est une fonction pure, testée avec une `FixedClock` ([#12](https://github.com/dascritch/machincast/issues/12)).
	`Machin_player` la demande par `PostgresRepository.grid`, qui ne la relit que si sa version, `queries.GRID_VERSION`, a changé ([#1014](https://github.com/dascritch/machincast/issues/1014)) : une colonne d'`events` y compte déjà, mais une autre table que la grille lirait, ou dont dépendrait une substitution de plugin, s'ajoute à cette version, sinon l'antenne suivrait une grille périmée.
	La grille se lit en base par `shared.grid_postgres.PostgresGrid`, l'adaptateur du port `GridRepository`, avec le rôle de la lecture, sessions sautées comprises (`Event.skipped_list`, [#273](https://github.com/dascritch/machincast/issues/273)) : une session sautée est écartée par chaque fonction de la grille qui produit des occurrences (`occurrence`, `_occurrences`, `next_change`) ; seules `sessions` et `plan`, pour le calendrier, la donnent encore.
- Le poste travaille en heure locale, celle de Paris (revue de [PR #82](https://github.com/dascritch/machincast/pull/82)) : pas de fuseau à manier.
	La grille convertit chaque heure en heure murale du poste (`wall_hour`) et calcule la récurrence sur ces heures murales.
	Les tests règlent le processus sur l'heure de Paris (`TZ`), quel que soit le poste qui les lance.
- Une occurrence terminée plus tôt (liste épuisée d'un événement sans fin) est repérée par sa clé `Occurrence.key`, l'identifiant de l'événement et le début de l'occurrence.

## Choix d'un sonore dans une banque

- `machincast.player.banks.choose_sound(connection, bank, instant, randomness)` ([#13](https://github.com/dascritch/machincast/issues/13)) : aucun état en mémoire, tout se déduit de l'airplay.
	Chaque passage doit donc noter dans `airplay.bank_id` la banque qui l'a fourni, et rien d'autre : un sonore placé directement dans un événement n'a pas de banque.
- Le tirage passe par le `Randomness` reçu, créé par `machincast.randomness.create_randomness` : jamais d'`import random` hors de `machincast.randomness`.
- Les règles de jouabilité (§ 4.5) sont dans `banks.playable` ; le maximum de lectures se compare à `sounds.plays`, jamais à un compte de l'airplay, que la purge raccourcit ([#1301](https://github.com/dascritch/machincast/issues/1301)).

## Déroulé et transitions

- `machincast.player.rundown.Scheduler.decide(instant, ongoing)` ([#14](https://github.com/dascritch/machincast/issues/14)) dit à la sortie audio de continuer, couper net, jouer un sonore ou se taire.
	Il ne garde en mémoire que les occurrences terminées plus tôt, l'occurrence avancée (`Scheduler.advanced`, [#257](https://github.com/dascritch/machincast/issues/257)) et l'état de blanc : la position dans chaque liste se lit dans l'airplay.
	L'occurrence active se demande toujours à `Scheduler._active`, jamais à `grid.active_event` directement : il y ajoute l'occurrence avancée, avec l'heure où elle a commencé (`Occurrence.started`), d'où se compte sa liste.
- Chaque passage doit donc noter dans l'airplay son événement (`event_id`) et son élément (`event_item_id`), en plus de sa banque.
- Séquences ([#99](https://github.com/dascritch/machincast/issues/99)) : `rundown.next_` joue un élément séquence par `in_sequence`, depuis son premier élément jouable ; chaque passage note `airplay.sequence_id` et `sequence_item_id` (`Choice.line`).
	À chaque décision, `Scheduler._remainder` continue d'abord la séquence du dernier passage de tout l'historique, même son événement fini (au nom de cet événement), sauf si un événement a commencé depuis ce passage ou pendant la suspension d'un stream.
	Une séquence ne contient jamais une autre séquence.
	Ses lignes se lisent par `machincast.player.sequences`.
- Banque « ne pas répéter » ([#63](https://github.com/dascritch/machincast/issues/63)) : à chaque décision, l'ordonnanceur lit le dernier passage de tout l'historique (`History.last_play`) ; si sa banque est marquée (`banks.has_no_repeat`), `next_` saute les éléments qui la rappellent.
	Chaque élément sauté est noté une seule fois par passage (`élément sauté`, info), même si la décision est reprise ; une émission ou un spécial terminé à cause du saut donne l'alerte `événement terminé plus tôt`, pas un événement terminé pour une autre raison.
	`rundown.ignored_calls` donne à l'interface les lignes d'une liste qui seront toujours sautées.
- Une seule alerte `blanc` par blanc, pas une par seconde.
- Interruption manuelle ([#104](https://github.com/dascritch/machincast/issues/104)) : les entrées de l'interface vers `Machin_player` sont la demande d'interruption, la demande de relire la grille ([#273](https://github.com/dascritch/machincast/issues/273), `Broadcast.reread_grid`) et celle de régénérer les prochains titres ([#858](https://github.com/dascritch/machincast/issues/858), `Broadcast.regenerate`), sur la socket d'état (`state.read_request`, `StateSocket.requests`) ; aucune autre commande n'y passe sans ticket.
	`Broadcast.interruptions.interrupt` éteint le sonore avec les crossfades par défaut de la configuration (`_switch_off`, `fade` et `rise`) ; l'ordonnanceur garde en mémoire la séquence abandonnée (`abandoned_sequence`) et les occurrences terminées (`finished_list`, `return_to_background_programming`), que `anticipate` et `forecast` restaurent.
- Démarrage, fin et plantage ([#342](https://github.com/dascritch/machincast/issues/342)) : `Machin_player` note son démarrage et sa fin par `machincast.runs` (`player.__main__.RECORDING`, rôle `machincast_player`, sauf en simulation) ; `Broadcast.start` ne note plus de démarrage, `Broadcast.halt` garde l'arrêt demandé.
	Pour le rapport de crash (`machincast.crash`), `run_broadcast` note la carte son d'antenne et fournit `wpctl status`, et `Broadcast._note_for_crash`, à chaque réservation d'un sonore, note les sonores précédent, en cours et les `CRASH_UPCOMING` suivants, en mémoire (`crash.note`) : le rapport d'une exception les donne ; après un signal fatal, ce sont les dernières lignes du journal qui disent ce qui jouait ([#413](https://github.com/dascritch/machincast/issues/413)).
- Prêt de nom ([#399](https://github.com/dascritch/machincast/issues/399)) : l'ordonnanceur ne garde rien de plus en mémoire, le prêt se déduit de la grille et des occurrences terminées (`Scheduler._lender`), si bien qu'une prévision ou un redémarrage le retrouve.
	`Decision.lender` le donne à chaque décision ; la diffusion le retient (`Broadcast.lender`), le relit au début de chaque passage (`Scheduler.lender`), et l'annonce dès qu'il change pendant un sonore (`Broadcast._follow_lender`) : log, journal, page publique (`Outputs.lend`) et socket d'état.
	L'airplay garde l'événement dont la liste joue (`event_id`, d'où la liste reprend) et celui qui prête son nom (`lender_event_id`) ; partout où l'airplay montre l'événement, c'est celui qui prête son nom.
- Playlist immédiate ([#228](https://github.com/dascritch/machincast/issues/228)) : les sonores à venir (`Broadcast.upcoming`, des `Planned`) se prévoient dans `Scheduler.forecast`, avec un `PlannedHistory` qui compte les passages prévus comme joués et n'écrit rien.
	Un sonore à venir se décide toujours dans `forecast` : hors d'elle, la décision consignerait et changerait l'état de l'ordonnanceur.
	Le hasard n'y est pas restauré : les tirages sont engagés, et un sonore prévu ne se retire jamais au hasard tant que rien d'imprévu n'arrive.
	Un nouvel état de l'ordonnanceur qui doit suivre les sonores prévus se copie dans `Planned` et s'applique dans `Scheduler.engage`.
	Les scénarios la font tourner sur `SimulatedEngine`, qui suit l'horloge du binaire.
	Une grille inchangée ne retire pas les sonores déjà tirés, mais la demande de relecture leur fait relire ce qu'il faut pour les jouer : artiste, titre, durée jouée, points de lecture, crossfades, texte public ([#858](https://github.com/dascritch/machincast/issues/858), `Broadcast._refresh_announced`) ; la demande de régénération les retire, et refait leur tirage.
	`GRID_FINGERPRINT` ne prend que ce qui règle l'antenne ([#266](https://github.com/dascritch/machincast/issues/266)) : une colonne qui ne change ni les occurrences, ni les listes, n'y entre pas, sinon chaque enregistrement d'une fiche retirerait les sonores déjà tirés ; de l'état des sonores, seule la sortie d'aperçu y compte ([#1146](https://github.com/dascritch/machincast/issues/1146)) ; `Broadcast.reread_grid` ne recalcule que si elle a changé.

- Requêtes de la diffusion ([#780](https://github.com/dascritch/machincast/issues/780)) : un pas revient vingt fois par seconde, et ne lit en base que la grille, une fois, pour sa décision.
	Une décision prise à blanc pour plus tard lit toute une banque : son résultat se garde jusqu'à ce qu'il ait pu changer, comme l'événement suivant et ceux qui prêteront leur nom aux sonores annoncés (`Interruptions.the_following_event`, `Broadcast._lenders`).
	Le choix d'un sonore ne compte les passages que des sonores qui ont un maximum de lectures.

## Moteur audio

- `machincast.player.engine.AudioEngine` ([#15](https://github.com/dascritch/machincast/issues/15)) : une voie (pipeline `playbin3`, `machincast.audio.PLAYER`, [#284](https://github.com/dascritch/machincast/issues/284)) par sonore, sur l'élément de la sortie configurée (`machincast.audio.create_output`).
	`playbin3` se bloque parfois au démarrage : un module qui l'emploie relance un fichier qui ne démarre pas, et s'ajoute à [`blocked_start.feature`](../../../tests/features/blocked_start.feature) et à la liste de [`code_rules.feature`](../../../tests/features/code_rules.feature), ou y dit pourquoi il s'en passe ([#1212](https://github.com/dascritch/machincast/issues/1212)).
	Le volume suit une enveloppe posée d'avance (GstController) d'après la durée en base.
	Le sonore suivant démarre à `sequencing(duration, end_crossfade, following_start_crossfade)`, avec la montée `entry_fade(…)` ; sans superposition (l'un des deux crossfades à 0), la voie sortante perd son fondu (`delete_output_fade`) et joue jusqu'au bout.
- Le moteur ne décide de rien : l'ordonnanceur lui dit quoi jouer et quand couper.
- `machincast.player.files.check_before_playback` avant chaque fichier : écart consigné, fichier introuvable non joué.
- Un fichier qui n'atteint pas l'état PLAYING dans `STARTUP_DELAY` (2 s, comme la pré-écoute) est relancé une fois par sa voie, à `handle_messages` ([#1202](https://github.com/dascritch/machincast/issues/1202), `Track._relaunch`) ; la garde se compte toujours depuis le premier démarrage.
	Un démarrage attend la pré-lecture d'un sonore rogné dans le fil de la diffusion, qui ne fait rien d'autre pendant ce temps : jamais plus de `STARTUP_DELAY` à la fois.
- Une voie qui n'atteint pas l'état PLAYING dans `GUARD_DELAY` est bloquée (`Track.blocked`, [#281](https://github.com/dascritch/machincast/issues/281)) : la diffusion la coupe, termine son passage en incident `lecture bloquée` et joue le suivant.
	L'horloge des voies est `time.monotonic`, injectée (`AudioEngine(clock=…)`) : les scénarios la remplacent ; toute voie (`PlaybackTrack`) répond à `blocked`, la voie simulée jamais.
- Le sonore à l'antenne qui ne donne plus de son, bloqué, gelé ou en blanc, est un événement typé de `machincast.player.loss_rules` ([#774](https://github.com/dascritch/machincast/issues/774)) : `observed` le donne, au plus un par pas, `transition` dit ce qui en découle, et `Broadcast._follow_loss` l'applique.
	Son ordre avec les autres événements d'un même pas, ses échéances et le propriétaire de son état : [ADR 774](../developpement/adr-774-sonore-sans-son.md).
	Une nouvelle cause de perte s'y ajoute, jamais dans `Broadcast`.
- Un seul délai de garde, `loss_rules.GUARD_DELAY` (10 s, celui de la connexion d'un flux HTTP/1.1, `CONNECTION_DELAY_SECONDS`), dans tous les cas ([#278](https://github.com/dascritch/machincast/issues/278)) : lecture bloquée au démarrage, stream gelé (`Track.frozen`, position qui n'avance plus, demandée à chaque pas), sonde sans son.
	Un stream gelé est un flux tombé, même sans erreur de GStreamer.
	Les flux se lisent en HTTP/1.1 (`SOUP_FORCE_HTTP1`, `machincast/__init__.py`) ; un nouveau programme qui lit des flux importe le paquet `machincast` avant GStreamer, ce que fait tout module du projet.
- Blanc dans un sonore ([#122](https://github.com/dascritch/machincast/issues/122)) : le niveau se mesure dans la voie, par un élément `level` avant `volume` (`Track.dead_air`, `Track.heard`, lus à `handle_messages`) ; toute voie (`PlaybackTrack`) y répond, la voie simulée jamais en blanc.
	La diffusion ne regarde que le sonore en cours (`Broadcast._follow_loss`).
	Avec `DeadAirSettings.fallback`, un stream en blanc garde sa voie comme sonde (`Probe.dead_air`), qui ne reprend qu'avec du son.
	Le moteur reçoit la durée et le seuil (`AudioEngine(dead_air=…)`), la diffusion le passage au secours (`Broadcast(dead_air=…)`), tous deux de `configuration.dead_air`.
	Un blanc n'est ni un silence ([#291](https://github.com/dascritch/machincast/issues/291)) ni l'alerte `blanc`.
- Analyse au dernier moment ([#181](https://github.com/dascritch/machincast/issues/181)) : `Broadcast._analyse`, à chaque réservation, lance l'audit complet du prochain sonore par `machincast.player.analysis.Analyser`, si `SoundRepository.needs_audit` le demande : pas d'audit complet depuis la dernière modification du fichier ([#401](https://github.com/dascritch/machincast/issues/401), `machincast.fingerprint.audited_since_modification`, partagé avec l'indexeur, dont `already_audited` y ajoute le seuil de silence).
	Jamais d'attente : `subprocess.Popen` dans sa propre session, relevé plus tard pour ne pas laisser de zombie.
	Le binaire lecture n'écrit rien de la vérification : c'est l'indexeur, avec son rôle, qui met la base à jour.
	Sans `Analyser` (simulation, scénarios par défaut), rien n'est lancé ; les scénarios imitent Machin indexer par un script.
- Les tests utilisent la sortie factice : en temps réel (`sync`) quand le temps compte, au plus vite sinon.
- Antenne factice ([#400](https://github.com/dascritch/machincast/issues/400)) : sur l'entrée « sortie factice » d'une sortie PipeWire ou PulseAudio, `run_broadcast` joue l'antenne sur la carte virtuelle de `machincast.player.virtual_card.on_air`, qui rend la configuration audio où jouer, le temps de la diffusion.
	La carte vit tant que son `pw-cli` tourne (`object.linger=false`) ; `pw-cli` reçoit SIGTERM à la mort de Machin player (`PR_SET_PDEATHSIG`), même tué.
	Aucun scénario ne joint le PipeWire du poste : ceux de la carte virtuelle lancent le leur, et jouent dans des processus à part (`tests/pipewire_player.py factice`, `tests/pipewire_levels.py`).

## Boucle de diffusion

- `machincast.player.broadcast.Broadcast` ([#88](https://github.com/dascritch/machincast/issues/88)) assemble l'ordonnanceur, le moteur, la vérification des fichiers et l'enregistrement.
	Elle avance par `step()`, à l'heure de la `Clock` reçue : les tests la font tourner pas à pas avec une `FixedClock`, sur la sortie factice, au plus vite ou en temps réel.
- La diffusion reçoit ses dépendances par des ports : `ScheduleRepository`, `SoundRepository`, `AirplayRepository`, `AudioPort` et `AirplayPublisherPort`.
	En production, `postgres_repositories(connection)` fournit les adaptateurs par défaut.
	Les tests d'intégration en mémoire (`tests/integration_ci/`) injectent les fakes (`InMemoryRepository` et `InMemoryPublisherStub` de `tests/doubles/`, `InMemoryAudioStub` de `src/machincast/player/audio.py`) et tournent sans base de données ni GStreamer ([#772](https://github.com/dascritch/machincast/issues/772)).
- Le moment d'enchaîner vient de la position de la voie (`duration - end_crossfade`) ; les heures de l'airplay et du log viennent de l'horloge.
- Détection de silence ([#146](https://github.com/dascritch/machincast/issues/146), [#234](https://github.com/dascritch/machincast/issues/234)) : `read_parameters` décide seul de la partie jouée et de ses fondus (`machincast.shared.fades.put`, avec les positions des fondus des préférences), et donne au moteur sa durée, son début dans le fichier (`Parameters.offset`) et les volumes aux bords d'un fondu qui déborde du fichier (`departure_volume`, `arrival_volume`) ; le reste de la diffusion ne voit que cette durée.
	Une voie dont la lecture ne commence pas au début du fichier, ou n'y finit pas (`offset` non `None`), pré-lit son fichier puis le borne par une recherche, et compte sa position, son enveloppe et ses fondus depuis le début de sa lecture ; une voie sans décalage joue le fichier en entier, sans recherche.
	Les règles du placement ne s'écrivent qu'une fois, dans `fades` : l'interface s'en sert aussi.
	Le fichier n'est jamais modifié.
- Un fichier introuvable est écarté par `Scheduler.exclude` pendant `NOT_FOUND_FILE_RETRY` ; `rundown.next_` et `choose_sound` reçoivent ces sonores écartés et les traitent comme non jouables.
- Les signaux ne font que lever un `threading.Event` (`install_stop`) : l'arrêt se fait entre deux pas, jamais au milieu d'une écriture.

## Streams

- Spec [§ 4.7](../spec/4-ordonnancement.md#47-streams), [#16](https://github.com/dascritch/machincast/issues/16).
	Un stream n'a pas de fin : une voie de stream finie ou en erreur avant son extinction (`Playback.off`) est un flux tombé, jamais une fin normale.
- `Scheduler.suspend` remplace l'occurrence du stream tombé par son événement de secours, ou par l'événement inférieur ; toute autre occurrence active lève la suspension.
	`Decision.switch_off` demande d'éteindre un stream à la fin de son événement.
- La reconnexion passe par une voie muette (`AudioEngine.play(..., silent=True)`), retentée tous les `Broadcast.reconnection_delay` ; la source HTTP ne retente rien d'elle-même (`retries` à 0).
	Le flux est revenu dès que la position de la voie avance.
- Les événements de secours ne sont jamais dans la grille : `GridRepository.grid` les écarte, `GridRepository.event` les lit.
- Les scénarios des streams utilisent un serveur HTTP local ([`tests/stream.py`](../../../tests/stream.py)), qui envoie le flux au rythme du temps réel ; aucun accès au réseau.

## Expiration

- `machincast.player.expiry.expire(connexion, instant, sonore=None)` ([#18](https://github.com/dascritch/machincast/issues/18)) : une requête `UPDATE … RETURNING` passe d'abord à `active` les sonores `scheduled` dont la date de début est venue ([#962](https://github.com/dascritch/machincast/issues/962)), une autre passe à `expired` les sonores `active` arrivés au bout ; chacun est consigné.
	Le `RETURNING` est permis sur `sounds`, que la lecture peut lire, jamais sur `log`.
- La diffusion vérifie le sonore de chaque passage qui commence, et tous les sonores au démarrage puis toutes les `EXPIRY_CHECK`.

## Sorties

- `machincast.player.outputs.Outputs` ([#19](https://github.com/dascritch/machincast/issues/19)) : la diffusion l'appelle à chaque passage qui commence (`started_play`) et qui finit (`finished_play`).
	La page HTML et la playlist se recalculent depuis l'airplay, et survivent donc à un redémarrage ; le CSV du jour reçoit une ligne par passage terminé.
- Le masquage ne s'applique qu'à la sortie publique : `hides(hidings, default)` prend le premier niveau renseigné, événement, séquence, banque, sonore, sinon la configuration.
- Une sortie ne doit jamais arrêter la diffusion : toute `OSError` à l'écriture devient une alerte `sortie inaccessible`, une fois par chemin.
- Les tests écrivent leurs sorties dans leur répertoire temporaire, jamais aux chemins de la configuration de test.
- `saving.record` recopie les alertes et incidents dans le journal du binaire (sortie d'erreur).

## Écritures autorisées

Connexion par `machincast.database.open_connection(…, Role.PLAYBACK)`.
Ces écritures sont garanties par les droits PostgreSQL ([spec § 3.2](../spec/3-base-de-donnees.md#32-rôles-et-droits)).
L'airplay et le log ne s'écrivent que par `machincast.player.saving` (`begin_play`, `finish_play`, `close_unfinished`, `record`), qui appelle `machincast.player.queries` : un scénario d'`saving.feature` refuse tout autre `INSERT INTO log` dans le binaire lecture ([#17](https://github.com/dascritch/machincast/issues/17)), et tout autre appel de `queries.insert_log` ([#583](https://github.com/dascritch/machincast/issues/583)).

- `airplay` : une ligne par passage, insérée à son début ; seule sa fin (`ended_at`, `played_duration`, `without_incident`) se modifie ensuite, et une fois ([#674](https://github.com/dascritch/machincast/issues/674)).
- `log` : toutes les opérations, normales et incidents.
	Le rôle ne peut pas lire cette table : pas de `RETURNING` sur une insertion dans `log`.
- `sounds.state` : passage de `scheduled` à `active` à la date de début ([#962](https://github.com/dascritch/machincast/issues/962)), et à `expired` au maximum de lectures ou à la fin de la période de diffusion, toujours consignés dans le log ; jamais un autre état ([#66](https://github.com/dascritch/machincast/issues/66)).

## Mode simulation

Aucune écriture en base, aucune sortie sonore, état tenu en mémoire, graine reproductible, sorties .csv, .pls et .html nommées à part ([#21](https://github.com/dascritch/machincast/issues/21), [spec § 5.5](../spec/5-binaire-lecture.md#55-mode-simulation)).

- La simulation rejoue la vraie `Broadcast` : toute règle de lecture vaut donc pour les deux.
	Un nouvel accès à l'airplay ou au log passe par l'historique, `History` (`machincast.player.history`), jamais par une requête directe dans un autre module : sinon la simulation ne verrait pas ses propres passages.
- Toute la simulation tient dans `read_only` : une transaction `READ ONLY` que PostgreSQL protège lui-même.
	Un scénario vérifie qu'une écriture y est refusée.
- `Broadcast` attend un `Engine` et des `PlaybackTrack` (`machincast.player.engine`) : `AudioEngine` à l'antenne, `SimulatedEngine` en simulation.

## Interfaces exposées

- Socket Unix d'état pour l'interface graphique ([#20](https://github.com/dascritch/machincast/issues/20), `machincast.player.state.StateSocket`) : format décrit par le [contrat des échanges avec Machin player](../developpement/contrat-player.md), règles au [§ 5.4](../spec/5-binaire-lecture.md#54-socket-détat).
	Un champ s'ajoute au contrat et à `machincast.player.publication` dans la même PR.
- La socket ne doit jamais bloquer la diffusion : un fil par client, et `publish` ne fait que déposer le dernier message.
- Le prochain sonore est réservé au début de chaque passage (`Scheduler.reserve`, sans alerte de blanc), et revalidé avant d'être joué (`Scheduler.validate`).
- Sortie audio GStreamer choisie dans la configuration (ALSA, PulseAudio, PipeWire).

- **Découpage de `Broadcast`** ([#440](https://github.com/dascritch/machincast/issues/440)) : `player/broadcast.py` garde la machine à états ; les types (`Parameters`, `Playback`, `Planned`…, `crossfade`) sont à `broadcast_types.py`, les textes annoncés à `broadcast_text.py`, le calcul du plan et des horizons à `broadcast_plan.py`, la perte du sonore à l'antenne à `loss_rules.py` ([#774](https://github.com/dascritch/machincast/issues/774)), et les interruptions (avancer, interrompre, couper par secours ou par feed) à `interruptions.py` (`Broadcast.interruptions`).
	Un comportement neuf va dans le module de sa responsabilité.
- Une insertion à la main ([#530](https://github.com/dascritch/machincast/issues/530)) ne coupe pas le sonore en cours : `Scheduler.insertion` nomme le passage après lequel elle joue, et ses passages n'ont pas d'élément d'événement (`rundown.INSERTED`, `event_item_id` vide).
	La suite de la liste se lit par `History.last_item`, qui ignore ces passages ; une séquence insérée se poursuit par `Scheduler._inserted`, d'après son dernier élément de séquence.

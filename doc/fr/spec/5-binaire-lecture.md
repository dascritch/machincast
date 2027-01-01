# 5. Binaire lecture

`Machin_player` ne fait que lire les événements et les jouer.
Il lit le fichier de configuration à son lancement et tourne comme service systemd.
Sans périphérique d'antenne (`audio.device`), il refuse de diffuser, sauf sur la sortie `factice` ([#116](https://github.com/dascritch/machincast/issues/116)).

Boucle de diffusion ([#88](https://github.com/dascritch/machincast/issues/88), `machincast.player.broadcast`) : connecté à la base de production avec le rôle `machincast_player`, le binaire consigne son démarrage, puis avance par pas d'environ 50 ms, à l'heure de son horloge.
À chaque pas : les voies finies terminent leur passage dans l'airplay ; pendant un sonore, l'ordonnanceur dit s'il faut couper net ; au début du crossfade de fin du sonore en cours, il donne le suivant, lancé aussitôt s'ils se superposent et que son fade-in n'est pas plus court que le fade-out du sortant, sinon à la fin du sortant moins ce fade-in ([#823](https://github.com/dascritch/machincast/issues/823), `engine.sequencing`) ; s'ils ne se superposent pas, à la fin du sonore en cours ; sans rien sur la sortie, le suivant démarre, ou c'est un blanc.
Une décision part toujours de la grille telle qu'elle est en base, mais ne la relit que si elle a changé ([#1014](https://github.com/dascritch/machincast/issues/1014), `PostgresRepository.grid`) : une courte requête, `GRID_VERSION`, donne d'abord sa version, et un changement validé vaut dès le pas suivant, sans demande de l'interface.
SIGTERM et SIGINT demandent l'arrêt, pris en compte à la fin du pas : les passages en cours se terminent sans incident, et l'arrêt est consigné.
Base injoignable, perdue, ou sortie audio impossible à créer : code de sortie 1.

## 5.1 Lecture audio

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
	Un fondu qui déborderait du fichier, faute de silence assez long, y est coupé ; `crossfades.recede` le fait plutôt reculer dans le son, juste assez pour garder sa durée ([#1287](https://github.com/dascritch/machincast/issues/1287)) : toujours, jamais, ou sauf quand la lecture, le point ou la position du fondu est réglé à la main de ce côté (`fades.receding`).
	Reculé, il ne dépasse pas une borne de lecture réglée à la main, et ne recouvre toujours pas un pic au-dessus du seuil de crête.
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
- Lecteur bloqué ([#281](https://github.com/dascritch/machincast/issues/281), [#1202](https://github.com/dascritch/machincast/issues/1202)) : sur un poste très chargé, `playbin3` ne branche parfois jamais de décodeur, sans erreur ni son ([#504](https://github.com/dascritch/machincast/issues/504)).
	Un fichier dont la voie n'a pas atteint l'état PLAYING 2 secondes après son démarrage (`engine.STARTUP_DELAY`) est relancé, une seule fois, avec sa partie jouée, ses effets, son niveau et ses fondus (`Track._relaunch`).
	Son passage reste le même dans l'airplay, et le journal du binaire note la relance.
	Mesuré processeur saturé, une relance a suffi à chaque fois : 43 sonores bloqués sur 800 avec GStreamer 1.24.2, 14 sur 360 avec GStreamer 1.28.2 et PipeWire 1.6.2, tous repartis en un peu plus de 2 secondes.
	Un fichier dont la voie n'a toujours pas atteint l'état PLAYING 10 secondes après son premier démarrage (`Track.blocked`, `loss_rules.Blocked`, `loss_rules.GUARD_DELAY`, le délai de garde, [#278](https://github.com/dascritch/machincast/issues/278), à l'horloge monotone du poste) est coupé : son passage se termine en incident (`lecture bloquée`), et le sonore suivant joue, comme après un sonore fini.
	Le sonore n'est pas écarté : le blocage est fortuit, et il rejoue à son tour suivant.
	Un stream n'est pas concerné : sa connexion a son propre délai, et sa chute son repli ([§ 4.7](4-ordonnancement.md#47-streams)).
- Blanc dans un sonore ([#122](https://github.com/dascritch/machincast/issues/122), `Track.dead_air`, `loss_rules.DeadAir`) : dans chaque voie, un élément `level`, placé avant l'élément `volume`, mesure le niveau du sonore lui-même toutes les 100 ms (`engine.LEVEL_MEASURE`) : les fondus et une voie muette ne font pas de blanc.
	Le sonore en cours qui reste `dead_air.duration` (10 s par défaut) sous `dead_air.threshold` (-90 dB crête par défaut), sur tous ses canaux, présente un blanc, signalé une fois même s'il dure ; le suivant vient après du son.
	Le log note l'incident `blanc dans un sonore`, avec l'emplacement, la durée, la position du début du blanc dans le fichier (depuis le début de la lecture pour un stream) et son niveau moyen, en énergie : `…/jingle.flac : blanc de 10 s à 1:23,4 du sonore, niveau moyen -95,2 dB`, ou `silence numérique` sous -200 dB.
	Avec `dead_air.fallback`, un fichier est coupé, son passage se termine en incident, et le sonore suivant joue aussitôt (`, le sonore suivant est joué`) ; un stream passe au secours ([§ 4.7](4-ordonnancement.md#47-streams)).
	Sans, le sonore continue, et son passage reste sans incident.
	Seul le sonore en cours compte : ni un sonore qui s'éteint, ni la simulation, qui n'a pas de son.
	À ne pas confondre avec un silence, au début ou à la fin d'un fichier, ni avec l'alerte `blanc`, rien à diffuser.
- S'il n'a aucun élément à lire dans le fil musical, il laisse un blanc et lève une alerte dans le log.
- Analyse au dernier moment ([#181](https://github.com/dascritch/machincast/issues/181), `machincast.player.analysis`) : au début de chaque sonore, quand il réserve le suivant et prévoit les sonores à venir, le binaire regarde si le prochain sonore, puis chacun des sonores à venir, et le sonore qui démarre sans avoir été réservé (le premier, ou après une coupure), est un fichier sans audit complet depuis la dernière modification de son fichier ([#401](https://github.com/dascritch/machincast/issues/401), [#646](https://github.com/dascritch/machincast/issues/646), `machincast.fingerprint.audited_since_modification`) : pas de date d'audit (`audited_at` vide, même vérifié par une indexation rapide), une date d'audit plus ancienne que la date de modification du fichier, un fichier changé depuis (date de modification ou taille), ou un fichier sain sans mesure de son niveau (`properties` → `loudness`, [#642](https://github.com/dascritch/machincast/issues/642)).
	Si c'est le cas, il lance `Machin_indexer --full-audit --sound N`, par son propre Python et avec sa configuration, dans un processus détaché de sa session, sans fenêtre, et ne l'attend jamais : un indexeur qui plante, ou pas encore fini, ne retarde ni ne bloque la lecture.
	Il le consigne (`info`, `analyse du prochain sonore`) ; une commande qui ne peut pas être lancée donne l'alerte `analyse impossible`.
	Cet audit ne prend aucun verrou : il se fait même pendant une indexation rapide ou un audit complet de toute la base ([§ 6](6-binaire-indexation.md)).
	Les sonores s'analysent dans l'ordre où ils joueront : le prochain, ceux à venir, puis, de plus en plus en avance, les fichiers placés dans la liste des événements dont une occurrence touche les six heures suivantes, ou dans leurs séquences (`analysis.files_ahead`), par exemple une émission d'une heure derrière des sonores de moins de trois minutes ; une banque ne dit pas d'avance ce qu'elle jouera.
	Un même sonore n'est pas redemandé avant une heure ; deux analyses tournent à la fois, au plus : la suivante part dès qu'une finit, au pas suivant de la diffusion, qui examine au plus dix sonores par pas.
	Un stream n'est jamais analysé.
	La simulation ne lance aucune analyse.

- Présentation au serveur audio ([#296](https://github.com/dascritch/machincast/issues/296), `machincast.audio.present`) : chaque sortie PipeWire ou PulseAudio dit le nom de son programme (`client-name`, `application.name`), celui de son flux (`media.name`) et l'icône `machincast` (`application.icon-name`, `application.icon_name`), pour PipeWire aussi dans les propriétés du client (`client-properties`) : « MachinCast lecteur », « Antenne » pour Machin player ; « MachinCast interface », « Pré-écoute » pour la pré-écoute ; « MachinCast interface », « Écoute de l'antenne » pour la source du vumètre de l'interface (`pipewiresrc`, `pulsesrc`, [#343](https://github.com/dascritch/machincast/issues/343)), dont la présentation garde les autres propriétés du flux (`stream.capture.sink`) ; « MachinCast envois », « Stream » pour la capture du streaming par Machin cast ([#1123](https://github.com/dascritch/machincast/issues/1123)) ; « MachinCast installation », « Son de test » pour l'essai de la sortie.
- Identité d'un nœud PipeWire ([#855](https://github.com/dascritch/machincast/issues/855), `machincast.audio.node_name`) : sans nom donné, PipeWire nomme le nœud d'après le processus, « python ».
  `pipewiresink` et `pipewiresrc` reçoivent `node.name`, le nom du programme et celui du flux sans accents ni espaces, `MachinCast_lecteur.Antenne`, et `node.description`, « MachinCast lecteur : Antenne ».
  Les sorties ALSA et PulseAudio n'en ont pas.
	Sans elles, la sortie se présentait sous le nom de l'interpréteur, « Python 3.14 ».
	Le réglage du son de Plasma ne montre qu'une icône du thème : `install.sh` installe celle de MachinCast en `icons/hicolor/512x512/apps/machincast.png` du compte.
	Une sortie ALSA ou factice n'a rien à présenter.
	Dès le début de leur `run`, `Machin_player` et `Machin_interface` se nomment aussi auprès de GLib (`machincast.audio.identify` : `GLib.set_application_name`, et le binaire en `GLib.set_prgname`), pour les clients du serveur audio que MachinCast ne présente pas lui-même, comme celui du `Gst.DeviceMonitor` sous PulseAudio.
	GLib n'accepte qu'un nom d'application par processus : le premier reste, et un nouvel essai, dans un processus qui lance plusieurs binaires comme les scénarios, ne le redonne pas, sans avertissement ([#619](https://github.com/dascritch/machincast/issues/619)).
- Départ d'un flux PipeWire ([#1130](https://github.com/dascritch/machincast/issues/1130), `machincast.audio.activate_pool`) : `pipewiresink` active sa réserve de tampons dès qu'il connaît le format du son, avant de se connecter, par une sonde sur son entrée.
	Laissé à lui-même, il ne l'active qu'au premier son joué ; si PipeWire lui donne le format avant, son fil et celui de GStreamer s'attendent l'un l'autre, et plus aucun flux du processus ne joue ni ne s'arrête, tous partageant le même fil de PipeWire.
	La pré-écoute de l'interface passe par la même sortie.
- Verrou sur le périphérique ([#345](https://github.com/dascritch/machincast/issues/345), `machincast.audio.lock`) : une sortie PipeWire qui vise un périphérique (`target-object`) le garde, par trois propriétés de son flux (`stream-properties`, `audio.LOCK`) : `node.dont-fallback`, jamais de repli sur la sortie par défaut ; `node.linger`, qui attend le périphérique absent au lieu de finir en erreur ; `node.dont-move`, qui refuse un déplacement par le réglage du son du poste.
	Le VU-mètre ([§ 8.1](8-interface-graphique/8.1-ecran-par-defaut.md)) verrouille de même sa source.
	Sans verrou, quand le périphérique de l'antenne disparaissait, WirePlumber reliait l'antenne à la sortie par défaut, souvent la pré-écoute.
	Avec le verrou, tant que le périphérique manque, la voie reste en lecture (PLAYING), reliée à rien, sans erreur, et sa position n'avance plus : le sonore reprend où il en était dès que le périphérique revient.
	La garde du lecteur bloqué ne se déclenche donc pas.
	Une sortie sans périphérique (`audio.device` vide), PulseAudio, ALSA ou factice n'a pas de verrou.

## 5.2 Écritures

- `airplay` : une ligne par passage, insérée à son début, puis sa fin remplie (`ended_at`, `played_duration`, `without_incident`), par `machincast.player.saving` ([#17](https://github.com/dascritch/machincast/issues/17), [#674](https://github.com/dascritch/machincast/issues/674)).
	L'artiste et le titre restent ceux du moment du passage, même modifiés entre-temps.
	Au démarrage, avant toute action (`Broadcast.start`, `saving.close_unfinished`), Machin player ferme les passages qu'un arrêt brutal a laissés sans fin : chacun finit au plus tard à la fin de son sonore, s'il a une durée, sinon à son début, jamais après ce démarrage, sans incident faux (`without_incident` à faux), avec un incident `player interrompu` au log : « « Café à minuit », commencé le 2026-10-15 20:00:00, était sans fin : clos au démarrage de Machin player ».
	Une coupure nette n'est pas un incident (`without_incident` vrai) ; une lecture interrompue par une erreur, si.
- `log` : toutes les opérations, normales comme incidents, avec l'heure de l'horloge du binaire.
	Natures déjà consignées : `démarrage` (info), `arrêt` (info), `début d'événement`, `fin d'événement`, `début de séquence` et `fin de séquence` (info, [#153](https://github.com/dascritch/machincast/issues/153)), `coupure nette` (info), `interruption manuelle` (info, [§ 4.9](4-ordonnancement.md#49-interruption-manuelle)), `événement avancé` (info, [#257](https://github.com/dascritch/machincast/issues/257)), `sonore activé` (info, [#962](https://github.com/dascritch/machincast/issues/962)), `sonore expiré` (info), `élément sauté` (info), `reconnexion abandonnée` (info), `blanc` (alerte ; `silence` avant [#291](https://github.com/dascritch/machincast/issues/291)), `événement terminé plus tôt` (alerte), `sortie inaccessible` (alerte), `socket d'état indisponible` (alerte), `fichier modifié` (alerte), `fichier introuvable` (incident), `lecture interrompue` (incident), `lecture bloquée` (incident, [#281](https://github.com/dascritch/machincast/issues/281)), `blanc dans un sonore` (incident, [#122](https://github.com/dascritch/machincast/issues/122)), `flux tombé` (incident), `reprise du flux` (incident), `analyse du prochain sonore` (info) et `analyse impossible` (alerte), [#181](https://github.com/dascritch/machincast/issues/181).
- Débuts et fins à l'antenne ([#153](https://github.com/dascritch/machincast/issues/153), `Broadcast._note_on_air`) : avant chaque passage qui commence, et à l'arrêt, le binaire note, au niveau info et avec l'événement, la fin de la séquence puis de l'événement que le passage ne continue pas, puis le début des siens.
	Un événement commence avec son premier passage (`« Journal », émission, de 20:00 à 20:30`, `« Élections », spécial, depuis 20:00`, `« Continue », fil musical, permanent`) et finit quand un passage d'un autre événement commence, coupure comprise, ou à l'arrêt (`« Journal »`).
	Une séquence (`« Pub », dans « Continue »`) commence avec un passage qui ne suit pas le précédent un élément plus loin dans la même séquence : une séquence qui revient aussitôt recommence.
	Les heures sont celles de l'antenne ; un blanc ne termine rien.
	La simulation les note de même dans son log.
- Démarrages et fins des programmes ([#341](https://github.com/dascritch/machincast/issues/341), [#342](https://github.com/dascritch/machincast/issues/342), `machincast.runs`) : `Machin_indexer`, `Machin_maintenance-db`, `Machin_purge` et `Machin_player`, hors simulation, notent au journal et au log, à chaque lancement (`machincast.cli.launch`, `recording`), leur démarrage, nature `start` (`démarrage`, info) : `Machin_indexer 0.9.0, pid 4812: --full-audit`, puis leur fin, nature `end` (`fin`) : `Machin_indexer, pid 4812: exit code 0`, au niveau info pour le code 0, incident sinon ; une exception qui interrompt le programme donne le code 1, Ctrl-C le code 130. Au démarrage, si le précédent du même programme n'a pas de fin et que son processus ne tourne plus (son pid n'existe plus, ou le démarrage est d'avant celui du poste, `/proc/stat`), un incident `probable crash` (`plantage probable`) le note : `Machin_purge, pid 3920, started on 2026-11-03 12:00, did not log its end`, suivi, s'il a laissé un rapport de crash ([§ 2, Rapports de crash](2-composants.md#rapports-de-crash)), de `; crash report <chemin>`.
	La purge et la maintenance écrivent avec le compte propriétaire de la base, l'indexation et la lecture avec leur rôle ; la lecture garde sa ligne `stop` (`arrêt demandé`) à l'arrêt par Ctrl-C ou SIGTERM, et ne note plus de ligne `start` à elle ([#342](https://github.com/dascritch/machincast/issues/342)).
	Un `systemctl stop` envoie SIGTERM : la fin est notée ; un `kill -9`, le manque de mémoire ou une coupure de courant n'en laissent pas, et le redémarrage du service note le plantage probable.
	Ne notent rien : `Machin indexer --sound N`, que demande `Machin player` avant chaque sonore ; un lancement à la configuration invalide, qui ne sait pas quelle base joindre ; une base injoignable, ce que dit le journal.
	`Machin maintenance-db --keep-open` note sa fin avant de garder son terminal ouvert (`then`).
- `sounds.state` : passage à `expired` ([§ 4.5](4-ordonnancement.md#45-sonore-jouable)).

## 5.3 Modules de sortie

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
Un module public applique le masquage ([§ 4.8](4-ordonnancement.md#48-métadonnées-publiques-et-masquage)).

## 5.4 Socket d'état

Le binaire expose une socket Unix donnant à l'interface : état de marche, sonore en cours (début, durée, fin estimée, progression), prochain sonore (début et fin estimés, durée, indicateur « sain »), et les 5 sonores à venir après lui ([§ 4.10](4-ordonnancement.md#410-playlist-immédiate)).

Mise en œuvre ([#20](https://github.com/dascritch/machincast/issues/20), `machincast.player.state`) :

- **Chemin** : `player.state_socket` dans la configuration ; par défaut, avec le service de diffusion, `/run/machincast/lecture.sock`, dans son répertoire d'exécution, quand le compte y écrit (`machincast.service.shared_runtime`, [#381](https://github.com/dascritch/machincast/issues/381)) : la socket y est en `0660`, au groupe `machincast`, où est le compte de MachinCast, et le répertoire reste celui de tmpfiles.d (`2770`) ; sinon `$XDG_RUNTIME_DIR/machincast/lecture.sock`, ou `/run/user/<uid>/machincast/lecture.sock` sans cette variable, dont le répertoire est en `0700` et la socket en `0600` : seul le compte qui diffuse les lit.
	Une socket déjà ouverte par un autre `Machin player` refuse la seconde diffusion (code de sortie 1, « un autre Machin player diffuse déjà ») ; une socket laissée par un binaire arrêté brutalement est remplacée.
	Une socket impossible à créer pour une autre raison est consignée (`socket d'état indisponible`, alerte), et la diffusion continue sans elle.
- **Protocole** ([#1090](https://github.com/dascritch/machincast/issues/1090)) : à la connexion, le binaire envoie le dernier état, puis chaque nouvel état, un message `Publication` du [contrat protobuf](../../../src/machincast/shared/protocol/player.proto), en binaire, précédé de sa longueur ([contrat des échanges avec Machin player](../developpement/contrat-player.md)).
	Le contrat décrit chaque champ ; cette page ne les recopie pas.
	Le binaire publie à chaque changement, et au moins chaque seconde pendant un sonore pour la progression.
	Un client lent ou qui se déconnecte ne gêne jamais la diffusion.
	Un état que le contrat ne sait pas dire n'est pas publié, et ne coupe pas l'antenne : le journal du binaire le dit, une fois par raison (`état non publié`).
- **Demandes** ([#104](https://github.com/dascritch/machincast/issues/104), [#1089](https://github.com/dascritch/machincast/issues/1089)) : un client peut envoyer des demandes, des messages `Request` du [contrat protobuf](../../../src/machincast/shared/protocol/player.proto), en binaire, chacun précédé de sa longueur ([contrat des échanges avec Machin player](../developpement/contrat-player.md)).
	Une demande porte une seule commande ; leur effet à l'antenne est décrit au [§ 4.9](4-ordonnancement.md#49-interruption-manuelle).

	| Commande | Effet |
	| --- | --- |
	| `interrupt` | Passer au sonore suivant, après la séquence, ou de l'événement au fil musical ([#104](https://github.com/dascritch/machincast/issues/104)) ; revenir au début du sonore ou de l'événement ([#366](https://github.com/dascritch/machincast/issues/366)), ou de la séquence ([#530](https://github.com/dascritch/machincast/issues/530)). |
	| `insert` | Jouer après le sonore en cours une séquence, un sonore d'une banque ([#530](https://github.com/dascritch/machincast/issues/530)) ou un sonore ([#675](https://github.com/dascritch/machincast/issues/675)), avec, s'il le faut, un blanc de 5 secondes avant, après, ou les deux ([#594](https://github.com/dascritch/machincast/issues/594)). |
	| `advance` | Commencer aussitôt l'événement suivant publié, que la demande nomme ([#257](https://github.com/dascritch/machincast/issues/257)). |
	| `cut_by_fallback`, `cut_by_feed` | Couper l'antenne par un événement de secours, ou par le stream d'un feed ([#323](https://github.com/dascritch/machincast/issues/323)). |
	| `reread_grid` | Relire la grille, après une session sautée ou rétablie ([#273](https://github.com/dascritch/machincast/issues/273)), ou une fiche enregistrée, supprimée ou restaurée ([#266](https://github.com/dascritch/machincast/issues/266), [§ 4.10](4-ordonnancement.md#410-playlist-immédiate)). |
	| `regenerate` | Refaire le tirage du prochain sonore et des sonores à venir, même sans changement de la grille ([#858](https://github.com/dascritch/machincast/issues/858)). |
	| `change_default_crossfades` | Prendre d'autres crossfades par défaut, de 0 à 10 secondes, et un autre recul des fondus ([#1287](https://github.com/dascritch/machincast/issues/1287)), sans redémarrer ([#1006](https://github.com/dascritch/machincast/issues/1006)) : le sonore à l'antenne garde les siens ; le prochain et les sonores à venir prennent les nouveaux. L'interface les écrit d'abord dans la configuration, que lira le prochain démarrage. |

	Un fil par client les lit ; la diffusion les traite au début de son pas suivant, dans l'ordre d'arrivée.
	protobuf vérifie les types ; `Machin player` vérifie le reste (`state.read_request`) : une commande connue, l'identifiant de ce qu'elle vise, et les bornes d'un crossfade.
	Une demande illisible, incomplète ou inconnue est ignorée et signalée dans le journal du binaire (`demande ignorée sur la socket d'état`).
	Une demande de plus de 4096 octets, ou dont la longueur est illisible, l'est aussi, et ferme la connexion : la suite des octets n'a plus de sens.
	Seul le compte qui diffuse peut ouvrir la socket : il n'y a pas d'autre contrôle.
- **Socket de l'intranet** ([#549](https://github.com/dascritch/machincast/issues/549)) : le binaire ouvre une seconde socket, au même protocole et aux mêmes états, que seul le serveur intranet joint : `player.intranet_socket` dans la configuration ; par défaut, à côté de `player.state_socket` quand la configuration la donne, sinon, avec le service, `/run/machincast-webserver/intranet.sock`, dans le répertoire que tmpfiles.d recrée au compte du service et au groupe `machincast-webserver` (`2750`), la socket en `0660` ; sinon à côté de la socket d'état par défaut, privée au compte.
	Chaque demande y nomme le compte de l'API qui la fait, `user`, obligatoire : le serveur intranet le tient de la session, et le binaire ne le croit que là, où rien d'autre ne se connecte ; sur la socket d'état, une demande qui nomme un compte est ignorée.
	Le log dit, pour chaque action d'antenne demandée, d'où elle vient, et le compte de l'API qui l'a faite (`log.origin`, `log.api_user`).
	Une demande de l'intranet peut aussi donner un identifiant, `id`, de 1 à 64 lettres, chiffres, `_` ou `-` ([#593](https://github.com/dascritch/machincast/issues/593)) : le binaire lui répond, sur la même connexion, entre deux états, par un `Reply` du contrat qui le reprend : la demande est faite, ou refusée avec sa raison, en anglais, que le serveur intranet traduit (`live.ask`, qui attend la réponse 5 secondes au plus).
	L'appelant HTTP qui veut pouvoir renvoyer sa demande sans qu'elle soit rejouée lui donne un identifiant, `Request.id`, transmis tel quel ; `live.ask` en donne un à une demande qui n'en a pas ([#1174](https://github.com/dascritch/machincast/issues/1174)).
	`Machin player` retient la réponse par compte et identifiant pendant une minute (`machincast.player.replies`) : la même demande, renvoyée d'ici là, reçoit la même réponse, sans être rejouée ; passé ce délai, elle est une nouvelle demande.
	Un identifiant déjà donné depuis moins d'une minute à une autre demande est refusé.
	Cette mémoire est celle du processus : un redémarrage de `Machin player` l'efface.
	Seule la diffusion la lit et l'écrit, en prenant les demandes dans la file : rien n'est partagé avec les fils des clients ([règle 17](../regles/architecture.md#cœur-audio-et-plugins)).
	Une demande incomplète ou inconnue qui donne un identifiant valide reçoit aussi son refus ; sur la socket d'état, une demande qui donne un identifiant est ignorée.
	Un refus d'une demande de l'intranet se consigne au log, au niveau `warning`, avec son origine et son compte, comme une demande faite (`Interruptions._refuse`).
	`live.ask` distingue trois issues ([#1173](https://github.com/dascritch/machincast/issues/1173)) : `done` quand Machin player l'a faite ; `refused` quand il l'a refusée avec sa raison, ou quand la connexion a été refusée avant tout envoi ; `unknown` quand la demande est partie sans réponse reçue à temps.
	Chaque demande identifiée laisse une ligne d'audit au journal, avec le compte, l'identifiant, la commande et l'issue, sans donnée sensible.
	À l'arrêt, un dernier état `STATUS_STOPPED` part, puis la socket est fermée et effacée.
- **Prochain sonore** : il est réservé dès le début du sonore en cours (décidé en relecture de [#20](https://github.com/dascritch/machincast/issues/20)) : c'est lui qui est joué ensuite, tiré au hasard compris.
	La réservation tombe si un événement coupe la diffusion, si son événement n'est plus actif, ou s'il n'est plus jouable (désactivé, expiré) : le suivant est alors choisi à ce moment-là.
	Une réservation sans rien de jouable ne déclenche pas l'alerte de blanc, qui vient à la fin du sonore en cours.
	Pendant un stream qui s'éteindra à la fin de son événement, le prochain sonore est choisi pour cette fin ([#242](https://github.com/dascritch/machincast/issues/242)) : c'est celui de l'événement qui reprendra l'antenne, et non le stream lui-même, que son émission, qui boucle, redonnerait à son début.

Ce que les champs du contrat ne disent pas d'eux-mêmes :

- **Blanc demandé par une insertion** ([#594](https://github.com/dascritch/machincast/issues/594)) : pendant qu'il dure (`blank_until`), l'état reste `STATUS_PLAYING`.
- **Sonore sortant** ([#955](https://github.com/dascritch/machincast/issues/955)) : pendant un crossfade, `current` est le sonore entrant, qui joue déjà, et `outgoing` le sortant encore audible.
	Tant que le sonore entrant n'a pas démarré (son fade-in plus court que le fade-out du sortant, [#823](https://github.com/dascritch/machincast/issues/823)), il reste annoncé dans `next`.
- **Événement suivant** ([#257](https://github.com/dascritch/machincast/issues/257)) : absent sans événement dans les sept jours, et à l'arrêt.
	Il est cherché au début de chaque sonore, après une demande, à son début, et au moins chaque minute.
- **Grille relue** ([#1121](https://github.com/dascritch/machincast/issues/1121)) : `grid_reread_at` change à chaque demande `reread_grid`, même si la grille n'a pas changé.
	Un client qui publie la programmation la relit quand cet instant change.
- **Sonores à venir** ([#228](https://github.com/dascritch/machincast/issues/228)) : 5 au plus ; aucun sans prochain sonore, pendant un blanc et à l'arrêt.
- **Artiste et titre** : jamais masqués, l'interface est privée.
	Le texte public est ce que la page publique affiche, masquage appliqué ([§ 4.8](4-ordonnancement.md#48-métadonnées-publiques-et-masquage)) ; pour un sonore à venir, au nom de l'événement qui lui prêtera le sien ([#858](https://github.com/dascritch/machincast/issues/858)).
	Il est absent en simulation, sans base, et pour un passage qui n'est pas encore dans l'airplay.
- **Événement qui prête son nom** ([#399](https://github.com/dascritch/machincast/issues/399)) : pour le sonore en cours, `lender` change dès l'heure où le prêt commence ou cesse.
- **Fin prévue** : l'instant de la coupure pour un sonore qu'un événement coupera, même un stream ([#169](https://github.com/dascritch/machincast/issues/169)).
	Pour un stream que rien ne coupe, la fin de son événement, où il s'éteint, absente sans elle ([#242](https://github.com/dascritch/machincast/issues/242)).
- **Début prévu d'un sonore à venir** : au début du crossfade de fin du sonore précédent s'ils se superposent, à sa fin sinon ; à l'instant de la coupure si un événement coupe le sonore précédent ; après un stream, à la fin de son événement, ou après son crossfade de fin sans superposition.
- **Coupure** ([#169](https://github.com/dascritch/machincast/issues/169)) : `cut_by` nomme l'événement qui commencera pendant le sonore et le coupera net ([§ 4.2](4-ordonnancement.md#42-transitions)).
	Elle est cherchée au début du sonore, jusqu'au début de son crossfade de fin ; pour un stream, jusqu'à la fin de son occurrence, et 12 heures au plus.
- **Progression et mémoire tampon** ([#351](https://github.com/dascritch/machincast/issues/351)) : leur changement ne suffit pas à republier l'état.
- **Contexte d'un sonore** (événement, séquence, banque, texte public) : il est lu une fois par sonore, pas à chaque message.
- **Sain** : l'indicateur du [§ 4.6](4-ordonnancement.md#46-sonore--sain-).

Après une coupure annoncée, le prochain sonore est **anticipé** ([#169](https://github.com/dascritch/machincast/issues/169)) : c'est celui que choisira la décision prise à la coupure, si rien ne change d'ici là, tirage au hasard compris.
L'anticipation ne laisse aucune trace : rien n'est consigné, aucune occurrence n'est terminée et le hasard n'avance pas ; c'est la décision prise à la coupure qui choisit le sonore et consigne ce qu'il faut, comme un élément sauté.

## 5.5 Mode simulation

Sur option de lancement, le binaire simule la diffusion entre deux dates et heures :

- aucune écriture en base, aucune sortie sonore ;
- l'état de départ (positions séquentielles, cycles aléatoires, compteurs de lectures, séquence en cours) est lu depuis `airplay`, puis tenu en mémoire pendant toute la simulation ; les règles sont celles de la diffusion, séquences comprises ;
- une graine (seed) rend le hasard reproductible, notamment pour les tests ;
- la grille est lue une fois pour toute la simulation (`FrozenSchedule`) : en lecture seule, rien ne la change, et la relire à chaque pas coûtait plusieurs milliers de requêtes par journée ([#879](https://github.com/dascritch/machincast/issues/879)) ;
- seules des sorties .csv, .pls, .html et .json sont produites, nommées par défaut avec un préfixe `simulation` suivi des dates de début et de fin, nommage modifiable par paramètre ;
- le .pls et le .html montrent ce que la page publique montrerait, masquage appliqué ; le CSV, interne, garde l'artiste et le titre réels, même masqués, et ajoute les colonnes `public_text`, le texte que le public lirait ([#878](https://github.com/dascritch/machincast/issues/878)), et `hidden`, `yes` ou `no` selon que l'artiste et le titre lui sont masqués ([#827](https://github.com/dascritch/machincast/issues/827)).

Mise en œuvre ([#21](https://github.com/dascritch/machincast/issues/21), `machincast.player.simulation`, choix notés sur le [ticket](https://github.com/dascritch/machincast/issues/21#issuecomment-6199262518)) :

- **Commande** : `Machin_player --simulation DEBUT FIN [--seed N] [--name NOM] [--directory REPERTOIRE] [--temporary] [--progress]`.
	Les dates sont en ISO 8601, en heure du poste, et la fin suit le début.
	Code de sortie 2 sinon, et pour `--seed`, `--name`, `--directory`, `--temporary` ou `--progress` sans `--simulation`.
	`--temporary`, que passe l'onglet Simulation de l'interface, laisse ses sorties hors de la liste des fichiers créés ([§ 10](10-installation.md), [#652](https://github.com/dascritch/machincast/issues/652)) : des fichiers d'exécution, dans le répertoire temporaire de l'onglet.
	`--progress`, qu'il passe aussi, compte sur la sortie standard la part simulée de la période, en pour cent, une ligne à chaque changement ([#996](https://github.com/dascritch/machincast/issues/996), `player.__main__.Progress`).
- **Aucune écriture en base**, au sens du cahier des charges (« pas une seule entrée ») : la simulation ouvre une seule transaction `REPEATABLE READ, READ ONLY` (`read_only`), annulée à la fin.
	PostgreSQL y refuse toute écriture, et l'état de départ est celui de son ouverture.
- **État en mémoire** : la logique de lecture lit et écrit l'historique par un `Historique` (`machincast.player.history`), la base en diffusion (`IN_DATABASE`) ou la mémoire en simulation (`SimulatedHistory`).
	En mémoire, les passages, le log et les expirations simulés s'ajoutent à ce que la base contient : compteurs de lectures, cycles des banques, dernier élément de chaque événement.
- **Aucune sortie sonore** : `SimulatedEngine` ne crée aucun pipeline GStreamer.
	La diffusion (`Diffusion`, la même qu'à l'antenne) avance d'échéance en échéance : fin prévue d'une voie, début du crossfade de fin du sonore en cours, prochain début ou fin d'une occurrence (`grid.next_change`), fin de la période ; pendant un blanc, toutes les minutes.
- **Durées** : celles de la base.
	Un stream n'est pas contacté et tient jusqu'à la fin de son événement ou jusqu'à une coupure ; une entrée audio, non captée, de même ([#623](https://github.com/dascritch/machincast/issues/623)).
- **Sorties** : `<nom>.csv`, `<nom>.pls`, `<nom>.html` et `<nom>.json` dans le répertoire de `outputs.csv`, ou dans celui de `--directory` ([#37](https://github.com/dascritch/machincast/issues/37)).
	Le nom par défaut est `simulation-AAAA-MM-JJTHHMM-AAAA-MM-JJTHHMM`.
	Ce sont quatre fichiers pour toute la période.
	L'artiste et le titre du .pls et du .html sont masqués comme sur la page publique ([§ 4.8](4-ordonnancement.md#48-métadonnées-publiques-et-masquage)) ; le CSV garde les vrais, avec le texte public à côté ([#878](https://github.com/dascritch/machincast/issues/878)) ; l'emplacement de chaque fichier, donné dans les trois, permet de vérifier ce qui est joué (décidé en relecture de [PR #95](https://github.com/dascritch/machincast/pull/95)).
	La page HTML liste les alertes et incidents simulés, puis les passages, avec leur emplacement.
	Les alertes et incidents vont aussi sur la sortie d'erreur, préfixés de `simulation :`.
- **Montage** ([#107](https://github.com/dascritch/machincast/issues/107), `machincast.shared.montage`) : le `.json` dit ce que l'antenne aurait fait entendre, voie par voie.
	Chaque voie simulée garde son fichier, son instant, sa partie jouée, son gain, ses effets et l'enveloppe de volume de la vraie (`shared.fades`), fondus et coupures compris.
	Les plugins y donnent leur gain et leurs effets (`player.sound_gain`, `player.sound_effects`) comme à l'antenne.
	Un stream ou une entrée audio y est sans fichier, pour que sa durée puisse se dire.
- **Export en son** ([#107](https://github.com/dascritch/machincast/issues/107), `machincast.player.simulation_audio`) : un processus à part mixe le montage dans un nouveau fichier Ogg Vorbis, MP3 ou M4A, stéréo à 44,1 kHz ; il ne rejoue pas le hasard, et fait donc entendre exactement les passages montrés.
	Chaque sonore est décodé au fil du mixage (`mixdown_gstreamer`), son gain et ses effets appliqués ; son enveloppe, puis la somme des voies, se calculent par blocs d'une seconde (`mixdown`) : la mémoire ne dépend pas de la durée.
	Les débits proposés (`shared.sound_formats`), de 96 à 256 kb/s, sont des débits moyens : qualité 2 à 8 de Vorbis, V7 à V0 de LAME, débit constant en AAC ; par défaut 192 kb/s, soit la qualité 6 de Vorbis et V2 de LAME.
	Un sonore illisible laisse un silence et se signale ; un stream ou une entrée audio aussi.
	Le fichier s'écrit à côté (`machincast.sound_writer`), sous un nom provisoire, et ne prend le sien qu'une fois fini : un export arrêté ou en erreur ne laisse rien.
	Un fichier existant n'est jamais remplacé, et un répertoire de banque n'est jamais écrit ([#96](https://github.com/dascritch/machincast/issues/96)) ; ces répertoires se lisent en base, et l'export ne se fait pas si elle est injoignable.
	C'est une tâche de fond (`priority.to_background`), qui compte son avancement sur la sortie standard, comme `--progress`.

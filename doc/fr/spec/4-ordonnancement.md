# 4. Règles d'ordonnancement

## 4.1 Choix de l'événement actif

1. À tout instant, l'événement actif est celui de plus haute priorité dont la plage couvre l'instant, sauf s'il s'est terminé plus tôt pour cette occurrence (liste épuisée d'un événement sans fin, ou banque « ne pas répéter » sans autre élément jouable, voir [§ 4.4](#44-choix-dun-sonore-dans-une-banque)).
2. Deux événements de même priorité ne doivent pas se chevaucher : l'interface l'interdit à la saisie (`machincast.shared.grid.overlap`, [#32](https://github.com/dascritch/machincast/issues/32)).
	Deux occurrences se chevauchent si elles ont un instant commun ; une occurrence sans fin ne compte que par son début ; un fil musical permanent, un événement de secours et une session sautée ne chevauchent rien.
	Seul compte ce qui chevauche à partir de l'heure de la saisie : la grille déjà diffusée ne bloque rien, et un chevauchement en cours compte à partir de cette heure ([#271](https://github.com/dascritch/machincast/issues/271)).
	Un événement qu'un plugin espace ne chevauche que les jours où il joue : deux émissions d'un même créneau, l'une les semaines paires, l'autre les impaires, ne se chevauchent pas ([#712](https://github.com/dascritch/machincast/issues/712)) ; leurs occurrences se comparent sur un an (`grid.SPACED_OVERLAP_DAYS`), celles des autres sur une semaine.
	À priorité égale, une occurrence sans fin, ou un fil musical permanent, laisse la place à toute occurrence qui a commencé après elle, et reprend ensuite : un fil permanent sert de fond.
	Si deux occurrences bornées se chevauchent quand même, le binaire joue le **dernier modifié en base**.
3. Plusieurs fils musicaux peuvent coexister selon l'heure (nuit, jour), régis par leur récurrence.
	- Un plugin peut faire jouer l'occurrence d'un événement par un autre ([#608](https://github.com/dascritch/machincast/issues/608), `machincast.shared.grid.Substitution`) : chaque lecture de la grille (`GridRepository`) demande le point « grid.substitutions ».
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

## 4.2 Transitions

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

## 4.3 Liste de lecture d'un événement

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

## 4.4 Choix d'un sonore dans une banque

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
		La décision se prend quand le sonore suivant est réservé, dès le début du sonore en cours ([§ 5.4](5-binaire-lecture.md#54-socket-détat)).
	- Le mode simulation applique la même règle, à partir de l'airplay puis des passages simulés ([§ 5.5](5-binaire-lecture.md#55-mode-simulation)).
	- Schéma : colonne `banks.no_repeat`, dans la migration `0001.initial-schema`.

## 4.5 Sonore jouable

Un sonore est jouable s'il est à l'état `active`, ou `scheduled` avec une date de début venue (jamais en `preview`, tant que son fichier n'a pas été décodé), si l'instant est dans sa période de diffusion (quand elle est renseignée), et si son maximum de lectures n'est pas atteint.

Un sonore `scheduled` ([#962](https://github.com/dascritch/machincast/issues/962)) devient `active` à sa date de début de diffusion, début compris : le binaire lecture le vérifie en même temps que les expirations, avant elles, et le consigne dans le log (`sonore activé`, info, avec la date de début).
La diffusion n'attend pas cette vérification pour le jouer : un sonore `scheduled` dont la date est venue est jouable.

Passages automatiques à l'état `expired` par le binaire lecture, chacun consigné dans le log (`sonore expiré`, info, avec la cause) ([#18](https://github.com/dascritch/machincast/issues/18), `machincast.player.expiry`) :

- maximum de lectures atteint (`max_plays` comparé à `plays`, qui compte toutes les diffusions, même celles que la purge a effacées de l'airplay, [#1301](https://github.com/dascritch/machincast/issues/1301)) : vérifié à chaque passage qui commence ;
- date de fin de diffusion atteinte (la période s'entend fin exclue) : tous les sonores sont vérifiés au démarrage du binaire, puis chaque minute.

Seul un sonore `active` expire, et seule sa colonne `state` change.
Un état unique couvre les deux causes : l'interface retrouve la cause en comparant `max_plays` à `plays`, ou `broadcast_end` à l'heure courante.

## 4.6 Sonore « sain »

Indicateur affiché pour le prochain sonore et les sonores à venir : fichier présent, actif, lisible, dernière lecture sans incident.
Un sonore encore `scheduled` compte comme actif ([#962](https://github.com/dascritch/machincast/issues/962)) : un sonore à venir est annoncé avant sa date de début, quand il passera à partir d'elle.
Un stream n'est pas testé automatiquement ; l'interface permet de le tester à la demande.

## 4.7 Streams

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
	Toute capture PipeWire, entrée audio ou port de monitoring, réserve 16 tampons, ou `audio.capture_buffers` ([#1248](https://github.com/dascritch/machincast/issues/1248), [#1255](https://github.com/dascritch/machincast/issues/1255)) : avec les deux que donne le greffon de PipeWire 1.6, le son se perd à la capture, et l'entrée se joue hachée.
	Une entrée que le poste ne voit pas (`engine.present_input`, d'après `audio.input_devices`) met la voie en erreur dès son démarrage, « entrée audio … introuvable » : c'est un flux tombé, qui passe au secours, puis se retente comme un stream.
	Un stream à l'adresse directe joue dès son premier son, sans mémoire tampon réglée, comme avant.
- Début d'un événement de priorité égale ou supérieure : coupure nette, comme pour un fichier.
- Fin de l'événement du stream : le stream s'éteint pendant son `crossfade_end`, et s'arrête à la fin du fondu (aussitôt si `crossfade_end` vaut 0).
	Le sonore suivant démarre en même temps s'il a un `crossfade_start` (superposition, [§ 5.1](5-binaire-lecture.md#51-lecture-audio)), sinon à la fin du fondu.
- Flux tombé : toute interruption avant la fin de son événement, erreur réseau, réponse en erreur, fin propre du flux, ou flux **gelé** : la connexion reste ouverte, mais plus rien n'arrive, et la position du stream n'avance plus pendant le délai de garde, 10 secondes (`loss_rules.GUARD_DELAY`, le même que pour une lecture bloquée et pour la connexion d'un flux en HTTP/1.1, `Track.frozen`, `loss_rules.Frozen`, [#278](https://github.com/dascritch/machincast/issues/278)), même sans erreur du lecteur.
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
- Blanc dans un stream ([#122](https://github.com/dascritch/machincast/issues/122), [§ 5.1](5-binaire-lecture.md#51-lecture-audio)) : avec `dead_air.fallback`, un stream qui ne donne plus que du vide, sa connexion ouverte, laisse l'antenne comme un flux tombé, au secours ou à l'événement inférieur, avec l'incident `blanc dans un sonore` au lieu de `flux tombé`.
	Sa voie reste ouverte et muette : elle sert de sonde, sans nouvelle connexion, et le stream reprend l'antenne, de même, dès que son niveau repasse le seuil (`Track.heard`), avec l'incident `reprise du flux`.
	Une sonde qui tombe ou gèle entre-temps est reprise comme les autres, et ne reprend l'antenne qu'avec du son.
	Sans `dead_air.fallback`, le blanc est seulement noté, et le stream garde l'antenne.
- Les métadonnées ICY du flux ne sont pas relayées : l'artiste et le titre viennent de la base.
- Prolonger un stream dont le direct déborde : [#47](https://github.com/dascritch/machincast/issues/47).

## 4.8 Métadonnées publiques et masquage

Artiste et titre sont **masqués**, jamais remplacés ; affichés, un format peut les mettre en forme ([#170](https://github.com/dascritch/machincast/issues/170)).
Chaque niveau porte son indicateur de masquage.
La valeur retenue est celle du premier niveau renseigné, dans cet ordre de priorité :

**Événement > Séquence > Banque > Sonore > valeur par défaut du fichier de configuration**

Les sorties privées affichent toujours tout.
Les sorties publiques respectent le masquage.

Le niveau événement est celui de l'événement qui prête son nom au passage, s'il y en a un ([#399](https://github.com/dascritch/machincast/issues/399), [§ 4.3](#43-liste-de-lecture-dun-événement)) ; pour le sonore en cours, dès l'heure où le prêt commence ou cesse.

Quand l'artiste et le titre sont masqués, la sortie publique affiche à leur place :

1. le premier nom public renseigné qui n'est pas un format, dans le même ordre que le masquage : celui de l'événement, puis de la séquence, puis de la banque ([#99](https://github.com/dascritch/machincast/issues/99)) ;
2. sinon, le texte public par défaut de la configuration (`metadata.public_text`).

**Formats** ([#170](https://github.com/dascritch/machincast/issues/170)) : un nom public qui cite `{artiste}` ou `{titre}`, ou leurs noms anglais `{artist}` et `{title}`, est un format, et non un texte fixe.

- Quand l'artiste et le titre ne sont pas masqués, le premier format dont tous les champs cités sont connus les met en forme, dans l'ordre événement, séquence, banque, puis le format général, celui de tous les sonores ([§ 14.24](14-plugins/14.24-public-title.md)) ; sans format qui convienne, la sortie affiche « artiste – titre ».
- Masqués, un format ne sert jamais : le premier texte fixe s'affiche, ou le texte public.
- Le format général se lit avec les noms publics, dans la même requête (`shared.queries.SOUNDS_FORMAT`) : changé, il vaut au sonore suivant.
- Un autre mot entre accolades reste tel quel ; un champ cité par l'artiste ou le titre lui-même n'est pas rempli.
- Un format ne nomme pas une émission : le calendrier, son export et la grille des envois gardent alors le nom interne (`public_text.fixed_name`).

La règle est dans `machincast.shared.public_text`, la même pour la page publique, l'état de l'antenne, les streams, les envois, l'onglet Airplay et la simulation.

Mise en œuvre ([#19](https://github.com/dascritch/machincast/issues/19), `machincast.player.outputs`) : chaque indicateur `hide_metadata` vide hérite du niveau suivant.
Les indicateurs sont lus en base quand la page publique est écrite, à chaque passage.
Un passage sans artiste ni titre affiche aussi le premier texte fixe renseigné, ou le texte public.
Un nom public vide compte comme non renseigné.

## 4.9 Interruption manuelle

Le responsable d'antenne peut revenir au début du sonore ou de l'événement à l'antenne ([#366](https://github.com/dascritch/machincast/issues/366)), sauter au sonore suivant, sauter après la séquence en cours, couper l'événement par le fil musical ([#104](https://github.com/dascritch/machincast/issues/104), [#228](https://github.com/dascritch/machincast/issues/228)), ou avancer l'événement suivant ([#257](https://github.com/dascritch/machincast/issues/257)).
L'interface envoie la demande sur la socket d'état ([§ 5.4](5-binaire-lecture.md#54-socket-détat)), depuis le menu « Diffusion » ([§ 8.11](8-interface-graphique/8.11-menu.md)), ou le clic droit sur le prochain sonore de l'onglet Antenne ([§ 8.1](8-interface-graphique/8.1-ecran-par-defaut.md)) ; `Machin_player` la traite au début de son pas suivant (`Broadcast.interruptions.interrupt`).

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
	L'airplay n'enregistre pas le blanc ; le journal le note avec l'insertion, « …, avec un blanc de 5 secondes avant » ; la socket d'état l'annonce (`blank_before_seconds` d'un sonore annoncé, `blank_until` pendant qu'il dure, [§ 5.4](5-binaire-lecture.md#54-socket-détat)).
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
	`Machin_player` le publie (`next_event`, [§ 5.4](5-binaire-lecture.md#54-socket-détat)) ; la demande nomme son identifiant, et elle est ignorée si un autre est devenu l'événement suivant (`avance ignorée : l'événement suivant est « Journal », pas « Concert »`), ou s'il n'y en a pas (`avance ignorée : aucun événement suivant`).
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

## 4.10 Playlist immédiate

Après le prochain sonore, `Machin_player` prévoit les 5 sonores qui seront normalement diffusés ensuite ([#228](https://github.com/dascritch/machincast/issues/228), `Broadcast.upcoming`, `UPCOMING`).
La socket d'état les publie ([§ 5.4](5-binaire-lecture.md#54-socket-détat)), et l'onglet Antenne de l'interface les montre au-dessus de l'airplay ([§ 8.1](8-interface-graphique/8.1-ecran-par-defaut.md)).

- **Prévision** : chaque sonore à venir est choisi comme le serait le prochain, à l'heure où le précédent appellera son suivant : au début de son crossfade de fin, à la coupure par un événement qui commence ([§ 4.2](#42-transitions)), ou, pour un stream, à la fin de son événement.
	Les sonores prévus comptent comme joués pour les suivants : position dans les listes et les séquences, cycles des banques, compteurs de lectures.
	La prévision ne laisse aucune trace (`Scheduler.forecast`, `PlannedHistory`) : rien n'est consigné, ni en base ni dans le log, et l'état de l'ordonnanceur est rétabli, sauf le hasard.
	La liste s'arrête sur un blanc, ou après un sonore dont la fin est inconnue (un stream sans fin d'événement).
- **Engagement** : les sonores à venir sont ceux qui passeront, dans cet ordre, tirages au hasard compris.
	À chaque changement de sonore, dans la situation attendue (c'est le prochain sonore qui a démarré, la grille n'a pas changé, et la coupure du sonore en cours est celle qui était prévue), le premier sonore à venir devient le prochain, et un cinquième est prévu au bout de la liste ; les occurrences que sa décision avait terminées le sont pour de bon (`Scheduler.engage`), et ce qu'elle aurait consigné, comme un élément sauté, l'est alors (`Planned.recorded_list`).
- **Imprévu** : sur une interruption manuelle ([§ 4.9](#49-interruption-manuelle)), sauf le saut au sonore annoncé, une coupure qui n'était pas prévue, une grille modifiée dans ce qui règle l'antenne (dates, jours, priorité et suppression des événements, leur fin de liste et leurs secours ([#564](https://github.com/dascritch/machincast/issues/564)), leurs listes, leurs sessions sautées, les listes des séquences, un sonore de ces listes qui sort d'aperçu, une fois vérifié ([#1146](https://github.com/dascritch/machincast/issues/1146)) : `GRID_FINGERPRINT` ; un nom, un nom public, un masquage ou la seule date de modification n'en sont pas, [#266](https://github.com/dascritch/machincast/issues/266)), un stream tombé, ou un sonore annoncé qui n'est plus jouable à son tour, le prochain sonore et les 5 sonores à venir sont recalculés aussitôt que le sonore suivant démarre.
	Après une session sautée ou rétablie ([#273](https://github.com/dascritch/machincast/issues/273)), et après une fiche enregistrée, supprimée ou restaurée ([#266](https://github.com/dascritch/machincast/issues/266)), l'interface demande en plus de relire la grille ([§ 5.4](5-binaire-lecture.md#54-socket-détat)) : si l'empreinte a changé, la durée de lecture du sonore en cours (sa coupure par un événement), le prochain sonore et les sonores à venir sont recalculés sans attendre (`Broadcast.reread_grid`), sauf quand le sonore suivant est déjà lancé, au crossfade de fin ; sinon, rien ne change, et les sonores déjà tirés restent ceux qui passeront.
	Un sonore annoncé qui n'est plus jouable (désactivé, expiré, fichier introuvable) est remplacé par la décision prise à son tour.
- **Relecture** ([#858](https://github.com/dascritch/machincast/issues/858)) : quand la grille n'a pas changé, la même demande de relecture ne retire aucun sonore à venir, mais lui fait relire ce qu'il faut pour le jouer : artiste, titre, durée jouée, points de lecture, crossfades et texte public (`Broadcast._refresh_announced`).
	Une fiche de sonore, de banque ou d'événement enregistrée vaut ainsi pour les sonores déjà tirés, dans le player comme dans l'interface, qui suit ce que le player publie.
	La demande `regenerate` refait en plus leur tirage (`Broadcast.regenerate`), même sans changement.
	Le prêt de nom est lu à l'heure où chaque sonore annoncé commencera (`Scheduler.lender_at`) : l'émission qui prêtera le sien au fil musical le donne déjà à ses sonores à venir.
	Il se cherche au début de chaque sonore, après une demande, au début de l'événement suivant, et au moins chaque minute ([#780](https://github.com/dascritch/machincast/issues/780)), et non à chaque pas de la diffusion.
- **Coupure** : à la coupure par un événement, ou quand le sonore coupé finit plus tôt, le sonore annoncé pour cet événement est joué, même tiré au hasard, s'il est encore valable.

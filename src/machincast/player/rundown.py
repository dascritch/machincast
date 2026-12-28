"""Déroulé de la liste de lecture et transitions entre événements (https://github.com/dascritch/machincast/issues/14).

Spec § 4.2 et § 4.3. L'ordonnanceur décide, à chaque instant, ce que la sortie audio doit faire : continuer le
sonore en cours, le couper net, jouer un nouveau sonore, ou se taire. Il ne joue rien lui-même (moteur audio :
https://github.com/dascritch/machincast/issues/15) et n'écrit pas l'airplay
(https://github.com/dascritch/machincast/issues/17) : il lit l'airplay pour savoir où en est chaque liste.

Liste de lecture d'un événement (§ 4.3) :

- les éléments se jouent dans l'ordre de leur position ; un même élément peut revenir plusieurs fois ;
- un élément banque fait jouer un seul sonore de la banque (machincast.player.banks) ;
- une banque sans sonore jouable, ou un sonore qui n'est pas jouable, est sauté : on passe à l'élément suivant ;
- arrivée au bout, la liste reprend au début, sauf pour une émission ou un spécial sans fin, qui se termine alors
  pour cette occurrence : l'événement de priorité inférieure reprend la main ;
- une émission ou un spécial dont plus rien n'est jouable se termine de même ;
- une banque marquée « ne pas répéter » ne passe jamais deux fois de suite
  (https://github.com/dascritch/machincast/issues/63) : si le dernier passage de l'airplay, tous événements
  confondus, a été fourni par elle, l'élément qui la rappelle est sauté, comme une banque vide, et noté dans le log
  (info « élément sauté », une fois par élément et par passage). Si l'occurrence n'a alors plus rien de jouable,
  elle se termine (alerte « événement terminé plus tôt ») ; un fil musical se tait. À l'édition, ignored_calls
  donne les lignes qui seront toujours sautées ;
- une séquence (https://github.com/dascritch/machincast/issues/99) joue ses éléments dans l'ordre, chaque banque
  un seul sonore ; un élément non jouable est sauté, et une séquence dont rien n'est jouable est sautée comme une
  banque vide. Pour les transitions, elle se comporte comme un seul sonore : à la fin de son événement, elle va
  jusqu'au bout (suite de la séquence du dernier passage, _suite), sauf si un événement commence, qui la coupe net
  avec son sonore en cours. Sa position se lit dans l'airplay (sequence_item_id) ; elle ne reprend que si le
  dernier passage de tout l'airplay vient d'elle. Ensuite, la liste reprend à l'élément qui suit la séquence ;
- l'élément suivant se lit dans l'airplay : celui qui suit le dernier élément joué. Pour une émission ou un
  spécial, seuls comptent les passages de l'occurrence en cours, qui commence donc au début de sa liste ; un fil
  musical reprend toujours à l'élément qui suit son dernier joué, d'une occurrence à l'autre (§ 4.2).

Transitions (§ 4.2) :

- le début d'un événement coupe net le sonore en cours, quel qu'il soit ;
- à la fin d'un événement, si aucun autre ne commence, le dernier sonore est joué jusqu'au bout, puis l'événement
  actif (le fil musical) reprend ;
- rien à diffuser : un blanc, et une alerte dans le log, une seule fois par blanc.

Streams (§ 4.7, https://github.com/dascritch/machincast/issues/16) :

- un stream s'arrête au début d'un événement de priorité égale ou supérieure (coupure nette, comme un fichier), ou à
  la fin de son événement : il s'éteint alors pendant son crossfade de fin (eteindre). Dernier élément de la liste
  d'une émission, d'un spécial ou d'un imprévu sans fin, il joue jusqu'à ce qu'il s'arrête, comme le dernier fichier :
  la liste épuisée ne l'éteint pas (_plays_on, https://github.com/dascritch/machincast/issues/725) ;
- un flux tombé suspend son occurrence (suspendre) : tant qu'elle reste active, la liste de l'événement de secours
  du stream la remplace, ou, sans secours, l'événement de priorité inférieure ; la diffusion retente la connexion
  et reprend le stream dès qu'il revient (reprendre). Une autre occurrence active met fin à la suspension.

Interruption manuelle (https://github.com/dascritch/machincast/issues/104,
https://github.com/dascritch/machincast/issues/228) : sauter après une séquence l'abandonne (abandon_sequence),
et la liste reprend à l'élément qui la suit ; couper l'événement par le fil musical l'abandonne aussi, et termine
chaque occurrence active au-dessus du fil musical (return_to_background_programming), comme une liste épuisée, jusqu'à
sa fin
prévue.

Coupure par le secours ou par un feed (https://github.com/dascritch/machincast/issues/323, cut_by) : comme pour le
fil musical, chaque occurrence active au-dessus du fil musical est terminée ; puis un remplacement (Remplacement) tient
l'antenne, au-dessus de la grille, jusqu'à la fin prévue de l'événement coupé, ou, sans fin connue ou sous le fil
musical, jusqu'au début de l'événement suivant. Le secours y joue sa liste ; un feed, le stream qui le suit, au nom de
l'événement coupé (ELEMENT_HORS_LISTE : le passage ne vient d'aucun élément de liste). Un secours qui n'a plus rien de
jouable, un feed dont le stream ne l'est plus ou qui tombe (suspendre), rendent l'antenne à la grille : sous elle, le
fil musical. Une coupure par le fil musical, ou une avance, met fin au remplacement.

Playlist immédiate (https://github.com/dascritch/machincast/issues/228) : les sonores à venir se prévoient dans une
prévision (prevision), où les décisions voient les passages prévus comme joués et ne laissent aucune trace, sauf leurs
tirages au hasard, qui sont engagés : ces sonores seront joués. Quand l'un d'eux devient le prochain sonore, les
occurrences que sa décision a terminées le sont pour de bon (engager).

Prêter son nom (https://github.com/dascritch/machincast/issues/399, END_LEND_NAME) : une émission ou un spécial dont la
liste est épuisée, ou vide dès son début, se termine comme les autres, mais reste au-dessus de la grille jusqu'à sa fin
prévue : l'événement en dessous, le plus souvent le fil musical, y joue sa liste sous son nom (Choice.lender,
Decision.lender). Ce prêt se déduit de la grille et des occurrences terminées (_lender) : il survit à une prévision et
se retrouve après un redémarrage. Une coupure par le fil musical, par le secours ou par un feed y met fin.

Avant le choix (https://github.com/dascritch/machincast/issues/640, BEFORE_CHOICE) : chaque sonore choisi dans la liste
de l'événement actif est d'abord proposé aux plugins abonnés au point « player.before_choice », prévision comprise. Le
premier qui répond une banque fait passer un de ses sonores jouables avant lui, comme un sonore inséré : la liste
n'avance pas, et le candidat est choisi de nouveau au tour suivant. Ni la suite d'une séquence, ni un sonore inséré à la
main, ni le stream d'un feed ne le demandent.

Un sonore dont le fichier est introuvable au moment de le jouer est écarté (exclure) pendant
NOT_FOUND_FILE_RETRY : il est traité comme non jouable, pour ne pas le réessayer à chaque tour de liste
(https://github.com/dascritch/machincast/issues/88).
"""

import dataclasses
import uuid
from collections.abc import Collection, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta

import psycopg
from psycopg.rows import TupleRow

from machincast.conversion import integer_or_none
from machincast.i18n import N_, _
from machincast.player import queries
from machincast.player.airplay_repository import AirplayRepository
from machincast.player.banks import choose_sound, playable_sound
from machincast.player.history import IN_DATABASE, AirplayHistory, History, HistoryInPlayback, LastPlay, PlannedHistory
from machincast.player.saving import Play
from machincast.player.schedule_repository import ScheduleRepository
from machincast.player.sequences import SequenceItem, items_after, read_sequence, sequence_of_item
from machincast.player.sound_repository import SoundRepository
from machincast.plugins.on_air import Candidate, WatchedBank
from machincast.plugins.points import Points
from machincast.randomness import Randomness
from machincast.shared.grid import (
	Event,
	Occurrence,
	Priority,
	active_event,
	following_event,
	next_change,
	wall_hour,
)

NOT_FOUND_FILE_RETRY = timedelta(hours=1)
"""Durée pendant laquelle un sonore au fichier introuvable n'est plus proposé."""
OUTSIDE_LIST = 0
"""Identifiant de l'élément d'un passage qui ne vient d'aucune liste : le stream d'un feed qui coupe l'antenne."""
BEFORE_CHOICE = "player.before_choice"
"""Le point demandé avant chaque sonore choisi dans la liste de l'événement actif (machincast.plugins.points.CORE)."""
INSERTED = -1
"""Identifiant de l'élément d'un passage inséré à la main après un sonore : une séquence, ou un sonore d'une banque
(https://github.com/dascritch/machincast/issues/530). Son passage n'a pas d'élément d'événement dans l'airplay."""
REPLAYED = -2
"""Identifiant de l'élément d'un passage d'une occurrence qui rejoue les mêmes sonores qu'une session passée
(https://github.com/dascritch/machincast/issues/692). Son passage n'a pas d'élément d'événement dans l'airplay."""
END_REPLAY = "replay"
END_TO_FALLBACK = "fallback"
END_LEND_NAME = "lend_name"
"""Les valeurs de events.end_of_list (https://github.com/dascritch/machincast/issues/350,
https://github.com/dascritch/machincast/issues/399)."""

# Ce qu'un sonore en cours devient face à un nouvel instant (Scheduler._ongoing_verdict).
KEEP = "keep"
CUT = "cut"
SWITCH_OFF = "switch_off"


@dataclass(frozen=True)
class Item:
	"""Un élément de la liste d'un événement : un sonore, une banque ou une séquence."""

	id: int
	position: int
	sound: int | None
	bank: int | None
	sequence: int | None = None


@dataclass(frozen=True)
class Choice:
	"""Sonore à jouer, avec ce que le passage doit noter dans l'airplay."""

	sound: int
	item: Item
	bank: int | None
	"""Banque qui a fourni le sonore ; None pour un sonore placé directement dans l'événement ou la séquence."""
	occurrence: Occurrence
	line: SequenceItem | None = None
	"""Élément de la séquence qui a fait jouer le sonore, quand l'élément de l'événement est une séquence."""
	lender: Occurrence | None = None
	"""L'occurrence au nom de qui le sonore passe, quand elle prête son nom à son événement
	(https://github.com/dascritch/machincast/issues/399)."""


@dataclass(frozen=True)
class Ongoing:
	"""Passage en cours sur la sortie audio."""

	occurrence: Occurrence
	start: datetime
	planned_end: datetime
	stream: bool = False
	"""Un stream n'a pas de fin connue : il s'éteint à la fin de son événement."""


@dataclass(frozen=True)
class Cutoff:
	"""L'événement qui commencera pendant le sonore en cours, et le coupera net
	(https://github.com/dascritch/machincast/issues/169)."""

	instant: datetime
	occurrence: Occurrence


@dataclass(frozen=True)
class Suspension:
	"""Occurrence d'un stream tombé, remplacée le temps de le reconnecter."""

	occurrence: Occurrence
	fallback: Event | None
	"""Événement de secours du stream ; None : l'événement de priorité inférieure."""


@dataclass(frozen=True)
class Replacement:
	"""Ce qui tient l'antenne à la place de la grille après une coupure par le secours ou par un feed
	(https://github.com/dascritch/machincast/issues/323)."""

	occurrence: Occurrence
	"""Pour le secours, son occurrence ; pour un feed, l'occurrence coupée, au nom de qui le stream passe."""
	until: datetime | None
	"""En heure murale ; None, sans événement suivant : jusqu'à une autre coupure."""
	stream: int | None = None
	"""Pour un feed : le stream qui le suit."""


@dataclass(frozen=True)
class Repetition:
	"""Banque « ne pas répéter » qui a fourni le dernier passage : elle ne peut pas fournir le suivant."""

	play: uuid.UUID
	bank: int
	name: str


def repetition_of(repository: ScheduleRepository, last: LastPlay | None) -> Repetition | None:
	"""La banque « ne pas répéter » qui a fourni le dernier passage, s'il y en a une ; le dépôt la lit par son port."""
	if (last is None) or (last.bank is None):
		return None
	name = repository.has_no_repeat(last.bank)
	if name is None:
		return None
	return Repetition(last.id, last.bank, name)


@dataclass(frozen=True)
class Insertion:
	"""Ce qui joue après le passage after, à la place de la suite de la liste : une séquence, jusqu'au bout, ou un
	sonore d'une banque (https://github.com/dascritch/machincast/issues/530)."""

	after: uuid.UUID
	sequence: int | None = None
	bank: int | None = None
	blank_before: bool = False
	blank_after: bool = False
	"""Un blanc avant ce qui est inséré, ou après (https://github.com/dascritch/machincast/issues/594) : la diffusion
	le tient (machincast.player.broadcast)."""
	sound: int | None = None
	"""Un sonore, inséré seul (https://github.com/dascritch/machincast/issues/675)."""


@dataclass(frozen=True)
class Skip:
	"""Élément sauté parce qu'il rappelle la banque « ne pas répéter » qui vient de passer."""

	key: tuple[str, int]
	"""Table et identifiant de l'élément : un élément d'événement ou de séquence."""
	description: str
	event: int


@dataclass(frozen=True)
class _Pick:
	"""Le choix d'un pas, avec ce qu'il faut pour noter les sonores sautés et finir l'occurrence."""

	choice: Choice | None
	repetition: Repetition | None
	skipped_list: list[Skip]


@dataclass(frozen=True)
class Decision:
	cut: bool = False
	"""Couper net le sonore en cours."""
	switch_off: bool = False
	"""Éteindre le stream en cours pendant son crossfade de fin : son événement est fini."""
	play: Choice | None = None
	dead_air: bool = False
	"""Rien à diffuser : se taire."""
	occurrence: Occurrence | None = None
	"""Événement actif pendant un blanc, pour le signaler."""
	lender: Occurrence | None = None
	"""L'occurrence qui prête son nom à l'antenne à cet instant, sonore en cours compris
	(https://github.com/dascritch/machincast/issues/399)."""

	@property
	def continue_(self) -> bool:
		return not ((self.cut) or (self.switch_off) or (self.play) or (self.dead_air))


def _skips_event(skipped_list: list[Skip], event: int) -> bool:
	"""Un des éléments sautés est de l'événement."""
	return any(skip.event == event for skip in skipped_list)


def items_to_try(items: list[Item], last: int | None, *, loop: bool) -> list[Item]:
	"""Éléments à essayer dans l'ordre, à partir de celui qui suit le dernier joué.

	Avec boucle, la liste fait un tour complet ; sans boucle, elle s'arrête à son dernier élément. Un dernier
	élément inconnu (jamais joué, ou supprimé depuis) fait repartir du début.
	"""
	ids = []
	for e in items:
		ids.append(e.id)
	departure = 0
	if last in ids:
		departure = ids.index(last) + 1
	if not loop:
		return items[departure:]
	return items[departure:] + items[:departure]


def _items(lines: list[TupleRow]) -> list[Item]:
	items = []
	for identifier, position, sound, bank, sequence in lines:
		items.append(
			Item(
				id=int(str(identifier)),
				position=int(str(position)),
				sound=integer_or_none(sound),
				bank=integer_or_none(bank),
				sequence=integer_or_none(sequence),
			)
		)
	return items


def read_items(connection: psycopg.Connection[TupleRow], event: int) -> list[Item]:
	return _items(queries.event_items(connection, event))


def read_item(connection: psycopg.Connection[TupleRow], item: int) -> Item | None:
	items = _items(queries.event_item(connection, item))
	if items:
		return items[0]
	return None


def _since(occurrence: Occurrence) -> datetime | None:
	"""Depuis quand compte la liste de l'occurrence : son début, ou toujours pour un fil musical."""
	since = None
	# Une occurrence avancée a commencé avant son début prévu (https://github.com/dascritch/machincast/issues/257).
	started = (occurrence.started) or (occurrence.start)
	if (occurrence.event.priority not in (Priority.BACKGROUND_PROGRAMMING, Priority.FALLBACK)) and (
		started is not None
	):
		since = started.astimezone()
	# Une occurrence recommencée à la main (https://github.com/dascritch/machincast/issues/366).
	if (occurrence.restarted is not None) and ((since is None) or (occurrence.restarted > since)):
		since = occurrence.restarted
	return since


def replayed_position(session: list[int], done: list[int]) -> int:
	"""Où reprend une occurrence qui rejoue les sonores d'une session : après le dernier de ses sonores déjà passé,
	dans l'ordre ; un sonore sauté, non jouable, ne la fait pas revenir en arrière, un sonore qui revient compte à sa
	place (https://github.com/dascritch/machincast/issues/692)."""
	position = 0
	for sound in done:
		found = position
		while (found < len(session)) and (session[found] != sound):
			found += 1
		if found < len(session):
			position = found + 1
	return position


def _replayed(
	connection: psycopg.Connection[TupleRow],
	occurrence: Occurrence,
	instant: datetime,
	randomness: Randomness,
	excluded_list: frozenset[int],
	history: History,
) -> Choice | None:
	"""Le prochain sonore d'une occurrence qui rejoue les mêmes sonores qu'une session passée, dans le même ordre ;
	None quand tous sont passés, ou que plus rien n'est jouable : elle se termine comme une liste épuisée."""
	replay = occurrence.event.replaying
	since = _since(occurrence)
	if (replay is None) or (replay.start is None) or (since is None):
		return None
	until = None
	if replay.end is not None:
		until = replay.end.astimezone()
	session = history.played_files(connection, replay.event, replay.start.astimezone(), until)
	done = history.played_files(connection, occurrence.event.id, since, None)
	for sound in session[replayed_position(session, done) :]:
		if _provide(connection, sound, None, instant, randomness, excluded_list, history) is not None:
			return Choice(sound, Item(REPLAYED, 0, sound, None), None, occurrence)
	return None


def loop(occurrence: Occurrence) -> bool:
	"""Une émission ou un spécial sans fin ne boucle pas : il se termine à la fin de sa liste. Un fil musical et un
	événement de secours bouclent toujours. Une occurrence qui a une fin rejoue sa liste, sauf si son événement passe
	alors au fil musical ou à un secours (https://github.com/dascritch/machincast/issues/350) : elle se termine, comme
	sans fin."""
	permanent_list = (Priority.BACKGROUND_PROGRAMMING, Priority.FALLBACK)
	if occurrence.event.priority in permanent_list:
		return True
	return (occurrence.end is not None) and (occurrence.event.end_of_list == END_REPLAY)


def next_(
	connection: psycopg.Connection[TupleRow] | None,
	occurrence: Occurrence,
	instant: datetime,
	randomness: Randomness,
	excluded_list: frozenset[int] = frozenset(),
	history: History = IN_DATABASE,
	forbidden: int | None = None,
	skipped_list: list[Skip] | None = None,
	schedule_repository: ScheduleRepository | None = None,
	sound_repository: SoundRepository | None = None,
	airplay_repository: AirplayRepository | None = None,
) -> Choice | None:
	"""Prochain sonore de la liste de l'occurrence ; None si rien n'est jouable jusqu'à la fin de la liste.

	exclus : sonores écartés, traités comme non jouables. interdite : banque « ne pas répéter » qui vient de passer ;
	les éléments qui la rappellent sont sautés, et ajoutés à sautes. Une séquence se joue depuis son premier élément
	jouable ; sans élément jouable, elle est sautée.
	"""
	replay = occurrence.event.replaying
	if (replay is not None) and (replay.sounds):
		assert connection is not None
		return _replayed(connection, occurrence, instant, randomness, excluded_list, history)
	items = []
	if schedule_repository is not None:
		items = schedule_repository.items(occurrence.event.id)
	else:
		if connection is not None:
			items = read_items(connection, occurrence.event.id)
	last = history.last_item(connection, occurrence.event.id, _since(occurrence))
	for item in items_to_try(items, last, loop=loop(occurrence)):
		if item.sequence is not None:
			assert connection is not None
			choice = in_sequence(
				connection, occurrence, item, None, instant, randomness, excluded_list, history, forbidden, skipped_list
			)
			if choice is not None:
				return choice
		else:
			if (item.bank is not None) and (item.bank == forbidden):
				if skipped_list is not None:
					description = N_("element {position} of “{name}”").format(
						position=item.position, name=occurrence.event.name
					)
					skipped_list.append(Skip(("event_items", item.id), description, occurrence.event.id))
			else:
				sound = _provide(
					connection,
					item.sound,
					item.bank,
					instant,
					randomness,
					excluded_list,
					history,
					sound_repository=sound_repository,
					airplay_repository=airplay_repository,
				)
				if sound is not None:
					return Choice(sound, item, item.bank, occurrence)
	return None


def in_sequence(
	connection: psycopg.Connection[TupleRow],
	occurrence: Occurrence,
	item: Item,
	last: int | None,
	instant: datetime,
	randomness: Randomness,
	excluded_list: frozenset[int] = frozenset(),
	history: History = IN_DATABASE,
	forbidden: int | None = None,
	skipped_list: list[Skip] | None = None,
) -> Choice | None:
	"""Premier sonore jouable de la séquence de l'élément, après son élément dernier (None : depuis le début) ;
	None quand il ne reste rien de jouable dans la séquence. Mêmes règles que prochain."""
	sequence = None
	if item.sequence is not None:
		sequence = read_sequence(connection, item.sequence)
	if sequence is None:
		return None
	for line in items_after(sequence, last):
		if (line.bank is not None) and (line.bank == forbidden):
			if skipped_list is not None:
				description = N_("element {position} of the sequence “{name}”, in “{name2}”").format(
					position=line.position, name=sequence.name, name2=occurrence.event.name
				)
				skipped_list.append(Skip(("sequence_items", line.id), description, occurrence.event.id))
		else:
			sound = _provide(connection, line.sound, line.bank, instant, randomness, excluded_list, history)
			if sound is not None:
				return Choice(sound, item, line.bank, occurrence, line)
	return None


def _provide(
	connection: psycopg.Connection[TupleRow] | None,
	sound: int | None,
	bank: int | None,
	instant: datetime,
	randomness: Randomness,
	excluded_list: frozenset[int],
	history: History,
	sound_repository: SoundRepository | None = None,
	airplay_repository: AirplayRepository | None = None,
) -> int | None:
	"""Le sonore, s'il est jouable, ou celui que la banque fournit ; None si rien n'est jouable."""
	if sound_repository is not None:
		assert airplay_repository is not None
		if sound is not None:
			playable = (sound not in excluded_list) and (
				sound_repository.playable_sound(sound, instant, airplay_repository, history)
			)
			if not playable:
				return None
			return sound
		if bank is not None:
			return sound_repository.choose_sound(bank, instant, randomness, excluded_list, airplay_repository, history)
	assert connection is not None
	if sound is not None:
		playable = (sound not in excluded_list) and (playable_sound(connection, sound, instant, history))
		if playable:
			return sound
		return None
	if bank is not None:
		return choose_sound(connection, bank, instant, randomness, excluded_list, history)
	return None


class Scheduler:
	"""Décide, à chaque instant, ce que la sortie audio doit faire.

	La connexion a endossé le rôle de la lecture (machincast.database.open_connection) : la grille, les listes et
	l'airplay
	sont lus ; seule une alerte de blanc est écrite, dans le log.
	"""

	def __init__(
		self,
		connection: psycopg.Connection[TupleRow] | None,
		randomness: Randomness,
		history: History = IN_DATABASE,
		*,
		repository: ScheduleRepository,
		sound_repository: SoundRepository | None = None,
		airplay_repository: AirplayRepository | None = None,
		points: Points | None = None,
	) -> None:
		self.connection = connection
		self.randomness = randomness
		self.history = history
		if airplay_repository is not None:
			# Le port de l'airplay est la source de l'historique : les passages en cours et prévus s'y superposent,
			# comme sur la base (https://github.com/dascritch/machincast/issues/772).
			self.history = AirplayHistory(airplay_repository)
		self.repository = repository
		self.sound_repository = sound_repository
		self.airplay_repository = airplay_repository
		"""Données de l'ordonnanceur par son port (https://github.com/dascritch/machincast/issues/773) : la base par défaut."""
		self.points = (points) or (Points())
		"""Les points d'extension où les plugins répondent, BEFORE_CHOICE
		(https://github.com/dascritch/machincast/issues/1155) ; sans plugin par défaut."""
		self.finished_list: set[tuple[int, datetime | None]] = set()
		"""Occurrences terminées plus tôt : liste épuisée, ou plus rien de jouable."""
		self.in_dead_air = False
		self.excluded_list: dict[int, datetime] = {}
		"""Sonores écartés, avec l'instant où ils l'ont été."""
		self.suspension: Suspension | None = None
		"""Stream tombé en attente de reconnexion."""
		self._reservation = False
		"""Décision prise pour réserver le prochain sonore : un blanc n'y est pas encore signalé."""
		self._notes_skips: tuple[uuid.UUID | None, set[tuple[str, int]]] = (None, set())
		"""Éléments sautés déjà notés dans le log, pour le dernier passage : une seule ligne par élément."""
		self.abandoned_sequence: uuid.UUID | None = None
		"""Passage dont la séquence a été interrompue : elle ne continue pas après lui."""
		self.replacement: Replacement | None = None
		"""La coupure par le secours ou par un feed en cours (https://github.com/dascritch/machincast/issues/323) ;
		retenue en mémoire seulement, comme une occurrence terminée plus tôt."""
		self.cut_list: set[tuple[int, datetime | None]] = set()
		"""Occurrences terminées à la main, coupées par le fil musical, par le secours ou par un feed : leur secours de
		fin de liste ne les remplace pas (https://github.com/dascritch/machincast/issues/350)."""
		self.restarts: dict[tuple[int, datetime | None], datetime] = {}
		"""Les occurrences recommencées à la main, et l'instant de leur recommencement
		(https://github.com/dascritch/machincast/issues/366) : leur liste se compte depuis là. Retenues en mémoire
		seulement, comme une occurrence terminée plus tôt."""
		self.insertion: Insertion | None = None
		"""La séquence ou la banque à jouer après le passage en cours, demandée à la main
		(https://github.com/dascritch/machincast/issues/530) ; retenue en mémoire seulement."""
		self.advanced: Occurrence | None = None
		"""L'occurrence avancée à la demande (https://github.com/dascritch/machincast/issues/257) : active dès la
		demande, jusqu'à son début prévu, où la grille la retrouve. Retenue en mémoire seulement, comme une occurrence
		terminée plus tôt."""

	def _active(
		self,
		events: list[Event],
		instant: datetime,
		finished_list: Collection[tuple[int, datetime | None]] | None = None,
	) -> Occurrence | None:
		"""L'occurrence active, l'occurrence avancée comprise ; terminees, sinon celles de l'ordonnanceur."""
		if finished_list is None:
			finished_list = self.finished_list
		active = active_event(events, instant, frozenset(finished_list), self.advanced)
		# Après son début prévu, la grille la retrouve, sans l'heure où elle a commencé : celle de l'avance.
		if (active is not None) and (self.advanced is not None) and (active.key == self.advanced.key):
			active = self.advanced
		if (active is not None) and (active.key in self.restarts):
			active = dataclasses.replace(active, restarted=self.restarts[active.key])
		return active

	def _on_grid(self, events: list[Event], instant: datetime) -> Occurrence | None:
		"""L'occurrence active, ou, au-dessus d'elle, le secours de fin de liste d'une occurrence dont la liste s'est
		épuisée (https://github.com/dascritch/machincast/issues/350) : il tient l'antenne jusqu'à la fin prévue de
		l'occurrence, tant qu'il a de quoi jouer."""
		active = self._active(events, instant)
		above: set[tuple[int, datetime | None]] = set()
		while True:
			top = self._active(events, instant, above)
			if (top is None) or ((active is not None) and (top.key == active.key)):
				return active
			event = top.event
			if (
				(top.key not in self.cut_list)
				and (event.end_of_list == END_TO_FALLBACK)
				and (event.end_fallback is not None)
				and (top.end is not None)
			):
				fallback = self.repository.event(event.end_fallback)
				if (fallback is not None) and (fallback.deleted_at is None):
					occurrence = _fallback_occurrence(fallback)
					if occurrence.key not in self.finished_list:
						return occurrence
			above.add(top.key)

	def following_event(self, instant: datetime) -> Occurrence | None:
		"""L'événement suivant, après l'occurrence en cours, avancée comprise (grid.following_event)."""
		with self.repository.transaction():
			events = self.repository.grid()
		return following_event(events, instant, frozenset(self.finished_list), self.advanced)

	def advance(self, instant: datetime) -> Occurrence | None:
		"""L'événement suivant commence aussitôt (https://github.com/dascritch/machincast/issues/257) ; None sans lui.
		Une séquence en cours ne continue pas : l'occurrence avancée a commencé après son dernier passage (_suite)."""
		following = self.following_event(instant)
		if following is None:
			return None
		self.replacement = None
		self.advanced = dataclasses.replace(following, started=wall_hour(instant))
		return self.advanced

	def reserve(self, instant: datetime) -> Choice | None:
		"""Prochain sonore, choisi dès le début du sonore en cours (https://github.com/dascritch/machincast/issues/20).

		Comme une décision sans sonore en cours, mais sans alerte de blanc : le blanc ne viendra qu'à la fin du
		sonore en cours, et sera signalé alors.
		"""
		self._reservation = True
		try:
			return self.decide(instant, None).play
		finally:
			self._reservation = False

	def cutoff(self, ongoing: Ongoing, instant: datetime, horizon: datetime) -> Cutoff | None:
		"""Le premier événement qui commencera après l'instant et avant l'horizon, et coupera net le sonore en cours,
		comme le décidera decider ; None si le sonore va jusqu'à l'horizon. Rien n'est changé.

		Un événement qui commence n'est une coupure que si la décision prise à son début coupe : un événement sans
		rien de jouable laisse l'antenne à celui de priorité inférieure, qui peut être celui du sonore en cours
		(https://github.com/dascritch/machincast/issues/253). La coupure nomme l'occurrence qui jouera alors."""
		with self.repository.transaction():
			events = self.repository.grid()
		finished_list = frozenset(self.finished_list)
		moment = next_change(events, instant)
		while (moment is not None) and (moment < horizon):
			active = self._active(events, moment, finished_list)
			if (
				(active is not None)
				and (active.key != ongoing.occurrence.key)
				and (self._begins_after(active, ongoing))
			):
				with self._without_trace():
					self._reservation = True
					decision = self.decide(moment, ongoing)
				if decision.cut:
					return Cutoff(moment, self._occurrence_of(decision, active))
			moment = next_change(events, moment)
		return None

	@staticmethod
	def _occurrence_of(decision: Decision, active: Occurrence) -> Occurrence:
		"""L'occurrence qui prend l'antenne à la coupure : celle du sonore qu'elle joue, ou celle qui s'y tait."""
		if decision.play is not None:
			return decision.play.occurrence
		return (decision.occurrence) or (active)

	def anticipate(self, instant: datetime) -> Choice | None:
		"""Le sonore que réserverait la décision à un instant à venir, sans en garder de trace : rien n'est consigné,
		aucune occurrence n'est terminée, aucune suspension levée, aucun saut noté, aucun sonore écarté n'est oublié,
		et le hasard n'avance pas : la décision prise à cet instant tirera le même sonore, si rien n'a changé
		(https://github.com/dascritch/machincast/issues/169)."""
		with self._without_trace():
			return self.reserve(instant)

	@contextmanager
	def _without_trace(self) -> Iterator[None]:
		"""Le temps d'une décision anticipée : rien n'est consigné, et à la sortie, l'état de l'ordonnanceur et le
		hasard sont rétablis."""
		# Une décision note les sauts d'un autre passage dans un nouvel ensemble : garder l'ancien suffit.
		skips = self._notes_skips
		state = (
			set(self.finished_list),
			self.in_dead_air,
			self.suspension,
			dict(self.excluded_list),
			self.history,
			self._reservation,
		)
		draws = self.randomness.getstate()
		self.history = HistoryInPlayback(self.history)
		try:
			yield
		finally:
			(
				self.finished_list,
				self.in_dead_air,
				self.suspension,
				self.excluded_list,
				self.history,
				self._reservation,
			) = state
			self.randomness.setstate(draws)
			self._notes_skips = skips

	@contextmanager
	def forecast(
		self, planned_list: list[Play], finished_list: Collection[tuple[int, datetime | None]] = ()
	) -> Iterator[PlannedHistory]:
		"""Le temps de prévoir les sonores à venir (https://github.com/dascritch/machincast/issues/228) : les décisions
		voient les passages prévus, du plus ancien au plus récent, comme joués, et les occurrences terminées données
		comme terminées. Rien n'est consigné ; à la sortie, l'état de l'ordonnanceur est rétabli, sauf le hasard : les
		tirages des sonores prévus sont engagés. La liste des passages prévus peut s'allonger dans la prévision. Le
		contexte donne l'historique de la prévision, qui garde ce que les décisions consigneraient."""
		skips = self._notes_skips
		state = (set(self.finished_list), self.in_dead_air, self.suspension, dict(self.excluded_list), self.history)
		self.finished_list |= set(finished_list)
		history = PlannedHistory(self.history, planned_list)
		self.history = history
		try:
			yield history
		finally:
			self.finished_list, self.in_dead_air, self.suspension, self.excluded_list, self.history = state
			self._notes_skips = skips

	def engage(self, finished_list: Collection[tuple[int, datetime | None]]) -> None:
		"""Un sonore prévu devient le prochain : les occurrences que sa décision a terminées le sont pour de bon."""
		self.finished_list |= set(finished_list)

	def _playable(self, sound: int, instant: datetime) -> bool:
		"""Le sonore est-il jouable : par le port des sons, ou, sans lui, par la base."""
		if self.sound_repository is not None:
			assert self.airplay_repository is not None
			return self.sound_repository.playable_sound(sound, instant, self.airplay_repository, self.history)
		assert self.connection is not None
		return playable_sound(self.connection, sound, instant, self.history)

	def validate(self, choice: Choice, instant: datetime) -> bool:
		"""Le sonore réservé peut-il encore être joué : son occurrence est toujours active et il est jouable."""
		with self.repository.transaction():
			events = self.repository.grid()
			active = self._cover(instant, self._replace(events, instant, self._on_grid(events, instant)))
			if (
				(active is None)
				or (active.key != choice.occurrence.key)
				or (choice.sound in self._excluded_list(instant))
			):
				return False
			if (choice.item.id == OUTSIDE_LIST) and (self._by_feed(instant, active) is None):
				# Le stream d'un feed ne passe que tant que le feed coupe l'antenne.
				return False
			return self._playable(choice.sound, instant)

	def suspend(self, occurrence: Occurrence, fallback: int | None) -> None:
		"""Le stream de l'occurrence est tombé : la remplacer, tant qu'elle reste active, par l'événement de secours,
		ou sans secours par l'événement de priorité inférieure."""
		event = None
		# Le secours d'un stream tombé, choisi dans l'événement, l'emporte sur celui du stream
		# (https://github.com/dascritch/machincast/issues/350).
		if occurrence.event.stream_fallback is not None:
			fallback = occurrence.event.stream_fallback
		if fallback is not None:
			with self.repository.transaction():
				event = self.repository.event(fallback)
		replacement = self.replacement
		if (replacement is not None) and (replacement.stream is not None) and (replacement.occurrence == occurrence):
			# Le feed qui coupait l'antenne est tombé : la grille reprend, sans secours ; sans suspension, la diffusion
			# abandonne la reconnexion.
			self.replacement = None
			self.suspension = None
			return
		self.suspension = Suspension(occurrence, event)

	def resume(self) -> None:
		"""Le stream est revenu : son occurrence reprend l'antenne."""
		self._raise_suspension()

	def _raise_suspension(self) -> None:
		if (self.suspension is not None) and (self.suspension.fallback is not None):
			self.finished_list.discard(_fallback_occurrence(self.suspension.fallback).key)
		self.suspension = None

	def restart(self, occurrence: Occurrence, instant: datetime) -> None:
		"""L'occurrence repart de son premier élément (https://github.com/dascritch/machincast/issues/366) : elle
		reprend l'antenne si elle s'était terminée plus tôt, comme une émission qui prête son nom ; sa liste se compte
		désormais depuis l'instant."""
		self.finished_list.discard(occurrence.key)
		self.restarts[occurrence.key] = instant

	def restart_sequence(self, choice: Choice, instant: datetime) -> Choice | None:
		"""Le premier sonore jouable de la séquence de ce choix, pour la recommencer
		(https://github.com/dascritch/machincast/issues/530) ; None si elle n'a plus rien de jouable."""
		assert self.connection is not None
		with self.connection.transaction():
			return in_sequence(
				self.connection,
				choice.occurrence,
				choice.item,
				None,
				instant,
				self.randomness,
				self._excluded_list(instant),
				self.history,
			)

	def insert(self, insertion: Insertion) -> None:
		"""Après le passage nommé, la séquence ou un sonore de la banque passent avant la suite de la liste."""
		self.insertion = insertion

	def abandon_sequence(self, play: uuid.UUID) -> None:
		"""La séquence du passage est interrompue : la liste de son événement reprend à l'élément qui la suit."""
		self.abandoned_sequence = play

	def return_to_background_programming(self, instant: datetime) -> list[Occurrence]:
		"""L'événement est coupé par le fil musical (https://github.com/dascritch/machincast/issues/228) : chaque
		occurrence active au-dessus du fil musical est terminée, comme une liste épuisée, jusqu'à sa fin prévue, et
		un stream tombé n'est plus reconnecté. Renvoie les occurrences terminées, de la plus prioritaire à la moins
		prioritaire."""
		self.replacement = None
		# Une occurrence déjà terminée ne passe plus à son secours de fin de liste.
		self.cut_list |= self.finished_list
		with self.repository.transaction():
			events = self.repository.grid()
		finished_list = []
		suspension = self.suspension
		if (suspension is not None) and (suspension.occurrence.event.priority is not Priority.BACKGROUND_PROGRAMMING):
			self.finished_list.add(suspension.occurrence.key)
			self.cut_list.add(suspension.occurrence.key)
			finished_list.append(suspension.occurrence)
			self._raise_suspension()
		while True:
			active = self._replace(events, instant, self._on_grid(events, instant))
			if (active is None) or (active.event.priority in (Priority.BACKGROUND_PROGRAMMING, Priority.FALLBACK)):
				return finished_list
			self.finished_list.add(active.key)
			self.cut_list.add(active.key)
			finished_list.append(active)

	def cut_by(self, instant: datetime, fallback: Event | None, stream: int | None) -> Replacement:
		"""Coupe l'antenne par le secours, ou par le stream d'un feed (https://github.com/dascritch/machincast/issues/323)
		: chaque occurrence active au-dessus du fil musical est terminée, et le remplacement tient l'antenne jusqu'à la
		fin prévue des occurrences coupées, ou, sans fin connue ou sous le fil musical, jusqu'au début de l'événement
		suivant."""
		with self.repository.transaction():
			events = self.repository.grid()
			under = self._replace(events, instant, self._on_grid(events, instant))
		cut_list = self.return_to_background_programming(instant)
		ends = []
		for cut in cut_list:
			ends.append(cut.end)
		until: datetime | None = None
		if (ends != []) and (None not in ends):
			end_list = []
			for end in ends:
				if end is not None:
					end_list.append(end)
			until = max(end_list)
		else:
			following = self.following_event(instant)
			if following is not None:
				until = following.start
		occurrence = (next(iter(cut_list), None)) or (under)
		if fallback is not None:
			occurrence = _fallback_occurrence(fallback)
			# Un secours épuisé par une coupure précédente retrouve toute sa liste.
			self.finished_list.discard(occurrence.key)
		assert occurrence is not None, _("nothing to cut: the broadcast checks that a sound is on air")
		self.replacement = Replacement(occurrence, until, stream)
		return self.replacement

	def _cover(self, instant: datetime, active: Occurrence | None) -> Occurrence | None:
		"""Le remplacement en cours, au-dessus de la grille, jusqu'à sa fin ; le secours, tant qu'il lui reste de quoi
		jouer ; un feed, tant que son stream est jouable. Ailleurs, l'occurrence active de la grille."""
		replacement = self.replacement
		if replacement is None:
			return active
		if (replacement.until is not None) and (wall_hour(instant) >= replacement.until):
			return active
		if replacement.stream is None:
			if replacement.occurrence.key in self.finished_list:
				return active
			return replacement.occurrence
		if (replacement.stream in self._excluded_list(instant)) or (not self._playable(replacement.stream, instant)):
			return active
		return replacement.occurrence

	def _by_feed(self, instant: datetime, active: Occurrence | None) -> Choice | None:
		"""Le stream du feed qui coupe l'antenne, s'il la tient : au nom de l'occurrence coupée, hors de toute liste."""
		replacement = self.replacement
		if (
			(replacement is None)
			or (replacement.stream is None)
			or (active is None)
			or (active != replacement.occurrence)
			or (self._cover(instant, None) is None)
		):
			return None
		item = Item(OUTSIDE_LIST, 0, replacement.stream, None)
		return Choice(replacement.stream, item, None, active)

	def exclude(self, sound: int, instant: datetime) -> None:
		"""Écarte un sonore pendant NOT_FOUND_FILE_RETRY, par exemple quand son fichier est introuvable."""
		self.excluded_list[sound] = instant

	def _excluded_list(self, instant: datetime) -> frozenset[int]:
		s_dict = {}
		for s, since in self.excluded_list.items():
			if instant < since + NOT_FOUND_FILE_RETRY:
				s_dict[s] = since
		self.excluded_list = s_dict
		return frozenset(self.excluded_list)

	def decide(self, instant: datetime, ongoing: Ongoing | None) -> Decision:
		"""Ce que la sortie audio doit faire à l'instant ; ongoing est le passage qu'elle diffuse, s'il y en a un. Le
		sonore à jouer, et la décision, portent l'occurrence qui prête alors son nom."""
		with self.repository.transaction():
			events = self.repository.grid()
			decision = self._decide(instant, ongoing, events)
			lender = self._lender(events, instant)
		play = decision.play
		if (play is not None) and (lender is not None) and (lender.event.id != play.occurrence.event.id):
			play = dataclasses.replace(play, lender=lender)
		return dataclasses.replace(decision, play=play, lender=lender)

	def lender(self, instant: datetime) -> Occurrence | None:
		"""L'occurrence qui prête son nom à cet instant : pour un sonore réservé, qui commence sans nouvelle décision."""
		with self.repository.transaction():
			return self._lender(self.repository.grid(), instant)

	def lender_at(self, instant: datetime) -> Occurrence | None:
		"""L'occurrence qui prêtera son nom à un sonore commençant à cet instant, pour l'annoncer sous ce nom avant
		d'y arriver (https://github.com/dascritch/machincast/issues/858) : la décision de cet instant est prise à
		blanc, rien n'est consigné ni terminé."""
		with self.repository.transaction():
			lending = any(event.end_of_list == END_LEND_NAME for event in self.repository.grid())
		if not lending:
			return None
		with self._without_trace():
			return self.decide(instant, None).lender

	def _lender(self, events: list[Event], instant: datetime) -> Occurrence | None:
		"""L'occurrence qui prête son nom (https://github.com/dascritch/machincast/issues/399) : la plus haute de la
		grille, si son événement prête son nom à la fin de sa liste, que sa liste est épuisée (terminée plus tôt), et
		qu'aucune coupure ne l'a terminée. Une occurrence terminée d'un autre événement n'en est pas une."""
		lending = set()
		for event in events:
			if event.end_of_list == END_LEND_NAME:
				lending.add(event.id)
		if not lending:
			return None
		key_list = []
		for key in self.finished_list:
			if (key[0] not in lending) or (key in self.cut_list):
				key_list.append(key)
		others = frozenset(key_list)
		top = self._active(events, instant, others)
		if (top is None) or (top.event.id not in lending) or (top.key not in self.finished_list) or (top.end is None):
			return None
		return top

	def _repetition(self, last: LastPlay | None) -> Repetition | None:
		"""La banque « ne pas répéter » qui a fourni le dernier passage, s'il y en a une."""
		return repetition_of(self.repository, last)

	def _note_skips(self, repetition: Repetition, skipped_list: list[Skip], instant: datetime) -> None:
		play, notes = self._notes_skips
		if play != repetition.play:
			notes = set()
			self._notes_skips = (repetition.play, notes)

		def note_skip(skip: Skip) -> None:
			if skip.key in notes:
				return
			notes.add(skip.key)
			assert self.connection is not None
			self.history.record(
				self.connection,
				"info",
				N_("skipped element"),
				N_("bank “{name}” not to repeat: it has just played, {description} is skipped").format(
					name=repetition.name, description=skip.description
				),
				instant,
				bank=repetition.bank,
				event=skip.event,
			)

		for skip in skipped_list:
			note_skip(skip)

	def _plays_on(self, ongoing: Ongoing, instant: datetime) -> bool:
		"""Le sonore en cours continue après la fin de son événement, sans successeur : un fichier va jusqu'au bout ; un
		stream qui a épuisé la liste de son occurrence, encore à l'antenne, joue jusqu'à ce qu'il s'arrête
		(https://github.com/dascritch/machincast/issues/725). Sinon, le stream s'éteint."""
		if not ongoing.stream:
			return True
		return self._last_of_list(ongoing, instant)

	def _last_of_list(self, ongoing: Ongoing, instant: datetime) -> bool:
		"""L'occurrence du sonore en cours est terminée parce que sa liste est épuisée, sans être coupée à la main, et
		elle couvre encore l'instant : une émission, un spécial ou un imprévu sans fin dont le stream est le dernier
		élément (https://github.com/dascritch/machincast/issues/725)."""
		occurrence = ongoing.occurrence
		key = occurrence.key
		if (key not in self.finished_list) or (key in self.cut_list):
			return False
		return (occurrence.end is None) or (wall_hour(instant) < occurrence.end)

	def _last_play(self) -> LastPlay | None:
		return self.history.last_play(self.connection)

	def _decide(self, instant: datetime, ongoing: Ongoing | None, events: list[Event]) -> Decision:
		cut = switch_off = False
		while True:
			active = self._cover(instant, self._replace(events, instant, self._on_grid(events, instant)))
			if (ongoing is not None) and (not cut) and (not switch_off):
				verdict = self._ongoing_verdict(instant, ongoing, active)
				if verdict == KEEP:
					return Decision()
				cut = verdict == CUT
				switch_off = verdict == SWITCH_OFF
			pick = self._pick(instant, active)
			if pick.choice is not None:
				self.in_dead_air = False
				return Decision(cut=cut, switch_off=switch_off, play=pick.choice)
			dead_air = self._nothing_to_play(instant, active, cut=cut, switch_off=switch_off)
			if dead_air is not None:
				return dead_air
			# Liste épuisée, ou plus rien de jouable : l'occurrence se termine, l'événement inférieur reprend. Le sonore
			# en cours est jugé de nouveau face à lui : il continue si c'est son événement
			# (https://github.com/dascritch/machincast/issues/253).
			cut = switch_off = False
			assert active is not None
			self._end_occurrence(instant, active, pick)

	def _ongoing_verdict(self, instant: datetime, ongoing: Ongoing, active: Occurrence | None) -> str:
		"""Le sonore en cours continue (KEEP), ou il est coupé net par un événement qui commence (CUT), ou il s'éteint
		parce que son événement ne joue plus (SWITCH_OFF)."""
		if (active is not None) and (active.key == ongoing.occurrence.key):
			return KEEP
		if (active is not None) and (self._begins_after(active, ongoing)):
			# Un événement a commencé pendant le sonore en cours : il le coupe net.
			return CUT
		if self._plays_on(ongoing, instant):
			return KEEP
		# Fin de l'événement du stream : il s'éteint, l'événement actif reprend.
		return SWITCH_OFF

	def _pick(self, instant: datetime, active: Occurrence | None) -> _Pick:
		"""Le prochain sonore, avec la répétition interdite qui s'applique et les sonores sautés en chemin."""
		# Lu seulement quand il faut choisir : pas à chaque pas d'un sonore qui continue.
		last = self._last_play()
		repetition = self._repetition(last)
		forbidden = None
		if repetition is not None:
			forbidden = repetition.bank
		skipped_list: list[Skip] = []
		choice = self._choose(instant, active, last, forbidden, skipped_list)
		if repetition is not None:
			self._note_skips(repetition, skipped_list, instant)
		return _Pick(choice=choice, repetition=repetition, skipped_list=skipped_list)

	def _choose(
		self,
		instant: datetime,
		active: Occurrence | None,
		last: LastPlay | None,
		forbidden: int | None,
		skipped_list: list[Skip],
	) -> Choice | None:
		"""Le stream d'un feed qui coupe l'antenne (https://github.com/dascritch/machincast/issues/323) ; sinon,
		d'abord ce qui est inséré à la main (https://github.com/dascritch/machincast/issues/530), puis la suite de la
		séquence en cours, s'il en reste ; sinon, l'élément suivant de l'événement actif."""
		choice = self._by_feed(instant, active)
		if choice is None:
			choice = self._inserted(instant, active, last, forbidden, skipped_list)
		if choice is None:
			choice = self._remainder(instant, active, last, forbidden, skipped_list)
		if (choice is None) and (active is not None):
			choice = self._from_list(instant, active, forbidden, skipped_list)
		return choice

	def _nothing_to_play(
		self, instant: datetime, active: Occurrence | None, *, cut: bool, switch_off: bool
	) -> Decision | None:
		"""Le silence qui remplit le temps, quand rien n'est jouable ; None si l'occurrence active peut finir."""
		if active is None:
			return self._dead_air(instant, cut=cut, switch_off=switch_off, active=None, message=N_("no active event"))
		if active.event.priority is Priority.BACKGROUND_PROGRAMMING:
			return self._dead_air(
				instant,
				cut=cut,
				switch_off=switch_off,
				active=active,
				message=N_("nothing to broadcast in the background programming"),
			)
		return None

	def _end_occurrence(self, instant: datetime, active: Occurrence, pick: _Pick) -> None:
		"""L'occurrence active est finie : elle ne se rejoue plus, et la répétition interdite le signale s'il a fallu
		sauter ses sonores."""
		self.finished_list.add(active.key)
		if (pick.repetition is not None) and (_skips_event(pick.skipped_list, active.event.id)):
			assert self.connection is not None
			self.history.record(
				self.connection,
				"warning",
				N_("event ended earlier"),
				N_("“{name}”: nothing playable any more once the bank “{name2}” is skipped").format(
					name=active.event.name, name2=pick.repetition.name
				),
				instant,
				bank=pick.repetition.bank,
				event=active.event.id,
			)

	def _from_list(
		self, instant: datetime, active: Occurrence, forbidden: int | None, skipped_list: list[Skip]
	) -> Choice | None:
		"""Le prochain sonore de la liste de l'occurrence active, ou celui qu'un plugin fait passer avant lui."""
		excluded_list = self._excluded_list(instant)
		choice = next_(
			self.connection,
			active,
			instant,
			self.randomness,
			excluded_list,
			self.history,
			forbidden,
			skipped_list,
			schedule_repository=self.repository,
			sound_repository=self.sound_repository,
			airplay_repository=self.airplay_repository,
		)
		if choice is None:
			return None
		return self._before_choice(instant, choice, excluded_list)

	def _before_choice(self, instant: datetime, choice: Choice, excluded_list: frozenset[int]) -> Choice:
		"""Le sonore d'une banque qu'un plugin fait passer avant le candidat, sinon le candidat
		(https://github.com/dascritch/machincast/issues/640)."""
		points = self.points
		# Une session rejouée a déjà ses sonores insérés (https://github.com/dascritch/machincast/issues/692).
		if (points.subscribers(BEFORE_CHOICE) == []) or (choice.item.id == REPLAYED):
			return choice
		for _plugin, answer in points.collect(BEFORE_CHOICE, self._candidate(instant, choice)):
			if (isinstance(answer, int)) and (not isinstance(answer, bool)):
				sound = _provide(
					self.connection,
					None,
					answer,
					instant,
					self.randomness,
					excluded_list,
					self.history,
					self.sound_repository,
					self.airplay_repository,
				)
				if sound is not None:
					return Choice(sound, Item(INSERTED, 0, None, answer), answer, choice.occurrence)
		return choice

	def _candidate(self, instant: datetime, choice: Choice) -> Candidate:
		"""Ce que les plugins savent du candidat : des valeurs lues avant de les appeler
		(https://github.com/dascritch/machincast/issues/1155)."""
		banks = {}
		for name, identifier in self.repository.banks_named(self.points.watched_banks).items():
			last_play = self.history.last_play_of_banks(self.connection, [identifier])
			banks[name] = WatchedBank(identifier, last_play)
		event = choice.occurrence.event
		return Candidate(
			instant=instant,
			event=event.id,
			priority=str(event.priority),
			sound=choice.sound,
			bank=choice.bank,
			sequence=choice.item.sequence,
			duration=self.repository.sound_duration(choice.sound),
			event_properties=self.repository.event_properties(event.id),
			banks=banks,
			forecast=isinstance(self.history, PlannedHistory),
		)

	def _remainder(
		self,
		instant: datetime,
		active: Occurrence | None,
		last: LastPlay | None,
		forbidden: int | None,
		skipped_list: list[Skip],
	) -> Choice | None:
		"""Suite de la séquence du dernier passage, tant qu'il lui reste un élément jouable.

		Une séquence se comporte comme un seul sonore : elle va jusqu'au bout, même son événement terminé, sauf si un
		événement a commencé depuis le dernier passage, qui l'a coupée. Pendant la suspension d'un stream, elle cède la
		place au secours.
		"""
		if (
			(last is None)
			or (last.item_sequence is None)
			or (last.item is None)
			or (self.suspension is not None)
			or (last.id == self.abandoned_sequence)
		):
			return None
		if (active is not None) and (last.start is not None) and (self._has_started(active, last.start)):
			return None
		assert self.connection is not None
		item = read_item(self.connection, last.item)
		if item is None:
			return None
		occurrence = self._occurrence_of_last(active, last)
		if occurrence is None:
			return None
		return in_sequence(
			self.connection,
			occurrence,
			item,
			last.item_sequence,
			instant,
			self.randomness,
			self._excluded_list(instant),
			self.history,
			forbidden,
			skipped_list,
		)

	def _occurrence_of_last(self, active: Occurrence | None, last: LastPlay) -> Occurrence | None:
		"""L'occurrence du dernier passage : l'active si c'est son événement ; sinon, son événement, fini, qui fait
		aller la séquence jusqu'au bout en son nom."""
		if (active is not None) and (active.event.id == last.event):
			return active
		if last.event is None:
			return None
		event = self.repository.event(last.event)
		if event is None:
			return None
		return Occurrence(event, None, None)

	def _inserted(
		self,
		instant: datetime,
		active: Occurrence | None,
		last: LastPlay | None,
		forbidden: int | None,
		skipped_list: list[Skip],
	) -> Choice | None:
		"""Ce qui est inséré à la main (https://github.com/dascritch/machincast/issues/530), au nom de l'occurrence
		active : juste après le passage nommé, le premier sonore de la séquence, ou un sonore de la banque ; puis la
		suite de la séquence insérée, tant que son occurrence reste active. Une séquence interrompue ne continue pas."""
		if (active is None) or (last is None) or (self.suspension is not None):
			return None
		insertion = self.insertion
		excluded_list = self._excluded_list(instant)
		if (insertion is not None) and (last.id == insertion.after):
			return self._first_inserted(instant, active, insertion, excluded_list, forbidden, skipped_list)
		return self._continued_insertion(instant, active, last, excluded_list, forbidden, skipped_list)

	def _first_inserted(
		self,
		instant: datetime,
		active: Occurrence,
		insertion: Insertion,
		excluded_list: frozenset[int],
		forbidden: int | None,
		skipped_list: list[Skip],
	) -> Choice | None:
		"""Le premier sonore inséré : la séquence insérée, ou un sonore de la banque insérée."""
		if insertion.sequence is not None:
			assert self.connection is not None
			item = Item(INSERTED, 0, None, None, insertion.sequence)
			return in_sequence(
				self.connection,
				active,
				item,
				None,
				instant,
				self.randomness,
				excluded_list,
				self.history,
				forbidden,
				skipped_list,
			)
		sound = _provide(
			self.connection,
			insertion.sound,
			insertion.bank,
			instant,
			self.randomness,
			excluded_list,
			self.history,
		)
		if sound is None:
			return None
		return Choice(sound, Item(INSERTED, 0, insertion.sound, insertion.bank), insertion.bank, active)

	def _continued_insertion(
		self,
		instant: datetime,
		active: Occurrence,
		last: LastPlay,
		excluded_list: frozenset[int],
		forbidden: int | None,
		skipped_list: list[Skip],
	) -> Choice | None:
		"""La suite d'une séquence insérée, tant que son occurrence reste active. Un passage inséré d'une séquence n'a
		pas d'élément d'événement, mais un élément de séquence."""
		if (
			(last.item is not None)
			or (last.item_sequence is None)
			or (last.event != active.event.id)
			or (last.id == self.abandoned_sequence)
		):
			return None
		assert self.connection is not None
		sequence = sequence_of_item(self.connection, last.item_sequence)
		if sequence is None:
			return None
		return in_sequence(
			self.connection,
			active,
			Item(INSERTED, 0, None, None, sequence),
			last.item_sequence,
			instant,
			self.randomness,
			excluded_list,
			self.history,
			forbidden,
			skipped_list,
		)

	def _replace(self, events: list[Event], instant: datetime, active: Occurrence | None) -> Occurrence | None:
		"""Pendant la suspension d'un stream, son occurrence cède la place à son secours ; ailleurs, la suspension
		prend fin."""
		suspension = self.suspension
		if suspension is None:
			return active
		if (active is None) or (active.key != suspension.occurrence.key):
			self._raise_suspension()
			return active
		if suspension.fallback is not None:
			fallback = _fallback_occurrence(suspension.fallback)
			if fallback.key not in self.finished_list:
				return fallback
		# Sans secours, ou secours sans rien de jouable : l'événement de priorité inférieure.
		return self._active(events, instant, self.finished_list | {suspension.occurrence.key})

	@staticmethod
	def _begins_after(active: Occurrence, ongoing: Ongoing) -> bool:
		return Scheduler._has_started(active, ongoing.start)

	@staticmethod
	def _has_started(active: Occurrence, since: datetime) -> bool:
		"""L'occurrence a-t-elle commencé après cet instant ?"""
		return (active.start is not None) and (active.start > wall_hour(since))

	def _dead_air(
		self, instant: datetime, *, cut: bool, switch_off: bool, active: Occurrence | None, message: str
	) -> Decision:
		if self._reservation:
			return Decision(cut=cut, switch_off=switch_off, dead_air=True, occurrence=active)
		if not self.in_dead_air:
			self.in_dead_air = True
			if active is None:
				event = None
			else:
				event = active.event.id
			assert self.connection is not None
			self.history.record(self.connection, "warning", N_("dead air"), message, instant, event=event)
		return Decision(cut=cut, switch_off=switch_off, dead_air=True, occurrence=active)


def _fallback_occurrence(event: Event) -> Occurrence:
	"""Un événement de secours n'a pas de dates : une seule occurrence, sans début ni fin."""
	return Occurrence(event, None, None)

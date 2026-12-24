"""Les interruptions de l'antenne demandées à Machin player (https://github.com/dascritch/machincast/issues/440).

Interruptions traite ce que l'interface demande sur la socket d'état, au début du pas suivant de la diffusion : avancer
l'événement suivant (https://github.com/dascritch/machincast/issues/257), interrompre le sonore, la séquence ou
l'événement en cours (https://github.com/dascritch/machincast/issues/104,
https://github.com/dascritch/machincast/issues/228), couper l'antenne par un secours ou par un feed
(https://github.com/dascritch/machincast/issues/323), recommencer la séquence en cours, ou insérer une séquence ou un
sonore d'une banque après le sonore en cours (https://github.com/dascritch/machincast/issues/530). Elle agit sur la diffusion qui la crée (broadcast), dont elle
partage l'état : le sonore en cours, ceux prévus, l'ordonnanceur et l'historique.
"""

import logging
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from machincast.i18n import N_, _, logged
from machincast.player import queries
from machincast.player.broadcast_plan import (
	_continues_sequence,
)
from machincast.player.broadcast_types import (
	Planned,
	Playback,
)
from machincast.player.rundown import Choice, Insertion
from machincast.player.state import INTRANET, Request
from machincast.shared.fades import NO_CROSSFADE
from machincast.shared.grid import Event, Occurrence, Priority, read_event, wall_hour

if TYPE_CHECKING:
	from machincast.player.broadcast import Broadcast

log = logging.getLogger(__name__)

MANUAL_INTERRUPTION = N_("manual interruption")
IGNORED = N_("{manual_interruption} ignored").format(manual_interruption=MANUAL_INTERRUPTION)
ADVANCED_EVENT = N_("advanced event")
"""Nature de la ligne du log d'une avance de l'événement suivant (https://github.com/dascritch/machincast/issues/257)."""
IGNORED_ADVANCE = N_("advance ignored")
MANUAL_INSERTION = N_("manual insertion")
"""Nature de la ligne du log d'une insertion après le sonore en cours (https://github.com/dascritch/machincast/issues/530)."""
IGNORED_INSERTION = N_("insertion ignored")
NOTHING_ON_AIR = N_("nothing on air")
INSERTION_MESSAGES = {
	("sequence", None): N_("of the sequence “{name}” after the sound “{sound_name}”"),
	("bank", None): N_("of a sound from the bank “{name}” after the sound “{sound_name}”"),
	("sequence", "before"): N_(
		"of the sequence “{name}” after the sound “{sound_name}”, with a blank of 5 seconds before"
	),
	("bank", "before"): N_(
		"of a sound from the bank “{name}” after the sound “{sound_name}”, with a blank of 5 seconds before"
	),
	("sequence", "after"): N_(
		"of the sequence “{name}” after the sound “{sound_name}”, with a blank of 5 seconds after"
	),
	("bank", "after"): N_(
		"of a sound from the bank “{name}” after the sound “{sound_name}”, with a blank of 5 seconds after"
	),
	("sequence", "both"): N_(
		"of the sequence “{name}” after the sound “{sound_name}”, with a blank of 5 seconds before and after"
	),
	("bank", "both"): N_(
		"of a sound from the bank “{name}” after the sound “{sound_name}”, with a blank of 5 seconds before and after"
	),
	("sound", None): N_("of the sound “{name}” after the sound “{sound_name}”"),
	("sound", "before"): N_("of the sound “{name}” after the sound “{sound_name}”, with a blank of 5 seconds before"),
	("sound", "after"): N_("of the sound “{name}” after the sound “{sound_name}”, with a blank of 5 seconds after"),
	("sound", "both"): N_(
		"of the sound “{name}” after the sound “{sound_name}”, with a blank of 5 seconds before and after"
	),
}
"""Le message du log d'une insertion, selon ce qui est inséré et le blanc qu'elle demande
(https://github.com/dascritch/machincast/issues/594)."""
FOLLOWING_EVENT_SEARCH = timedelta(minutes=1)
"""L'événement suivant publié se cherche de nouveau au plus tard après ce délai, même si rien n'a changé."""


class Interruptions:
	"""Les demandes d'interruption de l'antenne, traitées pour une diffusion."""

	def __init__(self, broadcast: "Broadcast") -> None:
		self.broadcast = broadcast
		self.asked: Request | None = None
		"""La demande en cours de traitement, que la diffusion donne : son origine et son compte vont au log
		(https://github.com/dascritch/machincast/issues/549)."""
		self.refusal: str | None = None
		"""La raison du refus de la dernière demande, en anglais, pour la réponse à son client ; None si elle a été
		faite (https://github.com/dascritch/machincast/issues/593)."""

	def _refuse(self, kind: str, reason: str) -> bool:
		"""Une demande ignorée, et sa raison, un gabarit N_ rempli : au journal du binaire, et, venue de l'intranet, au
		log, avec son origine et son compte, comme une demande faite (https://github.com/dascritch/machincast/issues/593).
		Rend False."""
		log.warning(_("{ignored}: {reason}").format(ignored=logged(kind), reason=logged(reason)))
		self.refusal = reason
		if (self.asked is not None) and (self.asked.origin == INTRANET):
			current = self.broadcast.current
			sound = None
			if current is not None:
				sound = current.choice.sound
			self.broadcast.airplay_port.record(
				"warning",
				kind,
				reason,
				self.broadcast.clock.now(),
				sound=sound,
				origin=self._origin(),
				api_user=self._user(),
			)
		return False

	def _origin(self) -> str | None:
		"""D'où vient la demande en cours, pour le log ; None hors d'une demande."""
		if self.asked is None:
			return None
		return self.asked.origin

	def _user(self) -> str | None:
		"""Le compte de l'API qui a fait la demande en cours, depuis l'intranet, pour le log."""
		if self.asked is None:
			return None
		return self.asked.user

	def advance(self, event: int | None) -> bool:
		"""L'événement suivant commence aussitôt (https://github.com/dascritch/machincast/issues/257), s'il est bien
		celui que la demande attend : l'interface nomme celui que Machin player a publié. Le sonore en cours
		s'éteint comme pour une interruption manuelle, une séquence en cours ne continue pas, et les sonores à venir
		sont recalculés. False si la demande est ignorée."""
		instant = self.broadcast.clock.now()
		following = self.broadcast.scheduler.following_event(instant)
		if following is None:
			return self._refuse(IGNORED_ADVANCE, N_("no next event"))
		if following.event.id != event:
			expected = self._expected_name(event)
			return self._refuse(
				IGNORED_ADVANCE,
				N_("the next event is “{name}”, not {expected}").format(name=following.event.name, expected=expected),
			)
		self.broadcast.scheduler.advance(instant)
		assert following.start is not None
		message = N_("of the event “{name}”, planned on {start:%Y-%m-%d %H:%M}").format(
			name=following.event.name, start=following.start
		)
		current = self.broadcast.current
		if current is None:
			sound = None
		else:
			sound = current.choice.sound
		self.broadcast.airplay_port.record(
			"info",
			ADVANCED_EVENT,
			message,
			instant,
			sound=sound,
			event=following.event.id,
			origin=self._origin(),
			api_user=self._user(),
		)
		if self.broadcast.outputs is not None:
			self.broadcast.outputs.announce(ADVANCED_EVENT, message)
		self.broadcast._following = None
		if current is not None:
			# Une séquence en cours ne continue pas : l'occurrence avancée a commencé après son dernier passage.
			self.broadcast.upcoming = []
			self.broadcast._expected = None
			play = self.broadcast._decide(instant, None).play
			fade = (self.broadcast.crossfades.end) or (NO_CROSSFADE)
			self.broadcast._switch_off(
				current, play, instant, fade, (self.broadcast.crossfades.start) or (NO_CROSSFADE)
			)
		self.broadcast._publish(instant)
		return True

	def _expected_name(self, event: int | None) -> str:
		"""L'événement qu'attendait une demande d'avance, pour le journal."""
		if event is None:
			return _("none")
		assert self.broadcast.connection is not None
		with self.broadcast.connection.transaction():
			line = queries.event_name(self.broadcast.connection, event)
		if line is None:
			return _("event no. {event}, unknown").format(event=event)
		return _("“{line}”").format(line=line[0])

	def the_following_event(self, instant: datetime) -> Occurrence | None:
		"""L'événement suivant à publier, cherché de nouveau quand il a pu changer : au début d'un sonore, après une
		demande, quand il commence, et au moins chaque minute ; ceux qui prêteront leur nom aux sonores annoncés aussi."""
		following = self.broadcast._following
		if (
			(following is None)
			or (instant - following[0] >= FOLLOWING_EVENT_SEARCH)
			or (
				(following[1] is not None)
				and (following[1].start is not None)
				and (wall_hour(instant) >= following[1].start)
			)
		):
			following = (instant, self.broadcast.scheduler.following_event(instant))
			self.broadcast._following = following
			self.broadcast.announced_lender_at.cache_clear()
		return following[1]

	def interrupt(self, item: str) -> bool:
		"""Interruption manuelle (https://github.com/dascritch/machincast/issues/228) : sauter au sonore suivant
		(« sound »), sauter après la séquence (« sequence »), ou couper l'événement par le fil musical
		(« event ») ; revenir au début du sonore (« restart_sound ») ou de l'événement à l'antenne (« restart_event »,
		https://github.com/dascritch/machincast/issues/366). False si elle est ignorée, faute de rien à interrompre."""
		instant = self.broadcast.clock.now()
		current = self.broadcast.current
		if current is None:
			return self._refuse(IGNORED, NOTHING_ON_AIR)
		choice = current.choice
		# L'événement à l'antenne : celui qui prête son nom, s'il y en a un (https://github.com/dascritch/machincast/issues/399).
		event = ((choice.lender) or (choice.occurrence)).event
		if (item in ("sequence", "restart_sequence")) and (choice.line is None):
			return self._refuse(IGNORED, N_("no sequence on air"))
		if (item == "event") and (event.priority is Priority.BACKGROUND_PROGRAMMING):
			return self._refuse(IGNORED, N_("the background programming is already on air"))
		if (item == "restart_sound") and (current.parameters.stream):
			return self._refuse(IGNORED, N_("a stream has no beginning"))
		self.broadcast._following = None
		message = self._interrupted(item, choice, event)
		self.broadcast.airplay_port.record(
			"info",
			MANUAL_INTERRUPTION,
			message,
			instant,
			sound=choice.sound,
			event=event.id,
			origin=self._origin(),
			api_user=self._user(),
		)
		if self.broadcast.outputs is not None:
			self.broadcast.outputs.announce(MANUAL_INTERRUPTION, message)
		if item not in ("sound", "restart_sound", "restart_sequence"):
			self.broadcast.scheduler.abandon_sequence(current.play.id)
		following = None
		match item:
			case "event":
				self.broadcast.scheduler.return_to_background_programming(instant)
				self.broadcast.upcoming = []
			case "restart_sound":
				# Le même sonore, du même élément : les sonores à venir le suivent toujours.
				following = choice
			case "restart_sequence":
				# Le premier sonore jouable de la séquence ; la suite de la séquence vient après lui.
				following = self.broadcast.scheduler.restart_sequence(choice, instant)
				self.broadcast.upcoming = []
			case "restart_event":
				self.broadcast.scheduler.restart((choice.lender) or (choice.occurrence), instant)
				self.broadcast.upcoming = []
			case _:
				following = self._skip(current, after_sequence=item == "sequence", instant=instant)
		if following is None:
			following = self.broadcast._decide(instant, None).play
		fade = (self.broadcast.crossfades.end) or (NO_CROSSFADE)
		self.broadcast._switch_off(
			current, following, instant, fade, (self.broadcast.crossfades.start) or (NO_CROSSFADE)
		)
		self.broadcast._publish(instant)
		return True

	def _interrupted(self, item: str, choice: Choice, event: Event) -> str:
		"""Ce que l'interruption manuelle interrompt, pour le log et les sorties."""
		match item:
			case "sequence":
				return N_("of the sequence {on_air_sequence}").format(on_air_sequence=self.broadcast._on_air_sequence)
			case "event":
				return N_("of the event “{name}”").format(name=event.name)
			case "restart_sound":
				return N_("back to the start of the sound “{sound_name}”").format(
					sound_name=self._sound_name(choice.sound)
				)
			case "restart_event":
				return N_("back to the start of the event “{name}”").format(name=event.name)
			case "restart_sequence":
				return N_("back to the start of the sequence {on_air_sequence}").format(
					on_air_sequence=self.broadcast._on_air_sequence
				)
		return N_("of the sound “{sound_name}”").format(sound_name=self._sound_name(choice.sound))

	def insert(
		self, sequence: int | None, bank: int | None, blank: str | None = None, *, sound: int | None = None
	) -> bool:
		"""Après le sonore en cours, la séquence, jusqu'au bout, un sonore de la banque, ou le sonore, passent avant la
		suite de la liste (https://github.com/dascritch/machincast/issues/530,
		https://github.com/dascritch/machincast/issues/675), avec un blanc avant, après, ou les deux, si blank le
		demande (https://github.com/dascritch/machincast/issues/594). Le sonore en cours n'est pas interrompu ; le
		prochain sonore et ceux à venir sont choisis de nouveau. False si la demande est ignorée : rien à l'antenne, ou
		une séquence, une banque ou un sonore qui n'est pas en base."""
		instant = self.broadcast.clock.now()
		current = self.broadcast.current
		if current is None:
			return self._refuse(IGNORED_INSERTION, NOTHING_ON_AIR)
		name = self._inserted_name(sequence, bank, sound)
		if (name is None) and (sound is not None):
			return self._refuse(IGNORED_INSERTION, N_("sound {sound} unknown").format(sound=sound))
		if name is None:
			return self._refuse(
				IGNORED_INSERTION, N_("sequence {sequence} or bank {bank} unknown").format(sequence=sequence, bank=bank)
			)
		self.broadcast.scheduler.insert(
			Insertion(
				current.play.id,
				sequence,
				bank,
				blank_before=blank in ("before", "both"),
				blank_after=blank in ("after", "both"),
				sound=sound,
			)
		)
		kind = "bank"
		if sequence is not None:
			kind = "sequence"
		if sound is not None:
			kind = "sound"
		message = INSERTION_MESSAGES[(kind, blank)].format(name=name, sound_name=self._sound_name(current.choice.sound))
		self.broadcast.airplay_port.record(
			"info",
			MANUAL_INSERTION,
			message,
			instant,
			sound=current.choice.sound,
			event=current.choice.occurrence.event.id,
			origin=self._origin(),
			api_user=self._user(),
		)
		if self.broadcast.outputs is not None:
			self.broadcast.outputs.announce(MANUAL_INSERTION, message)
		# Le prochain sonore et ceux à venir changent : ils se choisissent de nouveau, comme au début d'un sonore.
		self.broadcast._expected = None
		self.broadcast.upcoming = []
		self.broadcast._reserve(instant)
		self.broadcast._publish(instant)
		return True

	def _inserted_name(self, sequence: int | None, bank: int | None, sound: int | None = None) -> str | None:
		"""Le nom de la séquence, de la banque ou du sonore à insérer ; None s'il n'est pas en base, ou supprimé."""
		assert self.broadcast.connection is not None
		with self.broadcast.connection.transaction():
			if sound is not None:
				line = queries.present_sound_name(self.broadcast.connection, sound)
			if (sound is None) and (sequence is not None):
				line = queries.present_sequence_name(self.broadcast.connection, sequence)
			if (sound is None) and (sequence is None):
				line = queries.bank_name(self.broadcast.connection, bank)
		if line is None:
			return None
		return str(line[0])

	def cut_by_fallback(self, event: int | None) -> bool:
		"""Coupe l'antenne par cet événement de secours (https://github.com/dascritch/machincast/issues/323) ; False si
		la demande est ignorée : rien à l'antenne, ou pas un secours en base."""
		fallback = None
		if event is not None:
			assert self.broadcast.connection is not None
			with self.broadcast.connection.transaction():
				fallback = read_event(self.broadcast.connection, event)
		if (fallback is None) or (fallback.priority is not Priority.FALLBACK) or (fallback.deleted_at is not None):
			return self._refuse(IGNORED, N_("event no. {event} is not a fallback").format(event=event))
		return self._cut_by(fallback, None, fallback.name)

	def cut_by_feed(self, feed: int | None) -> bool:
		"""Coupe l'antenne par le stream actif qui suit ce feed, le plus ancien
		(https://github.com/dascritch/machincast/issues/323) ; False si la demande est ignorée."""
		assert self.broadcast.connection is not None
		with self.broadcast.connection.transaction():
			line = queries.feed_stream(self.broadcast.connection, feed)
		if line is None:
			return self._refuse(IGNORED, N_("feed no. {feed} does not exist").format(feed=feed))
		name, stream = line
		if stream is None:
			return self._refuse(IGNORED, N_("no active stream follows the feed “{name}”").format(name=name))
		return self._cut_by(None, int(str(stream)), str(name))

	def _cut_by(self, fallback: Event | None, stream: int | None, by: str) -> bool:
		"""Comme une interruption de l'événement, mais le secours ou le stream remplace la grille jusqu'à la fin de
		l'événement coupé ; by : le nom du secours, ou celui du feed du stream."""
		instant = self.broadcast.clock.now()
		current = self.broadcast.current
		if current is None:
			return self._refuse(IGNORED, NOTHING_ON_AIR)
		event = current.choice.occurrence.event
		# Une phrase entière par cas, que le log traduit d'un seul gabarit.
		if event.priority is Priority.BACKGROUND_PROGRAMMING:
			message = N_("of the background programming “{name}” by the fallback “{by}”")
			if fallback is None:
				message = N_("of the background programming “{name}” by the feed “{by}”")
		else:
			message = N_("of the event “{name}” by the fallback “{by}”")
			if fallback is None:
				message = N_("of the event “{name}” by the feed “{by}”")
		message = message.format(name=event.name, by=by)
		self.broadcast.airplay_port.record(
			"info",
			MANUAL_INTERRUPTION,
			message,
			instant,
			sound=current.choice.sound,
			event=event.id,
			origin=self._origin(),
			api_user=self._user(),
		)
		if self.broadcast.outputs is not None:
			self.broadcast.outputs.announce(MANUAL_INTERRUPTION, message)
		self.broadcast._following = None
		self.broadcast.scheduler.abandon_sequence(current.play.id)
		self.broadcast.scheduler.cut_by(instant, fallback, stream)
		self.broadcast.upcoming = []
		self.broadcast._expected = None
		following = self.broadcast._decide(instant, None).play
		fade = (self.broadcast.crossfades.end) or (NO_CROSSFADE)
		self.broadcast._switch_off(
			current, following, instant, fade, (self.broadcast.crossfades.start) or (NO_CROSSFADE)
		)
		self.broadcast._publish(instant)
		return True

	def _skip(self, current: Playback, *, after_sequence: bool, instant: datetime) -> Choice | None:
		"""Le sonore où sauter : le prochain, ou, après la séquence, le premier sonore prévu qui ne la continue pas ;
		les sonores à venir qui le suivent sont gardés. None s'il n'est pas prévu, ou plus jouable : l'ordonnanceur
		décide alors, et la liste sera recalculée."""
		reserve = self.broadcast.reserve
		if (reserve is None) or (reserve.early):
			return None
		candidates: list[tuple[Choice, Planned | None]] = [(reserve.choice, None)]
		for upcoming in self.broadcast.upcoming:
			candidates.append((upcoming.choice, upcoming))
		previous = current.choice
		for rank, (choice, planned) in enumerate(candidates):
			same_occurrence = previous.occurrence.key == choice.occurrence.key
			if (after_sequence) and (same_occurrence) and (_continues_sequence(previous, choice)):
				# Un sonore de la séquence est passé avec elle.
				previous = choice
			else:
				if not self.broadcast.scheduler.validate(choice, instant):
					return None
				if planned is not None:
					self.broadcast._engage(planned, instant)
				self.broadcast.upcoming = self.broadcast.upcoming[rank:]
				self.broadcast._expected = choice
				return choice
		return None

	def _sound_name(self, sound: int) -> str:
		assert self.broadcast.connection is not None
		with self.broadcast.connection.transaction():
			line = queries.sound_name(self.broadcast.connection, sound)
		if (line is None) or (line[0] is None):
			return str(sound)
		return str(line[0])

"""Ce que l'onglet « Enchaînements » fait se suivre (https://github.com/dascritch/machincast/issues/1006, spec § 8.16) :
un fichier de la base, avec ses réglages selon ce qui le joue, ou un son de référence."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import timedelta
from functools import partial
from pathlib import Path

from machincast.configuration import Crossfades
from machincast.i18n import _
from machincast.interface import display
from machincast.interface.card_ports import ChooseElements
from machincast.interface.excerpt_port import ExcerptPort
from machincast.interface.on_air_repository import OnAirRepository, StoredPlan
from machincast.interface.playback_port import PlaybackPort
from machincast.interface.preview_repository import PreviewRepository
from machincast.interface.sound_uses_repository import SoundUsesRepository
from machincast.interface.timeline import Plan, plan_of, sound_plan
from machincast.interface.transition_rules import Sound
from machincast.interface.transition_rules import tone as tone_sound
from machincast.plugins.repository import Unreachable
from machincast.shared.fades import ENTRY_KEY, OUTPUT_KEY, POINT_ENTRY_KEY, POINT_OUTPUT_KEY
from machincast.shared.result import Err, Ok, Result

TONE = timedelta(seconds=30)
"""La durée d'un son de référence."""
OWN_FADES = frozenset({ENTRY_KEY, OUTPUT_KEY, POINT_ENTRY_KEY, POINT_OUTPUT_KEY})
"""Les propriétés d'un sonore qui règlent ses fondus."""


@dataclass(frozen=True)
class TransitionPorts:
	sounds: PreviewRepository
	plans: OnAirRepository
	uses: SoundUsesRepository
	choose: ChooseElements
	playback: PlaybackPort
	excerpts: ExcerptPort


@dataclass(frozen=True)
class Setting:
	"""Les réglages d'un sonore selon ce qui le joue : les siens, ceux d'une de ses banques, ou ceux par défaut."""

	name: str
	plan: Plan


@dataclass(frozen=True)
class Tone:
	"""Un son de référence, à la place d'un sonore."""

	frequency: int
	"""En hertz."""


@dataclass(frozen=True)
class Piece:
	source: int | Tone
	"""L'identifiant du sonore, ou le son de référence."""
	title: str
	settings: tuple[Setting, ...]
	"""Les siens d'abord."""
	decode: Callable[[float, float], Sound]
	"""Son extrait, d'un instant du fichier et d'une durée, en secondes ; à appeler hors du fil de l'interface."""


def tone_piece(tone: Tone, defects: Crossfades) -> Piece:
	plan = sound_plan(
		TONE,
		None,
		None,
		detection_silences=False,
		start_crossfade=None,
		end_crossfade=None,
		defects=defects,
		audited=True,
	)
	title = _("{frequency} Hz tone").format(frequency=tone.frequency)
	return Piece(tone, title, (Setting(_("Default settings"), plan),), partial(tone_sound, tone.frequency))


def read_piece(ports: TransitionPorts, source: int | Tone, defects: Crossfades) -> Result[Piece, str]:
	"""Ce son de référence, ou ce sonore tel qu'en base ; Err dit pourquoi il ne peut pas s'enchaîner."""
	if isinstance(source, Tone):
		return Ok(tone_piece(source, defects))
	try:
		return _stored_piece(ports, source, defects)
	except Unreachable as error:
		return Err(_("Unreadable sound: {error}").format(error=error))


def _stored_piece(ports: TransitionPorts, sound: int, defects: Crossfades) -> Result[Piece, str]:
	stored, own = ports.sounds.stored(sound), ports.plans.stored_plan(sound, None)
	if (stored is None) or (stored.location is None) or (own is None):
		return Err(_("Only a file whose duration is known can be tried: not a stream."))
	settings = [Setting(_("Settings of the sound"), plan_of(own, defects))]
	for bank in [relation for relation in ports.uses.relations(sound) if relation.category == "bank"]:
		name = _("Settings of the bank “{name}”").format(name=bank.name)
		banked = (ports.plans.stored_plan(sound, bank.identifier)) or (own)
		settings.append(Setting(name, plan_of(banked, defects)))
	settings.append(Setting(_("Default settings"), plan_of(_by_default(own), defects)))
	title = display.sound_name(stored.artist, stored.title, stored.location, stored.url)
	return Ok(Piece(sound, title, tuple(settings), partial(ports.excerpts.decode, Path(stored.location))))


def _by_default(stored: StoredPlan) -> StoredPlan:
	"""Le sonore, comme si aucun de ses fondus n'était réglé."""
	kept = {key: value for key, value in stored.properties.items() if key not in OWN_FADES}
	return replace(stored, crossfade_start=None, crossfade_end=None, properties=kept)

"""Ce que l'onglet « Enchaînements » fait se suivre (https://github.com/dascritch/machincast/issues/1006, spec § 8.16) :
un fichier de la base, avec ses réglages selon ce qui le joue, ou un son de référence."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from datetime import timedelta
from functools import partial
from pathlib import Path

from machincast.configuration import Crossfades
from machincast.i18n import _
from machincast.interface import display
from machincast.interface.card_ports import ChooseElements
from machincast.interface.excerpt_port import ExcerptPort
from machincast.interface.fine_settings_repository import StoredSettings
from machincast.interface.on_air_repository import OnAirRepository, StoredPlan
from machincast.interface.playback_port import PlaybackPort
from machincast.interface.preview_repository import PreviewRepository
from machincast.interface.sound_uses_repository import SoundUsesRepository
from machincast.interface.timeline import Plan, plan_of
from machincast.interface.transition_fields import BankTarget, DefaultTarget, SavingPorts, SoundTarget, Target
from machincast.interface.transition_rules import Excerpt
from machincast.interface.transition_rules import tone as tone_sound
from machincast.plugins.repository import Unreachable
from machincast.shared.fades import ENTRY_KEY, OUTPUT_KEY, POINT_ENTRY_KEY, POINT_OUTPUT_KEY
from machincast.shared.result import Err, Ok, Result

TONE = timedelta(seconds=30)
"""La durée d'un son de référence."""
WITHOUT_FADES = dict.fromkeys((ENTRY_KEY, OUTPUT_KEY, POINT_ENTRY_KEY, POINT_OUTPUT_KEY))
"""Les propriétés d'un sonore qui règlent ses fondus, aucune n'étant réglée."""


@dataclass(frozen=True)
class TransitionPorts:
	sounds: PreviewRepository
	plans: OnAirRepository
	uses: SoundUsesRepository
	saving: SavingPorts
	choose: ChooseElements
	playback: PlaybackPort
	excerpts: ExcerptPort
	silence_threshold: Callable[[], float]
	"""Le seuil de silence des paramètres du service, en dB crête."""


@dataclass(frozen=True)
class Setting:
	"""Les réglages d'un sonore selon ce qui le joue : les siens, ceux d'une de ses banques, ou ceux par défaut."""

	name: str
	plan: Plan
	target: Target
	saving: str
	"""Pour quoi ils s'enregistrent."""
	bank: int | None = None
	"""La banque dont ce sont les réglages."""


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
	stored: StoredSettings
	"""Ce que la base règle de lui-même."""
	settings: tuple[Setting, ...]
	"""Les siens d'abord, ceux par défaut à la fin."""
	decode: Callable[[float, float], Excerpt]
	"""Son extrait, d'un instant du fichier et d'une durée, en secondes ; à appeler hors du fil de l'interface."""

	def rank(self, bank: int | None) -> int:
		"""Le rang des réglages de cette banque ; ceux du sonore sans banque, ou s'il n'y est plus."""
		# À l'envers : les siens, sans banque comme ceux par défaut, viennent avant eux.
		ranks = {setting.bank: rank for rank, setting in reversed(tuple(enumerate(self.settings)))}
		return ranks.get(bank, 0)


BARE = StoredPlan(TONE, None, None, False, None, None, True, {}, ())
"""Un son de référence n'a aucun réglage à lui."""


def tone_piece(tone: Tone, defects: Crossfades) -> Piece:
	title = _("{frequency} Hz tone").format(frequency=tone.frequency)
	return Piece(tone, title, _own(BARE), (_by_default(BARE, defects),), partial(tone_sound, tone.frequency))


def _own(plan: StoredPlan) -> StoredSettings:
	"""Les réglages propres du sonore, hors de toute banque."""
	return StoredSettings(
		plan.duration,
		plan.detected_start,
		plan.detected_end,
		plan.silence_detection,
		plan.crossfade_start,
		plan.crossfade_end,
		plan.audited,
		plan.properties,
		plan.edited_fields,
		banked=False,
	)


def _by_default(own: StoredPlan, defects: Crossfades) -> Setting:
	bare = replace(own, crossfade_start=None, crossfade_end=None, properties={**own.properties, **WITHOUT_FADES})
	return Setting(_("Default settings"), plan_of(bare, defects), DefaultTarget(), _("By default"))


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
	if (stored is None) or (own is None):
		return Err(_("Only a file whose duration is known can be tried: not a stream."))
	settings = (
		Setting(_("Settings of the sound"), plan_of(own, defects), SoundTarget(sound), _("This sound")),
		*_through_banks(ports, sound, own, defects),
		_by_default(own, defects),
	)
	title = display.sound_name(stored.artist, stored.title, stored.location, stored.url)
	# Un fichier de durée connue a toujours son emplacement.
	decode = partial(ports.excerpts.decode, Path(str(stored.location)))
	return Ok(Piece(sound, title, _own(own), settings, decode))


def _through_banks(ports: TransitionPorts, sound: int, own: StoredPlan, defects: Crossfades) -> Iterator[Setting]:
	"""Les réglages du sonore joué par chacune des banques qui le contiennent."""
	for bank in [relation for relation in ports.uses.relations(sound) if relation.category == "bank"]:
		plan = plan_of((ports.plans.stored_plan(sound, bank.identifier)) or (own), defects)
		yield Setting(
			_("Settings of the bank “{name}”").format(name=bank.name),
			plan,
			BankTarget(bank.identifier, bank.name),
			_("The bank “{name}”").format(name=bank.name),
			bank.identifier,
		)

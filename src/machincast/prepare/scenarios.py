"""Les scénarios d'usage que Machin prepare propose (https://github.com/dascritch/machincast/issues/372).

Ce fichier décrit chaque scénario, et s'édite à la main : un scénario de plus, ou un plugin présélectionné de plus, est
une ligne de plus, sans toucher à l'assistant qui les lit. Les textes sont en anglais, traduits par le catalogue ; la
clé nomme le scénario dans le code et les tests.
"""

from dataclasses import dataclass
from datetime import timedelta

from machincast.i18n import N_

NIGHT = "night"
STATION_ID = "station_id"
OPTIONS = {
	NIGHT: N_("A different music thread at night, every day from 10:30 pm to 6:30 am, with its own bank of sounds"),
	STATION_ID: N_("Insert the station identifiers automatically, about every quarter of an hour"),
	"push_email": N_("Be warned of a broadcast incident by e-mail"),
	"push_signal": N_("Be warned of a broadcast incident by Signal"),
	"push_slack": N_("Be warned of a broadcast incident in a Slack channel"),
}
"""Les questions que certains scénarios posent, par leur clé : un choix à cocher, qui change ce que l'assistant crée."""
PUSH = "push"
ALERTS = ("push_email", "push_signal", "push_slack")
"""Les options qui préviennent d'un incident (https://github.com/dascritch/machincast/issues/395) : leur clé est le plugin du
canal, un mode d'envoi du plugin PUSH."""
TIMELY_STATION_ID = "timely_station_id"
"""Le plugin du station ID régulier : il joue la banque STATION_BANK, dans les événements qui le demandent."""
BACKGROUND = "background_programming"
FALLBACK = "fallback"
"""Les priorités d'un événement que les scénarios créent : le fil musical permanent, et le secours."""


@dataclass(frozen=True)
class Bank:
	"""Une banque que le scénario crée, avec ses réglages ; l'installateur en choisit le répertoire si directory."""

	name: str
	no_repeat: bool = False
	directory: bool = True
	min_duration: timedelta | None = None
	max_duration: timedelta | None = None
	target: float | None = None
	"""La sonie visée, en LUFS, pour la normalisation du niveau, crête à -1 dBFS ; None : celle du plugin."""
	silence: bool = False
	"""Les silences détectés sont retirés."""


@dataclass(frozen=True)
class Feed:
	"""Un feed externe que le scénario crée, dont l'installateur donne l'adresse ; son stream est l'élément d'un
	événement."""

	name: str


@dataclass(frozen=True)
class Event:
	"""Un événement que le scénario crée : ses éléments, dans l'ordre et avec leurs répétitions, par le nom d'une banque
	ou un Feed ; l'événement (par son nom) qui prend le relais quand un stream de sa liste est perdu ; et le station ID
	régulier, quand le scénario l'active."""

	name: str
	items: tuple[str | Feed, ...]
	priority: str = BACKGROUND
	fallback: str | None = None
	station_id: bool = False


@dataclass(frozen=True)
class Scenario:
	"""Un cas d'usage : ce que l'installateur lit pour choisir, les plugins que le choix présélectionne, les banques et
	les événements qu'il crée, et les options qu'il propose en plus."""

	key: str
	name: str
	description: str
	plugins: tuple[str, ...] = ()
	banks: tuple[Bank, ...] = ()
	events: tuple[Event, ...] = ()
	options: tuple[str, ...] = ()

	def banks_for(self, chosen: tuple[str, ...]) -> tuple[Bank, ...]:
		"""Les banques créées, celle du fil de nuit en plus si l'installateur le choisit."""
		if NIGHT in chosen:
			return (*self.banks, NIGHT_BANK)
		return self.banks

	def asked(self, chosen: tuple[str, ...]) -> tuple[Bank, ...]:
		"""Les banques dont l'installateur choisit le répertoire."""
		return tuple(bank for bank in self.banks_for(chosen) if bank.directory)

	def feeds(self) -> tuple[Feed, ...]:
		"""Les feeds dont l'installateur donne l'adresse, dans l'ordre des événements."""
		found: list[Feed] = []
		for event in self.events:
			found += [item for item in event.items if isinstance(item, Feed)]
		return tuple(found)


_MINUTE = timedelta(minutes=1)
NIGHT_BANK = Bank(N_("Music night rotation"), target=-5.0, silence=True)
NIGHT_THREAD = N_("Night thread")
"""La banque et le fil de nuit : un fil de 22 h 30 à 6 h 30, tous les jours."""
STATION_BANK = N_("Station identifier")
"""La banque des identifiants station, que le plugin timely_station_id joue."""


def _station(target: float) -> Bank:
	return Bank(
		STATION_BANK,
		no_repeat=True,
		min_duration=timedelta(seconds=2),
		max_duration=_MINUTE,
		target=target,
		silence=True,
	)


def _music(name: str, target: float, *, directory: bool = True) -> Bank:
	return Bank(name, directory=directory, min_duration=_MINUTE, max_duration=15 * _MINUTE, target=target, silence=True)


_HEAVY = _music(N_("Music heavy rotation"), -5.0)
_RADIO_BANKS = (
	_station(-5.0),
	_HEAVY,
	_music(N_("Music normal rotation"), -5.0, directory=False),
	_music(N_("Music rare rotation"), -5.0, directory=False),
)
_RADIO_THREAD = Event(
	N_("Background programming"),
	(STATION_BANK, _HEAVY.name, N_("Music normal rotation"), _HEAVY.name, N_("Music rare rotation")),
	station_id=True,
)
"""Les banques et le fil musical d'une radio : la rotation type de
https://github.com/dascritch/machincast/issues/119, reprise par la radio avec un fil musical et par la webradio."""
_RADIO_PLUGINS = (
	"calendar",
	"loudness_normalization",
	"public_title",
	"spectrum_wave",
	TIMELY_STATION_ID,
	"simulation",
)
_RADIO_OPTIONS = (NIGHT, STATION_ID, *ALERTS)

_MOOD, _TRY, _ANNOUNCEMENTS = N_("Musical mood"), N_("Music to try"), N_("Announcements")
_VENUE_BANKS = (
	Bank(_MOOD, target=-5.0, silence=True),
	Bank(_TRY, target=-5.0, silence=True),
	Bank(_ANNOUNCEMENTS, no_repeat=True, target=-5.0, silence=True),
)

_MAIN_FEED = N_("Antenna feed")
_BACKUP_FEED = N_("Fallback feed when the first feed is lost")
_BACKUP_MUSIC = N_("Fallback music when the second feed is lost")
_SYNDICATION_MUSIC = N_("Music")

SCENARIOS = (
	Scenario(key="skip", name=N_("Skip the installation"), description=N_("Go straight to the application")),
	Scenario(
		key="minimal",
		name=N_("Minimal configuration"),
		description=N_(
			"To help you build a minimal antenna as fast as possible: a single event for the broadcast thread, and a"
			" single bank of sounds. It is up to you to architect it as you feel."
		),
		banks=(Bank(N_("Music")),),
		events=(Event(N_("Background programming"), (N_("Music"),)),),
	),
	Scenario(
		key="music_radio",
		name=N_("Radio with a music thread"),
		description=N_("You are a radio with a music programming, and possibly shows and specials."),
		plugins=_RADIO_PLUGINS,
		banks=_RADIO_BANKS,
		events=(_RADIO_THREAD,),
		options=_RADIO_OPTIONS,
	),
	Scenario(
		key="webradio",
		name=N_("Webradio"),
		description=N_("The same use case as a radio with a music thread, but meant to be broadcast as a stream."),
		plugins=(*_RADIO_PLUGINS, "streaming"),
		banks=_RADIO_BANKS,
		events=(_RADIO_THREAD,),
		options=_RADIO_OPTIONS,
	),
	Scenario(
		key="venue",
		name=N_("Sound system for a venue"),
		description=N_(
			"You want to put sound in a venue, like a shop or a fair. You have a music selection to set the mood,"
			" with the possibility to play announcements."
		),
		plugins=("loudness_normalization",),
		banks=_VENUE_BANKS,
		events=(Event(N_("Ambiance"), (_ANNOUNCEMENTS, _MOOD, _MOOD, _TRY, _MOOD, _MOOD)),),
	),
	Scenario(
		key="syndication",
		name=N_("Radio syndication or transmitter modulation"),
		description=N_(
			"An external source feeds your antenna, and if the reception of the source fails or goes blank, you have a"
			" fallback programming."
		),
		plugins=("feed", "loudness_normalization", "public_title", TIMELY_STATION_ID),
		banks=(_music(_SYNDICATION_MUSIC, -23.0), _station(-23.0)),
		events=(
			Event(_MAIN_FEED, (Feed(_MAIN_FEED),), fallback=_BACKUP_FEED),
			Event(_BACKUP_FEED, (Feed(_BACKUP_FEED),), priority=FALLBACK, fallback=_BACKUP_MUSIC),
			Event(_BACKUP_MUSIC, (_SYNDICATION_MUSIC,), priority=FALLBACK, station_id=True),
		),
		options=ALERTS,
	),
)
"""Les scénarios, dans l'ordre où l'assistant les propose ; le premier saute l'installation."""

SKIP = SCENARIOS[0]
RECOVERED = Scenario(key="recovered", name=N_("Resumption of a previous installation"), description="")
"""Le cas d'une reprise d'activité (https://github.com/dascritch/machincast/issues/372) : la base et le fichier de
configuration repris portent déjà tout, l'assistant n'y ajoute que la langue, les plugins en plus et les sorties son."""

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
}
"""Les questions que certains scénarios posent, par leur clé : un choix à cocher, qui change ce que l'assistant crée."""
TIMELY_STATION_ID = "timely_station_id"
"""Le plugin que le choix STATION_ID active, avec la banque des identifiants station."""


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
class Scenario:
	"""Un cas d'usage : ce que l'installateur lit pour choisir, les plugins que le choix présélectionne, les banques
	qu'il crée et le fil musical (thread_name) qui les enchaîne, par leurs noms, dans l'ordre et avec les répétitions
	de thread, et les options qu'il propose en plus."""

	key: str
	name: str
	description: str
	plugins: tuple[str, ...] = ()
	banks: tuple[Bank, ...] = ()
	thread_name: str = ""
	thread: tuple[str, ...] = ()
	options: tuple[str, ...] = ()

	def banks_for(self, chosen: tuple[str, ...]) -> tuple[Bank, ...]:
		"""Les banques créées, celle du fil de nuit en plus si l'installateur le choisit."""
		if NIGHT in chosen:
			return (*self.banks, NIGHT_BANK)
		return self.banks

	def asked(self, chosen: tuple[str, ...]) -> tuple[Bank, ...]:
		"""Les banques dont l'installateur choisit le répertoire."""
		return tuple(bank for bank in self.banks_for(chosen) if bank.directory)


NIGHT_BANK = Bank(N_("Music night rotation"), target=-5.0, silence=True)
NIGHT_THREAD = N_("Night thread")
"""La banque et le fil de nuit : un fil de 22 h 30 à 6 h 30, tous les jours."""
_MINUTE = timedelta(minutes=1)
STATION_BANK = N_("Station identifier")
"""La banque des identifiants station, que le plugin timely_station_id joue."""
_STATION = Bank(
	STATION_BANK,
	no_repeat=True,
	min_duration=timedelta(seconds=2),
	max_duration=_MINUTE,
	target=-5.0,
	silence=True,
)


def _rotation(name: str, *, directory: bool) -> Bank:
	return Bank(name, directory=directory, min_duration=_MINUTE, max_duration=15 * _MINUTE, target=-5.0, silence=True)


_HEAVY = _rotation(N_("Music heavy rotation"), directory=True)
_NORMAL = _rotation(N_("Music normal rotation"), directory=False)
_RARE = _rotation(N_("Music rare rotation"), directory=False)
RADIO_BANKS = (_STATION, _HEAVY, _NORMAL, _RARE)
RADIO_THREAD = (_STATION.name, _HEAVY.name, _NORMAL.name, _HEAVY.name, _RARE.name)
"""Les banques et le fil musical d'une radio : la rotation type de https://github.com/dascritch/machincast/issues/119,
reprise par la radio avec un fil musical et par la webradio."""
RADIO_OPTIONS = (NIGHT, STATION_ID)


SCENARIOS = (
	Scenario("skip", N_("Skip the installation"), N_("Go straight to the application")),
	Scenario(
		"minimal",
		N_("Minimal configuration"),
		N_(
			"To help you build a minimal antenna as fast as possible: a single event for the broadcast thread, and a"
			" single bank of sounds. It is up to you to architect it as you feel."
		),
		(),
		(Bank(N_("Music")),),
		N_("Background programming"),
		(N_("Music"),),
	),
	Scenario(
		"music_radio",
		N_("Radio with a music thread"),
		N_("You are a radio with a music programming, and possibly shows and specials."),
		("calendar", "loudness_normalization", "public_title", "spectrum_wave", "timely_station_id", "simulation"),
		RADIO_BANKS,
		N_("Background programming"),
		RADIO_THREAD,
		RADIO_OPTIONS,
	),
	Scenario(
		"webradio",
		N_("Webradio"),
		N_("The same use case as a radio with a music thread, but meant to be broadcast as a stream."),
		(
			"calendar",
			"loudness_normalization",
			"public_title",
			"spectrum_wave",
			"timely_station_id",
			"simulation",
			"streaming",
		),
		RADIO_BANKS,
		N_("Background programming"),
		RADIO_THREAD,
		RADIO_OPTIONS,
	),
	Scenario(
		"venue",
		N_("Sound system for a venue"),
		N_(
			"You want to put sound in a venue, like a shop or a fair. You have a music selection to set the mood,"
			" with the possibility to play announcements."
		),
		("loudness_normalization",),
		(Bank(N_("Musical mood")), Bank(N_("Music to try")), Bank(N_("Announcements"), no_repeat=True)),
		N_("Ambiance"),
		(
			N_("Announcements"),
			N_("Musical mood"),
			N_("Musical mood"),
			N_("Music to try"),
			N_("Musical mood"),
			N_("Musical mood"),
		),
	),
	Scenario(
		"syndication",
		N_("Radio syndication or transmitter modulation"),
		N_(
			"An external source feeds your antenna, and if the reception of the source fails or goes blank, you have a"
			" fallback programming."
		),
		("feed", "loudness_normalization", "public_title"),
	),
)
"""Les scénarios, dans l'ordre où l'assistant les propose ; le premier saute l'installation."""

SKIP = SCENARIOS[0]

"""Les scénarios d'usage que Machin prepare propose (https://github.com/dascritch/machincast/issues/372).

Ce fichier décrit chaque scénario, et s'édite à la main : un scénario de plus, ou un plugin présélectionné de plus, est
une ligne de plus, sans toucher à l'assistant qui les lit. Les textes sont en anglais, traduits par le catalogue ; la
clé nomme le scénario dans le code et les tests.
"""

from dataclasses import dataclass

from machincast.i18n import N_


@dataclass(frozen=True)
class Bank:
	"""Une banque que le scénario crée, dont l'installateur choisit le répertoire."""

	name: str
	no_repeat: bool = False


@dataclass(frozen=True)
class Scenario:
	"""Un cas d'usage : ce que l'installateur lit pour choisir, les plugins que le choix présélectionne, les banques
	qu'il crée et le fil musical (thread_name) qui les enchaîne, par leurs noms, dans l'ordre et avec les répétitions
	de thread."""

	key: str
	name: str
	description: str
	plugins: tuple[str, ...] = ()
	banks: tuple[Bank, ...] = ()
	thread_name: str = ""
	thread: tuple[str, ...] = ()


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

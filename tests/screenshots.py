"""Captures d'écran du guide utilisateur (https://github.com/dascritch/machincast/issues/128).

« bin/Machin dev-screenshots [REPERTOIRE] » lance ce module, depuis le répertoire de MachinCast, avec le Python du
venv : il remplit la base de TEST d'une démonstration, « Radio Exemple », ouvre l'interface hors de l'écran
(QT_QPA_PLATFORM=offscreen), à une heure fixe, le mercredi 21 octobre 2026 à 09:41:30, et enregistre chaque écran de
SCREENSHOTS en PNG.

Il les fait dans chaque langue du guide (https://github.com/dascritch/machincast/issues/766) : doc/fr/captures en
français, doc/en/captures en anglais, ou les sous-répertoires fr et en du répertoire donné. La langue de machincast se
fixe à son import (machincast.i18n) : chaque langue a son propre processus, ce module relancé avec
MACHINCAST_SCREENSHOTS_LANGUAGE, que tests/__init__.py lit à la place du français des scénarios. La démonstration a sa
version anglaise, « Example Radio » : ses noms passent par local(). Dans chaque langue, tests.plugin_screenshots fait
ensuite celles des plugins (https://github.com/dascritch/machincast/issues/940).

La base de production n'est jamais ouverte : la connexion est celle des tests (tests.sample_database), sur la base de
test de la configuration des tests. Ses fichiers sonores sont des copies d'un fichier de test, dans DEMONSTRATION, un
répertoire temporaire propre à ce module. L'état de la diffusion vient d'une socket d'état publiée ici même ; aucun
Machin player ne tourne.

Les captures sont reproductibles : même heure, mêmes données, même style de Qt (Fusion). Refaire les captures après
un changement d'écran, puis les relire avant de les livrer avec le ticket.
"""

import dataclasses
import functools
import json
import logging
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["TZ"] = "Europe/Paris"
time.tzset()

import gi  # noqa: E402

gi.require_version("Gst", "1.0")
import psycopg  # noqa: E402
import pytest  # noqa: E402
import tomlkit  # noqa: E402
from gi.repository import Gst  # noqa: E402
from PySide6.QtCore import QPoint, QRect, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication, QCheckBox, QGroupBox, QLabel, QWidget  # noqa: E402

from machincast import audio as audio_outputs  # noqa: E402
from machincast import i18n, plugins  # noqa: E402
from machincast.clock import FixedClock  # noqa: E402
from machincast.configuration import Audio, Crossfades, Metadata  # noqa: E402
from machincast.configuration import load as load_configuration  # noqa: E402
from machincast.database import Role, open_connection  # noqa: E402
from machincast.i18n import _  # noqa: E402
from machincast.interface import columns, desktop_style, expandable, sections, tab_help  # noqa: E402
from machincast.interface.application import translate  # noqa: E402
from machincast.interface.calendar import Calendar  # noqa: E402
from machincast.interface.database_link_postgres import PostgresDatabaseLink  # noqa: E402
from machincast.interface.event_card import EventCard  # noqa: E402
from machincast.interface.fine_settings_postgres import PostgresFineSettings  # noqa: E402
from machincast.interface.found_table import FoundTable  # noqa: E402
from machincast.interface.main_ports_postgres import main_ports  # noqa: E402
from machincast.interface.preferences import PreferencesWindow, Settings  # noqa: E402
from machincast.interface.preview import PreviewWindow  # noqa: E402
from machincast.interface.preview_postgres import PostgresPreview  # noqa: E402
from machincast.interface.search import SearchScreen  # noqa: E402
from machincast.interface.simulation import SimulationScreen, report  # noqa: E402
from machincast.interface.sound_card import SoundCard  # noqa: E402
from machincast.interface.sound_gstreamer import gstreamer_sound_ports  # noqa: E402
from machincast.interface.transitions import TransitionScreen  # noqa: E402
from machincast.interface.window import MainWindow  # noqa: E402
from machincast.player.simulation import simulate  # noqa: E402
from machincast.player.state import StateSocket  # noqa: E402
from machincast.shared import passwords  # noqa: E402
from machincast.shared.grid_postgres import PostgresGrid  # noqa: E402
from tests.database_fixtures import (  # noqa: E402
	configuration_test,
	purge_database,
	reset_database,
	sample_connection,
	sample_database_parameters,
)
from tests.published import published  # noqa: E402
from tests.sounds import SOUND_FILES, generate_silences  # noqa: E402

log = logging.getLogger("machincast.screenshots")

Connection = psycopg.Connection[tuple[object, ...]]
ROOT = Path(__file__).resolve().parents[1]
LANGUAGE_VARIABLE = "MACHINCAST_SCREENSHOTS_LANGUAGE"
"""La langue des captures d'un processus, que tests/__init__.py donne à LANGUAGE ; le français des scénarios sans
elle."""
GUIDE_LANGUAGES = ("fr", "en")
STYLE_VARIABLE = "MACHINCAST_SCREENSHOTS_STYLE"
"""« desktop » : le style du bureau KDE du poste (https://github.com/dascritch/machincast/issues/728), pour y vérifier
les écrans ; sinon Fusion, le même sur tous les postes."""
"""Les langues du guide, chacune avec ses captures, dans doc/<langue>/captures."""
LANGUAGE = i18n.current()


def guide_screenshots(language: str) -> Path:
	"""Les captures du guide dans cette langue."""
	return ROOT / "doc" / language / "captures"


ENGLISH = {
	"Radio Exemple": "Example Radio",
	"Les Gaufres": "The Waffles",
	"Café à minuit": "Midnight Coffee",
	"Nuits courtes": "Short Nights",
	"Chanson": "Folk",
	"Disques du Canal": "Canal Records",
	"Nina Lune": "Nina Moon",
	"Toulouse sous la pluie": "Toulouse in the Rain",
	"Orchestre du Canal": "Canal Orchestra",
	"Brique rose": "Pink Brick",
	"Café Noir": "Black Coffee",
	"Nuit blanche": "Sleepless Night",
	"Les Pavés": "The Cobblestones",
	"Garonne": "Garonne",
	"Sœurs Volantes": "Flying Sisters",
	"Vieux vinyles": "Old Vinyls",
	"Brume": "Mist",
	"Nocturne n° 3": "Nocturne No. 3",
	"Identifiant": "Station ID",
	"Jingle du matin": "Morning Jingle",
	"Début de publicité": "Ad Break Opener",
	"Spot de la boulangerie du port": "Harbour Bakery Spot",
	"Spot de la librairie des Carmes": "Carmes Bookshop Spot",
	"Démo abîmée": "Damaged Demo",
	"nouvel-arrivage": "new-arrival",
	"Respiration": "Breathing",
	"lourde": "heavy",
	"normale": "normal",
	"rare": "rare",
	"nuit": "night",
	"habillage": "imaging",
	"publicite": "advertising",
	"Identifiant station": "Station identifier",
	"Musique rotation lourde": "Music heavy rotation",
	"Musique rotation normale": "Music normal rotation",
	"Musique rotation rare": "Music rare rotation",
	"Musique rotation de nuit": "Music night rotation",
	"La nuit de Radio Exemple": "Example Radio by night",
	"Publicité": "Advertising",
	"Passage pub": "Ad break",
	"Les partenaires de Radio Exemple": "Example Radio's partners",
	"Studio mobile": "Mobile studio",
	"https://flux.radio-exemple.test/mobile": "https://stream.example-radio.test/mobile",
	"regie": "control-room",
	"matinale": "morning-show",
	"stagiaire": "intern",
	"Fil de jour": "Daytime programming",
	"Fil de nuit": "Night programming",
	"Matinale": "Morning Show",
	"La Matinale de Radio Exemple": "Example Radio's Morning Show",
	"Le Journal": "The News",
	"Secours studio": "Studio fallback",
	"Direct du marché": "Market live",
	"En direct du marché": "Live from the market",
	"Carte son de l'antenne": "On-air sound card",
	"Casque de la régie": "Control room headphones",
	"Micro du plateau": "Studio microphone",
	"café": "coffee",
}
"""La démonstration en anglais : chaque texte français de la démonstration, et le sien."""


LOCALISED: set[str] = set()
"""Les textes français que la démonstration a demandés à local(), tous à l'import de ce module."""


def local(french: str, language: str = LANGUAGE) -> str:
	"""Le texte de la démonstration dans la langue des captures : le français, ou sa traduction de ENGLISH."""
	LOCALISED.add(french)
	if language == "fr":
		return french
	return ENGLISH[french]


DEMONSTRATION = Path(tempfile.gettempdir()) / "machincast-demonstration"
"""Les fichiers sonores de la démonstration : des copies d'un fichier de test, jamais un fichier de l'utilisateur."""
NOW = datetime.fromisoformat("2026-10-21T09:41:30").astimezone()
HISTORY_START = datetime.fromisoformat("2026-10-19T00:00:00").astimezone()
WIDTH, HEIGHT = 1280, 800
WAITING = 60.0
"""Secondes qu'un écran a pour se remplir : un poste lent met du temps à calculer les formes d'onde, l'une après
l'autre."""
DEVICES = (
	audio_outputs.Device("antenne", local("Carte son de l'antenne")),
	audio_outputs.Device("casque", local("Casque de la régie")),
)
"""Les périphériques de sortie que montre la démonstration, à la place de ceux du poste."""
INPUTS = (audio_outputs.Device("plateau", local("Micro du plateau")),)
"""Ses entrées audio, à la place de celles du poste."""
WEEK = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
OPENED_LIST = WEEK[:5]

GUIDE_PAGES = (
	"accueil",
	"menu-diffusion",
	"liste-evenements",
	"liste-sonores",
	"menu-colonnes",
	"fiche-evenement",
	"fiche-sequence",
	"fiche-banque",
	"fiche-sonore",
	"fiche-erreur",
	"calendrier",
	"simulation",
	"recherche",
	"onglet-airplay",
	"incidents",
	"preferences",
	"preferences-audio",
	"preferences-taches",
	"preecoute",
	"preecoute-fichier",
	"preecoute-reglages",
)
"""Les captures du guide, par nom de fichier sans extension, dans l'ordre où elles sont prises."""
HELP_SCREENSHOTS: dict[str, str] = {}
"""Les images annotées des pages d'aide (https://github.com/dascritch/machincast/issues/534), par genre d'onglet."""
for _kind, _help in tab_help.KINDS.items():
	HELP_SCREENSHOTS[_kind] = f"aide/{_help.page}"
SCREENSHOTS = GUIDE_PAGES + tuple(HELP_SCREENSHOTS.values())
"""Toutes les captures, par chemin sans extension, relatif au répertoire des captures."""
MARK_RADIUS = 11
MARK_COLOUR = "#d84315"
"""Les numéros des images annotées : un disque orange brûlé, lisible sur un thème clair comme sombre."""


@dataclass(frozen=True)
class Sound:
	artist: str | None
	title: str
	duration: int
	"""En secondes."""
	folder: str
	state: str = "active"
	metadata: str = "{}"


GAINS = {"nuit": 2.3, "garonne": -1.5}
"""Le gain appliqué, en dB, de deux sonores de la démonstration, par clé."""


SOUNDS = {
	"cafe": Sound(
		local("Les Gaufres"),
		local("Café à minuit"),
		214,
		local("lourde"),
		metadata=json.dumps(
			{
				"album": local("Nuits courtes"),
				"year": "2019",
				"genre": local("Chanson"),
				"label": local("Disques du Canal"),
			},
			ensure_ascii=False,
		),
	),
	"toulouse": Sound(
		local("Nina Lune"),
		local("Toulouse sous la pluie"),
		242,
		local("lourde"),
		metadata='{"year": "2022", "genre": "Pop"}',
	),
	"brique": Sound(
		local("Orchestre du Canal"), local("Brique rose"), 228, local("lourde"), metadata='{"genre": "Jazz"}'
	),
	"nuit": Sound(local("Café Noir"), local("Nuit blanche"), 200, local("normale"), metadata='{"genre": "Rock"}'),
	"garonne": Sound(local("Les Pavés"), local("Garonne"), 255, local("normale")),
	"vinyles": Sound(local("Sœurs Volantes"), local("Vieux vinyles"), 310, local("rare")),
	"nocturne": Sound(local("Brume"), local("Nocturne n° 3"), 400, local("nuit")),
	"identifiant": Sound(local("Radio Exemple"), local("Identifiant"), 8, local("habillage")),
	"matin": Sound(local("Radio Exemple"), local("Jingle du matin"), 6, local("habillage")),
	"pub-debut": Sound(local("Radio Exemple"), local("Début de publicité"), 5, local("habillage")),
	"boulangerie": Sound(None, local("Spot de la boulangerie du port"), 30, local("publicite")),
	"librairie": Sound(None, local("Spot de la librairie des Carmes"), 30, local("publicite")),
	"abime": Sound(local("Les Gaufres"), local("Démo abîmée"), 180, local("normale"), "corrupt"),
	"nouveau": Sound(None, local("nouvel-arrivage"), 190, local("lourde"), "preview"),
}
BANKS = {
	"identifiant": (local("Identifiant station"), None, "random", True, ["identifiant"], None),
	"lourde": (
		local("Musique rotation lourde"),
		None,
		"random",
		False,
		["cafe", "toulouse", "brique"],
		local("lourde"),
	),
	"normale": (
		local("Musique rotation normale"),
		None,
		"random",
		False,
		["nuit", "garonne", "abime"],
		local("normale"),
	),
	"rare": (local("Musique rotation rare"), None, "random", False, ["vinyles"], local("rare")),
	"nuit": (
		local("Musique rotation de nuit"),
		local("La nuit de Radio Exemple"),
		"random",
		False,
		["nocturne"],
		local("nuit"),
	),
	"publicite": (local("Publicité"), None, "sequential", True, ["boulangerie", "librairie"], None),
}
"""Nom interne, nom public, mode, « ne pas répéter », sonores et dossier indexé de chaque banque."""


@dataclass
class Demonstration:
	"""Les identifiants en base de la démonstration."""

	sounds: dict[str, int]
	banks: dict[str, int]
	events: dict[str, int]
	sequence: int
	plays: list[tuple[datetime, datetime, str, str | None, str]]
	"""Début, fin, sonore, banque et événement de chaque passage de l'historique, le dernier en cours."""


def _un(connection: Connection, query: str, parameters: tuple[object, ...]) -> int:
	line = connection.execute(query, parameters).fetchone()  # type: ignore[arg-type]
	assert line is not None
	return int(str(line[0]))


def _location(key: str) -> Path:
	sound = SOUNDS[key]
	name = sound.title
	if sound.artist is not None:
		name = f"{sound.artist} - {sound.title}"
	return DEMONSTRATION / sound.folder / f"{name}.flac"


BREATHING = Sound(local("Brume"), local("Respiration"), 21, local("nuit"))
"""Le sonore de la capture de la frise de la pré-écoute (https://github.com/dascritch/machincast/issues/224) : un
fichier généré, avec ses silences, hors de toute banque."""


def breathing_pieces(duration: float = 40.0, seed: float = 0.0) -> tuple[tuple[float, float], ...]:
	"""Une seconde de silence, une montée, un thème qui respire, une extinction, puis une seconde et demie de silence :
	des morceaux, chacun à son amplitude, sur toute la durée. graine : décale le souffle, pour que deux sonores
	générés ne se ressemblent pas."""
	pieces = [(1.0, 0.0)]
	body = duration - 3.0
	step = max(0.1, body / 400)
	for index in range(round(body / step)):
		instant = index * step
		envelope = min(1.0, instant / 3.0, (body - instant) / 6.0)
		rhythm = instant * 40.0 / body
		breath = 0.55 + 0.3 * math.sin(rhythm * 1.3 + seed) + 0.15 * math.sin(rhythm * 7.1 + 2 * seed)
		pieces.append((step, max(0.0, min(0.95, envelope * breath))))
	pieces += [(0.5, 0.004), (1.5, 0.0)]
	return tuple(pieces)


CAPTURE_SOUND = ROOT / "tests" / "fichiers-captures" / "DeepNoteTHX-soundtweet.mp3"
"""Le sonore de « Respiration », celui de la pré-écoute des captures : 21 secondes en stéréo, libre de droits, dont les
graves, les médiums et les aigus donnent à la forme d'onde ses couleurs avec le plugin spectrum_wave
(https://github.com/dascritch/machincast/issues/872)."""


def _stereo_sound(target: Path, source: Path = SOUND_FILES / "sain.flac") -> Path:
	"""Le fichier de test, en stéréo : les captures montrent la pré-écoute d'un sonore à deux canaux, comme la plupart des
	sonores d'une radio (https://github.com/dascritch/machincast/issues/872) ; le fichier de test des scénarios, lui, reste
	mono."""
	Gst.init(None)
	pipeline = Gst.parse_launch(
		f'filesrc location="{source}" ! decodebin ! audioconvert'
		" ! audio/x-raw,channels=2 ! flacenc ! filesink name=fichier"
	)
	assert isinstance(pipeline, Gst.Bin)
	file = pipeline.get_by_name("fichier")
	assert file is not None
	file.set_property("location", str(target))
	pipeline.set_state(Gst.State.PLAYING)
	bus = pipeline.get_bus()
	assert bus is not None
	message = bus.timed_pop_filtered(60 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
	pipeline.set_state(Gst.State.NULL)
	assert (message is not None) and (message.type == Gst.MessageType.EOS), f"génération de {target} impossible"
	return target


def fill(connection: Connection) -> Demonstration:
	"""La démonstration, dans la base de test vide."""
	# fichier de MachinCast : les copies de fichier de test de la démonstration précédente.
	shutil.rmtree(DEMONSTRATION, ignore_errors=True)
	sounds = {}
	DEMONSTRATION.mkdir(parents=True, exist_ok=True)
	stereo = _stereo_sound(DEMONSTRATION / "stereo.flac")
	for key, sound in SOUNDS.items():
		path = _location(key)
		path.parent.mkdir(parents=True, exist_ok=True)
		shutil.copyfile(stereo, path)
		checks = None
		if sound.state == "active":
			checks = NOW - timedelta(days=2)
		sounds[key] = _un(
			connection,
			"INSERT INTO sounds (type, location, artist, title, state, duration, music_metadata, mime_type,"
			" checked_at) VALUES ('file', %s, %s, %s, %s, %s, %s, 'audio/flac', %s) RETURNING id",
			(
				str(path),
				sound.artist,
				sound.title,
				sound.state,
				timedelta(seconds=sound.duration),
				sound.metadata,
				checks,
			),
		)
	# Le gain que le plugin de normalisation du niveau range, montré à droite de l'horaire de l'onglet Antenne
	# (https://github.com/dascritch/machincast/issues/934).
	for key, gain in GAINS.items():
		connection.execute(
			"UPDATE sounds SET properties = jsonb_build_object('applied_gain', %s::float) WHERE id = %s",
			(gain, sounds[key]),
		)
	breathing = DEMONSTRATION / BREATHING.folder / f"{BREATHING.artist} - {BREATHING.title}.flac"
	_stereo_sound(breathing, CAPTURE_SOUND)
	# Ses silences, retirés à l'antenne, et ses crossfades, tels qu'un audit complet et sa fiche les auraient posés.
	sounds["respiration"] = _un(
		connection,
		"INSERT INTO sounds (type, location, artist, title, state, duration, mime_type, checked_at, detected_start,"
		" detected_end, silence_detection, crossfade_start, crossfade_end, audited_at, audit_threshold)"
		" VALUES ('file', %s, %s, %s, 'active', %s, 'audio/flac', %s, %s, %s, true, %s, %s, %s, -40) RETURNING id",
		(
			str(breathing),
			BREATHING.artist,
			BREATHING.title,
			timedelta(seconds=BREATHING.duration),
			NOW - timedelta(days=2),
			timedelta(seconds=1.0),
			timedelta(seconds=2.0),
			timedelta(seconds=2.0),
			timedelta(seconds=4.0),
			NOW - timedelta(days=2),
		),
	)
	marks = _un(
		connection,
		"INSERT INTO feeds (name, url) VALUES (%s, %s) RETURNING id",
		FEED,
	)
	# Les comptes de l'intranet, de l'onglet API (https://github.com/dascritch/machincast/issues/537).
	for name, role, disabled in ACCOUNTS:
		connection.execute(
			"INSERT INTO api_users (name, password_hash, role, disabled_at) VALUES (%s, %s, %s,"
			" CASE WHEN %s THEN clock_timestamp() END)",
			(name, passwords.digest("demonstration-machincast"), role, disabled),
		)
	banks = {}
	for key, (name, public_name, mode, no_repeat, members, folder) in BANKS.items():
		banks[key] = _un(
			connection,
			"INSERT INTO banks (internal_name, public_name, mode, no_repeat, crossfade_end_rule, crossfade_end)"
			" VALUES (%s, %s, %s, %s, 'default', '2 s') RETURNING id",
			(name, public_name, mode, no_repeat),
		)
		for position, member in enumerate(members, start=1):
			connection.execute(
				"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)",
				(banks[key], sounds[member], position),
			)
		if folder is not None:
			connection.execute(
				"INSERT INTO bank_directories (bank_id, directory) VALUES (%s, %s)",
				(banks[key], str(DEMONSTRATION / folder)),
			)
	sequence = _un(
		connection,
		"INSERT INTO sequences (internal_name, public_name) VALUES (%s, %s) RETURNING id",
		SEQUENCE,
	)
	for position, (column, value) in enumerate(
		(
			("sound_id", sounds["pub-debut"]),
			("bank_id", banks["publicite"]),
			("bank_id", banks["publicite"]),
			("bank_id", banks["identifiant"]),
		),
		start=1,
	):
		connection.execute(
			f"INSERT INTO sequence_items (sequence_id, position, {column}) VALUES (%s, %s, %s)",
			(sequence, position, value),
		)
	events = _events(connection, sounds, banks, sequence)
	stream = _un(
		connection,
		"INSERT INTO sounds (type, feed_id, title, state, fallback_event_id)"
		" VALUES ('stream', %s, %s, 'active', %s) RETURNING id",
		(marks, FEED[0], events["secours"]),
	)
	connection.execute(
		"INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, 1, %s)",
		(events["marche"], stream),
	)
	plays = _history(connection, sounds, banks, events)
	_incidents(connection, sounds, events)
	return Demonstration(sounds, banks, events, sequence, plays)


EVENTS = {
	"jour": local("Fil de jour"),
	"nuit": local("Fil de nuit"),
	"matinale": local("Matinale"),
	"journal": local("Le Journal"),
	"secours": local("Secours studio"),
}
"""Le nom interne des événements de la démonstration."""
MORNING_SHOW = local("La Matinale de Radio Exemple")
"""Le nom public de la Matinale."""
MARKET = (local("Direct du marché"), local("En direct du marché"))
"""Les noms interne et public de l'émission spéciale du samedi."""
SEQUENCE = (local("Passage pub"), local("Les partenaires de Radio Exemple"))
"""Les noms interne et public de la séquence."""
FEED = (local("Studio mobile"), local("https://flux.radio-exemple.test/mobile"))
"""Le nom et l'adresse du feed, et le nom de son stream."""
ACCOUNTS = (
	(local("regie"), "actions", False),
	(local("matinale"), "consult", False),
	(local("stagiaire"), "consult", True),
)
"""Les comptes de l'intranet : nom, rôle, et s'il est désactivé."""
STATION = local("Radio Exemple")
SEARCHED = local("café")
"""La recherche de la démonstration : deux sonores la trouvent."""


def _events(connection: Connection, sounds: dict[str, int], banks: dict[str, int], sequence: int) -> dict[str, int]:
	day = datetime.fromisoformat("2026-10-01T00:00").astimezone()

	def create(
		name: str, public_name: str | None, priority: str, start: timedelta | None, end: timedelta | None, days: tuple
	) -> int:
		if start is None:
			starts_at = None
		else:
			starts_at = day + start
		if end is None:
			ends_at = None
		else:
			ends_at = day + end
		return _un(
			connection,
			"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, recurrence_days)"
			" VALUES (%s, %s, %s, %s, %s, %s::weekday[]) RETURNING id",
			(
				name,
				public_name,
				priority,
				starts_at,
				ends_at,
				list(days),
			),
		)

	events = {
		"jour": create(EVENTS["jour"], None, "background_programming", None, None, ()),
		"nuit": create(EVENTS["nuit"], None, "background_programming", timedelta(hours=0), timedelta(hours=6), WEEK),
		"matinale": create(
			EVENTS["matinale"],
			MORNING_SHOW,
			"show",
			timedelta(hours=7),
			timedelta(hours=9),
			OPENED_LIST,
		),
		"journal": create(
			EVENTS["journal"], None, "show", timedelta(hours=12), timedelta(hours=12, minutes=15), OPENED_LIST
		),
		"secours": create(EVENTS["secours"], None, "fallback", None, None, ()),
	}
	# La Matinale fait relâche le vendredi : une session sautée (https://github.com/dascritch/machincast/issues/273).
	connection.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, '2026-10-23')", (events["matinale"],))
	saturday = datetime.fromisoformat("2026-10-24T10:00").astimezone()
	events["marche"] = _un(
		connection,
		"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at)"
		" VALUES (%s, %s, 'special', %s, %s) RETURNING id",
		(*MARKET, saturday, saturday + timedelta(hours=2)),
	)
	lists = {
		"jour": [("banque", "identifiant"), ("banque", "lourde"), ("banque", "normale"), ("banque", "lourde")],
		"nuit": [("banque", "identifiant"), ("banque", "nuit")],
		"matinale": [
			("sonore", "matin"),
			("banque", "lourde"),
			("sequence", ""),
			("banque", "normale"),
			("banque", "rare"),
		],
		"journal": [("sonore", "identifiant"), ("banque", "normale")],
		"secours": [("banque", "normale")],
	}
	added_list = {"jour": [("banque", "rare")]}
	for key, items in lists.items():
		for position, (category, value) in enumerate(items + added_list.get(key, []), start=1):
			column, identifier = {
				"banque": ("bank_id", banks.get(value)),
				"sonore": ("sound_id", sounds.get(value)),
				"sequence": ("sequence_id", sequence),
			}[category]
			connection.execute(
				f"INSERT INTO event_items (event_id, position, {column}) VALUES (%s, %s, %s)",
				(events[key], position, identifier),
			)
	return events


def _program(instant: datetime) -> str:
	"""L'événement à l'antenne à l'instant, d'après la grille de la démonstration."""
	open_ = instant.weekday() < 5
	hour = instant.hour + instant.minute / 60
	if hour < 6:
		return "nuit"
	if (open_) and (7 <= hour < 9):
		return "matinale"
	if (open_) and (12 <= hour < 12.25):
		return "journal"
	return "jour"


ROTATIONS = {
	"jour": ["identifiant", "lourde", "normale", "lourde", "rare"],
	"nuit": ["identifiant", "nuit"],
	"matinale": ["matin", "lourde", "pub-debut", "publicite", "publicite", "identifiant", "normale", "rare"],
	"journal": ["identifiant", "normale"],
}
"""Ce que chaque événement fait passer, en boucle : une banque, ou un sonore placé directement."""


def _history(
	connection: Connection, sounds: dict[str, int], banks: dict[str, int], events: dict[str, int]
) -> list[tuple[datetime, datetime, str, str | None, str]]:
	"""Les passages, du lundi 19 octobre à maintenant, comme les aurait notés Machin player : le dernier est en
	cours."""
	turns = dict.fromkeys(BANKS, 0)
	positions = dict.fromkeys(ROTATIONS, 0)
	playable_list = {}
	for key, (*_others, bank_members, _d) in BANKS.items():
		playable = []
		for m in bank_members:
			if SOUNDS[m].state == "active":
				playable.append(m)
		playable_list[key] = playable
	plays: list[tuple[datetime, datetime, str, str | None, str]] = []
	instant = HISTORY_START
	while instant <= NOW:
		event = _program(instant)
		rotation = ROTATIONS[event]
		item = rotation[positions[event] % len(rotation)]
		positions[event] += 1
		bank: str | None = None
		sound = item
		if item in BANKS:
			bank = item
			members = playable_list[item]
			sound = members[turns[item] % len(members)]
			turns[item] += 1
		end = instant + timedelta(seconds=SOUNDS[sound].duration)
		plays.append((instant, end, sound, bank, event))
		instant = end
	lines = []
	for start, end, sound, bank, event in plays:
		play = uuid.uuid4()
		if bank is None:
			bank_identifier = None
		else:
			bank_identifier = banks[bank]
		common = (
			play,
			sounds[sound],
			bank_identifier,
			events[event],
			str(_location(sound)),
			SOUNDS[sound].artist,
			SOUNDS[sound].title,
		)
		if end <= NOW:
			lines.append((*common, start, end, end - start, True))
		else:
			lines.append((*common, start, None, None, None))
	with connection.cursor() as slider:
		slider.executemany(
			"INSERT INTO airplay (play_id, sound_id, bank_id, event_id, location, artist, title,"
			" started_at, ended_at, played_duration, without_incident)"
			" VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
			lines,
		)
	return plays


def _incidents(connection: Connection, sounds: dict[str, int], events: dict[str, int]) -> None:
	# Notés en anglais, comme les note Machin player, et traduits à l'affichage (machincast.i18n.logged).
	entries = [
		(
			"2026-10-20T14:12:05",
			"incident",
			"file not found",
			f"{_location('garonne')}: no file at this location",
			"garonne",
			"jour",
		),
		(
			"2026-10-20T16:40:12",
			"warning",
			"event ended earlier",
			f"“{EVENTS['journal']}”: nothing playable any more once the bank “{BANKS['normale'][0]}” is skipped",
			None,
			"journal",
		),
		(
			"2026-10-21T03:10:00",
			"warning",
			"dead air",
			"nothing to broadcast in the background programming",
			None,
			"nuit",
		),
		(
			"2026-10-21T07:00:00",
			"info",
			"event start",
			f"“{EVENTS['matinale']}”, show, from 07:00 to 09:00",
			None,
			"matinale",
		),
		(
			"2026-10-21T08:20:31",
			"info",
			"manual interruption",
			f"of the sound “{SOUNDS['nuit'].title}”",
			"nuit",
			"matinale",
		),
		("2026-10-21T09:00:00", "info", "event end", f"“{EVENTS['matinale']}”", None, "matinale"),
	]
	for timestamp, level, kind, message, sound, event in entries:
		if sound is None:
			sound_identifier = None
		else:
			sound_identifier = sounds[sound]
		connection.execute(
			"INSERT INTO log (logged_at, level, kind, message, sound_id, event_id) VALUES (%s, %s, %s, %s, %s, %s)",
			(
				datetime.fromisoformat(timestamp).astimezone(),
				level,
				kind,
				message,
				sound_identifier,
				events[event],
			),
		)


# ─── État de la diffusion ──────────────────────────────────


def _shows(demonstration: Demonstration, rank: int, start_key: str) -> dict[str, object]:
	start, end, sound, bank, event = demonstration.plays[rank]
	model = SOUNDS[sound]
	text = model.title
	if model.artist is not None:
		text = f"{model.artist} – {model.title}"
	if bank is None:
		bank_name = None
	else:
		bank_name = BANKS[bank][0]
	if bank is None:
		bank_identifier = None
	else:
		bank_identifier = demonstration.banks[bank]
	return {
		"sound_id": demonstration.sounds[sound],
		"type": "file",
		"artist": model.artist,
		"title": model.title,
		"location": str(_location(sound)),
		"event": EVENTS[event],
		"event_id": demonstration.events[event],
		"event_start": None,
		"event_end": None,
		"sequence": None,
		"sequence_id": None,
		"bank": bank_name,
		"bank_id": bank_identifier,
		start_key: start.isoformat(),
		"duration": float(model.duration),
		"estimated_end": end.isoformat(),
		"public_text": text,
	}


def _finished_shape(card: SoundCard) -> bool:
	return (card.shape is not None) and (card.shape.finished)


def give_relief(connection: Connection, demonstration: Demonstration) -> None:
	"""Les frises de l'onglet Antenne (https://github.com/dascritch/machincast/issues/230) : le sonore en cours et le
	prochain ont un fichier généré à leur durée, à basse fréquence pour l'écrire vite, et leurs silences et
	crossfades, tels qu'un audit complet et leur fiche les auraient posés. De même pour « Café à minuit », dont la
	fiche montre la frise (https://github.com/dascritch/machincast/issues/223)."""
	for key, seed in ((demonstration.plays[-1][2], 0.0), (demonstration.plays[-6][2], 2.0), ("cafe", 4.0)):
		generate_silences(_location(key), breathing_pieces(SOUNDS[key].duration, seed), frequency=4000, channels=2)
		connection.execute(
			"UPDATE sounds SET detected_start = '1 s', detected_end = '1.5 s', silence_detection = true,"
			" crossfade_start = '2 s', crossfade_end = '4 s', audited_at = %s, audit_threshold = -40 WHERE id = %s",
			(NOW - timedelta(days=2), demonstration.sounds[key]),
		)


def publish(socket: StateSocket, demonstration: Demonstration) -> None:
	"""L'état qu'aurait publié Machin player à MAINTENANT : le dernier passage en cours, le suivant réservé."""
	ongoing = _shows(demonstration, -1, "start")
	start = demonstration.plays[-1][0]
	position = (NOW - start).total_seconds()
	ongoing |= {"position": position, "progress": round(position / float(str(ongoing["duration"])), 3)}
	end = demonstration.plays[-1][1]
	next_ = {
		**_shows(demonstration, -6, "estimated_start"),
		"estimated_start": end.isoformat(),
		"healthy": True,
	}
	next_["estimated_end"] = (end + timedelta(seconds=float(str(next_["duration"])))).isoformat()
	# Les sonores à venir (https://github.com/dascritch/machincast/issues/228) : d'autres passages de la
	# démonstration, enchaînés après le prochain.
	upcoming = []
	following_start = datetime.fromisoformat(str(next_["estimated_end"]))
	for rank in (-2, -3, -4, -5, -7):
		sound = {**_shows(demonstration, rank, "estimated_start"), "healthy": rank != -4}
		sound["estimated_start"] = following_start.isoformat()
		following_start += timedelta(seconds=float(str(sound["duration"])))
		sound["estimated_end"] = following_start.isoformat()
		upcoming.append(sound)
	message = published(
		{
			"timestamp": NOW.isoformat(),
			"state": "playing",
			"current": ongoing,
			"next": next_,
			"upcoming": upcoming,
		}
	)
	socket.publish(message)


# ─── Captures ──────────────────────────────────────────────


def wait(condition: Callable[[], bool], delay: float = WAITING) -> None:
	"""Attend qu'un écran soit rempli ; lève TimeoutError s'il ne l'est pas à temps : une capture incomplète ne se livre
	pas (https://github.com/dascritch/machincast/issues/975)."""
	limit = time.monotonic() + delay
	while not condition():
		if time.monotonic() >= limit:
			raise TimeoutError(f"écran pas rempli en {delay:g} s")
		QApplication.processEvents()
		time.sleep(0.02)
	pause(0)


def pause(delay: float) -> None:
	"""Laisse Qt finir ce qu'il a à dessiner."""
	limit = time.monotonic() + delay
	while time.monotonic() < limit:
		QApplication.processEvents()
		time.sleep(0.02)
	for _turn in range(5):
		QApplication.processEvents()


def searched() -> None:
	"""Attend les lignes que l'interface cherche encore, hors de son fil
	(https://github.com/dascritch/machincast/issues/1005)."""
	tables: list[FoundTable] = []
	for window in QApplication.topLevelWidgets():
		tables += window.findChildren(FoundTable)
	wait(lambda: not any(table.searching() for table in tables))


def save(widget: QWidget, path: Path) -> Path:
	searched()
	pause(0.2)
	assert widget.grab().save(str(path), "PNG"), path
	log.info(f"capture : {path}")
	return path


def _tab(window: MainWindow, title: str) -> None:
	tabs = window.ui.tabs
	index_list = []
	for rank in range(tabs.count()):
		if tabs.tabText(rank) == title:
			index_list.append(rank)
	(index,) = index_list
	tabs.setCurrentIndex(index)


def _screen[T](window: MainWindow, category: type[T]) -> T:
	tabs = window.ui.tabs
	index_list = []
	for index in range(tabs.count()):
		if isinstance(screen := tabs.widget(index), category):
			index_list.append(screen)
	(found,) = index_list
	return found


def _close_tab(window: MainWindow) -> None:
	"""L'onglet capturé se ferme : la barre d'onglets ne déborde pas dans les captures suivantes."""
	window._close(window.ui.tabs.currentIndex())
	pause(0.1)


def _expand(window: MainWindow, title: str) -> None:
	opened = window.ui.tabs.currentWidget()
	assert opened is not None
	group_list = []
	for candidate in opened.findChildren(QGroupBox):
		if candidate.title() == title:
			group_list.append(candidate)
	(group,) = group_list
	expandable.display(group, expanded=True)


@dataclass(frozen=True)
class Opened:
	"""La fenêtre principale, ouverte sur la démonstration, et de quoi ouvrir les autres fenêtres."""

	window: MainWindow
	connection: Connection
	audio: Audio
	configuration: Path
	demonstration: Demonstration


def ready_application() -> QApplication:
	"""L'application, dans la langue et le style des captures."""
	desktop = os.environ.get(STYLE_VARIABLE) == "desktop"
	application = QApplication.instance()
	if application is None:
		if desktop:
			desktop_style.install()
		application = QApplication(sys.argv[:1])
		# Lancé seul, par Machin dev-screenshots, l'outil traduit lui-même ses écrans, comme tests/conftest.py pour les
		# scénarios : sans quoi leurs titres restent en anglais (https://github.com/dascritch/machincast/issues/455).
		translate(application)
	assert isinstance(application, QApplication)
	if not desktop:
		application.setStyle("Fusion")
	return application


def _configuration(path: Path, enabled: Sequence[str]) -> None:
	"""La configuration des tests, ses plugins activés ; sa « base de production » est la base de test, pour les plugins
	qui s'y connectent eux-mêmes : jamais la vraie."""
	database = configuration_test().database
	text = (ROOT / "tests" / "configuration-test.toml").read_text(encoding="utf-8")
	document = tomlkit.parse(text)
	section = document["database"]
	assert isinstance(section, tomlkit.items.Table)
	section["socket"] = str(database.socket)
	section["production"] = database.test
	section["test"] = f"{database.test}-jamais"
	document["plugins"] = {"enabled": list(enabled)}
	path.write_text(tomlkit.dumps(document), encoding="utf-8")


@contextmanager
def opened_demonstration(
	enabled: Sequence[str],
	complete: Callable[[Connection, Demonstration], None] | None = None,
	outputs: Sequence[audio_outputs.Device] = DEVICES,
	inputs: Sequence[audio_outputs.Device] = INPUTS,
) -> Iterator[Opened]:
	"""La fenêtre principale sur la démonstration, dans la base de test déjà migrée, qu'elle remplace, avec ces plugins
	activés ; « complete » y ajoute les réglages des plugins, avant l'ouverture ; outputs et inputs y sont les
	périphériques audio du poste. Tout se referme et s'efface ensuite."""
	with sample_connection() as owner:
		purge_database(owner)
		demonstration = fill(owner)
		give_relief(owner, demonstration)
	work = Path(tempfile.mkdtemp(prefix="machincast-captures-"))
	configuration = work / "machincast.toml"
	# Les colonnes d'origine, ajustées au contenu : jamais la disposition gardée par le compte qui fait les captures.
	views, columns.FILE = columns.FILE, work / "vues.ini"
	_configuration(configuration, enabled)
	loaded, plugins._active = plugins._active, plugins.Loaded()
	plugins.load(load_configuration(configuration), "Machin_interface")
	socket = StateSocket(work / "lecture.sock")
	socket.open_()
	publish(socket, demonstration)
	link = PostgresDatabaseLink(functools.partial(open_connection, *sample_database_parameters(), Role.INTERFACE))
	connection = link.connection
	if complete is not None:
		complete(connection, demonstration)
	audio = dataclasses.replace(configuration_test().audio, device="antenne", preview="casque")
	devices, audio_outputs.devices = audio_outputs.devices, lambda _output: list(outputs)
	input_devices, audio_outputs.input_devices = audio_outputs.input_devices, lambda _output: list(inputs)
	clock, sound_ports = FixedClock(NOW), gstreamer_sound_ports()
	grid = PostgresGrid(connection, plugins.active().points)
	window = MainWindow(
		main_ports(link, grid, sound_ports, clock, None),
		socket.path,
		clock,
		configuration=configuration,
		audio=audio,
		sound_ports=sound_ports,
		offered=plugins.active().offered,
	)
	try:
		yield Opened(window, connection, audio, configuration, demonstration)
	finally:
		window.close()
		connection.close()
		socket.shut_down()
		audio_outputs.devices = devices
		audio_outputs.input_devices = input_devices
		columns.FILE = views
		plugins._active = loaded
		# fichier de MachinCast : le répertoire de travail des captures, sa configuration et sa socket.
		shutil.rmtree(work, ignore_errors=True)


def produce(directory: Path) -> dict[str, Path]:
	"""Les captures de CAPTURES, dans le répertoire, sur la base de test déjà migrée, qu'elles remplacent."""
	(directory / "aide").mkdir(parents=True, exist_ok=True)
	ready_application()
	# Les formes d'onde arc-en-ciel, que la documentation et le README montrent : le plugin spectrum_wave est activé
	# pour les captures, comme chez un utilisateur qui l'a coché (https://github.com/dascritch/machincast/issues/807).
	with opened_demonstration(["spectrum_wave"]) as opened:
		return _take_all(opened, directory)


def _take_all(shown: Opened, directory: Path) -> dict[str, Path]:
	window, connection, audio, demonstration = shown.window, shown.connection, shown.audio, shown.demonstration
	configuration = shown.configuration
	screenshots: dict[str, Path] = {}

	def take(name: str, widget: QWidget) -> None:
		screenshots[name] = save(widget, directory / f"{name}.png")

	window.resize(WIDTH, HEIGHT)
	window.show()
	wait(lambda: window.home.ui.playback_state.text() == _("Broadcasting"))
	timelines = (window.home.ongoing_timeline, window.home.next_timeline)

	def drawn() -> bool:
		return all(
			(timeline.shape is not None) and (timeline.shape.finished) and (not timeline.is_drawing())
			for timeline in timelines
		)

	wait(drawn)
	take("accueil", window)
	window.broadcast_menu.aboutToShow.emit()
	window.broadcast_menu.popup(window.mapToGlobal(QPoint(200, 30)))
	wait(lambda: window.broadcast_menu.isVisible())
	take("menu-diffusion", window.broadcast_menu)
	window.broadcast_menu.hide()
	_tab(window, _("Events"))
	take("liste-evenements", window)
	window.tab_manager.open_list(_("Sounds"))
	take("liste-sonores", window)
	list__list = []
	for list_ in window.tab_manager.lists:
		if window.tab_manager.titles[list_] == _("Sounds"):
			list__list.append(list_)
	(sounds,) = list__list
	menu = sounds.columns.menu()
	menu.popup(window.mapToGlobal(QPoint(400, 110)))
	wait(lambda: menu.isVisible())
	take("menu-colonnes", menu)
	menu.hide()
	for name, category, identifier in (
		("fiche-evenement", "event", demonstration.events["matinale"]),
		("fiche-sequence", "sequence", demonstration.sequence),
		("fiche-banque", "bank", demonstration.banks["lourde"]),
		("fiche-sonore", "sound", demonstration.sounds["cafe"]),
	):
		window._open(category, identifier, "")
		if category == "sound":
			_expand(window, _("Broadcast"))
			card = window.ui.tabs.currentWidget()
			assert isinstance(card, SoundCard)
			wait(functools.partial(_finished_shape, card))
		take(name, window)
		_close_tab(window)
	# Une erreur de fiche, en haut, sur son liseré rouge (https://github.com/dascritch/machincast/issues/270).
	window._open("event", demonstration.events["matinale"], "")
	corrupt = window.ui.tabs.currentWidget()
	assert isinstance(corrupt, EventCard)
	corrupt.ui.internal_name.setText("")
	corrupt.save()
	take("fiche-erreur", window)
	corrupt.load()
	_close_tab(window)
	window._open_calendar()
	wait(lambda: _screen(window, Calendar).isVisible())
	take("calendrier", window)
	_close_tab(window)
	_simulate(window)
	take("simulation", window)
	_close_tab(window)
	window._open_search()
	_screen(window, SearchScreen).field.setText(SEARCHED)
	take("recherche", window)
	_close_tab(window)
	window._open_airplay()
	take("onglet-airplay", window)
	_close_tab(window)
	_tab(window, _("Incidents"))
	take("incidents", window)
	# Des crossfades par défaut, pour que la frise de démonstration montre ses fondus
	# (https://github.com/dascritch/machincast/issues/234).
	crossfades = Crossfades(start=timedelta(seconds=2), end=timedelta(seconds=4))
	settings = Settings(crossfades, audio.device, audio.preview, backup_directory=Path("/srv/radio/backup"))
	preferences = PreferencesWindow(
		settings, "pipewire", window, timers=True, configuration=configuration, sound_ports=window.sound_ports
	)
	preferences.show()
	take("preferences", preferences)
	# La page « Audio », et son bloc des cartes son (https://github.com/dascritch/machincast/issues/339).
	preferences.ui.pages.setCurrentWidget(preferences.ui.page_audio)
	take("preferences-audio", preferences)
	# La page « Tâches » : la tâche quotidienne (https://github.com/dascritch/machincast/issues/455), la base, les
	# sauvegardes.
	preferences.ui.pages.setCurrentWidget(preferences.ui.tasks_page)
	take("preferences-taches", preferences)
	preferences.close()
	preview = PreviewWindow(
		PostgresPreview(connection),
		PostgresFineSettings(connection),
		audio,
		configuration,
		sound_ports=gstreamer_sound_ports(),
	)
	preview.listen_on_air(f"{SOUNDS['nuit'].artist} – {SOUNDS['nuit'].title}")
	preview.show()
	take("preecoute", preview)
	preview.preview(demonstration.sounds["respiration"])
	wait(lambda: (preview.shape is not None) and (preview.shape.finished) and (not preview.timeline.is_drawing()))
	preview.player.read()
	preview.player.put_to(14.2)
	preview.player.pause()
	wait(lambda: preview.timeline.head is not None)
	take("preecoute-fichier", preview)
	# Les paramètres fins de lecture, dépliés (https://github.com/dascritch/machincast/issues/823).
	preview.fine.header.setChecked(True)
	take("preecoute-reglages", preview)
	preview.close()
	for kind, name in HELP_SCREENSHOTS.items():
		show_kind(window, connection, kind)
		screenshots[name] = annotate(window, kind, directory / f"{name}.png")
		if (kind.startswith("card:")) or (kind in CLOSED):
			_close_tab(window)
	return screenshots


CLOSED = ("simulation", "transitions", "airplay", "api", "search")
"""Les onglets qu'une image annotée ouvre, puis referme : les fiches aussi."""
LISTS = {"list:sound": _("Sounds"), "list:bank": _("Banks"), "list:sequence": _("Sequences"), "list:event": _("Events")}


def show_kind(window: MainWindow, connection: Connection, kind: str) -> None:
	"""L'onglet d'un genre, tel que le montre sa page d'aide : une fiche de la démonstration, ou une liste."""
	cards = {
		"card:sound": ("SELECT id FROM sounds WHERE title = %s", (SOUNDS["cafe"].title,)),
		"card:bank": ("SELECT id FROM banks WHERE internal_name = %s", (BANKS["lourde"][0],)),
		"card:sequence": ("SELECT min(id) FROM sequences", ()),
		"card:event": ("SELECT id FROM events WHERE internal_name = %s", (EVENTS["matinale"],)),
		"card:feed": ("SELECT min(id) FROM feeds", ()),
	}
	if kind in cards:
		query, parameters = cards[kind]
		row = connection.execute(query, parameters).fetchone()  # type: ignore[arg-type]
		assert row is not None, kind
		window._open(kind.removeprefix("card:"), int(row[0]), "")
		return
	if kind in LISTS:
		window.tab_manager.open_list(LISTS[kind])
		return
	if kind == "list:feed":
		window.tab_manager.open_list(_("Feeds"))
		return
	openings = {
		"calendar": window._open_calendar,
		"airplay": window._open_airplay,
		"api": window._open_api,
		"simulation": lambda: _simulate(window),
		"transitions": lambda: _try_transition(window, connection),
	}
	if kind in openings:
		openings[kind]()
		return
	if kind == "search":
		window._open_search()
		_screen(window, SearchScreen).field.setText(SEARCHED)
		return
	fixed = {"on_air": window.home, "incidents": window.incidents}
	window.ui.tabs.setCurrentWidget(fixed[kind])


def _mark(widget: QWidget, window: QWidget) -> QRect:
	"""Le disque d'un numéro, dans la fenêtre, là où il ne couvre pas de texte : après le titre d'un bloc ; à gauche
	d'une case à cocher ou d'un texte, si la place y est ; sinon sur le coin de l'élément."""
	corner = widget.mapTo(window, QPoint(0, 0))
	centre = corner
	if isinstance(widget, QGroupBox):
		width = sections.title_width(widget) + widget.fontMetrics().horizontalAdvance(sections.shown_end(widget))
		centre = corner + QPoint(
			sections.title_left(widget) + width + 4 + MARK_RADIUS, sections.title_height(widget) // 2
		)
	if (isinstance(widget, (QCheckBox, QLabel))) and (corner.x() > 2 * MARK_RADIUS):
		centre = corner + QPoint(-MARK_RADIUS - 2, min(widget.height() // 2, MARK_RADIUS))
	left = max(centre.x() - MARK_RADIUS, 0)
	return QRect(left, centre.y() - MARK_RADIUS, 2 * MARK_RADIUS, 2 * MARK_RADIUS)


def annotate(window: MainWindow, kind: str, path: Path) -> Path:
	"""La fenêtre, et, sur chaque élément visible que décrit la page d'aide du genre, son numéro dans la page."""
	searched()
	pause(0.3)
	screen = window.ui.tabs.currentWidget()
	assert screen is not None
	picture = window.grab()
	font = QFont(window.font())
	font.setBold(True)
	font.setPixelSize(13)
	with QPainter(picture) as painter:
		painter.setRenderHint(QPainter.RenderHint.Antialiasing)
		painter.setFont(font)
		for entry in tab_help.read(kind):
			widget = tab_help.widget_of(screen, entry.widget)
			if (widget is not None) and (widget.isVisible()) and (not widget.visibleRegion().isEmpty()):
				disc = _mark(widget, window)
				painter.setPen(QColor("white"))
				painter.setBrush(QColor(MARK_COLOUR))
				painter.drawEllipse(disc)
				painter.drawText(disc, Qt.AlignmentFlag.AlignCenter, str(entry.number))
	assert picture.save(str(path), "PNG"), path
	log.info(f"capture annotée : {path}")
	return path


def _simulate(window: MainWindow) -> None:
	"""La simulation de la fin de la matinée, faite ici sur la base de test, comme l'aurait faite Machin player."""
	window._open_simulation()
	screen = _screen(window, SimulationScreen)
	start, end = NOW.replace(minute=0, second=0), NOW.replace(hour=12, minute=30, second=0)
	screen.start.setDateTime(screen.start.dateTime().fromSecsSinceEpoch(int(start.timestamp())))
	screen.end.setDateTime(screen.end.dateTime().fromSecsSinceEpoch(int(end.timestamp())))
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as playback:
		result = simulate(
			playback,
			screen.temporary,
			start,
			end,
			seed=1,
			name="simulation",
			metadata=Metadata(hide=False, public_text=STATION),
			points=None,
		)
	anomalies = []
	for level, _kind, message in result.log:
		if level != "info":
			anomalies.append(message)
	plays = screen._read(screen.temporary / "simulation.csv")
	screen.anomalies.addItems(anomalies)
	screen.anomalies.setVisible(bool(anomalies))
	screen.count.setText(report(plays, len(anomalies)))
	screen.period = (start, end)
	screen.export.setEnabled(True)


def _try_transition(window: MainWindow, connection: Connection) -> None:
	"""« Respiration », puis « Café à minuit », dont les fichiers ont des silences, et les fiches des crossfades."""
	window._open_transitions()
	screen = _screen(window, TransitionScreen)
	for track, sound in ((screen.outgoing, BREATHING), (screen.incoming, SOUNDS["cafe"])):
		row = connection.execute("SELECT id FROM sounds WHERE title = %s", (sound.title,)).fetchone()
		assert row is not None, sound
		screen._take(track, int(row[0]))
	wait(screen.listen.isEnabled)


def every_language(arguments: list[str]) -> int:
	"""Les captures dans chaque langue du guide, chacune par son propre processus : doc/<langue>/captures, ou le
	sous-répertoire <langue> du répertoire donné ; puis celles des plugins (tests.plugin_screenshots), dans leur
	répertoire illustrations/, ou sous le sous-répertoire plugins/ du répertoire donné."""
	for language in GUIDE_LANGUAGES:
		directory, plugins_directory = guide_screenshots(language), ROOT / "plugins"
		if arguments:
			directory, plugins_directory = Path(arguments[0]) / language, Path(arguments[0]) / "plugins"
		for module, target in (("tests.screenshots", directory), ("tests.plugin_screenshots", plugins_directory)):
			log.info(f"captures en {language} : {target}")
			completed = subprocess.run(
				[sys.executable, "-m", module, str(target)],
				cwd=ROOT,
				env={**os.environ, LANGUAGE_VARIABLE: language},
				check=False,
			)
			if completed.returncode != 0:
				return completed.returncode
	return 0


def prepare_database() -> bool:
	"""La base de test, remise à neuf ; False, avec la raison dans le log, si elle est injoignable."""
	try:
		with sample_connection() as owner:
			reset_database(owner)
	except pytest.skip.Exception as reason:
		log.error(f"captures impossibles : {reason}")
		return False
	return True


def main(arguments: list[str]) -> int:
	logging.basicConfig(level=logging.INFO, format="{message}", style="{")
	if LANGUAGE_VARIABLE not in os.environ:
		return every_language(arguments)
	directory = guide_screenshots(LANGUAGE)
	if arguments:
		directory = Path(arguments[0])
	if not prepare_database():
		return 1
	produce(directory)
	return 0


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))

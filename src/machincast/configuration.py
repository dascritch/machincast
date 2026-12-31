"""Lecture et validation du fichier de configuration TOML de MachinCast.

Le modèle documenté clé par clé est `machincast.exemple.toml`, à la racine du dépôt.
"""

import ipaddress
import logging
import os
import re
import tomllib
from dataclasses import dataclass, field
from datetime import time, timedelta
from pathlib import Path
from typing import Any, Literal, cast

from machincast import blank_cards, i18n, service
from machincast.blank_cards import BlankCards
from machincast.database import SHORT_TEXT_LENGTH
from machincast.i18n import _
from machincast.protection import is_sound_file
from machincast.shared import week
from machincast.shared.fades import (
	DEFAULT_ENTRY,
	DEFAULT_OUTPUT,
	DEFAULT_RECEDE,
	POSITIONS,
	RECEDE_LABELS,
	Position,
	Recede,
)

log = logging.getLogger(__name__)

FILE_NAME = "machincast.toml"

PROJECT_DIRECTORY = Path(__file__).resolve().parents[2]
"""Répertoire de MachinCast : dépôt local ou release décompressée, où se trouve machincast.toml.

Déduit de l'emplacement de ce module (src/machincast/), installé en mode éditable par install.sh : le même
répertoire que celui du wrapper Machin, qui appelle les binaires de son .venv
(https://github.com/dascritch/machincast/issues/76).
"""


def default_file() -> Path:
	"""Fichier lu quand aucun n'est passé avec --config, quel que soit le répertoire courant."""
	return PROJECT_DIRECTORY / FILE_NAME


AudioOutput = Literal["alsa", "pulseaudio", "pipewire", "dummy"]
AUDIO_OUTPUTS: tuple[AudioOutput, ...] = ("alsa", "pulseaudio", "pipewire", "dummy")
"""« factice » ne joue aucun son : pour les tests et les essais."""


class InvalidConfiguration(Exception):
	"""Le fichier de configuration est absent, mal formé ou incomplet."""


RETENTION = 60
"""Durée de péremption par défaut, en jours (https://github.com/dascritch/machincast/issues/268)."""


@dataclass(frozen=True)
class Database:
	socket: Path
	"""Répertoire de la socket Unix de PostgreSQL."""
	production: str
	test: str
	retention: int = RETENTION
	"""Jours au-delà desquels Machin purge efface de la base l'airplay, le log et les éléments supprimés
	(https://github.com/dascritch/machincast/issues/268)."""


DUMMY = "dummy"
"""L'entrée « sortie factice », que prennent audio.device et audio.preview
(https://github.com/dascritch/machincast/issues/339) : l'antenne ne joue aucun son, la pré-écoute est désactivée."""
VIRTUAL_CARD = "machincast_antenne_factice"
"""Le nœud de PipeWire de la carte virtuelle où Machin player joue l'antenne factice d'une sortie PipeWire ou
PulseAudio (https://github.com/dascritch/machincast/issues/400, machincast.player.virtual_card)."""
VIRTUAL_CARD_DESCRIPTION = "MachinCast antenne factice"
"""Le nom de la carte virtuelle dans les réglages du son du poste, comme « MachinCast lecteur »."""
VIRTUAL_OUTPUTS: tuple[AudioOutput, ...] = ("pipewire", "pulseaudio")
"""Les sorties dont l'antenne factice joue sur la carte virtuelle."""


CAPTURE_BUFFERS = 16
"""Les tampons que PipeWire réserve à une capture (https://github.com/dascritch/machincast/issues/1248). Le greffon de
PipeWire 1.6 n'en demande qu'un, et en reçoit deux : pendant que la sortie attend l'heure de jouer, PipeWire n'a plus où
écrire, et jette le son. Une entrée se joue alors hachée : un quart du son perdu à 1024 échantillons par cycle, la moitié
à 256, les deux tiers à 128."""
CAPTURE_BUFFERS_BOUNDS = (2, 32)
"""Ce que PipeWire 1.6 accepte : à 33, la capture ne donne plus rien, et bloque le programme
(https://github.com/dascritch/machincast/issues/1255)."""


@dataclass(frozen=True)
class AudioInput:
	"""Une entrée de carte son que MachinCast peut passer à l'antenne (https://github.com/dascritch/machincast/issues/622) :
	son périphérique, une source de la sortie audio (nœud PipeWire, source PulseAudio ou périphérique ALSA), et son
	nom, celui de son feed."""

	device: str
	name: str


@dataclass(frozen=True)
class Audio:
	output: AudioOutput
	device: str | None
	"""Périphérique d'antenne ; None tant qu'il n'est pas renseigné ; FACTICE pour l'entrée « sortie factice »."""
	preview: str
	"""Périphérique de pré-écoute ; FACTICE pour l'entrée « sortie factice », qui désactive la pré-écoute."""
	inputs: tuple[AudioInput, ...] = ()
	"""Les entrées audio, [[audio.inputs]], dans l'ordre du fichier."""
	capture_buffers: int = CAPTURE_BUFFERS
	"""Les tampons réservés à chaque capture, sous PipeWire : une entrée audio, ou le port de monitoring de l'antenne."""

	def on_air(self) -> tuple[AudioOutput, str | None]:
		"""La sortie et le périphérique où joue l'antenne : la sortie factice, sans périphérique, sur l'entrée « sortie
		factice »."""
		if self.device == DUMMY:
			return "dummy", None
		return self.output, self.device

	def virtual_on_air(self) -> bool:
		"""L'antenne factice d'une sortie PipeWire ou PulseAudio : Machin player la joue sur la carte virtuelle
		(https://github.com/dascritch/machincast/issues/400)."""
		return (self.device == DUMMY) and (self.output in VIRTUAL_OUTPUTS)

	def monitored_on_air(self) -> tuple[AudioOutput, str | None]:
		"""La sortie et le périphérique dont l'interface écoute l'antenne : la carte virtuelle pour l'antenne factice
		d'une sortie PipeWire ou PulseAudio, sinon ceux où elle joue."""
		if self.virtual_on_air():
			return self.output, VIRTUAL_CARD
		return self.on_air()

	def dummy_on_air(self) -> bool:
		"""L'antenne ne joue aucun son : sortie factice, ou entrée « sortie factice »."""
		return self.on_air()[0] == "dummy"

	def to_fill_in_on_air(self) -> bool:
		"""Sur une vraie sortie, sans périphérique d'antenne, Machin player refuse de diffuser."""
		return (not self.dummy_on_air()) and (self.device is None)

	def disabled_preview(self) -> bool:
		"""Pré-écoute sur l'entrée « sortie factice » : ses boutons et ses menus sont grisés dans l'interface."""
		return self.preview == DUMMY


@dataclass(frozen=True)
class Outputs:
	csv: Path
	pls: Path
	html: Path


@dataclass(frozen=True)
class Metadata:
	hide: bool
	"""Masquage par défaut de l'artiste et du titre sur les sorties publiques."""
	public_text: str
	"""Texte public affiché à la place de l'artiste et du titre masqués, quand l'événement n'a pas de nom public."""


@dataclass(frozen=True)
class Player:
	state_socket: Path
	"""Socket Unix d'état du binaire lecture, lue par l'interface (https://github.com/dascritch/machincast/issues/20)."""
	intranet_socket: Path
	"""La socket au même protocole que Machin player réserve au serveur intranet, qui y nomme le compte de l'API de
	chaque demande (https://github.com/dascritch/machincast/issues/549)."""


STATE_SOCKET = "lecture.sock"
INTRANET_SOCKET = "intranet.sock"


def default_intranet_socket(state_socket: Path | None) -> Path:
	"""À côté de la socket d'état donnée par la configuration ; sinon dans le répertoire que le service réserve au
	serveur intranet, quand il est installé ; sinon à côté de la socket d'état par défaut, privée au compte."""
	if state_socket is not None:
		return state_socket.with_name(INTRANET_SOCKET)
	if service.intranet_runtime().is_dir():
		return service.intranet_runtime() / INTRANET_SOCKET
	return default_state_socket().with_name(INTRANET_SOCKET)


def default_state_socket() -> Path:
	"""Dans le répertoire d'exécution du service de diffusion, quand il est installé et que ce compte y écrit : le
	service et le compte de MachinCast, de son groupe, s'y retrouvent (https://github.com/dascritch/machincast/issues/381).
	Sinon, dans celui du compte ($XDG_RUNTIME_DIR, sinon /run/user/<uid>) : privé. Tous deux sont effacés au redémarrage
	du poste."""
	if service.shared_runtime():
		return service.runtime() / STATE_SOCKET
	directory = (os.environ.get("XDG_RUNTIME_DIR")) or (f"/run/user/{os.getuid()}")
	return Path(directory) / "machincast" / STATE_SOCKET


Granularity = Literal["second", "tenth"]
GRANULARITIES: tuple[Granularity, ...] = ("second", "tenth")
CROSSFADES_MAXIMUM = timedelta(seconds=10)
"""Le plus long fondu, et le maximum par défaut de crossfades.maximum : aucun ne dure plus en radio, et l'audit complet ne
mesure les pics que sur les dix secondes du début et de la fin (https://github.com/dascritch/machincast/issues/1019)."""
PEAK_LIMIT = -10.0
"""Crête, en dBFS, au-delà de laquelle un sonore n'a pas de crossfade dans la zone où il fond
(https://github.com/dascritch/machincast/issues/823)."""
MINIMUM_PEAK_LIMIT = -100.0
"""Le crossfade le plus long que l'interface propose, sans réglage : 10 s
(https://github.com/dascritch/machincast/issues/223)."""


@dataclass(frozen=True)
class Crossfades:
	"""Réglages des crossfades (https://github.com/dascritch/machincast/issues/145), section [crossfades]."""

	start: timedelta | None = None
	"""Crossfade de début d'un sonore sans crossfade paramétré, que sa banque ne règle pas ; None : 0 seconde."""
	end: timedelta | None = None
	"""Crossfade de fin, de même."""
	maximum: timedelta = CROSSFADES_MAXIMUM
	"""Durée la plus longue que l'interface propose pour un crossfade, CROSSFADES_MAXIMUM au plus."""
	granularity: Granularity = "tenth"
	"""Pas des crossfades dans l'interface : à la seconde ou au dixième de seconde."""
	entry: Position = DEFAULT_ENTRY
	"""Où le fade-in se place par rapport au début détecté d'un sonore joué sans ses silences
	(https://github.com/dascritch/machincast/issues/234)."""
	output: Position = DEFAULT_OUTPUT
	"""Où le fade-out se place par rapport à sa fin détectée, de même."""
	peak_limit: float = PEAK_LIMIT
	"""Crête, en dBFS, au-delà de laquelle un sonore n'a pas de crossfade dans la zone où il fond, que ni sa fiche ni sa
	banque ne règlent (https://github.com/dascritch/machincast/issues/823)."""
	recede: Recede = DEFAULT_RECEDE
	"""Quand un fondu recule dans le son, faute de silence où se jouer
	(https://github.com/dascritch/machincast/issues/1287)."""


SILENCE_THRESHOLD = -40.0
"""Seuil de silence par défaut, en dB crête : 0 dB est la pleine échelle (https://github.com/dascritch/machincast/issues/146)."""
MINIMUM_SILENCE_THRESHOLD = -100.0
"""Seuil de silence le plus bas accepté, compris ; le plus haut est 0 dB, exclu."""


@dataclass(frozen=True)
class Silences:
	"""Détection de silence (https://github.com/dascritch/machincast/issues/146), section [silences]."""

	threshold: float = SILENCE_THRESHOLD
	"""Niveau crête, en dB, sous lequel le début et la fin d'un sonore sont un silence : l'audit complet mesure les
	silences à ce seuil."""


DEAD_AIR_DURATION = timedelta(seconds=10)
"""Durée d'un blanc dans un sonore, par défaut (https://github.com/dascritch/machincast/issues/122)."""
DEAD_AIR_DURATIONS = (timedelta(seconds=1), timedelta(seconds=300))
"""Durées d'un blanc acceptées, bornes comprises."""
DEAD_AIR_THRESHOLD = -90.0
"""Niveau crête d'un blanc dans un sonore, par défaut, en dB."""


@dataclass(frozen=True)
class DeadAirSettings:
	"""Blanc dans un sonore, à l'antenne (https://github.com/dascritch/machincast/issues/122), section [dead_air].
	À ne pas confondre avec un silence, qui borne un fichier (Silences, https://github.com/dascritch/machincast/issues/291)."""

	duration: timedelta = DEAD_AIR_DURATION
	"""Le sonore qui joue reste au moins cette durée sous le seuil : c'est un blanc."""
	threshold: float = DEAD_AIR_THRESHOLD
	"""Niveau crête, en dB, sous lequel le sonore ne donne plus de son."""
	fallback: bool = False
	"""Un blanc fait passer au sonore suivant, ou au secours d'un stream ; sinon, il est seulement noté."""


TABLE_ROWS = 1000
"""Les lignes qu'un tableau de fiche charge d'un coup, par défaut ; la suite se charge en descendant (https://github.com/dascritch/machincast/issues/383)."""
MINIMUM_TABLE_ROWS = 100
WAVEFORM_CACHE = 200
"""Mo que le cache disque des formes d'onde peut prendre au plus, par défaut ; 0 : pas de cache
(https://github.com/dascritch/machincast/issues/945)."""
NEXT_COUNTDOWN = 10
"""Secondes avant le début du prochain sonore où l'onglet Antenne en montre le décompte, par défaut
(https://github.com/dascritch/machincast/issues/793)."""
MAXIMUM_NEXT_COUNTDOWN = 60
ALWAYS = "always"
"""interface.next_countdown : le décompte du prochain sonore, toujours montré."""


@dataclass(frozen=True)
class Interface:
	"""Réglages de l'interface graphique (https://github.com/dascritch/machincast/issues/191), section [interface]."""

	clipping: bool = True
	"""Le voyant « Saturation » de la colonne Antenne, dans l'onglet du même nom est affiché."""
	icon: Path | None = None
	"""L'image choisie pour icône de l'application, ses fenêtres et ses raccourcis ; None : celle de MachinCast
	(https://github.com/dascritch/machincast/issues/111)."""
	table_rows: int = TABLE_ROWS
	"""Les lignes qu'un tableau de fiche charge d'un coup (https://github.com/dascritch/machincast/issues/383)."""
	notes: Path | None = None
	"""Le document « Votre installation » ; None : celui du Bureau du compte (machincast.notes,
	https://github.com/dascritch/machincast/issues/451)."""
	team_link: str | None = None
	"""L'adresse web de l'équipe, qu'ouvre Aide → « Lien de l'équipe… » ; None : aucune."""
	next_countdown: int | None = NEXT_COUNTDOWN
	"""Secondes avant le début du prochain sonore où l'onglet Antenne en montre le décompte, de 0 à 60 ; None : toujours
	(https://github.com/dascritch/machincast/issues/793)."""
	waveform_cache: int = WAVEFORM_CACHE
	"""Mo que le cache disque des formes d'onde prend au plus ; 0 : pas de cache
	(https://github.com/dascritch/machincast/issues/945)."""
	single_instance: bool = True
	"""Un second lancement sur le même écran ramène l'interface déjà ouverte, au lieu d'en ouvrir une autre
	(https://github.com/dascritch/machincast/issues/1111)."""


DAY_STARTS = week.DAY_STARTS


@dataclass(frozen=True)
class Grid:
	"""La grille, section [grid] : le premier jour de la semaine, celui de la locale du poste (« system »), le lundi
	(« monday ») ou le dimanche (« sunday ») (machincast.shared.week, https://github.com/dascritch/machincast/issues/762),
	et l'heure où commence un jour du calendrier affiché, dans l'interface et l'intranet
	(https://github.com/dascritch/machincast/issues/756, https://github.com/dascritch/machincast/issues/787)."""

	first_day: str = week.SYSTEM
	day_start: int = 0
	"""0, 2, 4 ou 6 (DAY_STARTS) : un jour du calendrier va de cette heure à la même heure le lendemain. Un réglage
	d'affichage seulement : la grille et la diffusion n'en dépendent pas."""


SYSTEM_LANGUAGE = "system"
"""La langue d'un service qui suit celle de sa session (https://github.com/dascritch/machincast/issues/855)."""
SERVICE_LANGUAGES = (SYSTEM_LANGUAGE, *i18n.LANGUAGES)
"""Les valeurs de service.language : celle de la session, puis chaque langue de MachinCast."""


@dataclass(frozen=True)
class Service:
	"""Les services, section [service] : la langue de Machin player et de Machin webserver, pour leurs messages, les
	pages de l'intranet et les textes des plugins qu'ils envoient (https://github.com/dascritch/machincast/issues/855).
	La session de leurs comptes peut avoir été installée dans une autre langue que celle de la radio."""

	language: str = SYSTEM_LANGUAGE


DAILY = time(10, 0)
"""L'heure des tâches quotidiennes par défaut : à 10 heures, il y a statistiquement quelqu'un au studio pour voir un
souci (https://github.com/dascritch/machincast/issues/455)."""


@dataclass(frozen=True)
class Schedule:
	"""Les tâches qu'installe install.sh --service, section [schedule]
	(https://github.com/dascritch/machincast/issues/455)."""

	daily: time = DAILY
	"""L'heure de la tâche quotidienne : Machin purge, puis Machin indexer --full-audit (machincast.schedule)."""


@dataclass(frozen=True)
class Backup:
	"""Les sauvegardes de la base, section [backup] (https://github.com/dascritch/machincast/issues/347)."""

	directory: Path = field(default_factory=Path.home)
	"""Le répertoire où Machin backup-db et Machin maintenance-db écrivent leur sauvegarde : le répertoire personnel du
	compte, par défaut."""


INTRANET_PORT = 8443
INTRANET_PORTS = (1024, 65535)
"""Un port que le compte du service ouvre sans droit particulier."""
VALIDATION = 30
VALIDATIONS = (1, 1440)
SESSION = 12
SESSIONS = (1, 720)
"""Heures de validité d'une session validée, d'une heure à trente jours
(https://github.com/dascritch/machincast/issues/539)."""
"""Minutes laissées pour valider au pupitre une connexion à l'intranet, d'une minute à un jour."""


FirstLogin = Literal["none", "desk", "desk_code"]
"""La sécurité de la première connexion à l'intranet (https://github.com/dascritch/machincast/issues/600) : aucune
validation, impossible en production ; validée au pupitre ; validée au pupitre, puis par le code qu'il donne."""
FIRST_LOGINS: tuple[FirstLogin, ...] = ("none", "desk", "desk_code")
SecondFactor = Literal["none", "totp", "desk"]
"""Le second facteur de chaque connexion à l'intranet (https://github.com/dascritch/machincast/issues/601) : aucun ;
le code de l'application d'authentification du compte ; la validation au pupitre."""
SECOND_FACTORS: tuple[SecondFactor, ...] = ("none", "totp", "desk")


@dataclass(frozen=True)
class Intranet:
	"""Le serveur intranet et son API, section [intranet] (https://github.com/dascritch/machincast/issues/538) : éteint
	par défaut, il n'écoute qu'en HTTPS."""

	enabled: bool = False
	address: str = "0.0.0.0"
	"""L'adresse d'écoute : 0.0.0.0, toutes les adresses IPv4 du poste."""
	port: int = INTRANET_PORT
	validation: int = VALIDATION
	"""Minutes pour valider au pupitre une connexion (https://github.com/dascritch/machincast/issues/539)."""
	session: int = SESSION
	"""Heures de validité d'une session validée."""
	certificate: Path | None = None
	"""Le certificat TLS, au format PEM ; sans lui, le lancement de nginx en génère un auto-signé
	(machincast.webserver.certificate)."""
	key: Path | None = None
	"""La clé privée du certificat donné, au format PEM."""
	first_login: FirstLogin = "desk_code"
	"""Comment la première connexion d'un navigateur, par nom et mot de passe, devient une session valide
	(https://github.com/dascritch/machincast/issues/600)."""
	second_factor: SecondFactor = "none"
	"""Le second facteur de chaque connexion, même d'un navigateur connu
	(https://github.com/dascritch/machincast/issues/601)."""
	system_nginx: bool = False
	"""Avec le service, le nginx du poste répond au réseau, au lieu de celui de MachinCast
	(https://github.com/dascritch/machincast/issues/1183)."""


@dataclass(frozen=True)
class Plugins:
	"""Les plugins, section [plugins] (https://github.com/dascritch/machincast/issues/585) : ceux qui sont activés, le
	répertoire où les chercher (machincast.plugins.DIRECTORY sans lui), et les réglages de chacun, ses sections
	[plugins.<nom>], que lit le plugin."""

	enabled: tuple[str, ...] = ()
	directory: Path | None = None
	settings: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class ImportedParameter:
	"""Une section [parameters.<portée>.<nom>] de machincast.toml : les réglages en clair, et ceux de sa sous-section
	secret, que l'installation importe en base, chiffrés, avant de les retirer du fichier
	(https://github.com/dascritch/machincast/issues/123, machincast.parameters)."""

	scope: str
	name: str
	public: dict[str, Any]
	secret: dict[str, Any]


SECRET_KEY_LENGTH = 32
"""La longueur minimale de parameters.key, la clé des secrets en base."""


@dataclass(frozen=True)
class Parameters:
	"""La section [parameters] (https://github.com/dascritch/machincast/issues/123) : la clé qui chiffre les secrets de
	la table parameters, et les paramètres à y importer."""

	key: str | None = field(default=None, repr=False)
	imported: tuple[ImportedParameter, ...] = ()


PLUGIN_NAME = re.compile(r"^[_\-a-zA-Z0-9]+$")
"""Le nom d'un plugin, celui de son répertoire (machincast.plugins.manifest.NAME)."""


ICON_EXTENSIONS = frozenset({".svg", ".png", ".jpg", ".jpeg"})
"""Les images acceptées pour icône, quelle que soit la casse de l'extension."""


@dataclass(frozen=True)
class Configuration:
	path: Path
	database: Database
	audio: Audio
	outputs: Outputs
	metadata: Metadata
	player: Player
	crossfades: Crossfades = field(default_factory=Crossfades)
	silences: Silences = field(default_factory=Silences)
	dead_air: DeadAirSettings = field(default_factory=DeadAirSettings)
	interface: Interface = field(default_factory=Interface)
	schedule: Schedule = field(default_factory=Schedule)
	grid: Grid = field(default_factory=Grid)
	"""La grille, section [grid] : le premier jour de la semaine (https://github.com/dascritch/machincast/issues/762)."""
	service: Service = field(default_factory=Service)
	"""Les services, section [service] : leur langue (https://github.com/dascritch/machincast/issues/855)."""
	backup: Backup = field(default_factory=Backup)
	intranet: Intranet = field(default_factory=Intranet)
	plugins: Plugins = field(default_factory=Plugins)
	blank_cards: BlankCards = field(default_factory=BlankCards)
	"""Les fiches vierges, section [blank_cards] (https://github.com/dascritch/machincast/issues/667)."""
	parameters: Parameters = field(default_factory=Parameters)
	"""La clé des secrets en base, et les paramètres à importer (https://github.com/dascritch/machincast/issues/123)."""


# Clés connues, par section, en anglais (https://github.com/dascritch/machincast/issues/357). Toute autre clé est
# refusée, pour détecter les fautes de frappe.
KEYS: dict[str, frozenset[str]] = {
	"database": frozenset({"socket", "production", "test", "retention"}),
	"audio": frozenset({"output", "device", "preview", "inputs", "capture_buffers"}),
	"outputs": frozenset({"csv", "pls", "html"}),
	"metadata": frozenset({"hide", "public_text"}),
	"player": frozenset({"state_socket", "intranet_socket"}),
	"crossfades": frozenset(
		{"granularity", "maximum", "start", "end", "fade_in_position", "fade_out_position", "peak_limit", "recede"}
	),
	"silences": frozenset({"threshold"}),
	"dead_air": frozenset({"duration", "threshold", "fallback"}),
	"interface": frozenset(
		{
			"clipping",
			"suggestions",
			"icon",
			"table_rows",
			"notes",
			"team_link",
			"next_countdown",
			"waveform_cache",
			"single_instance",
		}
	),
	"schedule": frozenset({"daily"}),
	"grid": frozenset({"first_day", "day_start"}),
	"service": frozenset({"language"}),
	"backup": frozenset({"directory"}),
	"intranet": frozenset(
		{
			"enabled",
			"address",
			"port",
			"validation",
			"session",
			"certificate",
			"key",
			"first_login",
			"second_factor",
			"system_nginx",
		}
	),
	"plugins": frozenset({"enabled", "directory"}),
	"blank_cards": blank_cards.KEYS,
	"parameters": frozenset({"key"}),
}
"""Dans [plugins], une section [plugins.<nom>] est aussi permise : les réglages d'un plugin ; dans [parameters], une
section [parameters.<portée>.<nom>], un paramètre à importer en base."""


INPUT_KEYS = ("device", "name")
"""Les clés d'une entrée de audio.inputs (https://github.com/dascritch/machincast/issues/622)."""


OLD_SECTIONS = {
	"base": "database",
	"sorties": "outputs",
	"metadonnees": "metadata",
	"lecture": "player",
	"blanc_antenne": "dead_air",
	"blancs": "silences",
}
"""Les anciens noms français des sections, refusés en nommant leur nom anglais : pas de compatibilité, les
installations se refont de zéro (https://github.com/dascritch/machincast/issues/357)."""


class _Player:
	"""Lit les valeurs d'un document TOML en produisant des messages d'erreur explicites."""

	def __init__(self, path: Path, document: dict[str, Any]) -> None:
		self.path = path
		self.document = document

	def error(self, message: str) -> InvalidConfiguration:
		return InvalidConfiguration(_("{path}: {message}").format(path=self.path, message=message))

	def check_keys(self) -> None:
		for section, content in self.document.items():
			if section in OLD_SECTIONS:
				raise self.error(
					_(
						"unknown section [{section}]: its name is now [{old_sections}], and its keys are in "
						"English, as in machincast.exemple.toml "
						"(https://github.com/dascritch/machincast/issues/357)"
					).format(section=section, old_sections=OLD_SECTIONS[section])
				)
			if section not in KEYS:
				raise self.error(_("unknown section [{section}]").format(section=section))
			if not isinstance(content, dict):
				raise self.error(_("[{section}] must be a section").format(section=section))
			for key in content:
				plugin = (section in ("plugins", "parameters")) and (isinstance(content[key], dict))
				if (key not in KEYS[section]) and (not plugin):
					raise self.error(_("unknown key {section}.{key}").format(section=section, key=key))

	def _value(self, section: str, key: str, *, mandatory: bool) -> object:
		content = self.document.get(section, {})
		if key not in content:
			if mandatory:
				raise self.error(_("missing key {section}.{key}").format(section=section, key=key))
			return None
		return cast(object, content[key])

	def text(self, section: str, key: str) -> str:
		value = self._value(section, key, mandatory=True)
		if not isinstance(value, str):
			raise self.error(
				_("key {section}.{key}: text expected, {describe} found").format(
					section=section, key=key, describe=_describe(value)
				)
			)
		if not value.strip():
			raise self.error(_("key {section}.{key}: the value cannot be empty").format(section=section, key=key))
		return value

	def short_text(self, section: str, key: str) -> str:
		"""Texte affiché au public : limité à SHORT_TEXT_LENGTH caractères, comme les textes en base."""
		value = self.text(section, key)
		if len(value) > SHORT_TEXT_LENGTH:
			raise self.error(
				_("key {section}.{key}: {short_text_length} characters at most, {count} found").format(
					section=section, key=key, short_text_length=SHORT_TEXT_LENGTH, count=len(value)
				)
			)
		return value

	def optional_text(self, section: str, key: str) -> str | None:
		value = self._value(section, key, mandatory=False)
		if value is None:
			return None
		if not isinstance(value, str):
			raise self.error(
				_("key {section}.{key}: text expected, {describe} found").format(
					section=section, key=key, describe=_describe(value)
				)
			)
		return (value) or (None)

	def optional_path(self, section: str, key: str) -> Path | None:
		"""Comme file_path, ou None si la clé est absente."""
		if self.optional_text(section, key) is None:
			return None
		return self.file_path(section, key)

	def web_address(self, section: str, key: str) -> str | None:
		"""Une adresse web, http:// ou https://, facultative (https://github.com/dascritch/machincast/issues/451)."""
		address = self.optional_text(section, key)
		if (address is not None) and (not address.startswith(("http://", "https://"))):
			raise self.error(
				_(
					"key {section}.{key}: web address expected, starting with http:// or https://, “{address}” found"
				).format(section=section, key=key, address=address)
			)
		return address

	def icon(self) -> Path | None:
		"""interface.icon : une image SVG, PNG ou JPEG ; elle peut manquer sur le poste, l'interface prend alors
		l'icône de MachinCast."""
		path = self.optional_path("interface", "icon")
		if (path is not None) and (path.suffix.lower() not in ICON_EXTENSIONS):
			raise self.error(
				_("key interface.icon: SVG, PNG or JPEG image expected, “{name}” found").format(name=path.name)
			)
		return path

	def boolean(self, section: str, key: str) -> bool:
		value = self._value(section, key, mandatory=True)
		if not isinstance(value, bool):
			raise self.error(
				_("key {section}.{key}: boolean expected (true or false), {describe} found").format(
					section=section, key=key, describe=_describe(value)
				)
			)
		return value

	def optional_boolean(self, section: str, key: str, *, default: bool) -> bool:
		value = self._value(section, key, mandatory=False)
		if value is None:
			return default
		if not isinstance(value, bool):
			raise self.error(
				_("key {section}.{key}: boolean expected (true or false), {describe} found").format(
					section=section, key=key, describe=_describe(value)
				)
			)
		return value

	def days(self, section: str, key: str, default: int) -> int:
		"""Un nombre entier de jours, 1 au moins ; defaut sans la clé."""
		value = self.document.get(section, {}).get(key, default)
		if (isinstance(value, bool)) or (not isinstance(value, int)) or (value < 1):
			raise self.error(
				_("key {section}.{key}: “{value}” is not a whole number of days, at least 1").format(
					section=section, key=key, value=value
				)
			)
		return value

	def hour(self, section: str, key: str, default: time) -> time:
		"""Une heure et ses minutes, « HH:MM » ; defaut sans la clé (https://github.com/dascritch/machincast/issues/455)."""
		value = self.document.get(section, {}).get(key)
		if value is None:
			return default
		parsed = None
		if (isinstance(value, str)) and (re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value) is not None):
			parsed = time.fromisoformat(value)
		if parsed is None:
			raise self.error(
				_("key {section}.{key}: “{value}” is not an hour and minutes, HH:MM").format(
					section=section, key=key, value=value
				)
			)
		return parsed

	def countdown(self, section: str, key: str) -> int | None:
		"""Des secondes, de 0 à MAXIMUM_NEXT_COUNTDOWN, ou « always » : None ; NEXT_COUNTDOWN sans la clé
		(https://github.com/dascritch/machincast/issues/793)."""
		value = self.document.get(section, {}).get(key, NEXT_COUNTDOWN)
		if value == ALWAYS:
			return None
		if (isinstance(value, bool)) or (not isinstance(value, int)) or (value < 0) or (value > MAXIMUM_NEXT_COUNTDOWN):
			raise self.error(
				_(
					"key {section}.{key}: “{value}” is neither a number of seconds from 0 to {maximum}, nor “{always}”"
				).format(section=section, key=key, value=value, maximum=MAXIMUM_NEXT_COUNTDOWN, always=ALWAYS)
			)
		return value

	def megabytes(self, section: str, key: str, default: int) -> int:
		"""Un nombre entier de Mo, 0 au moins ; default sans la clé (https://github.com/dascritch/machincast/issues/945)."""
		return self._whole(
			section, key, default, 0, _("key {section}.{key}: “{value}” is not a whole number of MB, 0 at least")
		)

	def rows(self, section: str, key: str, default: int) -> int:
		"""Un nombre entier de lignes, MINIMUM_TABLE_ROWS au moins ; defaut sans la clé."""
		return self._whole(
			section,
			key,
			default,
			MINIMUM_TABLE_ROWS,
			_("key {section}.{key}: “{value}” is not a whole number of rows, at least {minimum}"),
		)

	def _whole(self, section: str, key: str, default: int, minimum: int, message: str) -> int:
		value = self.document.get(section, {}).get(key, default)
		if (isinstance(value, bool)) or (not isinstance(value, int)) or (value < minimum):
			raise self.error(message.format(section=section, key=key, value=value, minimum=minimum))
		return value

	def optional_count(self, section: str, key: str) -> float | None:
		value = self._value(section, key, mandatory=False)
		if value is None:
			return None
		if (isinstance(value, bool)) or (not isinstance(value, (int, float))):
			raise self.error(
				_("key {section}.{key}: number expected, {describe} found").format(
					section=section, key=key, describe=_describe(value)
				)
			)
		return float(value)

	def blank_cards(self) -> BlankCards:
		"""La section [blank_cards], facultative, comme toutes ses clés (https://github.com/dascritch/machincast/issues/667)."""
		values: dict[str, Any] = {}
		for key, possible in blank_cards.CHOICES.items():
			chosen = self.optional_text("blank_cards", key)
			if (chosen is not None) and (chosen not in possible):
				raise self.error(
					_("key blank_cards.{key}: unknown “{chosen}”, possible values: {list}").format(
						key=key, chosen=chosen, list=", ".join(possible)
					)
				)
			if chosen is not None:
				values[key] = chosen
		for key in blank_cards.BOOLEANS:
			values[key] = self.optional_boolean("blank_cards", key, default=getattr(BlankCards(), key))
		for key in (*blank_cards.DURATIONS, *blank_cards.CROSSFADES):
			seconds = self.optional_count("blank_cards", key)
			if (seconds is not None) and (seconds < 0):
				raise self.error(
					_("key blank_cards.{key}: a positive or zero number of seconds is expected").format(key=key)
				)
			if seconds is not None:
				values[key] = seconds
		for key in sorted(values.keys() & set(blank_cards.CROSSFADES)):
			values[key] = self._fade(f"blank_cards.{key}", values[key])
		return BlankCards(**values)

	def _fade(self, name: str, seconds: float) -> float:
		"""Une durée de fondu, ramenée à CROSSFADES_MAXIMUM si elle est plus longue : le journal le dit, et le programme
		démarre quand même (https://github.com/dascritch/machincast/issues/1019)."""
		longest = CROSSFADES_MAXIMUM.total_seconds()
		if seconds > longest:
			log.warning(
				_("key {name}: {seconds:g} s brought down to {longest:g} s, the longest fade").format(
					name=name, seconds=seconds, longest=longest
				)
			)
		return min(seconds, longest)

	def crossfades(self) -> Crossfades:
		"""La section [crossfades], facultative, comme toutes ses clés."""
		fetched = (self.optional_text("crossfades", "granularity")) or ("tenth")
		granularity = fetched
		if granularity not in GRANULARITIES:
			raise self.error(
				_("key crossfades.granularity: unknown “{fetched}”, possible values: {list}").format(
					fetched=fetched, list=", ".join(GRANULARITIES)
				)
			)
		maximum = CROSSFADES_MAXIMUM.total_seconds()
		seconds = self.optional_count("crossfades", "maximum")
		if seconds is not None:
			if seconds <= 0:
				raise self.error(_("key crossfades.maximum: a strictly positive number of seconds is expected"))
			maximum = seconds
		durations: list[timedelta | None] = []

		def read_crossfade(key: str | str) -> None:
			duration = self.optional_count("crossfades", key)
			if duration is None:
				durations.append(None)
				return
			if duration < 0:
				raise self.error(
					_("key crossfades.{key}: a positive or zero number of seconds is expected").format(key=key)
				)
			if duration > maximum:
				raise self.error(
					_("key crossfades.{key}: at most crossfades.maximum, {maximum:g} s").format(
						key=key, maximum=maximum
					)
				)
			durations.append(timedelta(seconds=self._fade(f"crossfades.{key}", duration)))

		for key in ("start", "end"):
			read_crossfade(key)
		return Crossfades(
			start=durations[0],
			end=durations[1],
			maximum=timedelta(seconds=self._fade("crossfades.maximum", maximum)),
			granularity=granularity,
			entry=self._crossfade_choice("fade_in_position", POSITIONS, DEFAULT_ENTRY),
			output=self._crossfade_choice("fade_out_position", POSITIONS, DEFAULT_OUTPUT),
			peak_limit=self._peak_limit(),
			recede=self._crossfade_choice("recede", tuple(RECEDE_LABELS), DEFAULT_RECEDE),
		)

	def _crossfade_choice[Choice: str](self, key: str, choices: tuple[Choice, ...], default: Choice) -> Choice:
		"""Une clé facultative de [crossfades], parmi ces valeurs."""
		fetched = (self.optional_text("crossfades", key)) or (default)
		if fetched not in choices:
			raise self.error(
				_("key crossfades.{key}: unknown “{fetched}”, possible values: {list}").format(
					key=key, fetched=fetched, list=", ".join(choices)
				)
			)
		return fetched

	def _peak_limit(self) -> float:
		"""crossfades.peak_limit, facultative : de −100 dB à 0 dB, compris (https://github.com/dascritch/machincast/issues/823)."""
		limit = self.optional_count("crossfades", "peak_limit")
		if limit is None:
			return PEAK_LIMIT
		if not (MINIMUM_PEAK_LIMIT <= limit <= 0):
			raise self.error(
				_(
					"key crossfades.peak_limit: a number of dB from {minimum:g} dB to 0 dB is expected, {limit:g} found"
				).format(minimum=MINIMUM_PEAK_LIMIT, limit=limit)
			)
		return limit

	def day_start(self) -> int:
		"""grid.day_start, facultative : 0, 2, 4 ou 6 (https://github.com/dascritch/machincast/issues/787)."""
		value = self.document.get("grid", {}).get("day_start", 0)
		if (isinstance(value, bool)) or (value not in DAY_STARTS):
			hours = []
			for hour in DAY_STARTS:
				hours.append(str(hour))
			raise self.error(
				_("key grid.day_start: “{value}” is not one of the hours {hours}").format(
					value=value, hours=", ".join(hours)
				)
			)
		assert isinstance(value, int)
		return value

	def grid(self) -> Grid:
		"""La section [grid], facultative, comme sa clé (https://github.com/dascritch/machincast/issues/762)."""
		fetched = (self.optional_text("grid", "first_day")) or (week.SYSTEM)
		if fetched not in week.FIRST_DAYS:
			raise self.error(
				_("key grid.first_day: unknown “{fetched}”, possible values: {list}").format(
					fetched=fetched, list=", ".join(week.FIRST_DAYS)
				)
			)
		return Grid(first_day=fetched, day_start=self.day_start())

	def service(self) -> Service:
		"""La section [service], facultative, comme sa clé (https://github.com/dascritch/machincast/issues/855)."""
		fetched = (self.optional_text("service", "language")) or (SYSTEM_LANGUAGE)
		if fetched not in SERVICE_LANGUAGES:
			raise self.error(
				_("key service.language: unknown “{fetched}”, possible values: {list}").format(
					fetched=fetched, list=", ".join(SERVICE_LANGUAGES)
				)
			)
		return Service(language=fetched)

	def silences(self) -> Silences:
		"""La section [silences], facultative, comme sa clé."""
		threshold = self.optional_count("silences", "threshold")
		if threshold is None:
			return Silences()
		if not (MINIMUM_SILENCE_THRESHOLD <= threshold < 0):
			raise self.error(
				_(
					"key silences.threshold: a number of dB from {minimum_silence_threshold:g} dB included to "
					"0 dB excluded is expected, {threshold:g} found"
				).format(minimum_silence_threshold=MINIMUM_SILENCE_THRESHOLD, threshold=threshold)
			)
		return Silences(threshold)

	def dead_air(self) -> DeadAirSettings:
		"""La section [dead_air], facultative, comme ses clés (https://github.com/dascritch/machincast/issues/122)."""
		duration = DEAD_AIR_DURATION
		seconds = self.optional_count("dead_air", "duration")
		if seconds is not None:
			bound_list = []
			for bound in DEAD_AIR_DURATIONS:
				bound_list.append(bound.total_seconds())
			minimum, maximum = bound_list
			if not (minimum <= seconds <= maximum):
				raise self.error(
					_(
						"key dead_air.duration: a number of seconds, from {minimum:g} to {maximum:g} seconds "
						"included, is expected, {seconds:g} found"
					).format(minimum=minimum, maximum=maximum, seconds=seconds)
				)
			duration = timedelta(seconds=seconds)
		threshold = self.optional_count("dead_air", "threshold")
		if threshold is None:
			threshold = DEAD_AIR_THRESHOLD
		else:
			if not (MINIMUM_SILENCE_THRESHOLD <= threshold < 0):
				raise self.error(
					_(
						"key dead_air.threshold: a number of dB from {minimum_silence_threshold:g} dB included to "
						"0 dB excluded is expected, {threshold:g} found"
					).format(minimum_silence_threshold=MINIMUM_SILENCE_THRESHOLD, threshold=threshold)
				)
		return DeadAirSettings(duration, threshold, self.optional_boolean("dead_air", "fallback", default=False))

	def whole(self, section: str, key: str, default: int, bounds: tuple[int, int]) -> int:
		"""Un nombre entier entre deux bornes comprises ; defaut sans la clé."""
		value = self.document.get(section, {}).get(key, default)
		minimum, maximum = bounds
		if (isinstance(value, bool)) or (not isinstance(value, int)) or (not (minimum <= value <= maximum)):
			raise self.error(
				_(
					"key {section}.{key}: a whole number from {minimum} to {maximum} is expected, “{value}” found"
				).format(section=section, key=key, minimum=minimum, maximum=maximum, value=value)
			)
		return value

	def intranet(self) -> Intranet:
		"""La section [intranet], facultative, comme ses clés (https://github.com/dascritch/machincast/issues/538). Un
		certificat donné vient avec sa clé."""
		certificate = self.optional_path("intranet", "certificate")
		key = self.optional_path("intranet", "key")
		if (certificate is None) != (key is None):
			raise self.error(_("key intranet.certificate: a certificate is given with its key, intranet.key"))
		address = (self.optional_text("intranet", "address")) or (Intranet.address)
		try:
			ipaddress.ip_address(address)
		except ValueError:
			raise self.error(
				_("key intranet.address: an IP address of the computer is expected, “{address}” found").format(
					address=address
				)
			) from None
		return Intranet(
			enabled=self.optional_boolean("intranet", "enabled", default=False),
			address=address,
			port=self.whole("intranet", "port", INTRANET_PORT, INTRANET_PORTS),
			validation=self.whole("intranet", "validation", VALIDATION, VALIDATIONS),
			session=self.whole("intranet", "session", SESSION, SESSIONS),
			certificate=certificate,
			key=key,
			first_login=self.first_login(),
			second_factor=self.second_factor(),
			system_nginx=self.optional_boolean("intranet", "system_nginx", default=False),
		)

	def first_login(self) -> FirstLogin:
		"""intranet.first_login, desk_code sans elle (https://github.com/dascritch/machincast/issues/600)."""
		value = self.document.get("intranet", {}).get("first_login", "desk_code")
		for known in FIRST_LOGINS:
			if value == known:
				return known
		raise self.error(
			_("key intranet.first_login: unknown “{fetched}”, possible values: {list}").format(
				fetched=value, list=", ".join(FIRST_LOGINS)
			)
		)

	def second_factor(self) -> SecondFactor:
		"""intranet.second_factor, none sans elle (https://github.com/dascritch/machincast/issues/601)."""
		value = self.document.get("intranet", {}).get("second_factor", "none")
		for known in SECOND_FACTORS:
			if value == known:
				return known
		raise self.error(
			_("key intranet.second_factor: unknown “{fetched}”, possible values: {list}").format(
				fetched=value, list=", ".join(SECOND_FACTORS)
			)
		)

	def plugins(self) -> Plugins:
		"""La section [plugins], facultative : la liste des plugins activés, des noms de plugins, une fois chacun, et
		les réglages de chacun, une section par plugin (https://github.com/dascritch/machincast/issues/585)."""
		content = self.document.get("plugins", {})
		enabled = content.get("enabled", [])
		if not isinstance(enabled, list):
			raise self.error(_("key plugins.enabled: a list of plugin names is expected"))
		names: list[str] = []
		for name in enabled:
			if (not isinstance(name, str)) or (not PLUGIN_NAME.match(name)):
				raise self.error(_("key plugins.enabled: “{name}” is not a plugin name").format(name=name))
			if name in names:
				raise self.error(_("key plugins.enabled: “{name}” is given twice").format(name=name))
			names.append(name)
		settings: dict[str, dict[str, Any]] = {}
		for key, value in content.items():
			if isinstance(value, dict):
				if not PLUGIN_NAME.match(key):
					raise self.error(_("section [plugins.{key}]: “{key}” is not a plugin name").format(key=key))
				settings[key] = dict(value)
		directory = None
		if "directory" in content:
			directory = self.file_path("plugins", "directory")
		return Plugins(enabled=tuple(names), directory=directory, settings=settings)

	def parameters(self) -> Parameters:
		"""La section [parameters], facultative (https://github.com/dascritch/machincast/issues/123) : la clé des
		secrets, de SECRET_KEY_LENGTH caractères au moins, et les sections [parameters.<portée>.<nom>], chacune avec sa
		sous-section secret, facultative."""
		content = self.document.get("parameters", {})
		key = None
		if "key" in content:
			key = self.text("parameters", "key")
			if len(key) < SECRET_KEY_LENGTH:
				raise self.error(
					_("key parameters.key: {length} characters at least, {count} found").format(
						length=SECRET_KEY_LENGTH, count=len(key)
					)
				)
		imported: list[ImportedParameter] = []
		for scope, entries in content.items():
			if isinstance(entries, dict):
				imported += self._scope_parameters(scope, entries)
		return Parameters(key=key, imported=tuple(imported))

	def _scope_parameters(self, scope: str, entries: dict[str, Any]) -> list[ImportedParameter]:
		"""Les paramètres d'une portée, [parameters.<portée>] : chacun une section, au nom de lettres, de chiffres, de
		« _ » et de « - »."""
		if not PLUGIN_NAME.match(scope):
			raise self.error(_("section [parameters.{scope}]: “{scope}” is not a valid name").format(scope=scope))
		found = []
		for name, entry in entries.items():
			if not isinstance(entry, dict):
				raise self.error(
					_("key parameters.{scope}.{name}: a section [parameters.{scope}.<name>] is expected").format(
						scope=scope, name=name
					)
				)
			if not PLUGIN_NAME.match(name):
				raise self.error(
					_("section [parameters.{scope}.{name}]: “{name}” is not a valid name").format(
						scope=scope, name=name
					)
				)
			public = dict(entry)
			secret = public.pop("secret", {})
			if not isinstance(secret, dict):
				raise self.error(
					_("key parameters.{scope}.{name}.secret: a section is expected").format(scope=scope, name=name)
				)
			found.append(ImportedParameter(scope=scope, name=name, public=public, secret=dict(secret)))
		return found

	def inputs(self, on_air: str | None, preview: str) -> tuple[AudioInput, ...]:
		"""La clé audio.inputs, facultative : une liste d'entrées, chacune un périphérique et un nom, sans les espaces
		qui les entourent, l'un et l'autre une fois chacun, ni l'antenne ni la pré-écoute
		(https://github.com/dascritch/machincast/issues/622)."""
		given = self.document.get("audio", {}).get("inputs", [])
		if not isinstance(given, list):
			raise self.error(_("key audio.inputs: a list of inputs is expected, each with its device and its name"))
		found: list[AudioInput] = []
		for entry in given:
			if not isinstance(entry, dict):
				raise self.error(_("key audio.inputs: a list of inputs is expected, each with its device and its name"))
			for key in entry:
				if key not in INPUT_KEYS:
					raise self.error(_("key audio.inputs: unknown key “{key}” in an input").format(key=key))
			values = {}
			for key in INPUT_KEYS:
				value = entry.get(key)
				if (not isinstance(value, str)) or (value.strip() == ""):
					raise self.error(_("key audio.inputs: each input needs a non-empty “{key}”").format(key=key))
				values[key] = value.strip()
			audio_input = AudioInput(device=values["device"], name=values["name"])
			for other in found:
				if other.name == audio_input.name:
					raise self.error(_("key audio.inputs: two inputs are named “{name}”").format(name=audio_input.name))
				if other.device == audio_input.device:
					raise self.error(_("key audio.inputs: “{device}” is given twice").format(device=audio_input.device))
			if audio_input.device == preview:
				raise self.error(
					_("key audio.inputs: “{device}” is the pre-listen device").format(device=audio_input.device)
				)
			if audio_input.device == on_air:
				raise self.error(
					_("key audio.inputs: “{device}” is the on-air device").format(device=audio_input.device)
				)
			found.append(audio_input)
		return tuple(found)

	def file_path(self, section: str, key: str) -> Path:
		"""Chemin absolu tel quel ; chemin relatif résolu depuis le répertoire du fichier de configuration."""
		path = Path(self.text(section, key)).expanduser()
		if path.is_absolute():
			return path
		return self.path.parent / path


def _describe(value: object) -> str:
	match value:
		case bool():
			return _("boolean")
		case int() | float():
			return _("number")
		case str():
			return _("text")
		case list():
			return _("list")
		case dict():
			return _("section")
		case _:
			return type(value).__name__


def load(path: Path | None = None) -> Configuration:
	"""Charge et valide la configuration.

	Sans chemin, lit `machincast.toml` dans le répertoire de MachinCast (default_file).
	Lève InvalidConfiguration avec un message qui nomme le fichier et la clé en cause.
	"""
	path = ((path) or (default_file())).expanduser().absolute()
	try:
		with path.open("rb") as file:
			document = tomllib.load(file)
	except FileNotFoundError:
		raise InvalidConfiguration(_("{path}: configuration file not found").format(path=path)) from None
	except tomllib.TOMLDecodeError as error:
		raise InvalidConfiguration(_("{path}: invalid TOML syntax ({error})").format(path=path, error=error)) from None

	reader = _Player(path, document)
	reader.check_keys()

	database = Database(
		socket=Path(reader.text("database", "socket")),
		production=reader.text("database", "production"),
		test=reader.text("database", "test"),
		retention=reader.days("database", "retention", RETENTION),
	)
	if database.test == database.production:
		raise reader.error(_("key database.test: the test database cannot be the production database"))

	fetched = reader.text("audio", "output")
	output = fetched
	if output not in AUDIO_OUTPUTS:
		raise reader.error(
			_("key audio.output: unknown “{fetched}”, possible values: {list}").format(
				fetched=fetched, list=", ".join(AUDIO_OUTPUTS)
			)
		)
	device = reader.optional_text("audio", "device")
	preview = reader.text("audio", "preview")
	# L'antenne en sortie virtuelle et la pré-écoute désactivée ne se disputent aucune carte
	# (https://github.com/dascritch/machincast/issues/1103).
	virtual = (device == DUMMY) and (output in VIRTUAL_OUTPUTS)
	if (preview == device) and (not virtual):
		raise reader.error(_("key audio.pre-listen: the pre-listen must use another device than the on-air one"))

	outputs = Outputs(
		csv=reader.file_path("outputs", "csv"),
		pls=reader.file_path("outputs", "pls"),
		html=reader.file_path("outputs", "html"),
	)
	given_socket = reader.optional_path("player", "state_socket")
	player = Player(
		state_socket=(given_socket) or (default_state_socket()),
		intranet_socket=(reader.optional_path("player", "intranet_socket")) or (default_intranet_socket(given_socket)),
	)
	# Un fichier sonore n'est jamais écrit ni remplacé (https://github.com/dascritch/machincast/issues/96).
	for key, value in (
		("outputs.csv", outputs.csv),
		("outputs.pls", outputs.pls),
		("outputs.html", outputs.html),
		("player.state_socket", player.state_socket),
		("player.intranet_socket", player.intranet_socket),
	):
		if is_sound_file(value):
			raise reader.error(
				_(
					"key {key}: “{value}” has the extension of a sound file, and MachinCast never writes to a "
					"sound file"
				).format(key=key, value=value)
			)

	return Configuration(
		path=path,
		database=database,
		audio=Audio(
			output=output,
			device=device,
			preview=preview,
			inputs=reader.inputs(device, preview),
			capture_buffers=reader.whole("audio", "capture_buffers", CAPTURE_BUFFERS, CAPTURE_BUFFERS_BOUNDS),
		),
		outputs=outputs,
		metadata=Metadata(
			hide=reader.boolean("metadata", "hide"),
			public_text=reader.short_text("metadata", "public_text"),
		),
		player=player,
		crossfades=reader.crossfades(),
		silences=reader.silences(),
		dead_air=reader.dead_air(),
		interface=Interface(
			clipping=reader.optional_boolean("interface", "clipping", default=True),
			single_instance=reader.optional_boolean("interface", "single_instance", default=True),
			icon=reader.icon(),
			table_rows=reader.rows("interface", "table_rows", TABLE_ROWS),
			notes=reader.optional_path("interface", "notes"),
			team_link=reader.web_address("interface", "team_link"),
			next_countdown=reader.countdown("interface", "next_countdown"),
			waveform_cache=reader.megabytes("interface", "waveform_cache", WAVEFORM_CACHE),
		),
		schedule=Schedule(daily=reader.hour("schedule", "daily", DAILY)),
		grid=reader.grid(),
		service=reader.service(),
		backup=Backup(directory=(reader.optional_path("backup", "directory")) or (Path.home())),
		intranet=reader.intranet(),
		plugins=reader.plugins(),
		blank_cards=reader.blank_cards(),
		parameters=reader.parameters(),
	)

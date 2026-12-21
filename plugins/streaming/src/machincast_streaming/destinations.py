"""Les destinations de la diffusion en stream (https://github.com/dascritch/machincast/issues/386).

Chaque destination est un relais Icecast : son adresse, http(s)://relais:port/point, le compte et le mot de passe de
la source, le format, MP3, Ogg Vorbis ou AAC, le mode, débit constant (CBR) ou variable borné (VBR, en Ogg Vorbis
seulement : lamemp3enc et voaacenc ne bornent pas un débit variable), le débit en kb/s, le nom public du flux, et si
elle est active, et, en MP3 et en AAC, si ses titres partent translittérés en ISO-8859-1
(https://github.com/dascritch/machincast/issues/813). Depuis le ticket https://github.com/dascritch/machincast/issues/822, aussi son URL de sortie, facultative, où
les auditeurs écoutent le flux ; le délai entre deux tentatives de connexion et leur nombre maximum ; et si les échecs
s'alertent dans l'interface. Ce sont des paramètres de la table parameters du cœur, de portée SCOPE, un par destination, le mot de
passe en secret, chiffré par la clé parameters.key de machincast.toml (machincast.shared.parameters) : un déploiement
par Ansible les écrit dans machincast.toml, [parameters.streaming.principal].
"""

import re
from dataclasses import dataclass, replace
from typing import Any

import psycopg

from machincast.shared import parameters
from machincast_streaming.texts import t

Connection = psycopg.Connection[Any]

SCOPE = "streaming"
PASSWORD = "password"
"""Le secret d'une destination."""
DEFAULT_PORT = 8000
"""Le port d'Icecast, sans port dans l'adresse."""
MP3 = "mp3"
OGG = "ogg"
AAC = "aac"
CBR = "cbr"
VBR = "vbr"
NAME = re.compile(r"[-_a-zA-Z0-9]+")
"""Le nom d'une destination, celui de son paramètre."""
ADDRESS = re.compile(r"(?P<scheme>https?)://(?P<host>[^/:\s?#]+)(?::(?P<port>\d{1,5}))?(?P<mount>/[^\s?#]+)")


@dataclass(frozen=True)
class Format:
	label: str
	content_type: str
	"""Le type du flux pour le relais."""
	admin_titles: bool
	"""Le titre passe par l'administration du relais ; sinon, il est dans le flux (Ogg)."""


FORMATS = {
	MP3: Format("MP3", "audio/mpeg", admin_titles=True),
	OGG: Format("Ogg Vorbis", "application/ogg", admin_titles=False),
	AAC: Format("AAC", "audio/aac", admin_titles=True),
}
MODES = {CBR: "CBR", VBR: "VBR"}
BITRATES = (64, 80, 96, 112, 128, 160, 192, 224)
"""Les débits que propose la fiche d'une destination, en kb/s, toujours en débit constant
(https://github.com/dascritch/machincast/issues/797)."""
DEFAULT_USER = "source"
"""Le compte de la source sur un relais Icecast, le plus souvent."""
RETRY_DELAY = 10
"""Secondes entre deux tentatives de connexion, par défaut (https://github.com/dascritch/machincast/issues/822)."""
MAX_ATTEMPTS = 3
"""Tentatives de connexion de suite avant d'y renoncer, par défaut."""
OUTPUT_URL = re.compile(r"https?://[^/:\s?#]+(?::\d{1,5})?(?:/\S*)?")
"""L'URL de sortie : http ou https, le serveur, son port, puis le chemin."""


@dataclass(frozen=True)
class Destination:
	name: str
	address: str
	user: str = "source"
	password: str = ""
	format: str = MP3
	mode: str = CBR
	bitrate: int = 128
	"""Le débit, en kb/s : constant, ou le plus haut d'un débit variable."""
	active: bool = True
	stream_name: str = ""
	"""Le nom public du flux, que le relais montre ; vide : le texte public de la configuration."""
	latin1_titles: bool = False
	"""En MP3 et en AAC, le titre du flux part translittéré en ISO-8859-1 (machincast_streaming.icecast.latin1) : un
	relais Icecast au réglage par défaut le donne aux auditeurs dans ce jeu de caractères, et y remplace un caractère
	absent, comme « – », par une entité HTML, « &#8211; » (https://github.com/dascritch/machincast/issues/813)."""
	output_url: str = ""
	"""Où les auditeurs écoutent le flux, facultative (https://github.com/dascritch/machincast/issues/822) : « Tester la diffusion » l'ouvre, et un point de
	diffusion refusé (403) se vérifie sur elle."""
	retry_delay: int = RETRY_DELAY
	"""Secondes entre deux tentatives de connexion."""
	max_attempts: int = MAX_ATTEMPTS
	"""Tentatives de connexion de suite avant d'y renoncer, une perte du flux en cours comprise."""
	alert: bool = True
	"""Les échecs et les reconnexions s'affichent dans un bandeau de l'interface."""

	def parsed(self) -> re.Match[str]:
		found = ADDRESS.fullmatch(self.address)
		assert found is not None, self.address
		return found

	def host(self) -> str:
		return self.parsed()["host"]

	def port(self) -> int:
		port = self.parsed()["port"]
		if port is None:
			return DEFAULT_PORT
		return int(port)

	def mount(self) -> str:
		return self.parsed()["mount"]

	def secure(self) -> bool:
		return self.parsed()["scheme"] == "https"

	def public(self) -> dict[str, Any]:
		"""Ses réglages en clair, tels que la table parameters les garde."""
		return {
			"address": self.address,
			"user": self.user,
			"format": self.format,
			"mode": self.mode,
			"bitrate": self.bitrate,
			"active": self.active,
			"stream_name": self.stream_name,
			"latin1_titles": self.latin1_titles,
			"output_url": self.output_url,
			"retry_delay": self.retry_delay,
			"max_attempts": self.max_attempts,
			"alert": self.alert,
		}


def refusal(destination: Destination) -> str | None:
	"""Pourquoi la destination ne convient pas, ou None."""
	name = destination.name
	if NAME.fullmatch(name) is None:
		return t("Destination “{name}”: a name has only letters without accent, digits, - and _.").format(name=name)
	if ADDRESS.fullmatch(destination.address) is None:
		return t(
			"Destination “{name}”: the address starts with http:// or https://, then the relay and the mount."
		).format(name=name)
	if destination.format not in FORMATS:
		return t("Destination “{name}”: unknown format.").format(name=name)
	if (destination.mode == VBR) and (destination.format != OGG):
		return t("Destination “{name}”: a bounded variable bitrate is only possible in Ogg Vorbis.").format(name=name)
	if destination.mode not in MODES:
		return t("Destination “{name}”: unknown mode.").format(name=name)
	if (destination.bitrate < 8) or (destination.bitrate > 320):
		return t("Destination “{name}”: a bitrate goes from 8 to 320 kb/s.").format(name=name)
	if destination.user == "":
		return t("Destination “{name}”: the account of the source is missing.").format(name=name)
	if (destination.output_url != "") and (OUTPUT_URL.fullmatch(destination.output_url) is None):
		return t("Destination “{name}”: the output URL starts with http:// or https://.").format(name=name)
	if (destination.retry_delay < 1) or (destination.retry_delay > 3600):
		return t("Destination “{name}”: the delay between two attempts goes from 1 to 3600 seconds.").format(name=name)
	if (destination.max_attempts < 1) or (destination.max_attempts > 100):
		return t("Destination “{name}”: the number of attempts goes from 1 to 100.").format(name=name)
	return None


def default_output_url(address: str) -> str:
	"""L'URL de sortie qu'Icecast donne par défaut : le même serveur, le même port et le même point de montage que
	l'adresse d'envoi, sans compte (https://github.com/dascritch/machincast/issues/822), ou vide si l'adresse n'est pas valable."""
	found = ADDRESS.fullmatch(address)
	if found is None:
		return ""
	port = found["port"]
	if port is None:
		port = str(DEFAULT_PORT)
	return f"{found['scheme']}://{found['host']}:{port}{found['mount']}"


def valid_output_url(url: str) -> bool:
	return (url != "") and (OUTPUT_URL.fullmatch(url) is not None)


def _text(value: object, default: str) -> str:
	if isinstance(value, str):
		return value
	return default


def _integer(value: object, default: int) -> int:
	if (isinstance(value, bool)) or (not isinstance(value, int)):
		return default
	return value


def _destination(parameter: parameters.Parameter) -> Destination:
	public = parameter.public
	bitrate = public.get("bitrate")
	if (isinstance(bitrate, bool)) or (not isinstance(bitrate, int)):
		bitrate = 128
	delay = _integer(public.get("retry_delay"), RETRY_DELAY)
	attempts = _integer(public.get("max_attempts"), MAX_ATTEMPTS)
	return Destination(
		parameter.name,
		_text(public.get("address"), ""),
		_text(public.get("user"), "source"),
		_text(parameter.secret.get(PASSWORD), ""),
		_text(public.get("format"), MP3),
		_text(public.get("mode"), CBR),
		bitrate,
		public.get("active") is not False,
		_text(public.get("stream_name"), ""),
		public.get("latin1_titles") is True,
		_text(public.get("output_url"), ""),
		delay,
		attempts,
		public.get("alert") is not False,
	)


def read_destinations(connection: Connection, key: str | None) -> list[Destination]:
	"""Les destinations, dans l'ordre de leurs noms ; sans clé, sans leurs mots de passe."""
	found = []
	for parameter in parameters.read_scope(connection, SCOPE, key):
		found.append(_destination(parameter))
	found.sort(key=_by_name)
	return found


def _by_name(destination: Destination) -> str:
	return destination.name


def usable(destination: Destination) -> bool:
	"""Une destination active, bien réglée : Machin player l'envoie."""
	return (destination.active) and (refusal(destination) is None)


def write_destinations(connection: Connection, destinations: list[Destination], key: str | None) -> None:
	"""Les destinations telles qu'elles sont réglées ; un mot de passe vide garde celui en base ; celles qui manquent
	partent. À appeler dans une transaction ; lève parameters.MissingSecretKey pour un mot de passe à écrire sans
	clé."""
	kept = set()
	for destination in destinations:
		kept.add(destination.name)
		secret: dict[str, Any] = {}
		if destination.password != "":
			secret = {PASSWORD: destination.password}
		parameters.write(connection, (SCOPE, destination.name), destination.public(), secret, key)
	for parameter in parameters.read_scope(connection, SCOPE, None):
		if parameter.name not in kept:
			parameters.delete(connection, SCOPE, parameter.name)


class PasswordLost(Exception):
	"""Une destination renommée, sans clé : son mot de passe en base ne se lit pas, il faut le retaper."""


def write_destination(connection: Connection, destination: Destination, key: str | None, former: str | None) -> None:
	"""Écrit une destination, depuis sa fiche (https://github.com/dascritch/machincast/issues/797) ; former : son nom en
	base, None pour une nouvelle. Un mot de passe vide garde celui en base, même quand elle est renommée. À appeler dans
	une transaction ; lève parameters.MissingSecretKey pour un mot de passe à écrire sans clé, et PasswordLost."""
	secret: dict[str, Any] = {}
	if destination.password != "":
		secret = {PASSWORD: destination.password}
	if (former is not None) and (former != destination.name):
		stored = parameters.read(connection, SCOPE, former, key)
		if (stored is not None) and (stored.has_secret) and (secret == {}):
			if key is None:
				raise PasswordLost
			secret = dict(stored.secret)
		parameters.delete(connection, SCOPE, former)
	parameters.write(connection, (SCOPE, destination.name), destination.public(), secret, key)


def remove_destination(connection: Connection, name: str) -> None:
	parameters.delete(connection, SCOPE, name)


def stored_password(connection: Connection, name: str, key: str | None) -> str:
	"""Le mot de passe en base d'une destination, déchiffré ; vide sans clé ou sans mot de passe."""
	if key is None:
		return ""
	stored = parameters.read(connection, SCOPE, name, key)
	if stored is None:
		return ""
	return _text(stored.secret.get(PASSWORD), "")


def without_password(destination: Destination) -> Destination:
	return replace(destination, password="")


def summary(destination: Destination) -> str:
	"""« relais.example (MP3, CBR 128 kb/s) », pour la ligne de la carte de l'antenne."""
	return t("{host} ({format}, {mode} {bitrate} kb/s)").format(
		host=destination.host(),
		format=FORMATS[destination.format].label,
		mode=MODES[destination.mode],
		bitrate=destination.bitrate,
	)

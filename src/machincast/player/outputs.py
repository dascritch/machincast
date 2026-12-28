"""Masquage des métadonnées et modules de sortie (https://github.com/dascritch/machincast/issues/19, spec § 4.8, § 5.3).

Sorties privées, qui disent tout :

- journal du binaire : chaque passage qui commence, en information sur la sortie standard ; les alertes et incidents
  du log vont sur la sortie d'erreur (machincast.player.saving.record) ;
- CSV : un fichier par jour, nommé avec la date du jour (outputs.csv « airplay.csv » donne « airplay-2026-10-15.csv »),
  une ligne par passage terminé, séparateur « ; », UTF-8 avec BOM ; jamais réécrit ;
- .pls : les PLAYLIST derniers fichiers joués, streams compris, du plus ancien au plus récent ; réécrit à chaque
  passage.

Sortie publique, avec le masquage :

- HTML : page statique, réécrite à chaque passage, qui montre le sonore à l'antenne puis les PRECEDENTS précédents,
  sans JavaScript, rafraîchie toutes les RAFRAICHISSEMENT secondes. L'emplacement d'un fichier n'y paraît jamais.

Masquage : la valeur retenue est celle du premier niveau renseigné, événement, séquence, banque, sonore, puis la
configuration (metadata.hide). L'événement d'un passage est celui qui lui prête son nom, s'il y en a un
(airplay.lender_event_id, https://github.com/dascritch/machincast/issues/399) : son nom, son nom public et son masquage
valent, sur toutes les sorties. Pour le passage en cours, c'est l'événement qui prête son nom à cet instant
(Outputs.lend) : la page publique change dès qu'un prêt commence ou cesse, sans attendre le passage suivant. Masqués, l'artiste et le titre laissent la place au premier nom public renseigné,
celui de l'événement, de la séquence puis de la banque (https://github.com/dascritch/machincast/issues/99), sinon au
texte public de la configuration. Les indicateurs sont lus en base au moment d'écrire la page.

Une sortie qui ne peut pas être écrite est signalée une fois dans le log (alerte « sortie inaccessible »), sans arrêter
la diffusion ; elle est de nouveau signalée si elle redevient inaccessible après avoir été écrite.
"""

import csv
import functools
import io
import logging
import os
import tempfile
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import psycopg
from psycopg.rows import TupleRow

from machincast import created_files, templating
from machincast.configuration import Configuration, Metadata
from machincast.configuration import Outputs as Paths
from machincast.conversion import boolean_or_none, text_or_none
from machincast.i18n import N_, _, logged
from machincast.player import queries
from machincast.player.saving import Play, record
from machincast.protection import check_writing

log = logging.getLogger(__name__)

PREVIOUS_LIST = 20
"""Passages précédents montrés par la page publique, sous le sonore à l'antenne."""
PLAYLIST = 100
"""Fichiers de la playlist .pls."""
REFRESH = 30
"""Délai de rafraîchissement de la page publique, en secondes."""
CSV_COLUMNS = (
	"start",
	"end",
	"duration",
	"artist",
	"title",
	"location",
	"event",
	"sequence",
	"bank",
	"without_incident",
)
"""L'en-tête du CSV de l'airplay et de la simulation : un format de données, en anglais, qui ne dépend pas de la langue
(https://github.com/dascritch/machincast/issues/367)."""
SIMULATION_COLUMNS = (*CSV_COLUMNS, "public_text")
"""Le CSV de la simulation ajoute le texte que la page publique montre, masquage appliqué : l'artiste et le titre, eux,
restent toujours les vrais, une information interne (https://github.com/dascritch/machincast/issues/878)."""
YES_NO = {True: "yes", False: "no"}
"""Les valeurs de without_incident dans les CSV."""
INACCESSIBLE_OUTPUT = N_("inaccessible output")


@dataclass(frozen=True)
class Line:
	"""Un passage de l'airplay, avec ce qu'il faut pour l'écrire sur chaque sortie."""

	start: datetime
	end: datetime | None
	duration: timedelta | None
	without_incident: bool | None
	artist: str | None
	title: str | None
	location: str | None
	event: str | None
	public_name: str | None
	"""Premier nom public renseigné : celui de l'événement, de la séquence, puis de la banque
	(https://github.com/dascritch/machincast/issues/99)."""
	sequence: str | None
	bank: str | None
	hidings: tuple[bool | None, bool | None, bool | None, bool | None]
	"""Masquage de l'événement, de la séquence, de la banque et du sonore ; None : non renseigné."""


def hides(hidings: tuple[bool | None, ...], *, default: bool) -> bool:
	"""Premier niveau renseigné, dans l'ordre événement, séquence, banque, sonore ; sinon la valeur de la
	configuration."""
	first = default
	for value in hidings:
		if value is not None:
			first = value
			break
	return first


def first_public_name(*names: object) -> str | None:
	"""Premier nom public renseigné, dans l'ordre donné : événement, séquence, banque."""
	first = None
	for name in names:
		if name:
			first = str(name)
			break
	return first


def artist_and_title(line: Line) -> str:
	part_list = []
	for part in (line.artist, line.title):
		if part:
			part_list.append(part)
	return " – ".join(part_list)


def shown_text(
	artist: str | None,
	title: str | None,
	public_name: str | None,
	hidings: tuple[bool | None, ...],
	metadata: Metadata,
) -> str:
	"""Ce que la sortie publique affiche d'un passage, passé ou à venir : l'artiste et le titre, sauf s'ils sont
	masqués ; sinon le nom public, sinon le texte public de la configuration."""
	text = " – ".join(filter(None, (artist, title)))
	if (not hides(hidings, default=metadata.hide)) and (text):
		return text
	return (public_name) or (metadata.public_text)


def public_text(line: Line, metadata: Metadata) -> str:
	"""Ce que la sortie publique affiche du passage : l'artiste et le titre, sauf s'ils sont masqués."""
	return shown_text(line.artist, line.title, line.public_name, line.hidings, metadata)


def csv_path(model: Path, day: datetime) -> Path:
	"""CSV du jour : la date au format ISO 8601 entre le nom et l'extension du chemin de la configuration."""
	return model.with_name(f"{model.stem}-{day:%Y-%m-%d}{model.suffix}")


def _duration(duration: timedelta | None) -> str:
	if duration is None:
		return ""
	seconds = round(duration.total_seconds())
	return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def _hour(instant: datetime | None) -> str:
	if instant is None:
		return ""
	return f"{instant.astimezone():%Y-%m-%d %H:%M:%S}"


def read_plays(
	connection: psycopg.Connection[TupleRow],
	count: int | None,
	play: uuid.UUID | None = None,
	since: datetime | None = None,
	ongoing_lender: tuple[int | None] | None = None,
	until: datetime | None = None,
) -> list[Line]:
	"""Les derniers passages, du plus récent au plus ancien, ou un seul ; nombre None : tous, depuis cet instant s'il
	est donné. La connexion a le rôle de la lecture, ou celui de l'interface pour l'export de son onglet Airplay
	(https://github.com/dascritch/machincast/issues/244).

	L'événement d'un passage est celui qui lui prête son nom, sinon le sien. ongoing_lender : pour un passage encore
	en cours, l'événement qui prête son nom à cet instant, ou (None,) sans prêt, à la place de celui qu'il avait à son
	début (https://github.com/dascritch/machincast/issues/399). until : jusqu'à cet instant, pour l'export des archives
	(https://github.com/dascritch/machincast/issues/629)."""
	override = ongoing_lender is not None
	if ongoing_lender is None:
		lender = None
	else:
		lender = ongoing_lender[0]
	with connection.transaction():
		lines = queries.plays(connection, count, play, since, (override, lender), until)
	plays = []
	for (
		start,
		end,
		duration,
		without_incident,
		artist,
		title,
		location,
		event,
		e_public_name,
		q_public_name,
		b_public_name,
		sequence,
		bank,
		e_mask,
		q_mask,
		b_mask,
		s_mask,
	) in lines:
		if isinstance(end, datetime):
			known_end = end
		else:
			known_end = None
		if isinstance(duration, timedelta):
			known_duration = duration
		else:
			known_duration = None
		plays.append(
			Line(
				start=start,
				end=known_end,
				duration=known_duration,
				without_incident=boolean_or_none(without_incident),
				artist=text_or_none(artist),
				title=text_or_none(title),
				location=text_or_none(location),
				event=text_or_none(event),
				public_name=first_public_name(e_public_name, q_public_name, b_public_name),
				sequence=text_or_none(sequence),
				bank=text_or_none(bank),
				hidings=(
					boolean_or_none(e_mask),
					boolean_or_none(q_mask),
					boolean_or_none(b_mask),
					boolean_or_none(s_mask),
				),
			)
		)
	return plays


@dataclass(frozen=True)
class Shown:
	"""Un passage tel que la page publique le montre : son heure, et son texte public."""

	iso: str
	hour: str
	text: str


def _shown(line: Line, metadata: Metadata) -> Shown:
	return Shown(line.start.isoformat(), f"{line.start.astimezone():%H:%M}", public_text(line, metadata))


def public_page(lines: list[Line], metadata: Metadata, instant: datetime) -> str:
	"""Page HTML publique : le sonore à l'antenne, puis les précédents, masquage appliqué ; du gabarit
	public_page.html.jinja (https://github.com/dascritch/machincast/issues/736)."""
	if (lines) and (lines[0].end is None):
		ongoing = lines[0]
	else:
		ongoing = None
	if ongoing is not None:
		previous_list = lines[1:]
	else:
		previous_list = lines
	on_air = None
	if ongoing is not None:
		on_air = _shown(ongoing, metadata)
	shown_list = []
	for previous in previous_list[:PREVIOUS_LIST]:
		shown_list.append(_shown(previous, metadata))
	return templating.DOCUMENTS.render(
		"public_page.html.jinja",
		name=metadata.public_text,
		refresh=REFRESH,
		on_air=on_air,
		previous_list=shown_list,
		updated=Shown(instant.isoformat(), f"{instant.astimezone():%H:%M:%S}", ""),
	)


def playlist(lines: list[Line]) -> str:
	"""Playlist .pls : du plus ancien au plus récent, sans masquage."""
	played_list = []
	for line in reversed(lines):
		if line.location:
			played_list.append(line)
	entries = []
	for number, line in enumerate(played_list, start=1):
		duration = -1
		if line.duration is not None:
			duration = round(line.duration.total_seconds())
		entries.append(f"File{number}={line.location}")
		entries.append(f"Title{number}={(artist_and_title(line)) or (line.location)}")
		entries.append(f"Length{number}={duration}")
	return "\n".join(["[playlist]", *entries, f"NumberOfEntries={len(played_list)}", "Version=2", ""])


def csv_line(line: Line, public_text: str | None = None) -> str:
	"""La ligne CSV d'un passage, séparée par des points-virgules et finie par un retour à la ligne de Windows ; la
	simulation y ajoute le texte public (https://github.com/dascritch/machincast/issues/878)."""
	buffer = io.StringIO()
	if line.without_incident is None:
		without_incident = ""
	else:
		without_incident = YES_NO[line.without_incident]
	cells = [
		_hour(line.start),
		_hour(line.end),
		_duration(line.duration),
		(line.artist) or (""),
		(line.title) or (""),
		(line.location) or (""),
		(line.event) or (""),
		(line.sequence) or (""),
		(line.bank) or (""),
		without_incident,
	]
	if public_text is not None:
		cells.append(public_text)
	csv.writer(buffer, delimiter=";", lineterminator="\r\n").writerow(cells)
	return buffer.getvalue()


def _write(path: Path, content: str) -> None:
	"""Remplace le fichier d'un coup : un lecteur ne voit jamais de page à moitié écrite."""
	check_writing(path)
	# Jamais un fichier qu'il n'a pas créé (https://github.com/dascritch/machincast/issues/652).
	created_files.check(path)
	path.parent.mkdir(parents=True, exist_ok=True)
	descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
	try:
		with os.fdopen(descriptor, "w", encoding="utf-8") as file:
			file.write(content)
		os.chmod(temporary, 0o644)
		os.replace(temporary, path)  # fichier de MachinCast : sortie, jamais un fichier sonore (check_writing)
		created_files.record([path])
	except BaseException:
		Path(temporary).unlink(missing_ok=True)  # fichier de MachinCast : fichier temporaire de la sortie
		raise


@dataclass
class Outputs:
	"""Modules de sortie du binaire lecture."""

	paths: Paths
	metadata: Metadata
	_inaccessible_list: set[Path] = field(default_factory=set, init=False, repr=False)
	_lender: tuple[int | None] = field(default=(None,), init=False, repr=False)
	"""L'événement qui prête son nom au passage en cours (https://github.com/dascritch/machincast/issues/399)."""

	@classmethod
	def since(cls, configuration: Configuration) -> "Outputs":
		return cls(configuration.outputs, configuration.metadata)

	def lend(
		self, connection: psycopg.Connection[TupleRow], lender: int | None, instant: datetime | None = None
	) -> None:
		"""L'événement qui prête son nom au passage en cours, ou None ; à l'instant donné, la page publique est réécrite
		aussitôt (https://github.com/dascritch/machincast/issues/399)."""
		self._lender = (lender,)
		if instant is not None:
			self.update(connection, instant)

	def started_play(self, connection: psycopg.Connection[TupleRow], play: Play) -> None:
		"""Annonce le passage dans le journal du binaire, puis met à jour la page publique et la playlist."""
		for line in read_plays(connection, 1, play.id, ongoing_lender=self._lender):
			place = ""
			if line.event:
				place = f" ({line.event})"
			log.info(
				_("on air: {artist_and_title}{place}").format(
					artist_and_title=(artist_and_title(line)) or (line.location), place=place
				)
			)
		self.update(connection, play.start)

	def announce(self, kind: str, message: str) -> None:
		"""Un début ou une fin d'événement ou de séquence, dans le journal du binaire
		(https://github.com/dascritch/machincast/issues/153)."""
		log.info(_("{kind}: {message}").format(kind=logged(kind), message=logged(message)))

	def finished_play(self, connection: psycopg.Connection[TupleRow], play: Play, instant: datetime) -> None:
		"""Ajoute le passage au CSV de son jour, puis met à jour la page publique et la playlist."""
		for line in read_plays(connection, 1, play.id):
			path = csv_path(self.paths.csv, line.start.astimezone())
			self._output(connection, path, instant, functools.partial(self._add, path, line))
		self.update(connection, instant)

	def update(self, connection: psycopg.Connection[TupleRow], instant: datetime) -> None:
		"""Réécrit la page publique et la playlist depuis l'airplay."""
		lines = read_plays(connection, max(PREVIOUS_LIST + 1, PLAYLIST), ongoing_lender=self._lender)
		page = public_page(lines[: PREVIOUS_LIST + 1], self.metadata, instant)
		list_ = playlist(lines[:PLAYLIST])
		self._output(connection, self.paths.html, instant, lambda: _write(self.paths.html, page))
		self._output(connection, self.paths.pls, instant, lambda: _write(self.paths.pls, list_))

	@staticmethod
	def _add(path: Path, line: Line) -> None:
		check_writing(path)
		created_files.check(path)
		path.parent.mkdir(parents=True, exist_ok=True)
		new = not path.exists()
		file_encoding = "utf-8"
		if new:
			file_encoding = "utf-8-sig"
		with path.open("a", encoding=file_encoding, newline="") as file:
			if new:
				file.write(";".join(CSV_COLUMNS) + "\r\n")
			file.write(csv_line(line))
		if new:
			created_files.record([path])

	def _output(
		self, connection: psycopg.Connection[TupleRow], path: Path, instant: datetime, write: Callable[[], None]
	) -> None:
		try:
			write()
		except OSError as error:
			if path not in self._inaccessible_list:
				self._inaccessible_list.add(path)
				record(
					connection,
					"warning",
					INACCESSIBLE_OUTPUT,
					N_("{path}: {error}").format(path=path, error=error),
					instant,
				)
		else:
			self._inaccessible_list.discard(path)


@dataclass
class OutputsPublisher:
	"""Les sorties de la diffusion vues par le port de publication (machincast.player.publisher) : la connexion de
	lecture, qu'elles lisent, reste derrière cet adaptateur."""

	outputs: Outputs
	connection: psycopg.Connection[TupleRow]

	def lend(self, lender: int | None, instant: datetime | None = None) -> None:
		self.outputs.lend(self.connection, lender, instant)

	def started_play(self, play: Play) -> None:
		self.outputs.started_play(self.connection, play)

	def finished_play(self, play: Play, instant: datetime) -> None:
		self.outputs.finished_play(self.connection, play, instant)

	def announce(self, kind: str, message: str) -> None:
		self.outputs.announce(kind, message)

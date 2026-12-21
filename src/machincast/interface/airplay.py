"""Airplay récent, pour l'écran par défaut (https://github.com/dascritch/machincast/issues/23, spec § 8.1) et l'onglet
Airplay (https://github.com/dascritch/machincast/issues/244).

Lu avec le rôle de l'interface, qui lit l'airplay sans pouvoir l'écrire. L'écran ne le relit qu'à chaque changement de
sonore annoncé par la socket d'état, jamais en boucle (doc/fr/regles/interface.md). L'interface est privée : l'artiste
et le titre sont toujours affichés, même masqués.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

import psycopg
from psycopg.rows import TupleRow

from machincast.configuration import Metadata
from machincast.conversion import boolean_or_none, integer_or_none, text_or_none
from machincast.interface.queries import airplay as queries
from machincast.player.outputs import shown_text

WITHOUT_METADATA = Metadata(hide=False, public_text="")
"""Sans la configuration : rien n'est masqué, et sans texte public par défaut."""

HOURS = 12
"""Heures de l'airplay que montre l'onglet Airplay, sans réglage du compte."""
LAST_LIST = 10
"""Passages de l'airplay que montre l'onglet Antenne."""


@dataclass(frozen=True)
class DisplayedPlay:
	start: datetime
	end: datetime | None
	"""None pour le passage en cours."""
	duration: timedelta | None
	artist: str | None
	title: str | None
	event: str | None
	sequence: str | None
	bank: str | None
	without_incident: bool | None
	id_sound: int | None = None
	id_event: int | None = None
	sequence_id: int | None = None
	id_bank: int | None = None
	"""Les éléments du passage, pour ouvrir leur fiche (https://github.com/dascritch/machincast/issues/144) ; None
	pour un élément supprimé depuis."""
	location: str | None = None
	"""Chemin du fichier, ou adresse du stream, recopié au passage (https://github.com/dascritch/machincast/issues/344)."""
	public_text: str | None = None
	"""Ce que les auditeurs ont vu du passage, masquage appliqué (https://github.com/dascritch/machincast/issues/858)."""


def read_airplay(
	connection: psycopg.Connection[TupleRow],
	since: datetime | None = None,
	count: int | None = None,
	until: datetime | None = None,
	metadata: Metadata = WITHOUT_METADATA,
) -> list[DisplayedPlay]:
	"""Passages commencés depuis cet instant, et jusqu'à until s'il est donné
	(https://github.com/dascritch/machincast/issues/629), ou les derniers, du plus récent au plus ancien ; nombre au
	plus."""
	with connection.transaction():
		lines = queries.plays(connection, since, count, until)
	plays = []

	def read_line(line: tuple[object, ...]) -> None:
		start, end, duration, without_incident, artist, title, event, sequence, bank, *identifiers = line
		*identifiers, public_name, e_mask, q_mask, b_mask, s_mask = identifiers
		hidings = tuple(boolean_or_none(mask) for mask in (e_mask, q_mask, b_mask, s_mask))
		if not isinstance(start, datetime):
			return
		if isinstance(end, datetime):
			known_end = end
		else:
			known_end = None
		if isinstance(duration, timedelta):
			known_duration = duration
		else:
			known_duration = None
		plays.append(
			DisplayedPlay(
				start=start,
				end=known_end,
				duration=known_duration,
				artist=text_or_none(artist),
				title=text_or_none(title),
				event=text_or_none(event),
				sequence=text_or_none(sequence),
				bank=text_or_none(bank),
				without_incident=boolean_or_none(without_incident),
				id_sound=integer_or_none(identifiers[0]),
				id_event=integer_or_none(identifiers[1]),
				sequence_id=integer_or_none(identifiers[2]),
				id_bank=integer_or_none(identifiers[3]),
				location=text_or_none(identifiers[4]),
				public_text=shown_text(
					text_or_none(artist), text_or_none(title), text_or_none(public_name), hidings, metadata
				),
			)
		)

	for line in lines:
		read_line(line)
	return plays


def last_launch(connection: psycopg.Connection[TupleRow]) -> datetime | None:
	"""Le dernier lancement de Machin player, noté au log ; None s'il n'en a pas noté
	(https://github.com/dascritch/machincast/issues/674)."""
	with connection.transaction():
		line = queries.last_player_start(connection)
	if (line is None) or (not isinstance(line[0], datetime)):
		return None
	return line[0]

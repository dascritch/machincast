"""Airplay récent, pour l'écran par défaut (https://github.com/dascritch/machincast/issues/23, spec § 8.1) et l'onglet
Airplay (https://github.com/dascritch/machincast/issues/244).

Lu avec le rôle de l'interface, qui lit l'airplay sans pouvoir l'écrire. L'écran ne le relit qu'à chaque changement de
sonore annoncé par la socket d'état, jamais en boucle (doc/fr/regles/interface.md). L'interface est privée : l'artiste
et le titre sont toujours affichés, même masqués.
"""

from dataclasses import replace
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.configuration import Metadata
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.queries import airplay as queries
from machincast.player.outputs import shown_text

WITHOUT_METADATA = Metadata(hide=False, public_text="")
"""Sans la configuration : rien n'est masqué, et sans texte public par défaut."""

HOURS = 12
"""Heures de l'airplay que montre l'onglet Airplay, sans réglage du compte."""
LAST_LIST = 10
"""Passages de l'airplay que montre l'onglet Antenne."""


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
	for line in lines:
		start, end, duration, without_incident, artist, title, event, sequence, bank, *cited = line
		*cited, public_name, event_hides, sequence_hides, bank_hides, sound_hides = cited
		hidings = (event_hides, sequence_hides, bank_hides, sound_hides)
		public_text = shown_text(artist, title, public_name, hidings, metadata)
		play = DisplayedPlay(start, end, duration, artist, title, event, sequence, bank, without_incident, *cited)
		plays.append(replace(play, public_text=public_text))
	return plays


def last_launch(connection: psycopg.Connection[TupleRow]) -> datetime | None:
	"""Le dernier lancement de Machin player, noté au log ; None s'il n'en a pas noté
	(https://github.com/dascritch/machincast/issues/674)."""
	with connection.transaction():
		line = queries.last_player_start(connection)
	if (line is None) or (not isinstance(line[0], datetime)):
		return None
	return line[0]

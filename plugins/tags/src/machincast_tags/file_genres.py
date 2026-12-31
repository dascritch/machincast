"""Le genre écrit dans un fichier, posé en étiquette, dans Machin indexer
(https://github.com/dascritch/machincast/issues/1100).

Machin indexer lit déjà le genre, et le donne aux plugins au point « indexer.sound_detailed », une fois le fichier lu : le
plugin n'ouvre aucun fichier. La case de la fenêtre du plugin (machincast_tags.management) choisit le type qui le reçoit.
"""

import logging
from collections.abc import Callable, Mapping
from typing import Any

from machincast.database import SHORT_TEXT_LENGTH
from machincast.plugins.repository import Opener, Unreachable
from machincast_tags.file_genres_repository import FileGenresRepository
from machincast_tags.tag import cleaned
from machincast_tags.texts import t

log = logging.getLogger(__name__)


def detailed(open_genres: Opener[FileGenresRepository]) -> Callable[[Mapping[str, Any]], None]:
	"""Dans le fil des plugins de Machin indexer : son dépôt, ouvert sur sa propre connexion."""

	def read(data: Mapping[str, Any]) -> None:
		genre = cleaned(str(data["metadata"].get("genre", "")))[:SHORT_TEXT_LENGTH]
		if genre == "":
			return
		try:
			with open_genres() as genres:
				tag(genres, data["sound"], genre)
		except Unreachable as error:
			log.error(t("Tags: {error}").format(error=error))

	return read


def tag(genres: FileGenresRepository, sound: int, genre: str) -> None:
	"""Un genre déjà repris, aux majuscules près, est laissé : son étiquette a pu être retirée à la main."""
	taken = (genres.taken(sound)) or ("")
	if taken.lower() != genre.lower():
		genres.take(sound, genre)

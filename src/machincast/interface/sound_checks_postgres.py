"""L'adaptateur des vérifications demandées depuis l'interface (https://github.com/dascritch/machincast/issues/1159) : le code de l'indexeur, et son rôle en
base."""

import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import psycopg
from psycopg.rows import TupleRow

from machincast.clock import Clock
from machincast.database import Role, open_connection
from machincast.i18n import _
from machincast.indexer.check import check_sounds
from machincast.indexer.decoding import UnavailableDecoder, check_file
from machincast.interface.queries import sounds as queries
from machincast.interface.sound_checks_repository import Audited, CheckedSound, ImpossibleCheck


@dataclass(frozen=True)
class PostgresSoundChecks:
	"""Chaque vérification a sa propre connexion, ouverte dans le fil qui la demande."""

	socket: Path
	database: str
	clock: Clock

	def check(self, sounds: Sequence[int], silence_threshold: float, stop: threading.Event) -> list[CheckedSound]:
		with self._indexing() as connection:
			check_sounds(
				connection,
				check_file,
				identifiers=sounds,
				stop=stop,
				silence_threshold=silence_threshold,
				clock=self.clock,
			)
			return queries.checked(connection, sounds)

	def audit(self, sound: int, silence_threshold: float, stop: threading.Event) -> Audited:
		return self._audit(sound, silence_threshold, stop, force=False)

	def audit_again(self, sound: int, silence_threshold: float, stop: threading.Event) -> Audited:
		return self._audit(sound, silence_threshold, stop, force=True)

	def _audit(self, sound: int, silence_threshold: float, stop: threading.Event, *, force: bool) -> Audited:
		with self._indexing() as connection:
			report = check_sounds(
				connection,
				check_file,
				full_audit=True,
				identifiers=[sound],
				silence_threshold=silence_threshold,
				force=force,
				clock=self.clock,
				stop=stop,
			)
			found = queries.checked(connection, [sound])
		if found == []:
			raise ImpossibleCheck(_("the sound is no longer in the database"))
		return Audited(found[0], already=report.already_audited != [])

	@contextmanager
	def _indexing(self) -> Iterator[psycopg.Connection[TupleRow]]:
		"""Une connexion au rôle de l'indexeur, le temps d'une vérification."""
		try:
			with open_connection(self.socket, self.database, Role.INDEXING) as connection:
				yield connection
		except (UnavailableDecoder, psycopg.Error) as error:
			raise ImpossibleCheck(str(error)) from error

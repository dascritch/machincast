"""Ce que le plugin répond au point « grid.event_metadata » (https://github.com/dascritch/machincast/issues/649).

Le point est demandé à chaque publication d'un événement, par le push ou un calendrier exporté : le catalogue répond
de mémoire. Il relit les champs et les valeurs des émissions et des spéciaux au plus tous les LIFETIME secondes, à sa
première réponse qui suit, et aussitôt après un enregistrement dans l'interface (forget). Une base injoignable garde le
catalogue qu'il avait.

- Sans événement : chaque champ, avec la valeur de la radio, vide sans elle.
- Pour une émission ou un spécial : la valeur de chaque champ, sinon, pour un champ qui la prend, celle de la radio ;
  un champ sans valeur n'y est pas. Rien pour un autre événement.
"""

import logging
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

import psycopg

from machincast_metadata import queries
from machincast_metadata.fields import Field, read_fields
from machincast_metadata.texts import t

log = logging.getLogger(__name__)

LIFETIME = 30.0
"""Secondes pendant lesquelles le catalogue répond sans relire la base."""


@dataclass(frozen=True)
class Known:
	fields: tuple[Field, ...] = ()
	events: dict[int, dict[str, str]] = field(default_factory=dict)
	"""Les valeurs de chaque émission ou spécial, par nom de champ."""


def texts(value: object) -> dict[str, str]:
	"""Les valeurs, en texte, d'un objet lu en base ; le reste est ignoré."""
	found: dict[str, str] = {}
	if isinstance(value, Mapping):
		for name, text in value.items():
			if (isinstance(name, str)) and (isinstance(text, str)) and (text != ""):
				found[name] = text
	return found


class Catalogue:
	def __init__(self, connect: Callable[[], queries.Connection], clock: Callable[[], float] = time.monotonic) -> None:
		self.connect = connect
		self.clock = clock
		self.known = Known()
		self._read_at: float | None = None
		self._lock = threading.Lock()

	def reload(self) -> None:
		"""Relit la base ; injoignable, le catalogue garde ce qu'il avait, et réessaie à sa prochaine réponse."""
		with self._lock:
			self._read_at = self.clock()
			try:
				with self.connect() as connection, connection.transaction():
					fields = tuple(read_fields(connection))
					events = {}
					for event, _priority, values in queries.event_values(connection):
						events[int(event)] = texts(values)
			except psycopg.Error as error:
				log.error(t("metadata: unreadable: {error}").format(error=error))
				self._read_at = None
				return
			self.known = Known(fields, events)

	def forget(self) -> None:
		"""La prochaine réponse relit la base : un événement, ou les réglages, viennent d'être enregistrés."""
		self._read_at = None

	def answer(self, data: Mapping[str, Any]) -> dict[str, str]:
		"""Les champs et la valeur de la radio, sans événement ; les métadonnées d'une émission ou d'un spécial."""
		if (self._read_at is None) or (self.clock() - self._read_at >= LIFETIME):
			self.reload()
		known = self.known
		event = data.get("event")
		found: dict[str, str] = {}
		if event is None:
			for chosen in known.fields:
				found[chosen.name] = chosen.value
			return found
		values = known.events.get(int(event))
		if values is None:
			return found
		for chosen in known.fields:
			value = values.get(chosen.name, "")
			if (value == "") and (chosen.inherit):
				value = chosen.value
			if value != "":
				found[chosen.name] = value
		return found

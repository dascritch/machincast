"""Adaptateur PostgreSQL du port des genres (https://github.com/dascritch/machincast/issues/913).

Les genres et les couleurs des priorités sont dans les tables du plugin ; le genre d'un événement dans sa colonne
properties, sous la clé du plugin, sans toucher aux autres clés.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg

from machincast.configuration import Database
from machincast.database import Role, open_connection
from machincast_color_the_shows.genres_repository import GenresRepository, Opener, Unreachable

Connection = psycopg.Connection[Any]
KEY = "color_the_shows"
"""La clé du plugin, dans la colonne properties des événements."""
ROLES = {"Machin_interface": Role.INTERFACE, "Machin_webserver": Role.INTRANET, "Machin_player": Role.PLAYBACK}
"""Les binaires qui montrent les couleurs, et leur rôle en base."""


def opener(database: Database, executable: str) -> Opener:
	"""De quoi ouvrir le dépôt sur la base de production, au rôle de ce binaire ; à sa fermeture, la connexion valide ce qui
	est écrit, ou l'annule sur une erreur."""

	@contextmanager
	def opened() -> Iterator[GenresRepository]:
		try:
			with open_connection(database.socket, database.production, ROLES[executable]) as connection:
				yield PostgresGenres(connection)
		except psycopg.Error as error:
			raise Unreachable(str(error)) from error

	return opened


class PostgresGenres:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, ou de la liste."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def genres(self) -> list[tuple[int, str, str]]:
		"""Les genres, par nom : identifiant, nom et couleur."""
		found = []
		for identifier, name, colour in self._connection.execute(
			"SELECT id, name, colour FROM color_the_shows__genres ORDER BY lower(name), id"
		).fetchall():
			found.append((int(identifier), str(name), str(colour)))
		return found

	def priorities(self) -> dict[str, str]:
		"""La couleur de chaque priorité qui en a une."""
		found = {}
		for priority, colour in self._connection.execute(
			"SELECT priority::text, colour FROM color_the_shows__priorities"
		).fetchall():
			found[str(priority)] = str(colour)
		return found

	def event_genres(self) -> dict[int, int]:
		"""Le genre de chaque événement qui en a un."""
		found = {}
		for event, genre in self._connection.execute(
			"SELECT id, (properties -> %s ->> 'genre')::bigint FROM events WHERE properties -> %s ->> 'genre' IS NOT NULL",
			(KEY, KEY),
		).fetchall():
			found[int(event)] = int(genre)
		return found

	def event_genre(self, event: int) -> int | None:
		found = self._connection.execute(
			"SELECT (properties -> %s ->> 'genre')::bigint FROM events WHERE id = %s", (KEY, event)
		).fetchone()
		if (found is None) or (found[0] is None):
			return None
		return int(found[0])

	def write_genre(self, event: int, genre: int | None) -> None:
		"""Le genre de l'événement ; sans genre, la clé du plugin quitte ses propriétés."""
		if genre is None:
			self._connection.execute("UPDATE events SET properties = properties - %s WHERE id = %s", (KEY, event))
			return
		self._connection.execute(
			"UPDATE events SET properties = properties || jsonb_build_object(%s::text, jsonb_build_object('genre', %s::bigint))"
			" WHERE id = %s",
			(KEY, genre, event),
		)

	def save(self, kept: list[tuple[int | None, str, str]], priority_colours: dict[str, str]) -> None:
		"""Les genres tels qu'ils sont réglés, identifiant, nom et couleur, un nouveau sans identifiant ; ceux qui manquent
		partent, et les événements qui les avaient perdent leur genre. Puis la couleur de chaque priorité. À appeler dans
		une transaction."""
		kept_list = []
		for identifier, _name, _colour in kept:
			if identifier is not None:
				kept_list.append(identifier)
		self._connection.execute(
			"UPDATE events SET properties = properties - %s"
			" WHERE properties -> %s ->> 'genre' IS NOT NULL AND NOT (properties -> %s ->> 'genre')::bigint = ANY(%s)",
			(KEY, KEY, KEY, kept_list),
		)
		self._connection.execute("DELETE FROM color_the_shows__genres WHERE NOT id = ANY(%s)", (kept_list,))
		# Deux genres qui échangent leurs noms : les noms passent d'abord par des valeurs uniques, sans conflit.
		for identifier, _name, _colour in kept:
			if identifier is not None:
				self._connection.execute(
					"UPDATE color_the_shows__genres SET name = '#' || id::text WHERE id = %s", (identifier,)
				)
		for identifier, name, colour in kept:
			if identifier is None:
				self._connection.execute(
					"INSERT INTO color_the_shows__genres (name, colour) VALUES (%s, %s)", (name, colour)
				)
			else:
				self._connection.execute(
					"UPDATE color_the_shows__genres SET name = %s, colour = %s WHERE id = %s",
					(name, colour, identifier),
				)
		for priority, colour in priority_colours.items():
			self._connection.execute(
				"UPDATE color_the_shows__priorities SET colour = %s WHERE priority = %s::event_priority",
				(colour, priority),
			)

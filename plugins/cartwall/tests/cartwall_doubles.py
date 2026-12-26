"""Les comptes, les cibles et les boutons d'un scénario du cartouchier
(https://github.com/dascritch/machincast/issues/912) : en mémoire, c'est aussi la doublure du port
(machincast_cartwall.buttons_repository) ; en base, les mêmes préparations, en SQL."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from typing import Any, Protocol

import psycopg
from machincast_cartwall.buttons import Button, Fields, target_kind
from machincast_cartwall.buttons_repository import ButtonsRepository

from machincast.plugins.repository import Unreachable


class Scene(Protocol):
	"""Ce qu'un scénario prépare, en mémoire ou en base."""

	def add_account(self, name: str) -> int: ...

	def account(self, name: str) -> int: ...

	def add_target(self, kind: str, name: str, *, no_repeat: bool = False) -> int:
		"""Une séquence, une banque, un secours ou un feed ; no_repeat, une banque « ne pas répéter »."""
		...

	def target(self, kind: str, name: str) -> int: ...

	def delete_target(self, kind: str, name: str) -> None: ...

	def play_from(self, bank: str) -> None:
		"""Le sonore à l'antenne vient de cette banque."""
		...


@dataclass(frozen=True)
class _Target:
	kind: str
	id: int
	name: str
	no_repeat: bool
	deleted: bool = False


@dataclass(frozen=True)
class _Kept:
	id: int
	account: int
	fields: Fields


class InMemoryButtons:
	"""Des boutons, dans l'ordre de chaque compte."""

	def __init__(self) -> None:
		self._accounts: dict[int, str] = {}
		self._targets: list[_Target] = []
		self._kept: list[_Kept] = []
		self._last = 0
		self._on_air: int | None = None
		self.reachable = True

	@contextmanager
	def opened(self) -> Iterator[ButtonsRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self

	# ─── Ce que prépare un scénario ────────────────────────

	def add_account(self, name: str) -> int:
		identifier = len(self._accounts) + 1
		self._accounts[identifier] = name
		return identifier

	def account(self, name: str) -> int:
		return {known: identifier for identifier, known in self._accounts.items()}[name]

	def add_target(self, kind: str, name: str, *, no_repeat: bool = False) -> int:
		identifier = len([target for target in self._targets if target.kind == kind]) + 1
		self._targets.append(_Target(kind, identifier, name, no_repeat))
		return identifier

	def target(self, kind: str, name: str) -> int:
		(found,) = [target.id for target in self._targets if (target.kind, target.name) == (kind, name)]
		return found

	def delete_target(self, kind: str, name: str) -> None:
		for rank, target in enumerate(self._targets):
			if (target.kind, target.name) == (kind, name):
				self._targets[rank] = replace(target, deleted=True)

	def play_from(self, bank: str) -> None:
		self._on_air = self.target("bank", bank)

	# ─── Le port ───────────────────────────────────────────

	def accounts(self) -> list[tuple[int, str]]:
		return sorted(self._accounts.items(), key=lambda account: account[1])

	def targets(self, kind: str) -> list[tuple[int, str]]:
		found = [(target.id, target.name) for target in self._targets if (target.kind == kind) and (not target.deleted)]
		return sorted(found, key=lambda target: target[1])

	def buttons_of(self, user: str) -> list[Button]:
		if user not in self._accounts.values():
			return []
		return self.buttons_of_account(self.account(user))

	def buttons_of_account(self, account: int) -> list[Button]:
		return [self._button(kept) for kept in self._kept if kept.account == account]

	def _button(self, kept: _Kept) -> Button:
		fields = kept.fields
		button = Button(kept.id, fields.label, fields.colour, fields.action, fields.target, fields.blank)
		for target in self._targets:
			if (target.kind, target.id) == (target_kind(fields.action), fields.target):
				repeated = (target.kind == "bank") and (target.no_repeat) and (target.id == self._on_air)
				button = replace(button, target_name=target.name, deleted=target.deleted, repeated=repeated)
		return button

	def add(self, account: int, fields: Fields) -> int:
		self._last += 1
		self._kept.append(_Kept(self._last, account, fields))
		return self._last

	def replace(self, button: int, fields: Fields) -> None:
		self._kept = [replace(kept, fields=fields) if kept.id == button else kept for kept in self._kept]

	def remove(self, button: int) -> None:
		self._kept = [kept for kept in self._kept if kept.id != button]

	def move(self, button: int, offset: int) -> None:
		(moved,) = [kept for kept in self._kept if kept.id == button]
		row = [kept for kept in self._kept if kept.account == moved.account]
		rank = row.index(moved) + offset
		if 0 <= rank < len(row):
			row.remove(moved)
			row.insert(rank, moved)
			self._kept = [kept for kept in self._kept if kept.account != moved.account] + row


TABLES = {
	"bank": ("banks", "internal_name"),
	"sequence": ("sequences", "internal_name"),
	"fallback": ("events", "internal_name"),
	"feed": ("feeds", "name"),
}


class Base:
	"""Les mêmes préparations, dans une base PostgreSQL."""

	def __init__(self, connection: psycopg.Connection[Any]) -> None:
		self.connection = connection

	def _one(self, query: str, values: tuple[object, ...]) -> int:
		found = self.connection.execute(query, values).fetchone()
		assert found is not None, values
		return int(found[0])

	def add_account(self, name: str) -> int:
		return self._one(
			"INSERT INTO api_users (name, password_hash, role) VALUES (%s, 'scrypt$aucun', 'actions') RETURNING id",
			(name,),
		)

	def account(self, name: str) -> int:
		return self._one("SELECT id FROM api_users WHERE name = %s", (name,))

	def add_target(self, kind: str, name: str, *, no_repeat: bool = False) -> int:
		if kind == "bank":
			return self._one(
				"INSERT INTO banks (internal_name, mode, no_repeat) VALUES (%s, 'sequential', %s) RETURNING id",
				(name, no_repeat),
			)
		query = {
			"sequence": "INSERT INTO sequences (internal_name) VALUES (%s) RETURNING id",
			"fallback": "INSERT INTO events (internal_name, priority) VALUES (%s, 'fallback') RETURNING id",
			"feed": "INSERT INTO feeds (name, url) VALUES (%s, 'https://flux.radio.lan/studio') RETURNING id",
		}[kind]
		return self._one(query, (name,))

	def target(self, kind: str, name: str) -> int:
		table, column = TABLES[kind]
		return self._one(f"SELECT id FROM {table} WHERE {column} = %s", (name,))

	def delete_target(self, kind: str, name: str) -> None:
		table, column = TABLES[kind]
		self.connection.execute(f"UPDATE {table} SET deleted_at = clock_timestamp() WHERE {column} = %s", (name,))

	def play_from(self, bank: str) -> None:
		self.connection.execute(
			"INSERT INTO airplay (play_id, bank_id, title) VALUES (gen_random_uuid(), %s, 'Jingle')",
			(self.target("bank", bank),),
		)

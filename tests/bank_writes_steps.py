"""Étapes partagées : ce que l'interface écrit dans les listes de sonores des banques, et en combien de requêtes, comme
pour les fichiers déposés (https://github.com/dascritch/machincast/issues/780). Chargé comme greffon pytest par
tests/conftest.py."""

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

import psycopg
import pytest
from psycopg.rows import TupleRow
from pytest_bdd import parsers, then, when

from tests.interface_steps import NAME, Connection

WRITES = re.compile(r"(INSERT INTO|UPDATE|DELETE FROM) bank_sounds\b")
BY_FILE = re.compile(r"INSERT INTO sounds\b|SELECT .* FROM sounds WHERE location")


@dataclass
class BankWrites:
	count: int = 0
	"""Les requêtes qui ont écrit dans bank_sounds, une par ligne pour un executemany."""
	by_file: int = 0
	"""Celles qui ont cherché ou créé des sonores par leur fichier."""
	places: dict[object, object] = field(default_factory=dict)
	"""La place en base de chaque ligne de la banque notée, par le titre de son sonore."""

	def note(self, query: object, times: int) -> None:
		if WRITES.match(str(query)):
			self.count += times
		if BY_FILE.match(str(query)):
			self.by_file += times


@pytest.fixture
def bank_writes() -> Iterator[BankWrites]:
	yield BankWrites()


def _places(database: Connection, name: str) -> dict[object, object]:
	"""ctid change quand la ligne est réécrite, même à l'identique."""
	found = database.execute(
		"SELECT s.title, bs.ctid::text FROM bank_sounds bs JOIN banks b ON b.id = bs.bank_id"
		" JOIN sounds s ON s.id = bs.sound_id WHERE b.internal_name = %s",
		(name,),
	).fetchall()
	return dict(found)


@when("je compte les écritures dans les listes de sonores des banques")
@when("je compte les requêtes qui cherchent ou créent des sonores par leur fichier")
def count_writes(bank_writes: BankWrites, monkeypatch: pytest.MonkeyPatch) -> None:
	execute, executemany = psycopg.Cursor.execute, psycopg.Cursor.executemany

	def counted(cursor: psycopg.Cursor[TupleRow], query: object, *arguments: object, **options: object) -> object:
		bank_writes.note(query, 1)
		return execute(cursor, query, *arguments, **options)  # type: ignore[arg-type]

	def counted_many(cursor: psycopg.Cursor[TupleRow], query: object, lines: Sequence[Sequence[object]]) -> None:
		bank_writes.note(query, len(lines))
		executemany(cursor, query, lines)  # type: ignore[arg-type]

	monkeypatch.setattr(psycopg.Cursor, "execute", counted)
	monkeypatch.setattr(psycopg.Cursor, "executemany", counted_many)


@then(
	parsers.re(r"(?P<count>\d+) requêtes? (?:a|ont) écrit dans les listes de sonores des banques"),
	converters={"count": int},
)
def written_in(bank_writes: BankWrites, count: int) -> None:
	assert bank_writes.count == count


@then(parsers.parse("{count:d} requêtes ont cherché ou créé des sonores par leur fichier"))
def queried_by_file(bank_writes: BankWrites, count: int) -> None:
	assert bank_writes.by_file == count


@when(parsers.parse("je note les lignes des sonores de la banque « {name} » en base"))
def note_lines(bank_writes: BankWrites, empty_database: Connection, name: str) -> None:
	bank_writes.places = _places(empty_database, name)


@then(parsers.re(r"les lignes réécrites de la banque « (?P<name>[^»]+) » sont celles de (?P<titles>aucun sonore|«.+)"))
def rewritten_lines(bank_writes: BankWrites, empty_database: Connection, name: str, titles: str) -> None:
	rewritten = []
	for title, place in _places(empty_database, name).items():
		if bank_writes.places[title] != place:
			rewritten.append(str(title))
	assert sorted(rewritten) == sorted(NAME.findall(titles))

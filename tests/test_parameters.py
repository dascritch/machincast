"""Scénarios des paramètres en base, de leurs secrets chiffrés et de leur import depuis machincast.toml
(https://github.com/dascritch/machincast/issues/123).

Les écritures passent par le rôle de l'interface, les lectures par celui de la diffusion, sur la base de test ; seule
la vérification du chiffrement lit la colonne secret, avec le compte propriétaire.
"""

import json
import logging
import os
import re
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import created_files, parameters_file
from machincast.configuration import load
from machincast.database import Role, open_connection
from machincast.parameters_file import import_parameters
from machincast.shared import parameters
from machincast.shared.parameters import MissingSecretKey, Parameter, WrongSecretKey
from tests.database_fixtures import configuration_test, sample_database_parameters

scenarios("parameters.feature")

Owner = psycopg.Connection[tuple[object, ...]]


@dataclass
class Context:
	owner: Owner | None = None
	read: Parameter | None = None
	error: Exception | None = None
	day: date = date(2026, 12, 1)
	path: Path | None = None
	secret_values: dict[str, str] = field(default_factory=dict)


@pytest.fixture
def context() -> Context:
	return Context()


def _write(identity: tuple[str, str], public: dict[str, Any], secret: dict[str, Any], key: str | None) -> None:
	with open_connection(*sample_database_parameters(), Role.INTERFACE) as connection, connection.transaction():
		parameters.write(connection, identity, public, secret, key)


def _read(scope: str, name: str, key: str | None) -> Parameter | None:
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection, connection.transaction():
		return parameters.read(connection, scope, name, key)


def _parts(datatable: list[list[str]]) -> tuple[dict[str, Any], dict[str, Any]]:
	public: dict[str, Any] = {}
	secret: dict[str, Any] = {}
	for part, key, value in datatable[1:]:
		if part == "public":
			public[key] = value
		else:
			secret[key] = value
	return public, secret


def _rows(found: Parameter) -> list[list[str]]:
	"""Les réglages puis les secrets, chacun par ordre alphabétique : jsonb range ses clés à sa façon."""
	rows = [["partie", "clé", "valeur"]]
	for part, values in (("public", found.public), ("secret", found.secret)):
		for key in sorted(values):
			rows.append([part, key, str(values[key])])
	return rows


# ─── Étant donné ───────────────────────────────────────────


@given("une base de test vide")
def database(context: Context, empty_database: Owner) -> None:
	context.owner = empty_database


@given(
	parsers.parse(
		"le paramètre « {scope} »/« {name} » enregistré avec la clé « {key} », et le secret « {secret} » = « {value} »"
	)
)
def saved(scope: str, name: str, key: str, secret: str, value: str) -> None:
	_write((scope, name), {}, {secret: value}, key)


@given(parsers.parse("le jour du « {day} »"))
def today(context: Context, day: str) -> None:
	context.day = date.fromisoformat(day)


@given("un fichier de configuration valide, complété de :")
def completed_file(context: Context, tmp_path: Path, docstring: str) -> None:
	path = tmp_path / "machincast.toml"
	text = configuration_test().path.read_text(encoding="utf-8")
	path.write_text(f"{text}\n{docstring}\n", encoding="utf-8")
	created_files.use(path)
	context.path = path


@given(parsers.parse('la clé "{key}" du fichier vaut "{value}"'))
def file_key(context: Context, key: str, value: str) -> None:
	assert context.path is not None
	*sections, name = key.split(".")
	text = context.path.read_text(encoding="utf-8")
	header = f"[{'.'.join(sections)}]"
	start = text.index(header)
	following = re.compile(rf"^{re.escape(name)} = .*$", re.MULTILINE)
	found = following.search(text, start)
	assert found is not None, key
	context.path.write_text(f'{text[: found.start()]}{name} = "{value}"{text[found.end() :]}', encoding="utf-8")


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("l'interface enregistre le paramètre « {scope} »/« {name} » avec la clé « {key} » :"))
def interface_writes(scope: str, name: str, key: str, datatable: list[list[str]]) -> None:
	public, secret = _parts(datatable)
	_write((scope, name), public, secret, key)


@when(
	parsers.parse("l'interface retire le secret « {secret} » du paramètre « {scope} »/« {name} » avec la clé « {key} »")
)
def interface_removes(scope: str, name: str, secret: str, key: str) -> None:
	_write((scope, name), {}, {secret: None}, key)


@when(parsers.parse("la diffusion lit le paramètre « {scope} »/« {name} » avec la clé « {key} »"))
def player_reads(context: Context, scope: str, name: str, key: str) -> None:
	try:
		context.read = _read(scope, name, key)
	except WrongSecretKey as error:
		context.error = error


@when(
	parsers.parse(
		"l'interface enregistre, sans clé, le paramètre « {scope} »/« {name} » avec le secret « {secret} » = « {value} »"
	)
)
def interface_writes_secret_without_key(context: Context, scope: str, name: str, secret: str, value: str) -> None:
	try:
		_write((scope, name), {}, {secret: value}, None)
	except MissingSecretKey as error:
		context.error = error


@when(parsers.parse("l'interface enregistre, sans clé, le paramètre « {scope} »/« {name} » avec l'adresse « {url} »"))
def interface_writes_without_key(scope: str, name: str, url: str) -> None:
	_write((scope, name), {"url": url}, {}, None)


@when(parsers.parse("l'interface supprime le paramètre « {scope} »/« {name} »"))
def interface_deletes(scope: str, name: str) -> None:
	with open_connection(*sample_database_parameters(), Role.INTERFACE) as connection, connection.transaction():
		parameters.delete(connection, scope, name)


@given("l'installation a importé les paramètres du fichier dans la base de test")
@when("l'installation importe les paramètres du fichier dans la base de test")
def imports(context: Context) -> None:
	assert context.path is not None
	with open_connection(*sample_database_parameters(), Role.INTERFACE) as connection:
		import_parameters(connection, load(context.path), context.day)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la colonne secret de « {scope} »/« {name} » ne contient pas « {text} »"))
def encrypted(context: Context, scope: str, name: str, text: str) -> None:
	assert context.owner is not None
	line = context.owner.execute(
		"SELECT secret FROM parameters WHERE scope = %s AND name = %s", (scope, name)
	).fetchone()
	assert line is not None
	secret = line[0]
	assert isinstance(secret, bytes)
	assert secret != b""
	assert text.encode() not in secret


@then(parsers.parse("la diffusion lit le paramètre « {scope} »/« {name} » avec la clé « {key} » :"))
def player_reads_table(scope: str, name: str, key: str, datatable: list[list[str]]) -> None:
	found = _read(scope, name, key)
	assert found is not None
	assert _rows(found) == datatable


@then(parsers.parse("la diffusion lit le paramètre « {scope} »/« {name} » avec la clé du fichier :"))
def player_reads_with_file_key(context: Context, scope: str, name: str, datatable: list[list[str]]) -> None:
	assert context.path is not None
	key = load(context.path).parameters.key
	player_reads_table(scope, name, str(key), datatable)


@then("la lecture échoue : la clé de chiffrement ne lit pas les secrets")
def wrong_key(context: Context) -> None:
	assert isinstance(context.error, WrongSecretKey), context.error
	assert "parameters.key" in str(context.error)


@then("l'enregistrement est refusé : il manque la clé parameters.key de machincast.toml")
def missing_key(context: Context) -> None:
	assert isinstance(context.error, MissingSecretKey), context.error
	assert "parameters.key" in str(context.error)


@then(
	parsers.parse(
		"la diffusion lit, sans clé, le paramètre « {scope} »/« {name} » avec l'adresse « {url} », sans secret"
	)
)
def player_reads_without_key(scope: str, name: str, url: str) -> None:
	found = _read(scope, name, None)
	assert found is not None
	assert (found.public, found.secret, found.has_secret) == ({"url": url}, {}, False)


@then(parsers.parse("la base refuse le paramètre de portée « {scope} », de nom « {name} », aux réglages {public}"))
def refused(context: Context, scope: str, name: str, public: str) -> None:
	assert context.owner is not None
	with pytest.raises(psycopg.errors.CheckViolation):
		context.owner.execute(
			"INSERT INTO parameters (scope, name, public) VALUES (%s, %s, %s::jsonb)",
			(scope, name, json.dumps(json.loads(public))),
		)


@then(parsers.parse("la portée « {scope} » n'a plus de paramètre"))
def no_parameter(scope: str) -> None:
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection, connection.transaction():
		assert parameters.read_scope(connection, scope, None) == []


@then(parsers.parse("le fichier ne contient plus « {text} »"))
def file_without(context: Context, text: str) -> None:
	assert context.path is not None
	assert text not in context.path.read_text(encoding="utf-8")


@then(parsers.parse("le fichier contient « {text} »"))
def file_with(context: Context, text: str) -> None:
	assert context.path is not None
	assert text in context.path.read_text(encoding="utf-8")


@then("la section [parameters.push.rds_fm.secret] du fichier est :")
def secret_section(context: Context, docstring: str) -> None:
	assert context.path is not None
	text = context.path.read_text(encoding="utf-8")
	section = text[text.index("[parameters.push.rds_fm.secret]") :]
	following = section.find("\n[", 1)
	if following >= 0:
		section = section[:following]
	assert section.strip() == docstring.strip(), section


@then("le fichier est dans la liste des fichiers de MachinCast")
def listed(context: Context) -> None:
	assert context.path is not None
	assert created_files.listed(context.path)


@then("le fichier a une clé parameters.key de 64 caractères")
def generated_key(context: Context) -> None:
	assert context.path is not None
	with context.path.open("rb") as file:
		document = tomllib.load(file)
	assert len(document["parameters"]["key"]) == 64


# ─── Relecture au démarrage ────────────────────────────────

ROLES = {"Machin player": Role.PLAYBACK, "Machin interface": Role.INTERFACE}


def _updated_at(context: Context, scope: str, name: str) -> object:
	assert context.owner is not None
	line = context.owner.execute(
		"SELECT updated_at FROM parameters WHERE scope = %s AND name = %s", (scope, name)
	).fetchone()
	assert line is not None
	return line[0]


@given(parsers.parse("la ligne de « {scope} »/« {name} » date d'avant le fichier"))
def row_older(context: Context, scope: str, name: str) -> None:
	assert (context.owner is not None) and (context.path is not None)
	modified = datetime.fromtimestamp(context.path.stat().st_mtime).astimezone()
	context.owner.execute(
		"UPDATE parameters SET updated_at = %s WHERE scope = %s AND name = %s",
		(modified - timedelta(hours=1), scope, name),
	)


@given("le fichier date d'hier")
def file_yesterday(context: Context) -> None:
	assert context.path is not None
	yesterday = (datetime.now() - timedelta(days=1)).timestamp()
	os.utime(context.path, (yesterday, yesterday))


@given("le fichier ne peut pas être écrit par le programme")
def unwritable(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(parameters_file, "writable", lambda _path: False)


@given(parsers.parse("l'interface enregistre le paramètre « {scope} »/« {name} » avec la clé « {key} » :"))
def interface_wrote(scope: str, name: str, key: str, datatable: list[list[str]]) -> None:
	interface_writes(scope, name, key, datatable)


@when(parsers.re(r"(?P<program>Machin player|Machin interface) démarre avec ce fichier"))
def starts(context: Context, caplog: pytest.LogCaptureFixture, program: str) -> None:
	assert context.path is not None
	if context.owner is not None:
		found = context.owner.execute("SELECT updated_at FROM parameters ORDER BY scope, name").fetchall()
		context.secret_values["dates"] = str(found)
	caplog.set_level(logging.INFO)
	with open_connection(*sample_database_parameters(), ROLES[program]) as connection:
		parameters_file.reread(connection, load(context.path), context.day)


@then(parsers.parse("la ligne de « {scope} »/« {name} » n'a pas été réécrite"))
def not_rewritten(context: Context, scope: str, name: str) -> None:
	assert context.owner is not None
	found = context.owner.execute("SELECT updated_at FROM parameters ORDER BY scope, name").fetchall()
	assert str(found) == context.secret_values["dates"]


@then(parsers.parse("le journal avertit : « {first} » et « {second} »"))
def warned(caplog: pytest.LogCaptureFixture, first: str, second: str) -> None:
	found = []
	for record in caplog.records:
		if (record.levelno == logging.WARNING) and (first in record.getMessage()) and (second in record.getMessage()):
			found.append(record.getMessage())
	assert found != [], caplog.text

"""Étapes des scénarios de lecture des tags (https://github.com/dascritch/machincast/issues/8).

Les étapes des fichiers, des sonores en base et du passage de l'indexeur sont dans tests/indexing_steps.py.
"""

import json
from pathlib import Path

import gi
import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.database import SHORT_TEXT_LENGTH
from machincast.indexer.decoding import Check, FileState
from machincast.indexer.tags import Tags, extract
from tests.indexing_steps import read_tags_in_database as read
from tests.sounds import generate_sound
from tests.tag_files import written_file

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

scenarios("tags.feature")

Connection = psycopg.Connection[tuple[object, ...]]
JSON = r"(?P<object_>\{.*\})"


def tags_list(text: str) -> Gst.TagList:
	Gst.init(None)
	list_ = Gst.TagList.new_from_string(text)
	assert list_ is not None, f"tags illisibles : {text}"
	return list_


# ─── Lecture ───────────────────────────────────────────────


@given(parsers.parse("les tags « {text} »"), target_fixture="list_")
def provided_tags(text: str) -> Gst.TagList:
	return tags_list(text)


@given("des tags dont l'artiste et le titre font 300 caractères", target_fixture="list_")
def long_tags() -> Gst.TagList:
	return tags_list(f'taglist, artist=(string)"{"a" * 300}", title=(string)"{"t" * 300}"')


@when("j'extrais ces tags", target_fixture="tags")
def extract_tags(list_: Gst.TagList) -> Tags:
	return extract(list_)


@given(
	parsers.re(r"un fichier (?P<sound_format>\w+) dont l'artiste est « (?P<artist>.+) » et le titre « (?P<title>.+) »"),
	target_fixture="file",
)
def file_with_texts(tmp_path: Path, sound_format: str, artist: str, title: str) -> Path:
	"""Écrit par GStreamer, donc en UTF-8 dans le format demandé."""
	return generate_sound(
		sound_format,
		tmp_path / f"textes.{sound_format}",
		tags=f'taglist, artist=(string)"{artist}", title=(string)"{title}"',
	)


@given(
	parsers.re(
		r"un fichier dont les tags « (?P<artist>.+) » et « (?P<title>.+) » sont écrits en (?P<charset>[\w-]+)"
		r" dans (?:un |des )(?P<form>.+)"
	),
	target_fixture="file",
)
def file_with_written_tags(tmp_path: Path, artist: str, title: str, charset: str, form: str) -> Path:
	return written_file(tmp_path, form, charset, artist, title)


@given(parsers.parse("GST_TAG_ENCODING de l'exploitant est « {name} »"))
def operator_charset(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
	monkeypatch.setenv("GST_TAG_ENCODING", name)


@then("le fichier est sain")
def healthy(result: Check) -> None:
	assert isinstance(result, Check), result
	assert result.state is FileState.HEALTHY, result.problem


@then(parsers.parse("le titre lu n'est pas « {title} »"))
def title_not_fetched(result: Check, title: str) -> None:
	assert result.tags.title != title


@then(parsers.parse("l'artiste lu est « {artist} » et le titre lu « {title} »"))
def artist_and_fetched_title(result: Check, artist: str, title: str) -> None:
	assert (result.tags.artist, result.tags.title) == (artist, title)


@then(parsers.re(rf"les métadonnées musicales lues sont {JSON}"))
def fetched_metadata(result: Check, object_: str) -> None:
	assert result.tags.metadata == json.loads(object_)


@then("aucun tag n'est lu")
def no_tag(result: Check) -> None:
	assert result.tags == Tags(None, None, {})


@then(parsers.re(r"l'année retenue est (?P<year>\d+|aucune)"))
def retained_year(tags: Tags, year: str) -> None:
	if year == "aucune":
		expected = None
	else:
		expected = int(year)
	assert tags.metadata.get("year") == expected


@then(parsers.re(rf"les métadonnées musicales retenues sont {JSON}"))
def retained_metadata(tags: Tags, object_: str) -> None:
	assert tags.metadata == json.loads(object_)


@then("l'artiste et le titre retenus font 255 caractères")
def truncated_list(tags: Tags) -> None:
	assert (tags.artist is not None) and (tags.title is not None)
	assert len(tags.artist) == len(tags.title) == SHORT_TEXT_LENGTH


@then("aucun artiste ni titre n'est retenu")
def nor_artist_nor_title(tags: Tags) -> None:
	assert (tags.artist, tags.title) == (None, None)


# ─── Enregistrement en base ────────────────────────────────


def insert(database: Connection, file: Path, column: str, value: str, metadata: str) -> int:
	line = database.execute(
		f"INSERT INTO sounds (type, location, {column}, music_metadata) VALUES ('file', %s, %s, %s) RETURNING id",
		(str(file), value, metadata),
	).fetchone()
	assert line is not None
	return int(str(line[0]))


@given(
	parsers.re(rf"pour ce fichier, un sonore d'artiste « (?P<artist>[^»]+) » et de métadonnées {JSON}"),
	target_fixture="sound",
)
def sound_with_artist(empty_database: Connection, file: Path, artist: str, object_: str) -> int:
	return insert(empty_database, file, "artist", artist, object_)


@given(
	parsers.re(rf"pour ce fichier, un sonore de titre « (?P<title>[^»]+) » et de métadonnées {JSON}"),
	target_fixture="sound",
)
def sound_with_title(empty_database: Connection, file: Path, title: str, object_: str) -> int:
	return insert(empty_database, file, "title", title, object_)


@given(parsers.parse("les champs « {first} » et « {second} » de ce sonore édités à la main"))
def edited_fields(empty_database: Connection, sound: int, first: str, second: str) -> None:
	empty_database.execute("UPDATE sounds SET edited_fields = %s WHERE id = %s", ([first, second], sound))


@then(parsers.re(rf"en base, les métadonnées musicales sont {JSON}"))
def metadata_in_database(empty_database: Connection, sound: int, object_: str) -> None:
	assert read(empty_database, sound)[2] == json.loads(object_)


@then("en base, le sonore n'a ni artiste ni titre")
def without_artist_nor_title(empty_database: Connection, sound: int) -> None:
	assert read(empty_database, sound)[:2] == (None, None)


@then(parsers.parse("en base, le titre est toujours « {title} »"))
def unchanged_title(empty_database: Connection, sound: int, title: str) -> None:
	assert read(empty_database, sound)[1] == title

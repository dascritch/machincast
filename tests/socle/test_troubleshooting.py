"""Scénarios des commandes du dépannage (https://github.com/dascritch/machincast/issues/1222)."""

import re
from datetime import timedelta
from pathlib import Path
from typing import Any

import psycopg
from pytest_bdd import given, scenarios, then, when

scenarios("troubleshooting.feature")

TROUBLESHOOTING = Path(__file__).parents[2] / "TROUBLESHOOTING.fr.md"
SOUND = "SELECT crossfade_start, crossfade_end, detected_start, edited_fields, properties, modified_at FROM sounds WHERE title = %s"


@given("un sonore aux fondus, aux points et aux positions réglés à la main, et un autre sans fondu réglé")
def faded_sounds(empty_database: psycopg.Connection[Any]) -> None:
	empty_database.execute(
		"INSERT INTO sounds (type, location, title, crossfade_start, crossfade_end, detected_start, edited_fields, properties)"
		" VALUES ('file', '/srv/regle.flac', 'Réglé', '0 s', '3 s', '1 s',"
		' \'{title,crossfade_start,crossfade_end,detected_start}\', \'{"fade_in_point": 1.5, "fade_out_point": 2,'
		' "fade_in_position": "before", "fade_out_position": "after", "fade_in_rule": "force"}\'),'
		" ('file', '/srv/libre.flac', 'Libre', NULL, NULL, NULL, '{title}', '{}')"
	)


@when("je joue la commande du dépannage qui efface les fondus", target_fixture="before")
def clear_fades(empty_database: psycopg.Connection[Any]) -> object:
	before = empty_database.execute(SOUND, ("Libre",)).fetchone()
	(script,) = re.findall(
		r"psql machincast <<'SQL'\n(.+?)\nSQL\n", TROUBLESHOOTING.read_text(encoding="utf-8"), re.DOTALL
	)
	empty_database.execute(script)
	empty_database.execute("RESET ROLE")
	return before


@then("le premier sonore n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête")
def cleared(empty_database: psycopg.Connection[Any]) -> None:
	found = empty_database.execute(SOUND, ("Réglé",)).fetchone()
	assert found is not None
	assert found[:-1] == (None, None, timedelta(seconds=1), ["title", "detected_start"], {"fade_in_rule": "force"})


@then("le second sonore n'a pas été modifié")
def left_alone(empty_database: psycopg.Connection[Any], before: object) -> None:
	assert empty_database.execute(SOUND, ("Libre",)).fetchone() == before

"""Étapes partagées des scénarios de l'interface : la vérification d'un sonore réactivé
(https://github.com/dascritch/machincast/issues/1018).

Chargé comme greffon pytest par tests/conftest.py. Les sonores de la plupart des scénarios n'ont pas de fichier : la
vérification demandée est seulement notée (Context.rechecked). Un scénario qui donne un vrai fichier à un sonore la fait
vraiment, par le code de l'indexeur.
"""

import shutil
from pathlib import Path

from pytest_bdd import given, parsers, then, when
from pytestqt.qtbot import QtBot

from machincast.fingerprint import file_state
from machincast.interface.check import Checker
from tests.interface_steps import NAME, Connection, Context, identifier
from tests.menu_steps import wait_check

SOUND_FILES = Path(__file__).parent / "fichiers-sonores"
RECHECK = Checker.recheck
AUDITED = '{"loudness": {"integrated": -20.0, "peak": -1.0, "start_from": 0.0}}'
"""La mesure que laisse un audit complet : avec elle, un fichier inchangé n'est pas relu."""


@given(
	parsers.re(r"le fichier du sonore « (?P<title>[^»]+) », déjà audité, est (?P<health>sain|endommagé|introuvable)$")
)
def real_file(interface: Context, empty_database: Connection, title: str, health: str) -> None:
	"""Un fichier endommagé sans que sa date ni sa taille le disent : son dernier audit le croit sain."""
	interface.monkeypatch.setattr(Checker, "recheck", RECHECK)
	path = interface.directory / f"{health}.flac"
	shutil.copy(SOUND_FILES / "sain.flac", path)
	if health == "endommagé":
		content = path.read_bytes()
		path.write_bytes(content[: len(content) // 2])
	state = file_state(path)
	assert state is not None
	if health == "introuvable":
		path.unlink()
	empty_database.execute(
		"UPDATE sounds SET location = %s, file_modified_at = %s, file_size = %s, checked_at = clock_timestamp(),"
		" audited_at = clock_timestamp(), audit_threshold = -40, properties = %s::jsonb,"
		" edited_fields = '{artist,title}' WHERE title = %s",
		(str(path), *state, AUDITED, title),
	)


@when("la vérification des sonores réactivés se termine")
def recheck_done(interface: Context, qtbot: QtBot) -> None:
	wait_check(interface, qtbot)


@then(parsers.re(r"la vérification (?:du sonore|des sonores) (?P<titles>«.+») est demandée$"))
def recheck_asked(interface: Context, empty_database: Connection, titles: str) -> None:
	"""Demandée à l'indexeur, et marquée en base : si l'interface se ferme avant, l'indexation suivante la fait."""
	expected = sorted(identifier(empty_database, "sounds", "title", title) for title in NAME.findall(titles))
	assert [sounds for sounds in interface.rechecked if sounds != []] == [expected]
	marked = empty_database.execute(
		"SELECT id FROM sounds WHERE audit_requested AND audited_at IS NULL ORDER BY id"
	).fetchall()
	assert [int(str(line[0])) for line in marked] == expected


@then("aucune vérification n'est demandée")
def nothing_asked(interface: Context, empty_database: Connection) -> None:
	assert [sounds for sounds in interface.rechecked if sounds != []] == []
	assert empty_database.execute("SELECT id FROM sounds WHERE audit_requested").fetchall() == []


@then(parsers.parse("l'audit de « {title} » est fait, ses silences mesurés"))
def audited(empty_database: Connection, title: str) -> None:
	found = empty_database.execute(
		"SELECT audit_requested, audited_at IS NOT NULL, detected_end IS NOT NULL FROM sounds WHERE title = %s",
		(title,),
	).fetchone()
	assert found == (False, True, True)

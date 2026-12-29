"""L'API de l'intranet, construite sur les adaptateurs PostgreSQL, comme en production
(https://github.com/dascritch/machincast/issues/1177).

Ce test d'intégration écrit un sonore et une session par SQL, puis interroge l'API par HTTP : la requête, la lecture
des colonnes et la mise en forme passent par la base réelle. Il tourne dans le job « Contrat de l'ordonnanceur », sur un
PostgreSQL jetable de Testcontainers, et sur le poste quand Docker y est disponible.
"""

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from machincast.clock import FixedClock
from machincast.configuration import Intranet as Settings
from machincast.database import Role
from machincast.shared import passwords
from machincast.webserver.api import ApiV1
from machincast.webserver.app import Intranet
from machincast.webserver.portal import Portal
from machincast.webserver.sessions_postgres import PostgresSessions
from tests import webserver_ports as ports
from tests.asgi_client import Answer, call
from tests.contrat.databases import contract_database
from tests.contrat.test_catalogue_repository import SOUND_1, _write_sound

TOKEN = "jeton-de-regie"
PASSWORD = "tisane-au-micro"
MOMENT = datetime(2026, 12, 29, 10, 0, tzinfo=UTC)


@pytest.fixture
def application(request: pytest.FixtureRequest) -> Iterator[Intranet]:
	connect = contract_database(request)

	def open_intranet() -> Any:
		connection = connect()
		connection.execute(f"SET ROLE {Role.INTRANET}")
		connection.commit()
		return connection

	with connect() as owner:
		owner.autocommit = True
		line = owner.execute(
			"INSERT INTO api_users (name, password_hash, role) VALUES (%s, %s, %s) RETURNING id",
			("regie", passwords.digest(PASSWORD), "consult"),
		).fetchone()
		assert line is not None
		_write_sound(owner, SOUND_1)
		sessions = PostgresSessions(open_intranet)
		sessions.open_valid(int(line[0]), TOKEN, 12, ("Navigateur", "10.0.0.31"))
		portal = Portal(Settings(enabled=True), sessions)
		api = ApiV1(
			portal,
			ports.catalogue(open_intranet),
			ports.antenna(open_intranet),
			Path("/absent/lecture.sock"),
			FixedClock(MOMENT),
			grid_of=ports.grid_reader(open_intranet),
		)
		yield Intranet({**portal.routes(), **api.routes()})


def _get(application: Intranet, path: str) -> Answer:
	return call(application, "GET", path, headers={"authorization": f"Bearer {TOKEN}"})


def test_la_fiche_d_un_sonore_vient_de_la_base(application: Intranet) -> None:
	answer = _get(application, "/api/v1/sounds/1")

	assert answer.status == 200, answer.text()
	assert json.loads(answer.text())["title"] == SOUND_1.title


def test_la_liste_des_sonores_vient_de_la_base(application: Intranet) -> None:
	answer = _get(application, "/api/v1/sounds")

	assert answer.status == 200, answer.text()
	assert json.loads(answer.text())["sounds"][0]["title"] == SOUND_1.title


def test_un_sonore_absent_de_la_base_donne_404(application: Intranet) -> None:
	assert _get(application, "/api/v1/sounds/999").status == 404


def test_les_incidents_se_lisent_dans_la_base_vide(application: Intranet) -> None:
	answer = _get(application, "/api/v1/incidents")

	assert answer.status == 200, answer.text()
	assert json.loads(answer.text())["incidents"] == []

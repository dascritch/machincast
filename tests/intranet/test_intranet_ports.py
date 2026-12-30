"""Scénarios du serveur web construit sur les doublures de ses ports, sans PostgreSQL
(https://github.com/dascritch/machincast/issues/1177).

Ces scénarios n'ont besoin ni de la base de test ni de Testcontainers : ils peuvent se jouer avec
`pytest --noconftest tests/intranet/test_intranet_ports.py`.
"""

import json
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pytest_bdd import given, parsers, scenarios, then, when

from machincast.clock import FixedClock
from machincast.configuration import Intranet as Settings
from machincast.shared.grid_repository import GridRepository
from machincast.webserver.antenna_repository import Incident, PastPlay
from machincast.webserver.api import ApiV1
from machincast.webserver.app import Intranet
from machincast.webserver.catalogue_repository import SoundCard, SoundSummary
from machincast.webserver.pages import Pages
from machincast.webserver.portal import Portal
from tests.asgi_client import Answer, call
from tests.doubles.antenna import InMemoryAntenna
from tests.doubles.catalogue import InMemoryCatalogue
from tests.doubles.grid import InMemoryGrid
from tests.doubles.sessions import InMemorySessions

scenarios("intranet_ports.feature")

TOKEN = "jeton-de-regie"
MOMENT = datetime(2026, 11, 20, 10, 0, tzinfo=UTC)
SOUND_SUMMARY = SoundSummary(
	1,
	"file",
	"Les Gaufres",
	"Café à minuit",
	"/srv/musique/cafe.flac",
	None,
	"active",
	timedelta(seconds=214),
	MOMENT,
)
SOUND_CARD = SoundCard(
	id=1,
	type="file",
	location="/srv/musique/cafe.flac",
	stream_url=None,
	feed_id=None,
	fallback_event_id=None,
	artist="Les Gaufres",
	title="Café à minuit",
	music_metadata={},
	crossfade_start=None,
	crossfade_end=None,
	max_plays=None,
	state="active",
	hide_metadata=None,
	duration=timedelta(seconds=214),
	broadcast_start=None,
	broadcast_end=None,
	file_modified_at=None,
	file_size=None,
	indexed_at=None,
	modified_at=MOMENT,
	mime_type=None,
	checked_at=None,
	detected_start=None,
	detected_end=None,
	silence_detection=False,
	audit_requested=False,
	audited_at=None,
	audit_threshold=None,
	deleted_at=None,
	missing_at=None,
	properties={},
)
INCIDENT = Incident(2, MOMENT, "dead air", "blanc de 4 s", None, None, None, None, None, None)
PLAY = PastPlay(
	sound_id=1,
	artist=None,
	title="Six",
	location="/srv/musique/six.flac",
	start=MOMENT,
	end=MOMENT + timedelta(minutes=3),
	duration=timedelta(minutes=3),
	event_id=None,
	event=None,
	sequence_id=None,
	sequence=None,
	bank_id=None,
	bank=None,
)


@dataclass
class Ports:
	application: Intranet
	answer: Answer | None = None


def _application() -> Intranet:
	sessions = InMemorySessions()
	identifier = sessions.add_account("regie", "tisane-au-micro")
	sessions.open_valid(identifier, TOKEN, 12, ("Navigateur", "10.0.0.31"))
	catalogue = InMemoryCatalogue()
	catalogue.listed_sounds.append(SOUND_SUMMARY)
	catalogue.sound_cards[1] = SOUND_CARD
	antenna = InMemoryAntenna()
	antenna.incident_list.append(INCIDENT)
	antenna.play_list.append(PLAY)

	def grid_of() -> AbstractContextManager[GridRepository]:
		return nullcontext(InMemoryGrid())

	clock = FixedClock(MOMENT)
	portal = Portal(Settings(enabled=True), sessions)
	pages = Pages(portal, antenna, Path("/absent/lecture.sock"), "Radio Thune", clock, grid_of=grid_of)
	api = ApiV1(portal, catalogue, antenna, Path("/absent/lecture.sock"), clock, grid_of=grid_of)
	return Intranet({**portal.routes(), **api.routes(), **pages.routes()})


@given("l'API de l'intranet construite par les ports, sans PostgreSQL", target_fixture="ports")
def ports() -> Ports:
	return Ports(_application())


@when(parsers.parse("je demande à l'API « {request} », avec le jeton « {value} »"))
def ask(ports: Ports, request: str, value: str) -> None:
	method, path = request.split(" ", 1)
	ports.answer = call(ports.application, method, path, headers={"authorization": f"Bearer {value}"})


def _answer(ports: Ports) -> Answer:
	assert ports.answer is not None
	return ports.answer


def _json(ports: Ports) -> Any:
	return json.loads(_answer(ports).text())


@then(parsers.parse("l'API répond {status:d}"))
def status(ports: Ports, status: int) -> None:
	assert _answer(ports).status == status, _answer(ports).text()


@then(parsers.parse("la liste « {kind} » a pour premier titre « {title} »"))
def first_title(ports: Ports, kind: str, title: str) -> None:
	assert _json(ports)[kind][0]["title"] == title


@then(
	parsers.re(
		r"la réponse JSON dit « (?P<first>[^»]+) » « (?P<first_value>[^»]+) » et « (?P<second>[^»]+) » « (?P<second_value>[^»]+) »"
	)
)
def json_says(ports: Ports, first: str, first_value: str, second: str, second_value: str) -> None:
	found = _json(ports)
	assert (found[first], found[second]) == (first_value, second_value)


@then(parsers.parse("le premier incident est « {kind} »"))
def first_incident(ports: Ports, kind: str) -> None:
	assert _json(ports)["incidents"][0]["kind"] == kind


@then(parsers.parse("le dernier passage de l'antenne en direct est « {title} »"))
def last_play(ports: Ports, title: str) -> None:
	assert _json(ports)["previous"][0]["title"] == title


@then(parsers.parse("la page contient « {text} »"))
def page_contains(ports: Ports, text: str) -> None:
	assert text in _answer(ports).text(), _answer(ports).text()

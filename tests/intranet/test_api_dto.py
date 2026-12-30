"""Scénarios des DTO de l'API v1 : le mapping des objets des ports, sans PostgreSQL, et les réponses de l'API
construite sur les doublures, comparées au schéma OpenAPI (https://github.com/dascritch/machincast/issues/1176).

Ces scénarios se jouent avec `pytest --noconftest tests/intranet/test_api_dto.py`.
"""

import json
import re
from contextlib import AbstractContextManager, nullcontext
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pytest_bdd import given, parsers, scenarios, then, when

from machincast.clock import FixedClock
from machincast.configuration import Intranet as Settings
from machincast.shared.grid_repository import GridRepository
from machincast.webserver import api_dto
from machincast.webserver.api import ApiV1, dumps
from machincast.webserver.app import Intranet
from machincast.webserver.catalogue_repository import SoundCard, SoundSummary
from machincast.webserver.portal import Portal
from tests.api_validation import faults_of
from tests.asgi_client import Answer, call
from tests.doubles.antenna import InMemoryAntenna
from tests.doubles.catalogue import InMemoryCatalogue
from tests.doubles.grid import InMemoryGrid
from tests.doubles.sessions import InMemorySessions

scenarios("api_dto.feature")

MOMENT = datetime(2026, 11, 20, 10, 0, tzinfo=UTC)
TOKEN = "jeton-de-regie"


def sample_card() -> SoundCard:
	"""Une fiche de sonore dont chaque champ technique porte une valeur repérable."""
	return SoundCard(
		id=1,
		type="file",
		location="/srv/musique/cafe.flac",
		stream_url=None,
		feed_id=None,
		fallback_event_id=None,
		artist="Les Gaufres",
		title="Café à minuit",
		music_metadata={"album": "Petit déjeuner"},
		crossfade_start=None,
		crossfade_end=None,
		max_plays=None,
		state="active",
		hide_metadata=None,
		duration=timedelta(seconds=214),
		broadcast_start=None,
		broadcast_end=None,
		file_modified_at=datetime(2001, 1, 1, tzinfo=UTC),
		file_size=123456,
		indexed_at=datetime(2002, 1, 1, tzinfo=UTC),
		modified_at=MOMENT,
		mime_type="audio/flac",
		checked_at=datetime(2003, 1, 1, tzinfo=UTC),
		detected_start=timedelta(seconds=1),
		detected_end=timedelta(seconds=2),
		silence_detection=True,
		audit_requested=True,
		audited_at=datetime(2004, 1, 1, tzinfo=UTC),
		audit_threshold=0.5,
		deleted_at=None,
		missing_at=None,
		properties={"extension": "valeur technique"},
	)


def sample_summary() -> SoundSummary:
	"""Le résumé d'un sonore dans la liste du catalogue."""
	return SoundSummary(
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


def payload_of(dto: Any) -> dict[str, Any]:
	"""Le DTO sérialisé comme le fait l'API, puis relu : dates en ISO 8601, durées en secondes."""
	return json.loads(dumps(asdict(dto)))


@given("une fiche de sonore du port catalogue", target_fixture="sound_card")
def sound_card_fixture() -> SoundCard:
	return sample_card()


@given("un résumé de sonore du port catalogue", target_fixture="sound_summary")
def sound_summary_fixture() -> SoundSummary:
	return sample_summary()


@when("je traduis la fiche en DTO", target_fixture="payload")
def translate_card(sound_card: SoundCard) -> dict[str, Any]:
	return payload_of(api_dto.sound_card(sound_card))


@when("je traduis le résumé en DTO", target_fixture="payload")
def translate_summary(sound_summary: SoundSummary) -> dict[str, Any]:
	return payload_of(api_dto.sound_summary(sound_summary))


@then(parsers.parse("les clés du DTO sont {keys}"))
def dto_keys(payload: dict[str, Any], keys: str) -> None:
	assert set(payload) == set(re.findall(r"« ([^»]+) »", keys)), sorted(payload)


@then(parsers.parse("le DTO dit « {name} » « {value} »"))
def dto_says(payload: dict[str, Any], name: str, value: str) -> None:
	assert payload[name] == value


@then(parsers.re(r"le DTO ne dit ni(?P<names>(?: « [^»]+ »|(?: ni)?)+)$"))
def dto_omits(payload: dict[str, Any], names: str) -> None:
	for name in re.findall(r"« ([^»]+) »", names):
		assert name not in payload, name


@dataclass
class NoDatabaseApi:
	application: Intranet
	answer: Answer | None = None


@given("l'API de l'intranet sur les doublures, avec une fiche de sonore", target_fixture="api")
def no_database_api() -> NoDatabaseApi:
	sessions = InMemorySessions()
	identifier = sessions.add_account("regie", "tisane-au-micro")
	sessions.open_valid(identifier, TOKEN, 12, ("Navigateur", "10.0.0.31"))
	catalogue = InMemoryCatalogue()
	catalogue.listed_sounds.append(sample_summary())
	catalogue.sound_cards[1] = sample_card()
	antenna = InMemoryAntenna()

	def grid_of() -> AbstractContextManager[GridRepository]:
		return nullcontext(InMemoryGrid())

	clock = FixedClock(MOMENT)
	portal = Portal(Settings(enabled=True), sessions)
	api = ApiV1(portal, catalogue, antenna, Path("/absent/lecture.sock"), clock, grid_of=grid_of)
	return NoDatabaseApi(Intranet({**portal.routes(), **api.routes()}))


@when(parsers.parse("je demande à l'API sans base « {request} », avec le jeton « {value} »"))
def ask_no_database(api: NoDatabaseApi, request: str, value: str) -> None:
	method, path = request.split(" ", 1)
	api.answer = call(api.application, method, path, headers={"authorization": f"Bearer {value}"})


@then(parsers.parse("la réponse sans base respecte le schéma de « {operation} »"))
def response_matches_schema(api: NoDatabaseApi, operation: str) -> None:
	assert api.answer is not None
	assert api.answer.status == 200, api.answer.text()
	method, path = operation.split(" ", 1)
	path = re.sub(r"/\d+$", "/{id}", path)
	schema_answer = call(api.application, "GET", "/api/v1/openapi.json", headers={"authorization": f"Bearer {TOKEN}"})
	assert schema_answer.status == 200, schema_answer.text()
	document = json.loads(schema_answer.text())
	declared = document["paths"][path][method.lower()]["responses"]["200"]["content"]["application/json"]["schema"]
	faults = faults_of(json.loads(api.answer.text()), declared, document)
	assert faults == [], faults

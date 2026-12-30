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
from machincast.webserver.antenna_repository import Incident, PastPlay
from machincast.webserver.api import ApiV1, dumps
from machincast.webserver.app import Intranet
from machincast.webserver.catalogue_repository import (
	BankCard,
	BankItem,
	BankSummary,
	Directory,
	EventCard,
	EventItem,
	EventSummary,
	SequenceCard,
	SequenceItem,
	SequenceSummary,
	SoundCard,
	SoundSummary,
)
from machincast.webserver.extensions import Endpoint, Extension, Extensions, Tools, dto_schema
from machincast.webserver.portal import Portal
from tests.api_validation import breaking_changes, faults_of, open_objects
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


def sample_bank_card() -> BankCard:
	"""Une fiche de banque dont `properties` porte une valeur technique repérable."""
	return BankCard(
		id=2,
		internal_name="Rotation",
		public_name=None,
		mode="random",
		hide_metadata=None,
		no_repeat=False,
		modified_at=MOMENT,
		crossfade_start_rule="none",
		crossfade_start=timedelta(0),
		crossfade_end_rule="none",
		crossfade_end=timedelta(0),
		min_duration=None,
		max_duration=None,
		silence_detection=False,
		deleted_at=None,
		properties={"extension": "valeur technique"},
		items=[BankItem(1, 1, "Les Gaufres – Café à minuit", "active")],
		directories=[Directory("/srv/musique", MOMENT)],
	)


def sample_sequence_card() -> SequenceCard:
	"""Une fiche de séquence dont `properties` porte une valeur technique repérable."""
	return SequenceCard(
		id=3,
		internal_name="Passage pub",
		public_name=None,
		hide_metadata=None,
		modified_at=MOMENT,
		deleted_at=None,
		properties={"extension": "valeur technique"},
		items=[SequenceItem(1, 1, None, "Café à minuit")],
	)


def sample_event_card() -> EventCard:
	"""Une fiche d'événement dont `properties` porte une valeur technique repérable."""
	return EventCard(
		id=4,
		internal_name="Fil de jour",
		public_name=None,
		priority="background_programming",
		starts_at=None,
		ends_at=None,
		recurrence_days=(),
		hide_metadata=None,
		modified_at=MOMENT,
		deleted_at=None,
		end_of_list="stop",
		properties={"extension": "valeur technique"},
		end_fallback_event_id=3,
		stream_fallback_event_id=None,
		items=[EventItem(1, None, 2, None, "Rotation")],
	)


def sample_incident() -> Incident:
	"""Un incident du port de l'antenne passée."""
	return Incident(2, MOMENT, "dead air", "blanc de 4 s", 1, None, None, "Café à minuit", None, None)


def sample_play() -> PastPlay:
	"""Un passage terminé du port de l'antenne passée."""
	return PastPlay(
		sound_id=1,
		artist="Les Gaufres",
		title="Café à minuit",
		location="/srv/musique/cafe.flac",
		start=MOMENT,
		end=MOMENT + timedelta(seconds=214),
		duration=timedelta(seconds=214),
		event_id=7,
		event="Journal",
		sequence_id=None,
		sequence=None,
		bank_id=None,
		bank=None,
	)


def sample_live() -> dict[str, Any]:
	"""La sortie de `live.live` : un sonore en cours, aucun suivant, un dernier passage, un événement en cours."""
	sound = {
		"sound_id": 1,
		"type": "file",
		"artist": "Les Gaufres",
		"title": "Café à minuit",
		"location": "/srv/musique/cafe.flac",
		"duration": 214.0,
		"event": "Journal",
		"event_id": 7,
		"event_start": "2026-11-20T09:30:00",
		"event_end": "2026-11-20T10:30:00",
		"sequence": None,
		"sequence_id": None,
		"bank": None,
		"bank_id": None,
	}
	current = dict(sound, start=MOMENT.isoformat(), estimated_end=MOMENT.isoformat(), position=12.5)
	event = {
		"id": 7,
		"name": "Journal",
		"priority": "special",
		"start": MOMENT,
		"end": MOMENT + timedelta(hours=1),
	}
	return {
		"time": MOMENT,
		"state": "playing",
		"public_text": "Radio Thune",
		"current": current,
		"next": [],
		"previous": [asdict(sample_play())],
		"events": {"previous": None, "current": event, "next": None},
	}


def sample_calendar_entry() -> dict[str, Any]:
	"""Une occurrence du calendrier, telle que `calendar.entries` la rend."""
	return {
		"id": 9,
		"name": "Journal",
		"priority": "special",
		"colour": None,
		"start": MOMENT,
		"end": MOMENT + timedelta(hours=1),
		"on_air": [{"start": MOMENT, "end": MOMENT + timedelta(hours=1)}],
		"covered": False,
		"skipped": False,
		"deleted": False,
		"defined": True,
	}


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


@given("une fiche de banque du port catalogue", target_fixture="bank_card")
def bank_card_fixture() -> BankCard:
	return sample_bank_card()


@given("une fiche de séquence du port catalogue", target_fixture="sequence_card")
def sequence_card_fixture() -> SequenceCard:
	return sample_sequence_card()


@given("une fiche d'événement du port catalogue", target_fixture="event_card")
def event_card_fixture() -> EventCard:
	return sample_event_card()


@given("les résumés du port catalogue", target_fixture="summaries")
def summaries_fixture() -> dict[str, Any]:
	return {
		"banks": BankSummary(2, "Rotation", None, "random", False, MOMENT),
		"sequences": SequenceSummary(3, "Passage pub", None, MOMENT),
		"events": EventSummary(4, "Fil de jour", None, "background_programming", None, None, (), MOMENT),
	}


@when("je traduis la fiche de banque en DTO", target_fixture="payload")
def translate_bank_card(bank_card: BankCard) -> dict[str, Any]:
	return payload_of(api_dto.bank_card(bank_card))


@when("je traduis la fiche de séquence en DTO", target_fixture="payload")
def translate_sequence_card(sequence_card: SequenceCard) -> dict[str, Any]:
	return payload_of(api_dto.sequence_card(sequence_card))


@when("je traduis la fiche d'événement en DTO", target_fixture="payload")
def translate_event_card(event_card: EventCard) -> dict[str, Any]:
	return payload_of(api_dto.event_card(event_card))


@when("je traduis les résumés en DTO", target_fixture="payloads")
def translate_summaries(summaries: dict[str, Any]) -> dict[str, Any]:
	return {
		"banks": payload_of(api_dto.bank_summary(summaries["banks"])),
		"sequences": payload_of(api_dto.sequence_summary(summaries["sequences"])),
		"events": payload_of(api_dto.event_summary(summaries["events"])),
	}


@given("un incident du port de l'antenne passée", target_fixture="incident")
def incident_fixture() -> Incident:
	return sample_incident()


@given("l'antenne en direct calculée", target_fixture="live_value")
def live_fixture() -> dict[str, Any]:
	return sample_live()


@given("une occurrence du calendrier", target_fixture="calendar_entry")
def calendar_entry_fixture() -> dict[str, Any]:
	return sample_calendar_entry()


@when("je traduis l'incident en DTO", target_fixture="payload")
def translate_incident(incident: Incident) -> dict[str, Any]:
	return payload_of(api_dto.incident(incident))


@when("je traduis l'antenne en direct en DTO", target_fixture="payload")
def translate_live(live_value: dict[str, Any]) -> dict[str, Any]:
	return payload_of(api_dto.live_answer(live_value))


@when("je traduis l'occurrence du calendrier en DTO", target_fixture="payload")
def translate_calendar_entry(calendar_entry: dict[str, Any]) -> dict[str, Any]:
	return payload_of(api_dto.calendar_entry(calendar_entry))


@then(parsers.parse("les clés du DTO sont {keys}"))
def dto_keys(payload: dict[str, Any], keys: str) -> None:
	assert set(payload) == set(re.findall(r"« ([^»]+) »", keys)), sorted(payload)


@then(parsers.parse("le DTO dit « {name} » « {value} »"))
def dto_says(payload: dict[str, Any], name: str, value: str) -> None:
	assert str(payload[name]) == value


@then(parsers.re(r"le DTO ne dit ni(?P<names>(?: « [^»]+ »|(?: ni)?)+)$"))
def dto_omits(payload: dict[str, Any], names: str) -> None:
	for name in re.findall(r"« ([^»]+) »", names):
		assert name not in payload, name


@then(parsers.parse("le sonore en cours du DTO dit « {name} » « {value} »"))
def current_says(payload: dict[str, Any], name: str, value: str) -> None:
	assert str(payload["current"][name]) == value


@then(parsers.parse("les clés du premier passage du DTO sont {keys}"))
def first_play_keys(payload: dict[str, Any], keys: str) -> None:
	assert set(payload["previous"][0]) == set(re.findall(r"« ([^»]+) »", keys))


@then(parsers.parse("les clés de l'événement en cours du DTO sont {keys}"))
def current_event_keys(payload: dict[str, Any], keys: str) -> None:
	assert set(payload["events"]["current"]) == set(re.findall(r"« ([^»]+) »", keys))


@then(parsers.parse("les clés du premier moment à l'antenne du DTO sont {keys}"))
def first_on_air_keys(payload: dict[str, Any], keys: str) -> None:
	assert set(payload["on_air"][0]) == set(re.findall(r"« ([^»]+) »", keys))


@then(parsers.parse("le premier élément du DTO dit « {name} » « {value} »"))
def first_item_says(payload: dict[str, Any], name: str, value: str) -> None:
	assert str(payload["items"][0][name]) == value


@then(parsers.parse("le premier répertoire du DTO dit « {name} » « {value} »"))
def first_directory_says(payload: dict[str, Any], name: str, value: str) -> None:
	assert str(payload["directories"][0][name]) == value


@then(parsers.parse("les clés du DTO « {kind} » sont {keys}"))
def kind_dto_keys(payloads: dict[str, Any], kind: str, keys: str) -> None:
	assert set(payloads[kind]) == set(re.findall(r"« ([^»]+) »", keys)), sorted(payloads[kind])


@dataclass
class NoDatabaseApi:
	application: Intranet
	answer: Answer | None = None


@dataclass(frozen=True)
class SonnerDTO:
	"""La réponse d'une route de plugin factice, pour la tranche E."""

	sonne: str


async def _ring(tools: Tools, request: Any) -> tuple[int, Any]:
	return 200, {"sonne": tools.session.user}


def build_api(
	catalogue: InMemoryCatalogue, antenna_passed: InMemoryAntenna | None = None, plugin: Extension | None = None
) -> NoDatabaseApi:
	"""L'API de l'intranet construite sur les doublures données, sans base."""
	sessions = InMemorySessions()
	identifier = sessions.add_account("regie", "tisane-au-micro")
	sessions.open_valid(identifier, TOKEN, 12, ("Navigateur", "10.0.0.31"))
	antenna = antenna_passed
	if antenna is None:
		antenna = InMemoryAntenna()

	def grid_of() -> AbstractContextManager[GridRepository]:
		return nullcontext(InMemoryGrid())

	clock = FixedClock(MOMENT)
	portal = Portal(Settings(enabled=True), sessions)
	api = ApiV1(portal, catalogue, antenna, Path("/absent/lecture.sock"), clock, grid_of=grid_of)
	routes = {**portal.routes(), **api.routes()}
	if plugin is not None:
		extensions = Extensions(
			portal, Path("/absent/lecture.sock"), "Radio Thune", [("horloge", plugin)], grid_of=grid_of
		)
		api.plugin_operations = extensions.operations
		routes = {**routes, **extensions.api_routes()}
	return NoDatabaseApi(Intranet(routes))


@given("l'API de l'intranet sur les doublures, avec une fiche de sonore", target_fixture="api")
def no_database_api() -> NoDatabaseApi:
	catalogue = InMemoryCatalogue()
	catalogue.listed_sounds.append(sample_summary())
	catalogue.sound_cards[1] = sample_card()
	return build_api(catalogue)


@given("l'API de l'intranet sur les doublures, avec le catalogue", target_fixture="api")
def catalogue_api() -> NoDatabaseApi:
	catalogue = InMemoryCatalogue()
	catalogue.listed_banks.append(BankSummary(2, "Rotation", None, "random", False, MOMENT))
	catalogue.bank_cards[2] = sample_bank_card()
	catalogue.listed_sequences.append(SequenceSummary(3, "Passage pub", None, MOMENT))
	catalogue.sequence_cards[3] = sample_sequence_card()
	catalogue.listed_events.append(
		EventSummary(4, "Fil de jour", None, "background_programming", None, None, (), MOMENT)
	)
	catalogue.event_cards[4] = sample_event_card()
	return build_api(catalogue)


@given("l'API de l'intranet sur les doublures, avec l'antenne passée", target_fixture="api")
def antenna_api() -> NoDatabaseApi:
	antenna = InMemoryAntenna()
	antenna.incident_list.append(sample_incident())
	antenna.play_list.append(sample_play())
	return build_api(InMemoryCatalogue(), antenna)


@given("l'API de l'intranet sur les doublures, avec une route de plugin à DTO", target_fixture="api")
def plugin_api() -> NoDatabaseApi:
	extension = Extension(endpoints=(Endpoint("GET", "sonner", _ring, responses={"200": dto_schema(SonnerDTO)}),))
	return build_api(InMemoryCatalogue(), plugin=extension)


@when(parsers.parse("je demande à l'API sans base « {request} », avec le jeton « {value} »"))
def ask_no_database(api: NoDatabaseApi, request: str, value: str) -> None:
	method, path = request.split(" ", 1)
	api.answer = call(api.application, method, path, headers={"authorization": f"Bearer {value}"})


def openapi_document(api: NoDatabaseApi) -> dict[str, Any]:
	"""Le schéma OpenAPI servi par l'application sans base."""
	schema_answer = call(api.application, "GET", "/api/v1/openapi.json", headers={"authorization": f"Bearer {TOKEN}"})
	assert schema_answer.status == 200, schema_answer.text()
	return json.loads(schema_answer.text())


@then(parsers.parse("la réponse sans base respecte le schéma de « {operation} »"))
def response_matches_schema(api: NoDatabaseApi, operation: str) -> None:
	assert api.answer is not None
	assert api.answer.status == 200, api.answer.text()
	method, path = operation.split(" ", 1)
	path = re.sub(r"/\d+$", "/{id}", path)
	document = openapi_document(api)
	declared = document["paths"][path][method.lower()]["responses"]["200"]["content"]["application/json"]["schema"]
	faults = faults_of(json.loads(api.answer.text()), declared, document)
	assert faults == [], faults


@then("aucun schéma de réponse n'est un objet ouvert")
def closed_schemas(api: NoDatabaseApi) -> None:
	document = openapi_document(api)
	faults = []
	for path, operations in document["paths"].items():
		for method, operation in operations.items():
			for code, response in operation["responses"].items():
				schema = response.get("content", {}).get("application/json", {}).get("schema")
				if schema is not None:
					faults.extend(open_objects(schema, document, f"{method.upper()} {path} {code}"))
	assert faults == [], faults


@then("le schéma reste compatible avec le contrat v1 figé")
def compatible_schema(api: NoDatabaseApi) -> None:
	document = openapi_document(api)
	baseline_path = Path(__file__).parent / "api_v1_openapi.json"
	baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
	faults = breaking_changes(baseline, document)
	assert faults == [], faults

"""Suite de contrat du port des métadonnées (https://github.com/dascritch/machincast/issues/915).

La même suite se joue sur la doublure en mémoire et sur PostgresMetadata, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import json
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_metadata.fields import EMAIL, IMAGE, TEXT, URL, Field  # noqa: E402
from machincast_metadata.metadata_postgres import PostgresMetadata  # noqa: E402
from machincast_metadata.metadata_repository import MetadataRepository  # noqa: E402
from metadata_doubles import InMemoryMetadata  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared import parameters  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
PODCAST = Field("podcast", URL, True, "https://radio.example/podcasts")
LOGO = Field("logo", IMAGE)
SPONSOR = Field("sponsor", TEXT, False, "Boulangerie")
CONTACT = Field("contact", EMAIL)


@dataclass
class Harness:
	"""Un adaptateur, et le moyen de créer une émission."""

	repository: MetadataRepository
	add_show: Callable[[], int]


@pytest.fixture(scope="module")
def server() -> Iterator[tuple[str, int]]:
	"""Un PostgreSQL jetable, aux migrations du cœur : le plugin n'a pas de table."""
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		container = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		container.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	try:
		host, port = container.get_container_host_ip(), int(container.get_exposed_port(5432))
		url = f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}"
		apply_migrations(url)
		yield host, port
	finally:
		container.stop()


@pytest.fixture
def connection(server: tuple[str, int]) -> Iterator[psycopg.Connection]:
	"""Une connexion dont rien ne reste : chaque test repart d'une base vide."""
	host, port = server
	opened = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
	yield opened
	opened.rollback()
	opened.close()


def _add_event(connection: psycopg.Connection, priority: str = "show", properties: str = "{}") -> int:
	row = connection.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, properties)"
		" VALUES (gen_random_uuid()::text, %s, '2026-11-23 10:00+01', '2026-11-23 11:00+01', %s) RETURNING id",
		(priority, properties),
	).fetchone()
	assert row is not None
	return int(row[0])


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryMetadata()
		numbers = iter(range(1, 1000))

		def add_in_memory() -> int:
			event = next(numbers)
			stored.add_show(event)
			return event

		return Harness(stored, add_in_memory)
	connection: psycopg.Connection = request.getfixturevalue("connection")
	connection.execute("SET ROLE machincast_interface")
	return Harness(PostgresMetadata(connection), lambda: _add_event(connection))


def test_a_l_installation_ni_champ_ni_repertoire(harness: Harness) -> None:
	assert harness.repository.fields() == []
	assert harness.repository.directory() is None


def test_les_champs_se_relisent_dans_leur_ordre_et_le_repertoire_avec_eux(harness: Harness) -> None:
	harness.repository.save([SPONSOR, PODCAST, LOGO, CONTACT], Path("/srv/documents"))

	assert harness.repository.fields() == [SPONSOR, PODCAST, LOGO, CONTACT]
	assert harness.repository.directory() == Path("/srv/documents")


def test_enregistrer_remplace_les_champs_et_le_repertoire(harness: Harness) -> None:
	harness.repository.save([SPONSOR, PODCAST], Path("/srv/documents"))
	changed = Field("podcast", TEXT, False, "à venir")

	harness.repository.save([LOGO, changed], None)

	assert harness.repository.fields() == [LOGO, changed]
	assert harness.repository.directory() is None


def test_une_emission_sans_valeur_est_connue_et_n_en_a_aucune(harness: Harness) -> None:
	event = harness.add_show()

	assert harness.repository.values(event) == {}
	assert harness.repository.event_values() == {event: {}}


def test_les_valeurs_ecrites_remplacent_les_precedentes(harness: Harness) -> None:
	event, other = harness.add_show(), harness.add_show()
	harness.repository.write_values(event, {"podcast": "https://radio.example/a", "sponsor": "Boulangerie"})

	harness.repository.write_values(event, {"podcast": "https://radio.example/é"})

	assert harness.repository.values(event) == {"podcast": "https://radio.example/é"}
	assert harness.repository.event_values() == {event: {"podcast": "https://radio.example/é"}, other: {}}


def test_ecrire_aucune_valeur_les_retire(harness: Harness) -> None:
	event = harness.add_show()
	harness.repository.write_values(event, {"sponsor": "Boulangerie"})

	harness.repository.write_values(event, {})

	assert harness.repository.values(event) == {}


def test_un_champ_retire_quitte_les_evenements_qui_l_avaient(harness: Harness) -> None:
	event, other = harness.add_show(), harness.add_show()
	harness.repository.save([PODCAST, SPONSOR], None)
	harness.repository.write_values(event, {"podcast": "https://radio.example/a", "sponsor": "Boulangerie"})
	harness.repository.write_values(other, {"podcast": "https://radio.example/b"})

	harness.repository.save([SPONSOR], None)

	assert harness.repository.event_values() == {event: {"sponsor": "Boulangerie"}, other: {}}


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def _properties(connection: psycopg.Connection, event: int) -> object:
	row = connection.execute("SELECT properties FROM events WHERE id = %s", (event,)).fetchone()
	assert row is not None
	return row[0]


def test_ecrire_ou_retirer_des_valeurs_garde_les_autres_proprietes(connection: psycopg.Connection) -> None:
	event = _add_event(connection, properties='{"autre": 1}')
	repository = PostgresMetadata(connection)

	repository.write_values(event, {"sponsor": "Boulangerie"})
	assert _properties(connection, event) == {"autre": 1, "metadata": {"sponsor": "Boulangerie"}}

	repository.write_values(event, {})
	assert _properties(connection, event) == {"autre": 1}


def test_retirer_le_dernier_champ_d_un_evenement_retire_la_cle_du_plugin(connection: psycopg.Connection) -> None:
	event = _add_event(connection, properties='{"autre": 1, "metadata": {"sponsor": "Boulangerie"}}')
	repository = PostgresMetadata(connection)
	repository.save([SPONSOR], None)

	repository.save([], None)

	assert _properties(connection, event) == {"autre": 1}


def test_seuls_les_emissions_et_les_speciaux_gardes_ont_des_metadonnees(connection: psycopg.Connection) -> None:
	show, special = _add_event(connection), _add_event(connection, "special")
	_add_event(connection, "background_programming")
	deleted = _add_event(connection)
	connection.execute("UPDATE events SET deleted_at = now() WHERE id = %s", (deleted,))

	assert PostgresMetadata(connection).event_values() == {show: {}, special: {}}


@pytest.mark.parametrize(
	("public", "expected"),
	[
		({}, Field("podcast")),
		({"kind": "inconnu", "inherit": "oui", "value": 3, "position": "a"}, Field("podcast")),
		(
			{"kind": "url", "inherit": True, "value": "https://a.example"},
			Field("podcast", URL, True, "https://a.example"),
		),
	],
)
def test_un_champ_mal_ecrit_par_un_deploiement_se_lit_quand_meme(
	connection: psycopg.Connection, public: dict[str, object], expected: Field
) -> None:
	parameters.write(connection, ("metadata_field", "podcast"), public, {}, None)

	assert PostgresMetadata(connection).fields() == [expected]


def test_a_rang_egal_les_champs_sont_par_nom(connection: psycopg.Connection) -> None:
	for name, position in (("c", 0), ("b", 1), ("a", 1)):
		parameters.write(connection, ("metadata_field", name), {"position": position}, {}, None)

	assert [field.name for field in PostgresMetadata(connection).fields()] == ["c", "a", "b"]


def test_une_valeur_qui_n_est_pas_un_texte_est_ignoree(connection: psycopg.Connection) -> None:
	properties = {"metadata": {"podcast": 3, "sponsor": "", "contact": "a@radio.example"}}
	event = _add_event(connection, properties=json.dumps(properties))
	broken = _add_event(connection, properties='{"metadata": "?"}')
	repository = PostgresMetadata(connection)

	assert repository.values(event) == {"contact": "a@radio.example"}
	assert repository.values(broken) == {}


def test_l_antenne_lit_sans_pouvoir_regler(connection: psycopg.Connection) -> None:
	connection.execute("SET ROLE machincast_player")
	repository = PostgresMetadata(connection)

	assert (repository.fields(), repository.directory(), repository.event_values()) == ([], None, {})
	with pytest.raises(psycopg.errors.InsufficientPrivilege):
		repository.save([PODCAST], None)

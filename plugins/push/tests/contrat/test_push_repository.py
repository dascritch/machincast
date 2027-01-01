"""Suite de contrat des ports du plugin « push » (https://github.com/dascritch/machincast/issues/916).

La même suite se joue sur la doublure en mémoire et sur PostgresPush, contre un vrai PostgreSQL lancé par Testcontainers,
avec les migrations du cœur ; les derniers tests vérifient les rôles de Machin cast et de l'interface. Un poste sans
Docker ignore la moitié PostgreSQL, avec un message.
"""

import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_push import http_transport, model  # noqa: E402
from machincast_push.model import DAILY, Destination, Document, Lines, Publication  # noqa: E402
from machincast_push.push_postgres import PostgresPush  # noqa: E402
from machincast_push.push_repository import MOST_INCIDENTS, LogEntry, Masks, PushRepository, References  # noqa: E402
from push_doubles import MINUTE, Base, InMemoryPush, Play, Scene  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared.grid import NEVER, Event, Priority  # noqa: E402
from machincast.shared.parameters import MissingSecretKey, Parameter, WrongSecretKey  # noqa: E402
from machincast.shared.queries import SOUNDS_FORMAT_PARAMETER  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
KEY = "une-cle-de-chiffrement-de-32-caracteres"
INCIDENTS = Lines(("incident",))
SEVEN = datetime(2026, 12, 1, 7, tzinfo=UTC)
SHOW = Event(0, "Matinale", Priority.SHOW, SEVEN, SEVEN + timedelta(hours=2), frozenset({1}), NEVER)
SITE = Destination(
	"site",
	label="Site web",
	url="https://radio.example/{filename}",
	attempts=5,
	delay=2.5,
	settings={"method": "PUT", "authentication": "headers", "headers": ["X-Cle"]},
)
PUBLICATION = Publication(
	"antenne",
	enabled=False,
	trigger=model.GRID,
	destinations=("site", "rds"),
	documents=(Document("onair.xml", "{{ title(0).name }}"), Document("grille.ics", encoding="iso-8859-15")),
	days=7,
	reruns=True,
	gap=20,
	empty=True,
)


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
def base(server: tuple[str, int]) -> Iterator[Base]:
	"""Une base dont rien ne reste : chaque test repart d'une base vide."""
	host, port = server
	opened = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
	yield Base(opened)
	opened.rollback()
	opened.close()


Harness = tuple[PushRepository, Scene]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryPush()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresPush(base.connection), base


# ─── L'antenne et la grille ────────────────────────────────


def test_la_grille_a_les_sessions_sautees(harness: Harness) -> None:
	repository, scene = harness
	show = scene.add_event(SHOW)
	scene.skip(show, date(2026, 12, 8))

	(found,) = repository.grid()

	assert (found.id, found.name, found.skipped_list) == (show, "Matinale", {date(2026, 12, 8)})


def test_les_noms_des_evenements_connus(harness: Harness) -> None:
	repository, scene = harness
	show, special = scene.add_event(SHOW, "La matinale"), scene.add_event(replace(SHOW, name="Concert"))
	scene.add_event(replace(SHOW, name="Autre"))

	found = repository.event_names({show, special, 999_999})

	assert found == {show: ("Matinale", "La matinale"), special: ("Concert", None)}
	assert repository.event_names([]) == {}


def test_un_format_ne_nomme_pas_une_emission(harness: Harness) -> None:
	"""https://github.com/dascritch/machincast/issues/170 : la grille garde son nom interne."""
	repository, scene = harness
	show = scene.add_event(SHOW, "La matinale : {titre}")

	assert repository.event_names([show]) == {show: ("Matinale", None)}


def test_le_masquage_et_les_noms_de_ce_qui_fait_jouer_un_sonore(harness: Harness) -> None:
	repository, scene = harness
	references = References(
		event=scene.add_event(SHOW, "La matinale", hides=False),
		sequence=scene.add_origin("sequences", "Pub", "Publicité", hides=True),
		bank=scene.add_origin("banks", "Jingles", "Habillage"),
		sound=scene.add_sound("Les Gaufres", "Café à minuit", hides=True),
	)

	assert repository.masks(references) == Masks(
		(False, True, None, True), ("La matinale", "Publicité", "Habillage", None)
	)
	assert repository.masks(References(bank=references.bank)) == Masks(names=(None, None, "Habillage", None))
	assert repository.masks(References()) == Masks()


def test_le_format_general_vient_apres_les_noms_publics(harness: Harness) -> None:
	"""https://github.com/dascritch/machincast/issues/170"""
	repository, scene = harness
	scene.store(Parameter(*SOUNDS_FORMAT_PARAMETER, {"format": "♪ {titre}"}), None)
	scene.add_play(Play(SEVEN, "a"))

	(play,) = repository.plays(1)

	assert repository.masks(References()).names == (None, None, None, "♪ {titre}")
	assert play.public_names == (None, None, None, "♪ {titre}")


def test_les_derniers_passages_du_plus_recent_au_plus_ancien(harness: Harness) -> None:
	repository, scene = harness
	show, bank = scene.add_event(SHOW, "La matinale", hides=True), scene.add_origin("banks", "Jingles", "Habillage")
	for rank, title in enumerate(("a", "b", "c")):
		scene.add_play(Play(SEVEN + rank * MINUTE, title, references=References(show, bank=bank), ended=title != "c"))

	last, previous = repository.plays(2)

	assert (last.title, last.start, last.end, last.duration) == ("c", SEVEN + 2 * MINUTE, None, None)
	assert (previous.title, previous.end, previous.duration) == ("b", SEVEN + 2 * MINUTE, MINUTE)
	assert (last.artist, last.event, last.public_names, last.bank) == (
		"Les Gaufres",
		"Matinale",
		("La matinale", None, "Habillage", None),
		"Jingles",
	)
	assert last.hidings == (True, None, None, None)


def test_l_evenement_d_un_passage_est_celui_qui_lui_prete_son_nom(harness: Harness) -> None:
	repository, scene = harness
	show, lender = scene.add_event(SHOW), scene.add_event(replace(SHOW, name="Journal"))
	assert (repository.recent_events(), repository.ongoing_event()) == ([], None)
	scene.add_play(Play(SEVEN, references=References(show)))
	scene.add_play(Play(SEVEN + MINUTE))
	assert repository.ongoing_event() is None

	scene.add_play(Play(SEVEN + 2 * MINUTE, references=References(show), lender=lender, ended=False))

	assert repository.recent_events() == [(lender, SEVEN + 2 * MINUTE), (None, SEVEN + MINUTE), (show, SEVEN)]
	assert repository.ongoing_event() == lender


# ─── Les destinations et les publications ──────────────────


def _read(repository: PushRepository) -> Destination:
	found = repository.destination("site", KEY)
	assert found is not None
	return found


def test_une_destination_se_relit_avec_ses_secrets(harness: Harness) -> None:
	repository, _scene = harness
	secrets = {http_transport.SECRET_HEADERS: {"X-Cle": "é"}, http_transport.TOKEN: "jeton"}

	repository.save_destination(SITE, secrets, KEY)

	assert repository.destination("site", KEY) == replace(SITE, secrets=secrets, has_secret=True)
	assert repository.destination("inconnue", KEY) is None


def test_la_liste_des_destinations_n_a_aucun_secret(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_destination(SITE, {http_transport.TOKEN: "jeton"}, KEY)

	assert repository.destinations() == {"site": replace(SITE, has_secret=True)}
	assert "jeton" not in repr(repository.destination("site", KEY))


def test_la_fenetre_sait_quels_secrets_sont_enregistres_sans_leurs_valeurs(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_destination(SITE, {"headers": {"X-Cle": "é", "X-Autre": "è"}, "token": "jeton"}, KEY)
	repository.save_destination(replace(SITE, name="rds"), {}, KEY)

	assert repository.kept_secrets(KEY) == {"site": {"headers": {"X-Cle": True, "X-Autre": True}, "token": True}}
	assert repository.kept_secrets(None) == {}
	with pytest.raises(WrongSecretKey):
		repository.kept_secrets("une-autre-cle")


def test_un_secret_d_un_groupe_change_sans_toucher_aux_autres(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_destination(SITE, {"sftp": {"password": "a", "private_key": "b"}, "email": {"password": "c"}}, KEY)

	repository.save_destination(SITE, {"sftp": {"password": "nouveau", "private_key": None}}, KEY)

	found = repository.destination("site", KEY)
	assert found is not None
	assert found.secrets == {"sftp": {"password": "nouveau"}, "email": {"password": "c"}}


def test_enregistrer_un_secret_change_la_revision(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_destination(SITE, {http_transport.TOKEN: "ancien"}, KEY)
	before = repository.destinations()["site"]
	assert repository.destinations()["site"].revision == before.revision

	repository.save_destination(SITE, {http_transport.TOKEN: "nouveau"}, KEY)

	after = repository.destinations()["site"]
	assert (after == before, after.revision == before.revision) == (True, False)


def test_sans_cle_une_destination_se_lit_sans_ses_secrets(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_destination(SITE, {http_transport.TOKEN: "jeton"}, KEY)
	repository.save_destination(replace(SITE, name="rds"), {}, None)

	assert repository.destination("site", None) == replace(SITE, has_secret=True)
	assert repository.destination("rds", None) == replace(SITE, name="rds")


def test_un_secret_se_retire_ou_se_garde(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_destination(SITE, {http_transport.TOKEN: "jeton", http_transport.PASSWORD: "ancien"}, KEY)

	repository.save_destination(
		replace(SITE, label="RDS"), {http_transport.TOKEN: None, http_transport.PASSWORD: "nouveau"}, KEY
	)
	found = _read(repository)
	assert (found.label, found.secrets) == ("RDS", {http_transport.PASSWORD: "nouveau"})

	repository.save_destination(SITE, {}, KEY)
	repository.save_destination(replace(SITE, label="Sans clé"), {}, None)
	found = _read(repository)
	assert (found.label, found.secrets) == ("Sans clé", {http_transport.PASSWORD: "nouveau"})


def test_un_secret_ne_s_ecrit_pas_sans_cle(harness: Harness) -> None:
	repository, _scene = harness

	with pytest.raises(MissingSecretKey):
		repository.save_destination(SITE, {http_transport.TOKEN: "jeton"}, None)

	assert repository.destinations() == {}


def test_une_autre_cle_ne_dechiffre_pas(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_destination(SITE, {http_transport.TOKEN: "jeton"}, KEY)

	with pytest.raises(WrongSecretKey):
		repository.destination("site", "une-autre-cle")
	with pytest.raises(WrongSecretKey):
		repository.save_destination(SITE, {}, "une-autre-cle")

	assert _read(repository).secrets == {http_transport.TOKEN: "jeton"}


def test_une_publication_se_relit(harness: Harness) -> None:
	repository, _scene = harness
	repository.save_publication(PUBLICATION)
	repository.save_publication(replace(PUBLICATION, name="grille", documents=()))
	repository.save_publication(replace(PUBLICATION, enabled=True))

	assert repository.publications() == {
		"antenne": replace(PUBLICATION, enabled=True),
		"grille": replace(PUBLICATION, name="grille", documents=()),
	}


def test_une_suppression_ne_touche_qu_a_la_sienne(harness: Harness) -> None:
	repository, _scene = harness
	for name in ("a", "b"):
		repository.save_destination(replace(SITE, name=name), {http_transport.TOKEN: name}, KEY)
		repository.save_publication(replace(PUBLICATION, name=name))

	repository.delete_destination("a")
	repository.delete_destination("inconnue")
	assert (list(repository.destinations()), sorted(repository.publications())) == (["b"], ["a", "b"])

	repository.delete_publication("b")
	assert (list(repository.destinations()), list(repository.publications())) == (["b"], ["a"])


def test_un_incident_va_au_log(harness: Harness) -> None:
	repository, scene = harness

	repository.note_incident("push failed", "“site”: refusé", SEVEN)

	assert scene.noted() == [("push failed", "“site”: refusé")]


# ─── Les incidents (https://github.com/dascritch/machincast/issues/687) ───


def test_les_incidents_se_lisent_apres_une_ligne_entre_deux_instants(harness: Harness) -> None:
	repository, scene = harness
	first = scene.add_log("incident", "dead air", "un", SEVEN)
	warning = scene.add_log("warning", "blank", "une alerte", SEVEN)
	scene.add_log("info", "start", "une information", SEVEN)
	second = scene.add_log("incident", "dead air", "deux", SEVEN + MINUTE)
	third = scene.add_log("incident", "dead air", "trois", SEVEN + 2 * MINUTE)

	assert repository.incidents(INCIDENTS, first, SEVEN, SEVEN + MINUTE) == [
		LogEntry(second, SEVEN + MINUTE, "incident", "dead air", "deux")
	]
	found = repository.incidents(INCIDENTS, first, SEVEN + MINUTE, SEVEN + timedelta(days=1))
	assert ([entry.identifier for entry in found], repository.last_logged()) == ([second, third], third)
	found = repository.incidents(Lines(("incident", "warning")), first - 1, SEVEN, SEVEN)
	assert [(entry.identifier, entry.level) for entry in found] == [(first, "incident"), (warning, "warning")]


def test_la_fin_d_un_incident_se_lit_a_part_quel_que_soit_son_niveau(harness: Harness) -> None:
	repository, scene = harness
	before = repository.last_logged()
	start = scene.add_log("incident", "dropped stream", "tombé", SEVEN)
	resumed = scene.add_log("incident", "stream resumption", "repris", SEVEN)
	back = scene.add_log("info", "sound back on the antenna", "revenu", SEVEN)
	scene.add_log("info", "start", "une information", SEVEN)

	def read(lines: Lines) -> list[int]:
		return [entry.identifier for entry in repository.incidents(lines, before, SEVEN, SEVEN)]

	assert read(INCIDENTS) == [start]
	assert read(Lines(ends=True)) == [resumed, back]
	assert read(Lines(("incident",), ends=True)) == [start, resumed, back]


def test_un_envoi_a_un_nombre_d_incidents_borne_les_plus_anciens_d_abord(harness: Harness) -> None:
	repository, scene = harness
	before = repository.last_logged()
	lines = [scene.add_log("incident", "dead air", str(rank), SEVEN) for rank in range(MOST_INCIDENTS + 1)]

	assert [entry.identifier for entry in repository.incidents(INCIDENTS, before, SEVEN, SEVEN)] == lines[:-1]


def test_le_dernier_incident_recu_se_retient_par_destination_et_s_oublie_avec_la_publication(harness: Harness) -> None:
	repository, _scene = harness
	assert repository.told("antenne", "site") is None

	repository.save_publication(PUBLICATION)
	repository.tell("antenne", "site", 3)
	repository.tell("antenne", "rds", 4)
	repository.tell("antenne", "site", 5)
	repository.tell("autre", "site", 1)
	assert (repository.told("antenne", "site"), repository.told("antenne", "rds")) == (5, 4)

	repository.delete_publication("antenne")
	assert (repository.told("antenne", "site"), repository.told("autre", "site")) == (None, 1)


def test_un_declencheur_change_oublie_ce_qui_a_ete_recu(harness: Harness) -> None:
	"""Un bilan retient une heure, un incident une ligne du log : l'un ne vaut pas pour l'autre."""
	repository, _scene = harness
	repository.save_publication(PUBLICATION)
	repository.tell("antenne", "site", 3)

	repository.save_publication(replace(PUBLICATION, gap=7))
	assert repository.told("antenne", "site") == 3

	repository.save_publication(replace(PUBLICATION, trigger=DAILY))
	assert repository.told("antenne", "site") is None


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_les_secrets_sont_chiffres_en_base(base: Base) -> None:
	PostgresPush(base.connection).save_destination(SITE, {http_transport.TOKEN: "jeton-secret"}, KEY)

	row = base.connection.execute("SELECT p::text FROM parameters p").fetchone()
	assert row is not None
	assert ("jeton-secret" not in row[0]) and (b"jeton-secret".hex() not in row[0])


def test_machin_cast_lit_les_reglages_et_note_les_incidents_a_son_role(base: Base) -> None:
	show = base.add_event(SHOW)
	base.add_play(Play(SEVEN, references=References(show), ended=False))
	PostgresPush(base.connection).save_destination(SITE, {http_transport.TOKEN: "jeton"}, KEY)
	base.connection.execute("SET ROLE machincast_cast")
	repository = PostgresPush(base.connection)

	assert _read(repository).secrets == {http_transport.TOKEN: "jeton"}
	assert ([event.id for event in repository.grid()], repository.ongoing_event()) == ([show], show)
	assert len(repository.plays(5)) == 1
	before = repository.last_logged()
	repository.note_incident("push failed", "“site”: refusé", SEVEN)
	assert [entry.identifier for entry in repository.incidents(INCIDENTS, before, SEVEN, SEVEN)] == [
		repository.last_logged()
	]
	repository.tell("antenne", "site", 1)
	with pytest.raises(psycopg.errors.InsufficientPrivilege):
		repository.delete_destination("site")


def test_un_log_vide_n_a_pas_de_derniere_ligne(base: Base) -> None:
	base.connection.execute("DELETE FROM log")

	assert PostgresPush(base.connection).last_logged() == 0


def test_l_interface_regle_les_destinations_a_son_role(base: Base) -> None:
	base.connection.execute("SET ROLE machincast_interface")
	repository = PostgresPush(base.connection)

	repository.save_destination(SITE, {http_transport.TOKEN: "jeton"}, KEY)
	repository.save_publication(PUBLICATION)
	repository.delete_destination("site")

	assert (repository.destinations(), list(repository.publications())) == ({}, ["antenne"])

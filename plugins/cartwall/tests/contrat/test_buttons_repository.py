"""Suite de contrat du port du cartouchier (https://github.com/dascritch/machincast/issues/912).

La même suite se joue sur la doublure en mémoire et sur PostgresButtons, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur et du plugin ; les derniers tests vérifient les rôles de l'interface et de
l'intranet. Un poste sans Docker ignore la moitié PostgreSQL, avec un message.
"""

import sys
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from cartwall_doubles import Base, InMemoryButtons, Scene  # noqa: E402
from machincast_cartwall.buttons import Button, Fields  # noqa: E402
from machincast_cartwall.buttons_postgres import PostgresButtons  # noqa: E402
from machincast_cartwall.buttons_repository import ButtonsRepository  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.plugins import schema  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
RED = "#aa3300"


@pytest.fixture(scope="module")
def server() -> Iterator[tuple[str, int]]:
	"""Un PostgreSQL jetable, aux migrations du cœur et du plugin."""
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
		schema.apply(url, PLUGIN)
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


Harness = tuple[ButtonsRepository, Scene]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryButtons()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresButtons(base.connection), base


def _skips(repository: ButtonsRepository, account: int, *labels: str) -> list[int]:
	return [repository.add(account, Fields(label, RED, "skip_sound")) for label in labels]


def _labels(repository: ButtonsRepository, account: int) -> list[str]:
	return [button.label for button in repository.buttons_of_account(account)]


def test_les_comptes_se_lisent_par_nom(harness: Harness) -> None:
	repository, scene = harness
	regie, infos = scene.add_account("regie"), scene.add_account("infos")

	assert repository.accounts() == [(infos, "infos"), (regie, "regie")]


@pytest.mark.parametrize("kind", ["sequence", "bank", "fallback", "feed"])
def test_les_cibles_d_un_genre_se_lisent_par_nom(harness: Harness, kind: str) -> None:
	repository, scene = harness
	second, first = scene.add_target(kind, "Musiques"), scene.add_target(kind, "Attente")
	for other in {"sequence", "bank", "fallback", "feed"} - {kind}:
		scene.add_target(other, "Autre")

	assert repository.targets(kind) == [(first, "Attente"), (second, "Musiques")]


@pytest.mark.parametrize("kind", ["sequence", "bank", "fallback"])
def test_une_cible_supprimee_ne_se_propose_plus(harness: Harness, kind: str) -> None:
	repository, scene = harness
	scene.add_target(kind, "Musiques")
	scene.delete_target(kind, "Musiques")

	assert repository.targets(kind) == []


@pytest.mark.parametrize(
	("action", "kind", "blank"),
	[
		("insert_sequence", "sequence", "before"),
		("insert_bank", "bank", None),
		("cut_by_fallback", "fallback", None),
		("cut_by_feed", "feed", None),
	],
)
def test_un_bouton_a_sa_cible_et_son_blanc(harness: Harness, action: str, kind: str, blank: str | None) -> None:
	repository, scene = harness
	account, target = scene.add_account("regie"), scene.add_target(kind, "Cible")

	button = repository.add(account, Fields("Bouton", RED, action, target, blank))

	expected = [Button(button, "Bouton", RED, action, target, blank, target_name="Cible")]
	assert repository.buttons_of("regie") == expected
	assert repository.buttons_of_account(account) == expected


def test_un_compte_n_a_que_ses_boutons(harness: Harness) -> None:
	repository, scene = harness
	regie, invite = scene.add_account("regie"), scene.add_account("invite")
	_skips(repository, regie, "a", "b")
	_skips(repository, invite, "c")

	assert [button.label for button in repository.buttons_of("regie")] == ["a", "b"]
	assert _labels(repository, invite) == ["c"]
	assert repository.buttons_of("inconnu") == []


def test_une_cible_supprimee_se_dit(harness: Harness) -> None:
	repository, scene = harness
	account, target = scene.add_account("regie"), scene.add_target("sequence", "Chronique")
	repository.add(account, Fields("Bouton", RED, "insert_sequence", target))
	scene.delete_target("sequence", "Chronique")

	(button,) = repository.buttons_of_account(account)

	assert (button.target_name, button.deleted, button.repeated) == ("Chronique", True, False)


def test_seule_la_derniere_banque_a_l_antenne_qui_ne_se_repete_pas_se_dit(harness: Harness) -> None:
	repository, scene = harness
	account = scene.add_account("regie")
	for name, no_repeat in (("Jingles", True), ("Infos", True), ("Jazz", False)):
		target = scene.add_target("bank", name, no_repeat=no_repeat)
		repository.add(account, Fields(name, RED, "insert_bank", target))

	def repeated() -> list[str]:
		return [button.label for button in repository.buttons_of_account(account) if button.repeated]

	assert repeated() == []
	scene.play_from("Jingles")
	assert repeated() == ["Jingles"]
	scene.play_from("Infos")
	assert repeated() == ["Infos"]
	scene.play_from("Jazz")
	assert repeated() == []


def test_un_bouton_remplace_garde_sa_place(harness: Harness) -> None:
	repository, scene = harness
	account, bank = scene.add_account("regie"), scene.add_target("bank", "Jazz")
	first = repository.add(account, Fields("a", RED, "insert_bank", bank, "both"))
	_skips(repository, account, "b")

	repository.replace(first, Fields("c", "#123456", "advance"))

	assert repository.buttons_of_account(account)[0] == Button(first, "c", "#123456", "advance")
	assert _labels(repository, account) == ["c", "b"]


def test_un_bouton_retire_laisse_sa_place_au_suivant(harness: Harness) -> None:
	repository, scene = harness
	account, other = scene.add_account("regie"), scene.add_account("invite")
	_a, b, _c = _skips(repository, account, "a", "b", "c")
	_skips(repository, other, "d", "e", "f")

	repository.remove(b)
	repository.remove(b)
	_skips(repository, account, "g")

	assert (_labels(repository, account), _labels(repository, other)) == (["a", "c", "g"], ["d", "e", "f"])


def test_un_bouton_change_de_place_avec_son_voisin_sauf_au_bord(harness: Harness) -> None:
	repository, scene = harness
	account, other = scene.add_account("regie"), scene.add_account("invite")
	a, _b, c = _skips(repository, account, "a", "b", "c")
	_skips(repository, other, "d", "e", "f")

	repository.move(a, 1)
	assert _labels(repository, account) == ["b", "a", "c"]
	repository.move(c, -1)
	assert _labels(repository, account) == ["b", "c", "a"]
	repository.move(a, 1)
	repository.move(_b, -1)
	assert _labels(repository, account) == ["b", "c", "a"]
	assert _labels(repository, other) == ["d", "e", "f"]


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_l_intranet_lit_les_boutons_sans_les_regler(base: Base) -> None:
	button = PostgresButtons(base.connection).add(base.add_account("regie"), Fields("a", RED, "skip_sound"))
	base.connection.execute("SET ROLE machincast_webserver")

	assert [found.id for found in PostgresButtons(base.connection).buttons_of("regie")] == [button]
	with pytest.raises(psycopg.errors.InsufficientPrivilege):
		PostgresButtons(base.connection).remove(button)


def test_l_interface_regle_les_boutons_a_son_role(base: Base) -> None:
	account = base.add_account("regie")
	base.connection.execute("SET ROLE machincast_interface")
	repository = PostgresButtons(base.connection)
	first, second = _skips(repository, account, "a", "b")

	repository.move(second, -1)
	repository.replace(second, Fields("c", RED, "advance"))
	repository.remove(first)

	assert _labels(repository, account) == ["c"]

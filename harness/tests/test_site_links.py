"""Le site de la documentation (https://github.com/dascritch/machincast/issues/969) renvoie au dépôt les liens qui sortent de doc/."""

import pytest
from harness.site_links import REPOSITORY, rewrite_links


def _directory(path: str) -> bool:
	return path in {"plugins/feed", "src/machincast"}


def _rewrite(markdown: str, page: str = "fr/regles/tests.md", ref: str = "main") -> str:
	return rewrite_links(markdown, page, ref, _directory)


@pytest.mark.parametrize(
	"link",
	[
		"[suite](developpement.md)",
		"[guide](../utilisateur/antenne.md#premiers-pas)",
		"[ancre](#sous-titre)",
		"[ticket](https://github.com/dascritch/machincast/issues/969)",
		"[courriel](mailto:contact@example.org)",
		"![capture](../captures/antenne.png)",
	],
)
def test_un_lien_qui_reste_dans_doc_est_inchange(link: str) -> None:
	assert _rewrite(link) == link


def test_un_fichier_hors_de_doc_renvoie_au_depot() -> None:
	assert _rewrite("[tests](../../../tests/conftest.py)") == f"[tests]({REPOSITORY}/blob/main/tests/conftest.py)"


def test_un_repertoire_hors_de_doc_renvoie_a_son_arborescence() -> None:
	assert _rewrite("[plugin](../../../plugins/feed)") == f"[plugin]({REPOSITORY}/tree/main/plugins/feed)"


def test_une_ancre_est_conservee() -> None:
	assert (
		_rewrite("[installation](../../../INSTALL.md#prerequis)")
		== f"[installation]({REPOSITORY}/blob/main/INSTALL.md#prerequis)"
	)


def test_un_lien_du_niveau_de_doc_est_resolu_depuis_la_page() -> None:
	assert _rewrite("[spec](../spec.md)", page="fr/regles/tests.md") == "[spec](../spec.md)"
	assert _rewrite("[readme](../README.md)", page="index.md") == f"[readme]({REPOSITORY}/blob/main/README.md)"


def test_la_reference_est_celle_de_la_version_publiee() -> None:
	assert (
		_rewrite("[source](../../../src/machincast)", ref="v0.9.4")
		== f"[source]({REPOSITORY}/tree/v0.9.4/src/machincast)"
	)


def test_plusieurs_liens_dans_une_ligne() -> None:
	text = "[a](../../../LICENSE) puis [b](autre.md) puis [c](../../../plugins/feed)"
	expected = f"[a]({REPOSITORY}/blob/main/LICENSE) puis [b](autre.md) puis [c]({REPOSITORY}/tree/main/plugins/feed)"
	assert _rewrite(text) == expected

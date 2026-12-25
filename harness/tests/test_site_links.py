"""Le site de la documentation (https://github.com/dascritch/machincast/issues/969) renvoie au dépôt les liens qui sortent de doc/."""

import tomllib
from pathlib import Path

import pytest
from harness.site_links import REPOSITORY, navigation, on_site, prepare, rewrite_links


def _directory(path: str) -> bool:
	return path in {"plugins/feed", "src/machincast"}


def _rewrite(markdown: str, page: str = "fr/administration/tests.md", ref: str = "main") -> str:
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


def test_une_image_en_html_hors_de_doc_est_servie_par_le_depot() -> None:
	assert (
		_rewrite('<img src="../../../src/machincast/interface/machincast.png" width="64">')
		== f'<img src="{REPOSITORY}/raw/main/src/machincast/interface/machincast.png" width="64">'
	)


def test_une_image_en_html_de_doc_est_inchangee() -> None:
	image = '<img src="../captures/antenne.png" width="64">'
	assert _rewrite(image) == image


def test_un_lien_du_niveau_de_doc_est_resolu_depuis_la_page() -> None:
	assert _rewrite("[accueil](../../index.md)") == "[accueil](../../index.md)"
	assert _rewrite("[readme](../README.md)", page="index.md") == f"[readme]({REPOSITORY}/blob/main/README.md)"


@pytest.mark.parametrize(
	("link", "target"),
	[
		("../spec/9-configuration.md", "blob/main/doc/fr/spec/9-configuration.md"),
		("../spec.md#sommaire", "blob/main/doc/fr/spec.md#sommaire"),
		("../developpement/poste.md", "blob/main/doc/fr/developpement/poste.md"),
		("../regles/code.md", "blob/main/doc/fr/regles/code.md"),
		("../architecture.md", "blob/main/doc/fr/architecture.md"),
	],
)
def test_une_page_pour_les_developpeurs_se_lit_dans_le_depot(link: str, target: str) -> None:
	assert _rewrite(f"[page]({link})") == f"[page]({REPOSITORY}/{target})"


def test_la_reference_est_celle_de_la_version_publiee() -> None:
	assert (
		_rewrite("[source](../../../src/machincast)", ref="v0.9.4")
		== f"[source]({REPOSITORY}/tree/v0.9.4/src/machincast)"
	)


def test_plusieurs_liens_dans_une_ligne() -> None:
	text = "[a](../../../LICENSE) puis [b](autre.md) puis [c](../../../plugins/feed)"
	expected = f"[a]({REPOSITORY}/blob/main/LICENSE) puis [b](autre.md) puis [c]({REPOSITORY}/tree/main/plugins/feed)"
	assert _rewrite(text) == expected


def _repository(root: Path) -> Path:
	"""Un dépôt minimal : deux pages, une image, un plugin, et l'habillage du site."""
	for name, content in {
		"doc/index.md": "[licence](../LICENSE)",
		"doc/fr/guide.md": "[feed](../../plugins/feed) et [accueil](../index.md)",
		"doc/banner.jpg": "image",
		"plugins/feed/README.md": "# Feed",
		"pages/assets/site.css": "body {}",
		"zensical.toml": '[project]\nsite_name = "MachinCast"\n',
	}.items():
		path = root / name
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_text(content, encoding="utf-8")
	return root


def test_la_preparation_copie_la_documentation_ses_liens_reecrits_sans_toucher_a_doc(tmp_path: Path) -> None:
	root = _repository(tmp_path)
	prepare(root, "v0.9.4")
	prepared = root / "_doc"
	assert (prepared / "index.md").read_text(encoding="utf-8") == f"[licence]({REPOSITORY}/blob/v0.9.4/LICENSE)"
	assert (prepared / "fr" / "guide.md").read_text(
		encoding="utf-8"
	) == f"[feed]({REPOSITORY}/tree/v0.9.4/plugins/feed) et [accueil](../index.md)"
	assert (prepared / "banner.jpg").read_text(encoding="utf-8") == "image"
	assert (root / "doc" / "index.md").read_text(encoding="utf-8") == "[licence](../LICENSE)"


def test_la_preparation_ajoute_l_habillage_du_site(tmp_path: Path) -> None:
	root = _repository(tmp_path)
	prepare(root, "main")
	assert (root / "_doc" / "assets" / "site.css").is_file()


def test_la_preparation_repart_de_zero(tmp_path: Path) -> None:
	root = _repository(tmp_path)
	prepare(root, "main")
	(root / "doc" / "fr" / "guide.md").unlink()
	prepare(root, "main")
	assert not (root / "_doc" / "fr" / "guide.md").exists()


def test_le_site_n_a_aucune_page_pour_les_developpeurs(tmp_path: Path) -> None:
	"""https://github.com/dascritch/machincast/issues/1036 : un développeur les lit dans son clone du dépôt."""
	root = _documentation(_repository(tmp_path) / "doc").parent
	for name in ("developpement/README.md", "regles/code.md", "spec.md", "spec/1-vocabulaire.md", "architecture.md"):
		path = root / "doc" / "fr" / name
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_text("# Développeur", encoding="utf-8")
	prepare(root, "main")
	prepared = sorted(entry.name for entry in (root / "_doc" / "fr").iterdir())
	assert prepared == ["administration", "guide.md", "utilisateur", "utilisation.md"]
	assert (root / "doc" / "fr" / "spec.md").is_file()


def _documentation(root: Path) -> Path:
	"""Deux guides et une page, en français : l'ordre du sommaire du guide n'est pas celui de l'alphabet."""
	for name, content in {
		"index.md": "# MachinCast",
		"fr/utilisation.md": "# Utilisation",
		"fr/administration/README.md": "# Guide d'administration",
		"fr/utilisateur/README.md": "# Guide de l'antenne\n\n1. [Prise en main](prise-en-main.md)\n2. [Antenne](antenne.md)",
		"fr/utilisateur/antenne.md": "# Antenne",
		"fr/utilisateur/oubliee.md": "# Oubliée du sommaire",
		"fr/utilisateur/prise-en-main.md": "# Prise en main",
		"fr/utilisateur/aide/api.md": "# Aide sur l'API",
	}.items():
		path = root / name
		path.parent.mkdir(parents=True, exist_ok=True)
		path.write_text(content, encoding="utf-8")
	return root


def test_le_menu_suit_les_publics_puis_le_sommaire_de_chaque_guide(tmp_path: Path) -> None:
	assert navigation(_documentation(tmp_path)) == [
		"index.md",
		{
			"Français": [
				{
					"Guide de l'antenne": [
						"fr/utilisateur/README.md",
						"fr/utilisateur/prise-en-main.md",
						"fr/utilisateur/antenne.md",
						"fr/utilisateur/oubliee.md",
						{"Aide de chaque onglet": ["fr/utilisateur/aide/api.md"]},
					]
				},
				{"Guide d'administration": ["fr/administration/README.md"]},
				"fr/utilisation.md",
			]
		},
	]


def test_la_preparation_ecrit_la_configuration_avec_son_menu(tmp_path: Path) -> None:
	root = _repository(tmp_path)
	_documentation(root / "doc")
	prepare(root, "main")
	project = tomllib.loads((root / "_zensical.toml").read_text(encoding="utf-8"))["project"]
	assert project["site_name"] == "MachinCast"
	assert project["nav"] == navigation(root / "_doc")


def test_le_menu_du_depot_a_toutes_les_pages_du_site(tmp_path: Path) -> None:
	depot = Path(__file__).resolve().parents[2]
	for name in ("doc", "pages", "zensical.toml"):
		(tmp_path / name).symlink_to(depot / name)
	prepare(tmp_path, "main")
	documentation = tmp_path / "_doc"

	def pages(entries: list[object]) -> list[str]:
		found = []
		for entry in entries:
			if isinstance(entry, str):
				found.append(entry)
			elif isinstance(entry, dict):
				for section in entry.values():
					found.extend(pages(section))
		return found

	names = [page.relative_to(depot).as_posix() for page in (depot / "doc").rglob("*.md")]
	expected = sorted(name.removeprefix("doc/") for name in names if on_site(name))
	assert sorted(pages(list(navigation(documentation)))) == expected


def test_une_page_du_site_ne_porte_que_sa_partie_du_menu() -> None:
	"""https://github.com/dascritch/machincast/issues/1036 : le menu complet, 258 liens, doublait le poids des pages."""
	configuration = tomllib.loads((Path(__file__).resolve().parents[2] / "zensical.toml").read_text(encoding="utf-8"))
	assert "navigation.prune" in configuration["project"]["theme"]["features"]

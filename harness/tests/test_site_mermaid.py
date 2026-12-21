"""Les diagrammes Mermaid de la documentation sont dessinés par le site (https://github.com/dascritch/machincast/issues/973)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_le_site_declare_le_format_mermaid_des_blocs_de_code() -> None:
	configuration = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
	assert "pymdownx.superfences" in configuration
	assert "name: mermaid" in configuration


def test_les_pages_qui_ont_des_diagrammes_les_ecrivent_en_blocs_mermaid() -> None:
	pages = [path for path in (ROOT / "doc").rglob("*.md") if "```mermaid" in path.read_text(encoding="utf-8")]
	assert pages, "plus aucun diagramme Mermaid : retirer la déclaration de mkdocs.yml"

"""Rapport des tests au format JUnit dans la CI (https://github.com/dascritch/machincast/issues/846).

Chaque lancement de pytest et de bats de la CI écrit un rapport JUnit XML, que le workflow publie sur la PR.
Les fichiers se lisent en texte : le job de décodage n'installe pas PyYAML.
"""

from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
WORKFLOW = RACINE / ".github" / "workflows" / "tests-ci.yml"
METRIQUES = RACINE / ".github" / "workflows" / "metriques.yml"
LANCEUR = RACINE / "tests" / "integration_ci" / "lancer.sh"
PUBLICATION = "mikepenz/action-junit-report@"
GARDE = "changements"
"""Le job qui dit si la PR modifie du code : il ne lance aucun test, donc ne publie aucun rapport."""


def _lines_running(chemin: Path, commande: str) -> list[str]:
	lignes = []
	for ligne in chemin.read_text(encoding="utf-8").splitlines():
		if (commande in ligne) and (not ligne.lstrip().startswith("#")):
			lignes.append(ligne)
	return lignes


def _blocks_of_jobs(texte: str) -> dict[str, str]:
	"""Découpe la section jobs du workflow en blocs, un par job, indentés de deux espaces."""
	blocs: dict[str, str] = {}
	courant = ""
	dans_jobs = False
	for ligne in texte.splitlines():
		if ligne == "jobs:":
			dans_jobs = True
		if (
			(dans_jobs)
			and (ligne.startswith("  "))
			and (not ligne.startswith("   "))
			and (ligne.rstrip().endswith(":"))
		):
			courant = ligne.strip().rstrip(":")
			blocs[courant] = ""
		if courant:
			blocs[courant] += ligne + "\n"
	return blocs


def _test_jobs() -> dict[str, str]:
	"""Les blocs des jobs qui lancent des tests : tous, sauf la garde."""
	blocs = _blocks_of_jobs(WORKFLOW.read_text(encoding="utf-8"))
	return {nom: bloc for nom, bloc in blocs.items() if nom != GARDE}


def test_chaque_lancement_de_pytest_du_workflow_ecrit_un_rapport_junit() -> None:
	lignes = _lines_running(WORKFLOW, "-m pytest")
	assert lignes
	for ligne in lignes:
		assert "--junitxml=" in ligne, ligne
		assert "junit_family=xunit1" in ligne, ligne


def test_chaque_module_de_la_suite_complete_ecrit_un_rapport_junit() -> None:
	lignes = _lines_running(LANCEUR, "-m pytest")
	assert lignes
	for ligne in lignes:
		assert "--junitxml=" in ligne, ligne
		assert "junit_family=xunit1" in ligne, ligne


def test_les_tests_du_wrapper_ecrivent_un_rapport_junit() -> None:
	lignes = _lines_running(LANCEUR, "bats ")
	assert lignes
	for ligne in lignes:
		assert "--report-formatter junit" in ligne, ligne


def test_chaque_job_de_tests_publie_son_rapport_meme_en_echec() -> None:
	blocs = _test_jobs()
	assert set(blocs) == {"regles", "decodage", "contrat", "suite"}
	for nom, bloc in blocs.items():
		assert PUBLICATION in bloc, nom
		publication = bloc.split(PUBLICATION, 1)[0].rsplit("- name:", 1)[1]
		assert "if: always()" in publication, nom


def test_le_rapport_publie_liste_chaque_test_par_son_fichier() -> None:
	"""Le format xunit1 de pytest garde le fichier et la ligne de chaque test ; xunit2, son défaut, les perd."""
	blocs = _test_jobs()
	for nom, bloc in blocs.items():
		assert "include_passed: true" in bloc, nom
		assert "include_skipped: true" in bloc, nom
		assert "group_suite: true" in bloc, nom


def test_le_check_des_jobs_de_pr_annote_chaque_test_a_son_fichier() -> None:
	"""Le check ne montre que des annotations ; la suite complète, des milliers de tests, garde son tableau au résumé du run."""
	blocs = _test_jobs()
	for nom in ("regles", "decodage", "contrat"):
		assert "annotate_notice: true" in blocs[nom], nom
	assert "annotate_notice: true" not in blocs["suite"]


def test_chaque_job_de_tests_garde_ses_rapports_en_artefact() -> None:
	blocs = _test_jobs()
	for nom, bloc in blocs.items():
		assert "actions/upload-artifact@" in bloc, nom


def test_le_workflow_peut_ecrire_les_checks_de_la_pr() -> None:
	texte = WORKFLOW.read_text(encoding="utf-8")
	assert "checks: write" in texte


def test_chaque_job_de_pr_ne_tourne_que_si_la_pr_le_concerne() -> None:
	"""Chaque job de tests lit sa propre sortie de la garde ; la suite complète reste un lancement à la main."""
	blocs = _blocks_of_jobs(WORKFLOW.read_text(encoding="utf-8"))
	assert "harness.code_changes" in blocs[GARDE]
	for nom in ("decodage", "contrat"):
		assert f"{nom}: ${{{{ steps.filtre.outputs.{nom} }}}}" in blocs[GARDE], nom
		assert f"needs: {GARDE}" in blocs[nom], nom
		assert f"if: needs.{GARDE}.outputs.{nom} == 'true'" in blocs[nom], nom


def test_les_regles_du_code_se_lisent_a_chaque_pr() -> None:
	"""https://github.com/dascritch/machincast/issues/1017 : sans garde, le job tourne aussi pour un script bash ou une
	dépendance."""
	bloc = _test_jobs()["regles"]
	assert "tests/socle/test_code_rules.py" in bloc
	assert GARDE not in bloc
	assert "\n    if:" not in bloc


def test_les_scenarios_de_la_documentation_se_jouent_a_chaque_pr() -> None:
	"""https://github.com/dascritch/machincast/issues/1078 : sans garde, le job tourne aussi pour une PR de documentation."""
	bloc = _blocks_of_jobs(METRIQUES.read_text(encoding="utf-8"))["documentation"]
	assert "tests/socle/test_documentation.py" in bloc
	assert GARDE not in bloc
	assert "\n    if:" not in bloc


def test_les_tests_du_harnais_se_jouent_a_chaque_pr() -> None:
	"""https://github.com/dascritch/machincast/issues/1080 : ils lisent le dépôt, une PR en casse un sans toucher au harnais."""
	bloc = _blocks_of_jobs(METRIQUES.read_text(encoding="utf-8"))["harnais"]
	assert "pytest --noconftest harness/tests" in bloc
	assert GARDE not in bloc
	assert "\n    if:" not in bloc

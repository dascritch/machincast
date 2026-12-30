"""Étapes du garde-fou des fichiers, vérifié en lisant le code (https://github.com/dascritch/machincast/issues/1270).

La CI les joue à chaque PR, avec pytest et pytest-bdd pour seules dépendances, et sans tests/conftest.py.
"""

from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then

from machincast.protection import unjustified

ROOT = Path(__file__).resolve().parents[2]

scenarios("protected_code.feature")


@given(parsers.parse("le code « {code} »"), target_fixture="code")
def written(code: str) -> str:
	return code


@then(
	parsers.parse(
		"chaque suppression, renommage ou remplacement de fichier de src, bin et install.sh porte la justification"
		" « {marks} »"
	)
)
def justified_code(marks: str) -> None:
	files = [*sorted((ROOT / "src").rglob("*.py")), ROOT / "bin" / "Machin", ROOT / "install.sh"]
	faults = []
	for path in files:
		for number, line in unjustified(path.read_text(encoding="utf-8"), bash=path.suffix != ".py"):
			faults.append(f"{path.relative_to(ROOT)}:{number} : {line.strip()}")
	assert not faults, "suppressions sans « " + marks + " » :\n" + "\n".join(faults)


@then(parsers.re(r"le garde-fou (?P<verdict>refuse|accepte) ce code"))
def guarded(code: str, verdict: str) -> None:
	found = unjustified(code, bash=code.startswith(("rm ", "mv ")))
	assert bool(found) is (verdict == "refuse"), found

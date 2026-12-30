"""L'adaptateur Qt de la règle du nom d'une séquence (https://github.com/dascritch/machincast/issues/775).

Le service rend son résultat ; l'adaptateur l'émet en signal : accepted pour le nom conformé, refused pour la raison et
le champ. Le faux du port vient de tests/doubles, comme au test de contrat.
"""

from pytestqt.qtbot import QtBot

from machincast.interface.sequence_name import NameGate
from machincast.shared.result import Err, Ok
from tests.doubles.schedule import InMemoryRepository


def test_nom_accepte_emet_accepted_avec_le_nom_conforme(qtbot: QtBot) -> None:
	gate = NameGate(InMemoryRepository())

	with qtbot.waitSignal(gate.accepted, timeout=1000) as blocker:
		outcome = gate.check("  Accroche ", None)

	assert blocker.args == ["Accroche"]
	assert outcome == Ok("Accroche")


def test_nom_pris_emet_refused_avec_la_raison_et_le_champ(qtbot: QtBot) -> None:
	names = InMemoryRepository()
	names.add_sequence(1, "Accroche")
	gate = NameGate(names)

	with qtbot.waitSignal(gate.refused, timeout=1000) as blocker:
		outcome = gate.check("Accroche", None)

	assert blocker.args == ["taken", "internal_name"]
	assert isinstance(outcome, Err)


def test_nom_vide_emet_refused_avec_la_raison_requise(qtbot: QtBot) -> None:
	gate = NameGate(InMemoryRepository())

	with qtbot.waitSignal(gate.refused, timeout=1000) as blocker:
		gate.check("", None)

	assert blocker.args == ["required", "internal_name"]

"""La règle du nom d'une séquence, en Python pur (https://github.com/dascritch/machincast/issues/775).

Ce test ne charge ni Qt, ni psycopg, ni la base : le service reçoit un faux de son port, SequenceNames, et rend
Ok avec le nom conformé, ou Err avec la raison du refus et le champ en cause.
"""

from machincast.shared.result import Err, Ok
from machincast.shared.sequence_rules import FIELD, NameProblem, NameRefusal, check_name


class Names:
	"""Un faux du port : les noms pris, avec l'identifiant de la séquence qui les porte."""

	def __init__(self, owners: dict[str, int] | None = None) -> None:
		self.owners = (owners) or ({})
		self.asked: list[str] = []

	def name_taken(self, name: str, identifier: int | None) -> bool:
		self.asked.append(name)
		return (name in self.owners) and (self.owners[name] != identifier)


def test_nom_libre_est_accepte() -> None:
	assert check_name(Names(), "Accroche", None) == Ok("Accroche")


def test_nom_est_conforme_avant_la_verification() -> None:
	assert check_name(Names(), "  Accroche\t  matin ", None) == Ok("Accroche matin")


def test_nom_vide_est_refuse_sans_interroger_le_port() -> None:
	names = Names()

	assert check_name(names, "", None) == Err(NameRefusal(NameProblem.REQUIRED, FIELD, ""))
	assert names.asked == []


def test_nom_blanc_est_refuse_comme_vide() -> None:
	assert check_name(Names(), " \t ", None) == Err(NameRefusal(NameProblem.REQUIRED, FIELD, ""))


def test_nom_pris_par_une_autre_sequence_est_refuse() -> None:
	names = Names({"Accroche": 7})

	assert check_name(names, "Accroche", None) == Err(NameRefusal(NameProblem.TAKEN, FIELD, "Accroche"))


def test_sequence_garde_son_propre_nom() -> None:
	names = Names({"Accroche": 7})

	assert check_name(names, "Accroche", 7) == Ok("Accroche")

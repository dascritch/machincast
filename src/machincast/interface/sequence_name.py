"""L'adaptateur Qt de la règle du nom d'une séquence (https://github.com/dascritch/machincast/issues/775).

Il appelle le service machincast.shared.sequence_rules, et émet son résultat en signal : accepted avec le nom conformé,
refused avec la raison (NameProblem.value) et le champ en cause. La fiche d'une séquence (machincast.interface.
sequence_card) lit le résultat rendu, et le traduit en refus. Ce module ne charge ni les préférences, ni GStreamer.
"""

from PySide6.QtCore import QObject, Signal

from machincast.shared.result import Err, Ok, Result
from machincast.shared.sequence_rules import NameRefusal, SequenceNames, check_name


class NameGate(QObject):
	"""Le service du nom, et ses signaux."""

	accepted = Signal(str)
	"""Le nom conformé, accepté."""
	refused = Signal(str, str)
	"""La raison du refus (NameProblem.value), et le champ en cause (FIELD)."""

	def __init__(self, names: SequenceNames, parent: QObject | None = None) -> None:
		super().__init__(parent)
		self._names = names

	def check(self, text: str, identifier: int | None) -> Result[str, NameRefusal]:
		"""Le résultat du service, émis en signal à la fois."""
		outcome = check_name(self._names, text, identifier)
		match outcome:
			case Ok(value=name):
				self.accepted.emit(name)
			case Err(error=refusal):
				self.refused.emit(refusal.reason.value, refusal.field)
		return outcome

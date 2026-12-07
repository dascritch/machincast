"""L'avertissement de la fiche d'une banque surveillée, dans Machin interface
(https://github.com/dascritch/machincast/issues/433), par le point « interface.bank_card »
(https://github.com/dascritch/machincast/issues/591).

La section, cachée, ne montre rien : à chaque lecture de la banque, elle estime sa rotation dans l'événement choisi
dans la fenêtre du plugin, le premier fil antenne par défaut, et la compare à la rotation visée. Hors de la marge, son
avertissement s'affiche en haut de la fiche, sur le liseré orange : il ne refuse rien, et la fiche s'enregistre. Une
banque non surveillée, hors de la liste de l'événement, ou dont l'intervalle est inconnu, n'en a pas.
"""

from PySide6.QtWidgets import QWidget

from machincast.interface.card import CardSection
from machincast_rotation_audit.estimate import LONG, SHORT, Rotation, Target, status
from machincast_rotation_audit.queries import Connection
from machincast_rotation_audit.targets import audit, chosen_event, read_targets
from machincast_rotation_audit.texts import duration, hours, t

WARNINGS = {
	SHORT: (
		"Rotation too short: a title of “{bank}” plays about every {interval} in “{event}”, for {target} ± {margin}"
		" targeted."
	),
	LONG: (
		"Rotation too long: a title of “{bank}” plays about every {interval} in “{event}”, for {target} ± {margin}"
		" targeted."
	),
}
"""L'avertissement d'une rotation hors de sa marge, à traduire."""


def warning_of(rotation: Rotation, target: Target, event: str) -> str:
	"""L'avertissement de la rotation, vide dans la marge ou inconnue."""
	found = WARNINGS.get(status(rotation, target))
	if found is None:
		return ""
	return t(found).format(
		bank=rotation.name,
		interval=duration(rotation.interval),
		event=event,
		target=hours(target.interval),
		margin=hours(target.margin),
	)


class RotationSection(CardSection):
	def __init__(self, connection: Connection, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("rotation_audit")
		self.connection = connection
		self.text = ""
		self.hide()

	def read(self, identifier: int | None) -> None:
		self.text = ""
		if identifier is not None:
			self.text = self._warning(identifier)
		self.warned.emit()

	def _warning(self, bank: int) -> str:
		target = read_targets(self.connection).get(bank)
		event = chosen_event(self.connection)
		if (target is None) or (event is None):
			return ""
		for rotation in audit(self.connection, event[0]):
			if rotation.bank == bank:
				return warning_of(rotation, target, event[1])
		return ""

	def write(self, identifier: int) -> None:
		"""Rien à écrire : la section ne fait qu'avertir."""

	def warning(self) -> str:
		return self.text

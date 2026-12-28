"""Les champs d'un mode d'envoi, dans le formulaire de l'onglet « Destinations »
(https://github.com/dascritch/machincast/issues/1138)."""

from collections.abc import Callable
from typing import Any, Protocol

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QLabel, QWidget

from machincast_push.model import Destination


class Editor(Protocol):
	"""Ce que l'onglet « Destinations » prête aux champs d'un mode d'envoi."""

	def widget(self) -> QWidget:
		"""Le parent des champs."""
		...

	def current_name(self) -> str:
		"""La clé de la destination montrée, ou "" sans destination."""
		...

	def save(self) -> bool:
		"""Enregistre la destination telle que le formulaire la montre ; vrai si elle l'est."""
		...

	def keeps_secrets(self) -> bool:
		"""machincast.toml a la clé qui chiffre les secrets : sans elle, enregistrer un secret est refusé."""
		...

	def tell(self, text: str) -> None:
		"""Écrit ce texte dans la ligne de résultat de la fenêtre."""
		...

	def notify(self, text: str, *, failure: bool) -> None:
		"""Un résultat à ne pas manquer : dans la ligne de résultat, et dans une fenêtre."""
		...


class Panel(QObject):
	"""Les champs d'un mode : l'onglet les place, et ne montre que ceux du mode choisi."""

	changed = Signal()
	"""Une saisie : la destination peut s'enregistrer."""
	arranged = Signal()
	"""Les champs à montrer ne sont plus les mêmes."""
	addressed = False
	"""Le mode envoie à une adresse : le champ « Adresse » se montre."""

	def __init__(self, editor: Editor) -> None:
		super().__init__(editor.widget())
		self.editor = editor
		self.rows: list[tuple[str, QWidget]] = []
		"""Chaque champ et son étiquette, déjà traduite ; sans étiquette, il prend toute la largeur."""

	def shows(self, field: QWidget) -> bool:
		"""Ce champ se montre quand le mode est choisi."""
		return True

	def fill(self, destination: Destination) -> None:
		"""Montre les réglages de cette destination ; d'un secret, la fenêtre sait seulement s'il est enregistré
		(Destination.kept)."""

	def settings(self) -> dict[str, Any]:
		"""Les réglages en clair à enregistrer, par leur clé."""
		return {}

	def secrets(self, stored: Destination) -> dict[str, Any]:
		"""Les secrets à changer, par leur clé ; None en retire un, et un champ laissé vide garde celui qui est
		enregistré."""
		return {}


class NotePanel(Panel):
	"""Un mode sans réglage : une phrase, écrite à chaque destination montrée."""

	def __init__(self, editor: Editor, name: str, text: Callable[[], str]) -> None:
		super().__init__(editor)
		self.text = text
		self.note = QLabel(editor.widget())
		self.note.setObjectName(name)
		self.note.setWordWrap(True)
		self.rows = [("", self.note)]

	def fill(self, destination: Destination) -> None:
		self.note.setText(self.text())

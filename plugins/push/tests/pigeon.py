"""Un mode d'envoi qu'un plugin ajoute à « push » : le pigeon voyageur, doublure en mémoire du port
machincast_push.transport.Transport (https://github.com/dascritch/machincast/issues/1138)."""

from collections.abc import Sequence
from typing import Any

from machincast_push.model import Destination
from machincast_push.panel import Editor, Panel
from machincast_push.rendering import Rendered
from machincast_push.transport import Outcome, Transport
from PySide6.QtWidgets import QLineEdit


class PigeonPanel(Panel):
	def __init__(self, editor: Editor) -> None:
		super().__init__(editor)
		self.loft = QLineEdit(editor.widget())
		self.ring = QLineEdit(editor.widget())
		self.rows = [("Volière", self.loft), ("Bague", self.ring)]
		self.loft.textChanged.connect(self.changed)

	def fill(self, destination: Destination) -> None:
		self.loft.setText(destination.settings.get("voliere", ""))
		self.ring.clear()

	def settings(self) -> dict[str, Any]:
		return {"voliere": self.loft.text()}

	def secrets(self, stored: Destination) -> dict[str, Any]:
		if self.ring.text() == "":
			return {}
		return {"bague": self.ring.text()}


class Pigeon(Transport):
	name = "pigeon"

	def __init__(self) -> None:
		self.carried: dict[tuple[str, str], str] = {}
		"""Ce que chaque pigeon a emporté, par sa bague et le nom du fichier."""

	def label(self) -> str:
		return "Pigeon"

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		ring = destination.secret("bague")
		for document in documents:
			self.carried[ring, document.filename] = document.content.decode()
		loft = destination.settings["voliere"]
		return Outcome(success=True, reason=f"pigeon {ring}, volière {loft}, {len(documents)} document.")

	def panel(self, editor: Editor) -> Panel:
		return PigeonPanel(editor)

	def refusal(self, destination: Destination, filename: str) -> str:
		if filename.endswith(".jpg"):
			return f"{filename} est trop lourd pour un pigeon"
		return ""

	def advice(self, destination: Destination, outcome: Outcome) -> str:
		return " Il est rentré."

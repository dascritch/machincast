"""Les modes d'envoi que des plugins ajoutent à « push », doublures en mémoire du port machincast_push.api.Transport :
le pigeon voyageur (https://github.com/dascritch/machincast/issues/1138), aux champs faits à la main ; le tiroir, qui garde
les documents ; le crieur, qui publie des messages (https://github.com/dascritch/machincast/issues/1152) ; le postier, qui écrit à une
personne."""

from collections.abc import Sequence
from typing import Any

from machincast_push.api import Destination, Message, Messenger, Outcome, Refused, Rendered, Social, Transport
from machincast_push.api_panel import Editor, Field, FormPanel, NotePanel, Panel, gap_field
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


class Drawer(Transport):
	name = "tiroir"

	def __init__(self) -> None:
		self.kept: dict[tuple[str, str], str] = {}
		"""Le dernier texte de chaque document, par la destination et son nom de fichier."""

	def label(self) -> str:
		return "Tiroir"

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		for document in documents:
			self.kept[destination.name, document.filename] = document.content.decode()
		return Outcome(success=True, reason="rangé")

	def panel(self, editor: Editor) -> Panel:
		return NotePanel(editor, "tiroir_note", lambda: "")


class Crier(Social):
	name = "crieur"

	def __init__(self) -> None:
		self.now = 0.0
		super().__init__(lambda: self.now)
		self.cried: list[Message] = []
		self.voiceless = False

	def label(self) -> str:
		return "Crieur"

	def publish(self, destination: Destination, message: Message) -> None:
		if self.voiceless:
			raise Refused("aphone")
		self.cried.append(message)

	def check(self, destination: Destination) -> str:
		return "crieur assermenté"

	def panel(self, editor: Editor) -> Panel:
		fields = (
			Field("place", "Place"),
			Field("voice", "Voix", "high", choices=(("high", "Aiguë"), ("low", "Grave"))),
			Field("bell", "Cloche", default=False),
			gap_field(0),
			Field("password", "Mot de passe", secret=True),
		)
		return FormPanel(editor, self.name, fields)


class Postman(Messenger):
	"""Un mode qui écrit à une personne."""

	name = "postier"

	def label(self) -> str:
		return "Courrier"

	def send(self, destination: Destination, message: Message) -> str:
		return "distribué"

	def panel(self, editor: Editor) -> Panel:
		return FormPanel(editor, self.name, (Field("street", "Rue"),))

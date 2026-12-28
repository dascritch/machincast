"""Les champs de l'envoi en HTTP : la méthode, l'authentification, et ce qu'elle demande. Un mot de passe, un jeton ou la
valeur d'un en-tête ne sont jamais réaffichés : laissés vides, ils gardent la valeur enregistrée."""

from collections.abc import Mapping
from typing import Any

from PySide6.QtWidgets import QComboBox, QLineEdit, QPlainTextEdit, QWidget

from machincast_push import http_transport as http
from machincast_push.model import Destination
from machincast_push.panel import Editor, Panel
from machincast_push.texts import t

AUTHENTICATION_LABELS = (
	(http.NONE, "None"),
	(http.BASIC, "Username and password"),
	(http.BEARER, "Token"),
	(http.HEADERS, "Free headers"),
)
KEPT = "saved, leave empty to keep it"
"""Le texte d'un champ secret déjà enregistré."""


def header_lines(text: str) -> dict[str, str]:
	"""Les en-têtes libres, une ligne « Nom: valeur » chacun ; une valeur vide garde celle qui est enregistrée."""
	found = {}
	for line in text.splitlines():
		name, _separator, value = line.partition(":")
		found[name.strip()] = value.strip()
	found.pop("", None)
	return found


def typed(values: Mapping[str, str]) -> dict[str, Any]:
	"""Ce qui a été tapé : un champ laissé vide ne change rien."""
	return {name: value for name, value in values.items() if value != ""}


class HttpPanel(Panel):
	addressed = True

	def __init__(self, editor: Editor) -> None:
		super().__init__(editor)
		parent = editor.widget()
		self.method = QComboBox(parent)
		self.method.setObjectName("method")
		self.method.addItems(list(http.METHODS))
		self.authentication = QComboBox(parent)
		self.authentication.setObjectName("authentication")
		for value, text in AUTHENTICATION_LABELS:
			self.authentication.addItem(t(text), value)
		self.authentication.currentIndexChanged.connect(self.arranged)
		self.username = self._line("username")
		self.password = self._line("password", QLineEdit.EchoMode.Password)
		self.token = self._line("token", QLineEdit.EchoMode.Password)
		self.headers = QPlainTextEdit(parent)
		self.headers.setObjectName("headers")
		self.headers.setPlaceholderText(t("One header per line: Name: value"))
		self.headers.setMaximumHeight(60)
		self.rows = [
			(t("Method"), self.method),
			(t("Authentication"), self.authentication),
			(t("Username"), self.username),
			(t("Password"), self.password),
			(t("Token"), self.token),
			(t("Headers"), self.headers),
		]
		self.wanted_by: dict[QWidget, str] = {
			self.username: http.BASIC,
			self.password: http.BASIC,
			self.token: http.BEARER,
			self.headers: http.HEADERS,
		}
		"""L'authentification qui demande ce champ."""
		for signal in (
			self.method.currentIndexChanged,
			self.authentication.currentIndexChanged,
			self.username.textChanged,
			self.password.textChanged,
			self.token.textChanged,
			self.headers.textChanged,
		):
			signal.connect(self.changed)

	def _line(self, name: str, echo: QLineEdit.EchoMode = QLineEdit.EchoMode.Normal) -> QLineEdit:
		field = QLineEdit(self.editor.widget())
		field.setObjectName(name)
		field.setEchoMode(echo)
		return field

	def shows(self, field: QWidget) -> bool:
		chosen = str(self.authentication.currentData())
		return self.wanted_by.get(field, chosen) == chosen

	def fill(self, destination: Destination) -> None:
		found = http.http_settings(destination.settings)
		self.method.setCurrentText(found.method)
		self.authentication.setCurrentIndex(max(self.authentication.findData(found.authentication), 0))
		self.username.setText(found.username)
		for field, secret in ((self.password, http.PASSWORD), (self.token, http.TOKEN)):
			field.clear()
			field.setPlaceholderText("")
			if destination.kept.get(secret):
				field.setPlaceholderText(t(KEPT))
		self.headers.setPlainText("\n".join(f"{header}: " for header in found.headers))

	def settings(self) -> dict[str, Any]:
		return http.HttpSettings(
			method=self.method.currentText(),
			authentication=str(self.authentication.currentData()),
			username=self.username.text(),
			headers=tuple(header_lines(self.headers.toPlainText())),
		).public()

	def secrets(self, stored: Destination) -> dict[str, Any]:
		changes = typed({http.PASSWORD: self.password.text(), http.TOKEN: self.token.text()})
		lines = header_lines(self.headers.toPlainText())
		removed = dict.fromkeys({*stored.kept.get(http.SECRET_HEADERS, {})} - {*lines})
		headers = {**removed, **typed(lines)}
		if headers != {}:
			changes[http.SECRET_HEADERS] = headers
		return changes

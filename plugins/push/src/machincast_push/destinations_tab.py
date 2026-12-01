"""L'onglet « Destinations » de la fenêtre du plugin « push » (https://github.com/dascritch/machincast/issues/123).

À gauche, les destinations ; à droite, celle choisie : son mode d'envoi, HTTP ou l'implant PHP
(https://github.com/dascritch/machincast/issues/665), son adresse, où « {filename} » devient le nom du fichier envoyé en
HTTP, sa méthode, son authentification et ses tentatives. Un mot de passe, un jeton ou la valeur d'un en-tête ne sont
jamais réaffichés : laissés vides, ils gardent la valeur enregistrée. « Générer l'implant PHP… » crée une nouvelle paire
de clés et un nouveau jeton, enregistrés avec la destination, et écrit le script là où on le demande. Seuls les champs
utiles au mode d'envoi et à l'authentification choisis sont montrés.
"""

from pathlib import Path
from typing import Any

import psycopg
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
	QComboBox,
	QDoubleSpinBox,
	QFileDialog,
	QFormLayout,
	QHBoxLayout,
	QInputDialog,
	QLabel,
	QLineEdit,
	QListWidget,
	QPlainTextEdit,
	QPushButton,
	QSpinBox,
	QVBoxLayout,
	QWidget,
)

from machincast import created_files
from machincast.configuration import PLUGIN_NAME
from machincast.shared import parameters
from machincast_push import implant, model
from machincast_push.model import Destination
from machincast_push.texts import t
from machincast_push.window import Shared

TRANSPORT_LABELS = (
	(model.HTTP, "HTTP"),
	(model.IMPLANT, "PHP implant"),
)
AUTHENTICATION_LABELS = (
	(model.NONE, "None"),
	(model.BASIC, "Username and password"),
	(model.BEARER, "Token"),
	(model.HEADERS, "Free headers"),
)
KEPT = "saved, leave empty to keep it"
"""Le texte d'un champ secret déjà enregistré."""


def header_lines(text: str) -> list[tuple[str, str]]:
	"""Les lignes « Nom: valeur » des en-têtes libres ; une valeur vide garde celle qui est enregistrée."""
	found = []
	for line in text.splitlines():
		name, _separator, value = line.partition(":")
		if name.strip() != "":
			found.append((name.strip(), value.strip()))
	return found


class DestinationsTab(QWidget):
	saved = Signal()
	"""Une destination enregistrée ou supprimée : les publications relisent la liste des destinations."""

	def __init__(self, shared: Shared, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("destinations")
		self.shared = shared
		self.stored: dict[str, Destination] = {}
		self.pending_implant: implant.Implant | None = None
		self.destination_list = QListWidget(self)
		self.destination_list.setObjectName("destination_list")
		self.destination_list.currentTextChanged.connect(self._show)
		new = QPushButton(t("New destination…"), self)
		new.setObjectName("new_destination")
		new.clicked.connect(self._ask_name)
		delete = QPushButton(t("Delete"), self)
		delete.setObjectName("delete_destination")
		delete.clicked.connect(self.delete_current)
		left = QVBoxLayout()
		left.addWidget(self.destination_list)
		left.addWidget(new)
		left.addWidget(delete)
		self.form = QFormLayout()
		self._build_fields()
		save = QPushButton(t("Save"), self)
		save.setObjectName("save_destination")
		save.clicked.connect(self.save)
		right = QVBoxLayout()
		right.addLayout(self.form)
		right.addWidget(save)
		right.addStretch()
		columns = QHBoxLayout(self)
		columns.addLayout(left, 1)
		columns.addLayout(right, 3)
		self.reload()

	def _line(self, name: str, *, secret: bool = False) -> QLineEdit:
		field = QLineEdit(self)
		field.setObjectName(name)
		if secret:
			field.setEchoMode(QLineEdit.EchoMode.Password)
		return field

	def _build_fields(self) -> None:
		self.transport = QComboBox(self)
		self.transport.setObjectName("transport")
		for value, text in TRANSPORT_LABELS:
			self.transport.addItem(t(text), value)
		self.transport.currentIndexChanged.connect(self._allow)
		self.url = self._line("url")
		self.url.setPlaceholderText("https://…")
		self.method = QComboBox(self)
		self.method.setObjectName("method")
		self.method.addItems(list(model.METHODS))
		self.authentication = QComboBox(self)
		self.authentication.setObjectName("authentication")
		for value, text in AUTHENTICATION_LABELS:
			self.authentication.addItem(t(text), value)
		self.authentication.currentIndexChanged.connect(self._allow)
		self.username = self._line("username")
		self.password = self._line("password", secret=True)
		self.token = self._line("token", secret=True)
		self.headers = QPlainTextEdit(self)
		self.headers.setObjectName("headers")
		self.headers.setPlaceholderText(t("One header per line: Name: value"))
		self.headers.setMaximumHeight(60)
		self.attempts = QSpinBox(self)
		self.attempts.setObjectName("attempts")
		self.attempts.setRange(1, model.MOST_ATTEMPTS)
		self.delay = QDoubleSpinBox(self)
		self.delay.setObjectName("delay")
		self.delay.setRange(0.0, model.LONGEST_DELAY)
		self.delay.setSuffix(" s")
		self.implant_button = QPushButton(t("Generate the PHP implant…"), self)
		self.implant_button.setObjectName("generate_implant")
		self.implant_button.clicked.connect(self._ask_directory)
		self.implant_note = QLabel(self)
		self.implant_note.setObjectName("implant_note")
		self.implant_note.setWordWrap(True)
		for label, field in (
			("Sending mode", self.transport),
			("Address", self.url),
			("Method", self.method),
			("Authentication", self.authentication),
			("Username", self.username),
			("Password", self.password),
			("Token", self.token),
			("Headers", self.headers),
			("Attempts", self.attempts),
			("Wait between attempts", self.delay),
		):
			self.form.addRow(t(label), field)
		self.form.addRow(self.implant_button)
		self.form.addRow(self.implant_note)

	# ─── Liste ──────────────────────────────────────────────

	def reload(self, chosen: str | None = None) -> None:
		"""Relit les destinations de la base, et choisit celle-ci, ou la première."""
		self.stored = {}
		try:
			with self.shared.open_base() as connection, connection.transaction():
				self.stored = model.read_destinations(connection, self.shared.key)
		except (psycopg.Error, parameters.WrongSecretKey) as error:
			self.shared.tell(t("The destinations cannot be read: {error}").format(error=error))
		self.destination_list.blockSignals(True)
		self.destination_list.clear()
		self.destination_list.addItems(sorted(self.stored))
		self.destination_list.blockSignals(False)
		names = sorted(self.stored)
		if (chosen is None) and (names != []):
			chosen = names[0]
		if chosen is not None:
			self.choose(chosen)
		else:
			self._show("")

	def choose(self, name: str) -> None:
		found = self.destination_list.findItems(name, Qt.MatchFlag.MatchExactly)
		if found != []:
			self.destination_list.setCurrentItem(found[0])
		self._show(name)

	def current_name(self) -> str:
		item = self.destination_list.currentItem()
		if item is None:
			return ""
		return item.text()

	def _ask_name(self) -> None:
		name, accepted = QInputDialog.getText(
			self, t("New destination"), t("Name of the destination (letters, digits, _ and -):")
		)
		if accepted:
			self.create_destination(name.strip())

	def create_destination(self, name: str) -> None:
		"""Une nouvelle destination, à enregistrer : son nom, de lettres, de chiffres, de « _ » et de « - »."""
		if (not PLUGIN_NAME.match(name)) or (name in self.stored):
			self.shared.tell(t("“{name}” is not a free name").format(name=name))
			return
		self.stored[name] = Destination(name=name)
		self.destination_list.addItem(name)
		self.choose(name)

	def _show(self, name: str) -> None:
		destination = self.stored.get(name, Destination(name=""))
		self.pending_implant = None
		self.transport.setCurrentIndex(max(self.transport.findData(destination.transport), 0))
		self.url.setText(destination.url)
		self.method.setCurrentText(destination.method)
		self.authentication.setCurrentIndex(max(self.authentication.findData(destination.authentication), 0))
		self.username.setText(destination.username)
		for field, secret in ((self.password, model.PASSWORD), (self.token, model.TOKEN)):
			field.clear()
			field.setPlaceholderText("")
			if destination.secrets.get(secret):
				field.setPlaceholderText(t(KEPT))
		lines = []
		for header in destination.headers:
			lines.append(f"{header}: ")
		self.headers.setPlainText("\n".join(lines))
		self.attempts.setValue(destination.attempts)
		self.delay.setValue(destination.delay)
		self.implant_note.setText("")
		if destination.implant != "":
			self.implant_note.setText(
				t("Implant generated: {name}. Its address is that of this script on the web server.").format(
					name=destination.implant
				)
			)
		self._allow()

	def _allow(self) -> None:
		"""Ne montre que les champs utiles au mode d'envoi et à l'authentification choisis : un implant PHP n'a ni méthode,
		ni authentification, ni mot de passe, ni jeton, ni en-têtes ; seul HTTP les montre, chacun selon l'authentification."""
		chosen = self.authentication.currentData()
		over_http = self.transport.currentData() == model.HTTP
		for field, shown in (
			(self.method, over_http),
			(self.authentication, over_http),
			(self.username, (over_http) and (chosen == model.BASIC)),
			(self.password, (over_http) and (chosen == model.BASIC)),
			(self.token, (over_http) and (chosen == model.BEARER)),
			(self.headers, (over_http) and (chosen == model.HEADERS)),
			(self.implant_button, not over_http),
			(self.implant_note, (not over_http) and (self.implant_note.text() != "")),
		):
			self.form.setRowVisible(field, shown)

	# ─── Enregistrement ─────────────────────────────────────

	def _secret_changes(self) -> dict[str, Any]:
		"""Les secrets tapés, et ceux d'un implant tout juste généré ; un champ vide garde le secret enregistré."""
		changes: dict[str, Any] = {}
		for field, secret in ((self.password, model.PASSWORD), (self.token, model.TOKEN)):
			if field.text() != "":
				changes[secret] = field.text()
		if self.pending_implant is not None:
			changes[model.PRIVATE_KEY] = self.pending_implant.private_key
			changes[model.IMPLANT_TOKEN] = self.pending_implant.token
		typed = {}
		for header, value in header_lines(self.headers.toPlainText()):
			if value != "":
				typed[header] = value
		if typed != {}:
			stored = self.stored.get(self.current_name(), Destination(name=""))
			values = dict(model.header_values(stored))
			values.update(typed)
			changes[model.SECRET_HEADERS] = values
		return changes

	def shown_destination(self) -> Destination:
		"""La destination telle que l'onglet la montre, avec ses secrets enregistrés, et ceux qu'on vient de taper."""
		name = self.current_name()
		stored = self.stored.get(name, Destination(name=name))
		names = []
		for header, _value in header_lines(self.headers.toPlainText()):
			names.append(header)
		secrets = dict(stored.secrets)
		secrets.update(self._secret_changes())
		implant_name, public_key = stored.implant, stored.public_key
		if self.pending_implant is not None:
			implant_name, public_key = self.pending_implant.name, self.pending_implant.public_key
		return Destination(
			name=name,
			transport=str(self.transport.currentData()),
			url=self.url.text().strip(),
			method=self.method.currentText(),
			authentication=str(self.authentication.currentData()),
			username=self.username.text(),
			headers=tuple(names),
			attempts=self.attempts.value(),
			delay=round(self.delay.value(), 1),
			implant=implant_name,
			public_key=public_key,
			secrets=secrets,
		)

	def save(self) -> bool:
		"""Écrit la destination dans la table parameters ; un secret tapé sans clé des secrets est refusé. Vrai si
		elle est enregistrée."""
		destination = self.shown_destination()
		if destination.name == "":
			return False
		try:
			with self.shared.open_base() as connection, connection.transaction():
				parameters.write(
					connection,
					(model.DESTINATIONS, destination.name),
					model.destination_public(destination),
					self._secret_changes(),
					self.shared.key,
				)
		except (psycopg.Error, parameters.MissingSecretKey, parameters.WrongSecretKey) as error:
			self.shared.tell(t("The destination cannot be saved: {error}").format(error=error))
			return False
		self.reload(destination.name)
		self.saved.emit()
		self.shared.tell(t("Saved. Machin player takes it at its next sending."))
		return True

	def delete_current(self) -> None:
		name = self.current_name()
		if name == "":
			return
		try:
			with self.shared.open_base() as connection, connection.transaction():
				parameters.delete(connection, model.DESTINATIONS, name)
		except psycopg.Error as error:
			self.shared.tell(t("The destination cannot be deleted: {error}").format(error=error))
			return
		self.reload()
		self.saved.emit()

	# ─── Implant PHP (https://github.com/dascritch/machincast/issues/665) ───

	def _ask_directory(self) -> None:
		directory = QFileDialog.getExistingDirectory(self, t("Where to write the PHP implant"))
		if directory != "":
			self.generate_implant(Path(directory))

	def generate_implant(self, directory: Path) -> Path | None:
		"""Génère l'implant PHP de la destination : une nouvelle paire de clés et un nouveau jeton, enregistrés chiffrés
		avec elle, puis son script, écrit dans ce répertoire. Un implant déjà posé ne la reconnaît plus."""
		if self.shared.key is None:
			self.shared.tell(t("The destination cannot be saved: {error}").format(error=parameters.MissingSecretKey()))
			return None
		self.transport.setCurrentIndex(max(self.transport.findData(model.IMPLANT), 0))
		generated = implant.new_implant()
		self.pending_implant = generated
		if not self.save():
			return None
		path = directory / generated.name
		try:
			created_files.write_text(path, implant.script(generated))
		except OSError as error:
			self.shared.tell(t("The PHP implant cannot be written: {error}").format(error=error))
			return None
		self.shared.tell(
			t(
				"PHP implant written: {path}. Place it on the web server, in the directory where the files go, then give"
				" its address here, and save."
			).format(path=path)
		)
		return path

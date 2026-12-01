"""La fenêtre du plugin « push », menu « Plugins » de Machin interface (https://github.com/dascritch/machincast/issues/123,
point « interface.plugin_window »).

À gauche, les canaux ; à droite, les réglages du canal choisi : actif ou non, son adresse, sa méthode, son type de
contenu, son encodage, son authentification, ses tentatives et son template, éditable ici ou dans l'éditeur de texte du
poste (« Éditer dans un éditeur externe », que la fenêtre relit à chaque enregistrement du fichier). Un mot de passe,
un jeton ou la valeur d'un en-tête ne sont jamais réaffichés : laissés vides, ils gardent la valeur enregistrée.

- « Tester le fichier » rend le template sur une antenne d'exemple, et montre le document, ou l'erreur et sa ligne.
- « Tester l'envoi » envoie ce document d'exemple au canal, une seule tentative, et dit la réponse.
- « Refaire l'envoi » envoie le document de l'antenne du moment : la base, et l'état que publie Machin player sur sa
  socket d'état, s'il diffuse.

Les envois partent dans un fil, sans figer la fenêtre ; même désactivé, un canal s'essaie. « Enregistrer » écrit le
canal dans la table parameters, au rôle de l'interface ; Machin player le prend à son prochain envoi.
"""

import json
import socket
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import psycopg
from PySide6.QtCore import QFileSystemWatcher, QObject, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QFontDatabase
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDoubleSpinBox,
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

from machincast.clock import Clock, SystemClock
from machincast.configuration import PLUGIN_NAME, Configuration
from machincast.shared import parameters
from machincast_push import antenna, channels, rendering, sending
from machincast_push.channels import Channel
from machincast_push.pushing import Connection
from machincast_push.texts import t

NAME = "push"
DEFAULT_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<onair>
	<event>{{ event(0).name | xml }}</event>
	<title>{{ title(0).name | xml }}</title>
	<next>{{ title(-1).name | xml }}</next>
</onair>
"""
DEFAULT_CONTENT_TYPE = "application/xml"
AUTHENTICATION_LABELS = (
	(channels.NONE, "None"),
	(channels.BASIC, "Username and password"),
	(channels.BEARER, "Token"),
	(channels.HEADERS, "Free headers"),
)
KEPT = "saved, leave empty to keep it"
"""Le texte d'un champ secret déjà enregistré."""
STATE_TIMEOUT = 1.0
LONGEST_STATE = 1_000_000
"""La plus longue ligne d'état lue de la socket d'état, en octets."""


def read_state(path: Path) -> dict[str, Any] | None:
	"""Le dernier état que publie Machin player, première ligne de sa socket d'état ; None s'il ne diffuse pas."""
	received = b""
	try:
		with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
			client.settimeout(STATE_TIMEOUT)
			client.connect(str(path))
			while (b"\n" not in received) and (len(received) < LONGEST_STATE):
				chunk = client.recv(65536)
				if chunk == b"":
					break
				received += chunk
	except OSError:
		return None
	try:
		found = json.loads(received.split(b"\n", 1)[0])
	except ValueError:
		return None
	if isinstance(found, dict):
		return found
	return None


class Answers(QObject):
	"""Le résultat d'un envoi, rendu à la fenêtre depuis le fil qui l'a fait."""

	sent = Signal(str)


def _header_lines(text: str) -> list[tuple[str, str]]:
	"""Les lignes « Nom: valeur » des en-têtes libres ; une valeur vide garde celle qui est enregistrée."""
	found = []
	for line in text.splitlines():
		name, _separator, value = line.partition(":")
		if name.strip() != "":
			found.append((name.strip(), value.strip()))
	return found


class PushWindow(QWidget):
	def __init__(
		self,
		configuration: Configuration,
		connect: Callable[[], Connection],
		parent: QWidget | None = None,
		clock: Clock | None = None,
	) -> None:
		super().__init__(parent)
		self.setObjectName(NAME)
		self.configuration = configuration
		self.open_base = connect
		self.clock: Clock = (clock) or (SystemClock())
		self.key = configuration.parameters.key
		self.stored: dict[str, Channel] = {}
		self.answers = Answers(self)
		self.answers.sent.connect(self._tell)
		self.sending_threads: list[threading.Thread] = []
		self.watcher = QFileSystemWatcher(self)
		self.watcher.fileChanged.connect(self._reread_template)
		self.edited: Path | None = None
		self._build()
		self.reload()

	# ─── Construction ───────────────────────────────────────

	def _build(self) -> None:
		explanation = QLabel(
			t(
				"At each change of event or title, Machin player renders the template of each enabled channel and sends"
				" the document, unless it is the same as the last one. The secrets are encrypted in the database."
			),
			self,
		)
		explanation.setWordWrap(True)
		self.channel_list = QListWidget(self)
		self.channel_list.setObjectName("channels")
		self.channel_list.currentTextChanged.connect(self._show)
		self.new_channel = QPushButton(t("New channel…"), self)
		self.new_channel.setObjectName("new_channel")
		self.new_channel.clicked.connect(self._ask_name)
		self.delete_channel = QPushButton(t("Delete"), self)
		self.delete_channel.setObjectName("delete_channel")
		self.delete_channel.clicked.connect(self.delete_current)
		left = QVBoxLayout()
		left.addWidget(self.channel_list)
		left.addWidget(self.new_channel)
		left.addWidget(self.delete_channel)
		self.form = QFormLayout()
		self._build_fields()
		self.preview = QPlainTextEdit(self)
		self.preview.setObjectName("preview")
		self.preview.setReadOnly(True)
		self.result = QLabel(self)
		self.result.setObjectName("result")
		self.result.setWordWrap(True)
		buttons = QHBoxLayout()
		for name, text, action in (
			("test_file", "Test the file", self.test_file),
			("test_sending", "Test the sending", self.test_sending),
			("resend", "Send again", self.resend),
			("save", "Save", self.save),
		):
			button = QPushButton(t(text), self)
			button.setObjectName(name)
			button.clicked.connect(action)
			buttons.addWidget(button)
		right = QVBoxLayout()
		right.addLayout(self.form)
		right.addLayout(buttons)
		right.addWidget(QLabel(t("Preview"), self))
		right.addWidget(self.preview)
		right.addWidget(self.result)
		columns = QHBoxLayout()
		columns.addLayout(left, 1)
		columns.addLayout(right, 3)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(explanation)
		arrangement.addLayout(columns)

	def _line(self, name: str, *, secret: bool = False) -> QLineEdit:
		field = QLineEdit(self)
		field.setObjectName(name)
		if secret:
			field.setEchoMode(QLineEdit.EchoMode.Password)
		return field

	def _build_fields(self) -> None:
		self.enabled = QCheckBox(t("Enabled: Machin player sends at each change"), self)
		self.enabled.setObjectName("enabled")
		self.url = self._line("url")
		self.method = QComboBox(self)
		self.method.setObjectName("method")
		self.method.addItems(list(channels.METHODS))
		self.content_type = self._line("content_type")
		self.encoding = QComboBox(self)
		self.encoding.setObjectName("encoding")
		self.encoding.addItems(list(channels.ENCODINGS))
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
		self.attempts.setRange(1, channels.MOST_ATTEMPTS)
		self.delay = QDoubleSpinBox(self)
		self.delay.setObjectName("delay")
		self.delay.setRange(0.0, channels.LONGEST_DELAY)
		self.delay.setSuffix(" s")
		self.template = QPlainTextEdit(self)
		self.template.setObjectName("template")
		self.template.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
		self.external = QPushButton(t("Edit in an external editor"), self)
		self.external.setObjectName("external_editor")
		self.external.clicked.connect(self.edit_outside)
		self.form.addRow(self.enabled)
		for label, field in (
			("Address", self.url),
			("Method", self.method),
			("Content type", self.content_type),
			("Encoding", self.encoding),
			("Authentication", self.authentication),
			("Username", self.username),
			("Password", self.password),
			("Token", self.token),
			("Headers", self.headers),
			("Attempts", self.attempts),
			("Wait between attempts", self.delay),
			("Template", self.template),
		):
			self.form.addRow(t(label), field)
		self.form.addRow(self.external)

	# ─── Canaux ─────────────────────────────────────────────

	def reload(self, chosen: str | None = None) -> None:
		"""Relit les canaux de la base, et choisit celui-ci, ou le premier."""
		self.stored = {}
		try:
			with self.open_base() as connection, connection.transaction():
				for channel in channels.read_channels(connection, self.key):
					self.stored[channel.name] = channel
		except (psycopg.Error, parameters.WrongSecretKey) as error:
			self._tell(t("The channels cannot be read: {error}").format(error=error))
		self.channel_list.blockSignals(True)
		self.channel_list.clear()
		self.channel_list.addItems(sorted(self.stored))
		self.channel_list.blockSignals(False)
		names = sorted(self.stored)
		if (chosen is None) and (names != []):
			chosen = names[0]
		if chosen is not None:
			self.choose(chosen)
		else:
			self._show("")

	def choose(self, name: str) -> None:
		found = self.channel_list.findItems(name, Qt.MatchFlag.MatchExactly)
		if found != []:
			self.channel_list.setCurrentItem(found[0])
		self._show(name)

	def current_name(self) -> str:
		item = self.channel_list.currentItem()
		if item is None:
			return ""
		return item.text()

	def _ask_name(self) -> None:
		name, accepted = QInputDialog.getText(
			self, t("New channel"), t("Name of the channel (letters, digits, _ and -):")
		)
		if accepted:
			self.create_channel(name.strip())

	def create_channel(self, name: str) -> None:
		"""Un nouveau canal, à enregistrer : son nom, de lettres, de chiffres, de « _ » et de « - »."""
		if (not PLUGIN_NAME.match(name)) or (name in self.stored):
			self._tell(t("“{name}” is not a free channel name").format(name=name))
			return
		self.stored[name] = Channel(name=name, content_type=DEFAULT_CONTENT_TYPE, template=DEFAULT_TEMPLATE)
		self.channel_list.addItem(name)
		self.choose(name)

	def _show(self, name: str) -> None:
		channel = self.stored.get(name, Channel(name=""))
		self.enabled.setChecked(channel.enabled)
		self.url.setText(channel.url)
		self.method.setCurrentText(channel.method)
		self.content_type.setText(channel.content_type)
		self.encoding.setCurrentText(channel.encoding)
		self.authentication.setCurrentIndex(max(self.authentication.findData(channel.authentication), 0))
		self.username.setText(channel.username)
		for field, secret in ((self.password, channels.PASSWORD), (self.token, channels.TOKEN)):
			field.clear()
			field.setPlaceholderText("")
			if channel.secrets.get(secret):
				field.setPlaceholderText(t(KEPT))
		header_lines = []
		for header in channel.headers:
			header_lines.append(f"{header}: ")
		self.headers.setPlainText("\n".join(header_lines))
		self.attempts.setValue(channel.attempts)
		self.delay.setValue(channel.delay)
		self.template.setPlainText(channel.template)
		self.preview.clear()
		self._allow()

	def _allow(self) -> None:
		chosen = self.authentication.currentData()
		self.username.setEnabled(chosen == channels.BASIC)
		self.password.setEnabled(chosen == channels.BASIC)
		self.token.setEnabled(chosen == channels.BEARER)
		self.headers.setEnabled(chosen == channels.HEADERS)

	def _secret_changes(self) -> dict[str, Any]:
		"""Les secrets tapés ; un champ vide garde le secret enregistré."""
		changes: dict[str, Any] = {}
		for field, secret in ((self.password, channels.PASSWORD), (self.token, channels.TOKEN)):
			if field.text() != "":
				changes[secret] = field.text()
		typed = {}
		for header, value in _header_lines(self.headers.toPlainText()):
			if value != "":
				typed[header] = value
		if typed != {}:
			stored = self.stored.get(self.current_name(), Channel(name=""))
			values = dict(channels.header_values(stored))
			values.update(typed)
			changes[channels.SECRET_HEADERS] = values
		return changes

	def shown_channel(self) -> Channel:
		"""Le canal tel que la fenêtre le montre, avec ses secrets enregistrés, et ceux qu'on vient de taper."""
		name = self.current_name()
		stored = self.stored.get(name, Channel(name=name))
		header_names = []
		for header, _value in _header_lines(self.headers.toPlainText()):
			header_names.append(header)
		secrets = dict(stored.secrets)
		secrets.update(self._secret_changes())
		return Channel(
			name=name,
			enabled=self.enabled.isChecked(),
			url=self.url.text().strip(),
			method=self.method.currentText(),
			content_type=self.content_type.text().strip(),
			encoding=self.encoding.currentText(),
			authentication=str(self.authentication.currentData()),
			username=self.username.text(),
			headers=tuple(header_names),
			attempts=self.attempts.value(),
			delay=round(self.delay.value(), 1),
			template=self.template.toPlainText(),
			secrets=secrets,
		)

	def save(self) -> None:
		"""Écrit le canal dans la table parameters ; un secret tapé sans clé des secrets est refusé."""
		channel = self.shown_channel()
		if channel.name == "":
			return
		try:
			with self.open_base() as connection, connection.transaction():
				parameters.write(
					connection,
					(channels.SCOPE, channel.name),
					channels.public_part(channel),
					self._secret_changes(),
					self.key,
				)
		except (psycopg.Error, parameters.MissingSecretKey, parameters.WrongSecretKey) as error:
			self._tell(t("The channel cannot be saved: {error}").format(error=error))
			return
		self.reload(channel.name)
		self._tell(t("Saved. Machin player takes it at its next sending."))

	def delete_current(self) -> None:
		name = self.current_name()
		if name == "":
			return
		try:
			with self.open_base() as connection, connection.transaction():
				parameters.delete(connection, channels.SCOPE, name)
		except psycopg.Error as error:
			self._tell(t("The channel cannot be deleted: {error}").format(error=error))
			return
		self.reload()

	# ─── Essais ─────────────────────────────────────────────

	def _render(self, found: antenna.Antenna) -> str | None:
		try:
			document = rendering.render(self.template.toPlainText(), found, self.current_name())
		except rendering.RenderingError as error:
			self.preview.setPlainText(str(error))
			return None
		self.preview.setPlainText(document)
		return document

	def test_file(self) -> None:
		"""Rend le template sur l'antenne d'exemple, et montre le document, ou son erreur."""
		self._render(antenna.sample(self.clock.now()))

	def test_sending(self) -> None:
		"""Envoie le document d'exemple, une seule tentative."""
		document = self._render(antenna.sample(self.clock.now()))
		if document is not None:
			self._send(document)

	def resend(self) -> None:
		"""Envoie le document de l'antenne du moment, une seule tentative."""
		state = read_state(self.configuration.player.state_socket)
		try:
			with self.open_base() as connection:
				found = antenna.build(connection, state, self.configuration.metadata, self.clock.now())
		except psycopg.Error as error:
			self._tell(t("The antenna cannot be read: {error}").format(error=error))
			return
		document = self._render(found)
		if document is not None:
			self._send(document)

	def _send(self, document: str) -> None:
		channel = self.shown_channel()
		self._tell(t("Sending…"))

		def run() -> None:
			outcome = sending.attempt(channel, document)
			text = t("Not sent: {reason}").format(reason=outcome.reason)
			if outcome.success:
				text = t("Sent: {reason}").format(reason=outcome.reason)
			self.answers.sent.emit(text)

		thread = threading.Thread(target=run, name="push trial", daemon=True)
		self.sending_threads.append(thread)
		thread.start()

	def _tell(self, text: str) -> None:
		self.result.setText(text)

	# ─── Éditeur externe ────────────────────────────────────

	def edit_outside(self) -> None:
		"""Ouvre le template dans l'éditeur de texte du poste, dans un fichier temporaire que la fenêtre relit à chaque
		enregistrement."""
		directory = Path(tempfile.mkdtemp(prefix="machincast-push-"))
		path = directory / f"{(self.current_name()) or ('template')}.jinja"
		path.write_text(self.template.toPlainText(), encoding="utf-8")
		if self.edited is not None:
			self.watcher.removePath(str(self.edited))
		self.edited = path
		self.watcher.addPath(str(path))
		QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

	def _reread_template(self, path: str) -> None:
		changed = Path(path)
		if changed.is_file():
			self.template.setPlainText(changed.read_text(encoding="utf-8"))
			# Un éditeur qui remplace le fichier le retire de la surveillance.
			if path not in self.watcher.files():
				self.watcher.addPath(path)

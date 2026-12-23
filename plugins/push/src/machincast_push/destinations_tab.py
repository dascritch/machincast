"""L'onglet « Destinations » de la fenêtre du plugin « push » (https://github.com/dascritch/machincast/issues/123).

À gauche, les destinations, sous le nom que l'équipe leur donne, « site web », d'où se tire leur clé en base, site_web ;
à droite, celle choisie : son nom, son mode d'envoi, HTTP ou l'implant PHP
(https://github.com/dascritch/machincast/issues/665), son adresse, où « {filename} » devient le nom du fichier envoyé en
HTTP, sa méthode, son authentification et ses tentatives. Un mot de passe, un jeton ou la valeur d'un en-tête ne sont
jamais réaffichés : laissés vides, ils gardent la valeur enregistrée. « Générer l'implant PHP… » crée une nouvelle paire
de clés et un nouveau jeton, enregistrés avec la destination, et écrit le script là où on le demande. Seuls les champs
utiles au mode d'envoi et à l'authentification choisis sont montrés.

Un implant généré plus ancien que celui du plugin (https://github.com/dascritch/machincast/issues/781) : la note le dit,
avec ce qu'apportent les versions venues depuis, et le bouton devient « Regénérer l'implant PHP… ». « Tester la
destination » dit la version que l'implant posé sur le serveur donne, et de le remplacer s'il est ancien.
"""

import threading
from pathlib import Path
from typing import Any

import psycopg
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
	QComboBox,
	QDoubleSpinBox,
	QFileDialog,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QListWidgetItem,
	QPlainTextEdit,
	QPushButton,
	QSpinBox,
	QVBoxLayout,
	QWidget,
)

from machincast import created_files
from machincast.interface import dialogs, intents, sections
from machincast.interface.display import NUMBERS
from machincast.shared import parameters
from machincast_push import implant, model, sending
from machincast_push.model import Destination
from machincast_push.texts import t
from machincast_push.window import Shared

TRANSPORT_LABELS = (
	(model.HTTP, "HTTP"),
	(model.IMPLANT, "PHP implant"),
	(model.LOCAL, "Local test"),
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


def implant_version_text(destination: Destination, outcome: sending.Outcome) -> str:
	"""La version que l'implant posé sur le serveur donne à l'essai, et de le remplacer s'il est plus ancien que celui du
	plugin ; un implant qui ne la donne pas est de la première version
	(https://github.com/dascritch/machincast/issues/781)."""
	if (destination.transport != model.IMPLANT) or (not outcome.success):
		return ""
	found = (outcome.implant_version) or (implant.FIRST_VERSION)
	if found < implant.VERSION:
		return " " + t(
			"The PHP implant on the server is version {found}, and the plugin is at version {current}: generate it"
			" again, then replace it on the web server."
		).format(found=found, current=implant.VERSION)
	return ", " + t("PHP implant version {version}").format(version=found)


def outdated_text(destination: Destination) -> str:
	"""Ce que dit la note d'un implant généré plus ancien que celui du plugin, et pourquoi le remplacer ; vide sinon."""
	if not destination.outdated():
		return ""
	lines = [
		t(
			"This implant is version {found}, and the plugin is at version {current}: generate it again, then replace it"
			" on the web server."
		).format(found=destination.implant_version, current=implant.VERSION)
	]
	for version, change in implant.changes_since(destination.implant_version):
		lines.append(t("Version {version}: {change}").format(version=version, change=t(change)))
	return "\n".join(lines)


def _implant_hint(destination: Destination, outcome: sending.Outcome) -> str:
	"""Le conseil d'un implant qui répond 404 : son adresse ne finit sans doute pas par le nom du script, celle du seul
	répertoire étant l'erreur courante."""
	if (destination.transport != model.IMPLANT) or (outcome.status != 404) or (destination.implant == ""):
		return ""
	if destination.url.endswith(destination.implant):
		return ""
	return " " + t("The address must end with the name of the script: {name}").format(name=destination.implant)


class DestinationsTab(QWidget):
	saved = Signal()
	"""Une destination enregistrée ou supprimée : les publications relisent la liste des destinations."""

	def __init__(self, shared: Shared, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("destinations")
		self.shared = shared
		self.stored: dict[str, Destination] = {}
		self._populating = False
		"""Le formulaire se remplit : ce n'est pas une modification (https://github.com/dascritch/machincast/issues/959)."""
		self.pending_implant: implant.Implant | None = None
		self.destination_list = QListWidget(self)
		self.destination_list.setObjectName("destination_list")
		self.destination_list.currentItemChanged.connect(self._item_chosen)
		new = QPushButton(intents.label(intents.ADD, t("New destination…")), self)
		new.setObjectName("new_destination")
		new.clicked.connect(self._ask_name)
		delete = QPushButton(intents.label(intents.DELETE, t("Delete")), self)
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
		self.save_button = save
		self.save_button.setEnabled(False)
		trial = QPushButton(t("Test the destination"), self)
		trial.setObjectName("test_destination")
		trial.setToolTip(t("Sends a small trial document, machincast_test.json, to check that it gets through"))
		trial.clicked.connect(self.test_destination)
		actions = QHBoxLayout()
		actions.addWidget(trial)
		actions.addWidget(save)
		right = QVBoxLayout()
		right.addLayout(self.form)
		right.addLayout(actions)
		right.addStretch()
		# Rien ne se règle avant d'avoir créé ou choisi une destination : le formulaire est caché, une phrase dit quoi faire.
		self.editor = QWidget(self)
		self.editor.setObjectName("destination_editor")
		self.editor.setLayout(right)
		self.empty_hint = QLabel(t("Create a destination with “➕ New destination…”, or choose one, to set it."), self)
		self.empty_hint.setObjectName("destination_hint")
		self.empty_hint.setWordWrap(True)
		self.delete_button = delete
		columns = QHBoxLayout(self)
		columns.addLayout(left, 1)
		columns.addWidget(sections.vertical_line(self))
		columns.addWidget(self.editor, 3)
		columns.addWidget(self.empty_hint, 3)
		# « Enregistrer » n'est disponible qu'une fois un champ changé (https://github.com/dascritch/machincast/issues/959).
		for signal in (
			self.label.textChanged,
			self.transport.currentIndexChanged,
			self.url.textChanged,
			self.method.currentIndexChanged,
			self.authentication.currentIndexChanged,
			self.username.textChanged,
			self.password.textChanged,
			self.token.textChanged,
			self.headers.textChanged,
			self.attempts.valueChanged,
			self.delay.valueChanged,
		):
			signal.connect(self._modified)
		self.reload()

	def _modified(self, *_: object) -> None:
		if not self._populating:
			self.save_button.setEnabled(True)

	def _line(self, name: str, *, secret: bool = False) -> QLineEdit:
		field = QLineEdit(self)
		field.setObjectName(name)
		if secret:
			field.setEchoMode(QLineEdit.EchoMode.Password)
		return field

	def _build_fields(self) -> None:
		self.label = self._line("label")
		self.label.setPlaceholderText(t("site web"))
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
		self.delay.setLocale(NUMBERS)
		self.delay.setObjectName("delay")
		self.delay.setRange(0.0, model.LONGEST_DELAY)
		self.delay.setSuffix(" s")
		self.implant_button = QPushButton(t("Generate the PHP implant…"), self)
		self.implant_button.setObjectName("generate_implant")
		self.implant_button.clicked.connect(self._ask_directory)
		self.implant_note = QLabel(self)
		self.implant_note.setObjectName("implant_note")
		self.implant_note.setWordWrap(True)
		# Le nom du script se sélectionne, et se copie d'un clic, pour le coller à la fin de l'adresse.
		self.implant_note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
		self.copy_implant = QPushButton(t("Copy the name of the script"), self)
		self.copy_implant.setObjectName("copy_implant")
		self.copy_implant.clicked.connect(self._copy_implant_name)
		self.implant_name = ""
		self.local_note = QLabel(self)
		self.local_note.setObjectName("local_note")
		self.local_note.setWordWrap(True)
		self.sending_threads: list[threading.Thread] = []
		for label, field in (
			("Name", self.label),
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
		self.form.addRow(self.copy_implant)
		self.form.addRow(self.local_note)

	# ─── Liste ──────────────────────────────────────────────

	def reload(self, chosen: str | None = None) -> None:
		"""Relit les destinations de la base, et choisit celle-ci (par sa clé), ou la première, par leur nom."""
		self.stored = {}
		try:
			with self.shared.open_base() as connection, connection.transaction():
				self.stored = model.read_destinations(connection, self.shared.current_key())
		except (psycopg.Error, parameters.WrongSecretKey) as error:
			self.shared.tell(t("The destinations cannot be read: {error}").format(error=error))
		self.destination_list.blockSignals(True)
		self.destination_list.clear()
		for destination in self._sorted():
			self._add_item(destination)
		self.destination_list.blockSignals(False)
		names = []
		for destination in self._sorted():
			names.append(destination.name)
		if (chosen is None) and (names != []):
			chosen = names[0]
		if chosen is not None:
			self.choose(chosen)
		else:
			self._show("")

	def _sorted(self) -> list[Destination]:
		found = list(self.stored.values())
		found.sort(key=Destination.display)
		return found

	def _add_item(self, destination: Destination) -> None:
		item = QListWidgetItem(destination.display(), self.destination_list)
		item.setData(Qt.ItemDataRole.UserRole, destination.name)
		item.setToolTip(destination.name)

	def choose(self, name: str) -> None:
		"""Choisit la destination de cette clé."""
		for row in range(self.destination_list.count()):
			item = self.destination_list.item(row)
			if item.data(Qt.ItemDataRole.UserRole) == name:
				self.destination_list.setCurrentItem(item)
		self._show(name)

	def _item_chosen(self, item: QListWidgetItem | None, _previous: QListWidgetItem | None) -> None:
		if item is not None:
			self._show(str(item.data(Qt.ItemDataRole.UserRole)))

	def current_name(self) -> str:
		"""La clé de la destination choisie, ou "" sans destination."""
		item = self.destination_list.currentItem()
		if item is None:
			return ""
		return str(item.data(Qt.ItemDataRole.UserRole))

	def _ask_name(self) -> None:
		label = dialogs.ask_text(
			self,
			t("New destination"),
			t("Name of the destination, to find it again, for instance “site web”:"),
			t("Cancel the creation"),
		)
		if label is not None:
			self.create_destination(label.strip())

	def create_destination(self, label: str) -> None:
		"""Une nouvelle destination, à enregistrer : le nom que l'équipe lui donne, « site web » ; sa clé en base en est
		tirée, site_web."""
		if label == "":
			return
		name = model.slug(label, self.stored)
		self.stored[name] = Destination(name=name, label=label)
		self._add_item(self.stored[name])
		self.choose(name)
		self.save_button.setEnabled(True)

	def _show(self, name: str) -> None:
		self.editor.setHidden(name == "")
		self.empty_hint.setHidden(name != "")
		self.delete_button.setEnabled(name != "")
		destination = self.stored.get(name, Destination(name=""))
		self.pending_implant = None
		self._populating = True
		self.label.setText(destination.label)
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
		self.implant_name = destination.implant
		self.implant_button.setText(t("Generate the PHP implant…"))
		if destination.implant != "":
			self.implant_note.setText(
				t(
					"Implant generated: {name}. The address ends with this name, that of the script on the web server:"
					" https://…/{name}"
				).format(name=destination.implant)
			)
		if destination.outdated():
			self.implant_note.setText(f"{self.implant_note.text()}\n{outdated_text(destination)}")
			self.implant_button.setText(t("Generate the PHP implant again…"))
		self._populating = False
		self.save_button.setEnabled(False)
		self._allow()

	def _allow(self) -> None:
		"""Ne montre que les champs utiles au mode d'envoi et à l'authentification choisis : un implant PHP n'a ni méthode,
		ni authentification, ni mot de passe, ni jeton, ni en-têtes ; seul HTTP les montre, chacun selon l'authentification."""
		chosen = self.authentication.currentData()
		over_http = self.transport.currentData() == model.HTTP
		local = self.transport.currentData() == model.LOCAL
		self.local_note.setText(
			t("Nothing is sent: the documents are written in {directory}, to look at them.").format(
				directory=sending.local_directory(Destination(name=(self.current_name()) or ("…")))
			)
		)
		self.implant_button.setEnabled(self.current_name() != "")
		for field, shown in (
			(self.method, over_http),
			(self.authentication, over_http),
			(self.username, (over_http) and (chosen == model.BASIC)),
			(self.password, (over_http) and (chosen == model.BASIC)),
			(self.token, (over_http) and (chosen == model.BEARER)),
			(self.headers, (over_http) and (chosen == model.HEADERS)),
			(self.url, not local),
			(self.implant_button, self.transport.currentData() == model.IMPLANT),
			(self.implant_note, (self.transport.currentData() == model.IMPLANT) and (self.implant_name != "")),
			(self.copy_implant, (self.transport.currentData() == model.IMPLANT) and (self.implant_name != "")),
			(self.local_note, local),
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
		implant_name, public_key, version = stored.implant, stored.public_key, stored.implant_version
		if self.pending_implant is not None:
			implant_name, public_key = self.pending_implant.name, self.pending_implant.public_key
			version = implant.VERSION
		return Destination(
			name=name,
			label=self.label.text().strip(),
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
			implant_version=version,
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
					self.shared.current_key(),
				)
		except (psycopg.Error, parameters.MissingSecretKey, parameters.WrongSecretKey) as error:
			self.shared.notify(t("The destination cannot be saved: {error}").format(error=error), failure=True)
			return False
		self.reload(destination.name)
		self.saved.emit()
		# Sans redémarrer Machin player (https://github.com/dascritch/machincast/issues/788).
		self.shared.tell(
			t(
				"Saved. Machin player takes it without restarting: what waits leaves to the destination as it is now,"
				" and all its documents leave again at the next change."
			)
		)
		return True

	def _deletion_question(self, name: str) -> str:
		"""La question de la suppression, qui dit les publications qui envoient à cette destination."""
		with self.shared.open_base() as connection, connection.transaction():
			senders = model.senders(model.read_publications(connection).values(), name)
		question = t(
			"Delete the destination “{name}”?\nIt will receive nothing more, not even a sending that is waiting."
		).format(name=self.stored[name].display())
		if senders != []:
			question += "\n" + t("Publications that send it their documents: {names}.").format(names=", ".join(senders))
		return question

	def delete_current(self) -> None:
		"""Supprime la destination choisie, une fois confirmé."""
		name = self.current_name()
		if name == "":
			return
		try:
			if not dialogs.confirm_deletion(self, t("Delete the destination"), self._deletion_question(name)):
				return
			with self.shared.open_base() as connection, connection.transaction():
				parameters.delete(connection, model.DESTINATIONS, name)
		except psycopg.Error as error:
			self.shared.tell(t("The destination cannot be deleted: {error}").format(error=error))
			return
		self.reload()
		self.saved.emit()

	def test_destination(self) -> None:
		"""Envoie le document d'essai à la destination telle que l'onglet la montre, une seule tentative, dans un fil ;
		une fenêtre dit si la communication passe."""
		destination = self.shown_destination()
		if destination.name == "":
			return
		self.shared.tell(t("Sending…"))
		document = sending.trial_document(self.shared.clock.now().isoformat())
		answers = self.shared.answers

		def run() -> None:
			outcome = sending.attempt(destination, (document,))
			text = t("Not sent: {reason}").format(reason=outcome.reason)
			if outcome.success:
				text = t("Sent: {reason}").format(reason=outcome.reason)
			hints = f"{implant_version_text(destination, outcome)}{_implant_hint(destination, outcome)}"
			text = f"“{destination.display()}”: {text}{hints}"
			answers.notified.emit(text, not outcome.success)

		thread = threading.Thread(target=run, name="push destination trial", daemon=True)
		self.sending_threads.append(thread)
		thread.start()

	# ─── Implant PHP (https://github.com/dascritch/machincast/issues/665) ───

	def _copy_implant_name(self) -> None:
		QGuiApplication.clipboard().setText(self.implant_name)
		self.shared.tell(t("“{name}” copied: paste it at the end of the address.").format(name=self.implant_name))

	def _ask_directory(self) -> None:
		directory = QFileDialog.getExistingDirectory(self, t("Where to write the PHP implant"))
		if directory != "":
			self.generate_implant(Path(directory))

	def generate_implant(self, directory: Path) -> Path | None:
		"""Génère l'implant PHP de la destination : une nouvelle paire de clés et un nouveau jeton, enregistrés chiffrés
		avec elle, puis son script, écrit dans ce répertoire. Un implant déjà posé ne la reconnaît plus."""
		if self.current_name() == "":
			self.shared.notify(t("Create or choose a destination first."), failure=True)
			return None
		if self.shared.current_key() is None:
			self.shared.notify(
				t("The PHP implant cannot be generated: {error}").format(error=parameters.MissingSecretKey()),
				failure=True,
			)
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
			self.shared.notify(t("The PHP implant cannot be written: {error}").format(error=error), failure=True)
			return None
		self.shared.notify(
			t(
				"PHP implant written: {path}. Place it on the web server, in the directory where the files go, then give"
				" its address here, and save."
			).format(path=path),
			failure=False,
		)
		return path

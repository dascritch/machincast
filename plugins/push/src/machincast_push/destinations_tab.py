"""L'onglet « Destinations » de la fenêtre du plugin « push » (https://github.com/dascritch/machincast/issues/123).

À gauche, les destinations, sous le nom que l'équipe leur donne, « site web », d'où se tire leur clé en base, site_web ;
à droite, celle choisie : son nom, son mode d'envoi, son adresse, les champs du mode (machincast_push.panel,
https://github.com/dascritch/machincast/issues/1138) et ses tentatives. Seuls les champs du mode choisi sont montrés.

Une destination dont le plugin du mode d'envoi n'est pas activé garde ses réglages et ses secrets : son mode se montre
quand même, avec ce qui lui manque.
"""

from dataclasses import replace
from typing import Any
from urllib.parse import urlsplit

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
	QComboBox,
	QDoubleSpinBox,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QListWidgetItem,
	QPushButton,
	QSpinBox,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import dialogs, intents, sections
from machincast.interface.display import NUMBERS
from machincast.plugins.repository import Unreachable
from machincast.shared import parameters
from machincast_push import model, orders
from machincast_push.model import Destination
from machincast_push.panel import Panel
from machincast_push.sharing import Shared, said
from machincast_push.texts import t
from machincast_push.transport import Transport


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
		self.panels: dict[str, Panel] = {}
		"""Les champs de chaque mode d'envoi, par son nom."""
		self.destination_list = QListWidget(self)
		self.destination_list.setObjectName("destination_list")
		self.destination_list.currentItemChanged.connect(self._item_chosen)
		new = QPushButton(intents.label(intents.ADD, t("New destination…")), self)
		new.setObjectName("new_destination")
		new.clicked.connect(lambda: self.ask_name())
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
			self.attempts.valueChanged,
			self.delay.valueChanged,
		):
			signal.connect(self._modified)
		self.reload()

	def _modified(self, *_: object) -> None:
		if not self._populating:
			self.save_button.setEnabled(True)

	def widget(self) -> QWidget:
		return self

	def keeps_secrets(self) -> bool:
		return self.shared.current_key() is not None

	def tell(self, text: str) -> None:
		self.shared.tell(text)

	def notify(self, text: str, *, failure: bool) -> None:
		self.shared.notify(text, failure=failure)

	def _line(self, name: str) -> QLineEdit:
		field = QLineEdit(self)
		field.setObjectName(name)
		return field

	def _build_fields(self) -> None:
		self.label = self._line("label")
		self.label.setPlaceholderText(t("site web"))
		self.transport = QComboBox(self)
		self.transport.setObjectName("transport")
		self.url = self._line("url")
		self.attempts = QSpinBox(self)
		self.attempts.setObjectName("attempts")
		self.attempts.setRange(1, model.MOST_ATTEMPTS)
		self.delay = QDoubleSpinBox(self)
		self.delay.setLocale(NUMBERS)
		self.delay.setObjectName("delay")
		self.delay.setRange(0.0, model.LONGEST_DELAY)
		self.delay.setSuffix(" s")
		for label, field in (
			("Name", self.label),
			("Sending mode", self.transport),
			("Address", self.url),
			("Attempts", self.attempts),
			("Wait between attempts", self.delay),
		):
			self.form.addRow(t(label), field)
		for transport in self.shared.transports.offered().values():
			self._offer(transport)
		self.transport.currentIndexChanged.connect(self._allow)

	def _offer(self, transport: Transport) -> None:
		"""Propose ce mode d'envoi, ses champs entre l'adresse et les tentatives ; une seule fois."""
		if transport.name in self.panels:
			return
		panel = transport.panel(self)
		self.panels[transport.name] = panel
		# Les tentatives et leur attente restent les deux dernières lignes.
		row = self.form.rowCount() - 2
		for label, field in panel.rows:
			if label == "":
				self.form.insertRow(row, field)
			else:
				self.form.insertRow(row, label, field)
			row += 1
		self.transport.addItem(transport.label(), transport.name)
		panel.changed.connect(self._modified)
		panel.arranged.connect(self._allow)

	# ─── Liste ──────────────────────────────────────────────

	def reload(self, chosen: str | None = None) -> None:
		"""Relit les destinations de la base, et choisit celle-ci (par sa clé), ou la première, par leur nom."""
		self.stored = {}
		try:
			with self.shared.open_push() as repository:
				self.stored = repository.destinations()
				for name, kept in repository.kept_secrets(self.shared.current_key()).items():
					self.stored[name] = replace(self.stored[name], kept=kept)
		except (Unreachable, parameters.WrongSecretKey) as error:
			self.shared.tell(t("The destinations cannot be read: {error}").format(error=error))
		self.destination_list.blockSignals(True)
		self.destination_list.clear()
		for destination in self._sorted():
			self._offer(self.shared.transports.of(destination))
			self._add_item(destination)
		self.destination_list.blockSignals(False)
		first, *_others = [*(destination.name for destination in self._sorted()), ""]
		self.choose((chosen) or (first))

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

	def ask_name(self, transport: str = model.DEFAULT_TRANSPORT) -> bool:
		"""Demande le nom d'une nouvelle destination, à ce mode d'envoi ; faux si la création est abandonnée."""
		label = dialogs.ask_text(
			self,
			t("New destination"),
			t("Name of the destination, to find it again, for instance “site web”:"),
			t("Cancel the creation"),
		)
		if (label is None) or (label.strip() == ""):
			return False
		self.create_destination(label.strip(), transport)
		return True

	def create_destination(self, label: str, transport: str = model.DEFAULT_TRANSPORT) -> None:
		"""Une nouvelle destination, à enregistrer : le nom que l'équipe lui donne, « site web » ; sa clé en base en est
		tirée, site_web."""
		name = model.slug(label, self.stored)
		self.stored[name] = Destination(name=name, label=label, transport=transport)
		self._add_item(self.stored[name])
		self.choose(name)
		self.save_button.setEnabled(True)

	def _show(self, name: str) -> None:
		self.editor.setHidden(name == "")
		self.empty_hint.setHidden(name != "")
		self.delete_button.setEnabled(name != "")
		destination = self.stored.get(name, Destination(name=""))
		self._populating = True
		self.label.setText(destination.label)
		self.transport.setCurrentIndex(max(self.transport.findData(destination.transport), 0))
		self.url.setText(destination.url)
		self.attempts.setValue(destination.attempts)
		self.delay.setValue(destination.delay)
		for panel in self.panels.values():
			panel.fill(destination)
		self._populating = False
		self.save_button.setEnabled(False)
		self._allow()

	def _chosen_panel(self) -> Panel:
		return self.panels[self.transport.currentData()]

	def _allow(self) -> None:
		"""Ne montre que les champs du mode d'envoi choisi, et parmi eux ceux qu'il demande."""
		chosen = self.transport.currentData()
		for name, panel in self.panels.items():
			for _label, field in panel.rows:
				self.form.setRowVisible(field, (name == chosen) and (panel.shows(field)))
		panel = self._chosen_panel()
		self.form.setRowVisible(self.url, panel.addressed)
		self.url.setPlaceholderText(panel.address_hint)

	# ─── Enregistrement ─────────────────────────────────────

	def _secret_changes(self) -> dict[str, Any]:
		"""Les secrets à changer, ceux du mode choisi ; un champ vide garde le secret enregistré."""
		stored = self.stored.get(self.current_name(), Destination(name=""))
		return self._chosen_panel().secrets(stored)

	def shown_destination(self) -> Destination:
		"""La destination telle que l'onglet la montre, sans ses secrets : _secret_changes donne ceux qu'on vient de taper."""
		name = self.current_name()
		stored = self.stored.get(name, Destination(name=name))
		return Destination(
			name=name,
			label=self.label.text().strip(),
			transport=str(self.transport.currentData()),
			url=self.url.text().strip(),
			attempts=self.attempts.value(),
			delay=round(self.delay.value(), 1),
			settings={**stored.settings, **self._chosen_panel().settings()},
		)

	def save(self) -> bool:
		"""Écrit la destination dans la table parameters ; un secret tapé sans clé des secrets est refusé. Vrai si
		elle est enregistrée."""
		destination = self.shown_destination()
		if destination.name == "":
			return False
		if urlsplit(destination.url).password is not None:
			reason = t(
				"The address contains a password, which would be stored in clear: remove it, and use the field for it."
			)
			self.shared.notify(reason, failure=True)
			return False
		try:
			with self.shared.open_push() as repository:
				repository.save_destination(destination, self._secret_changes(), self.shared.current_key())
		except (Unreachable, parameters.MissingSecretKey, parameters.WrongSecretKey) as error:
			self.shared.notify(t("The destination cannot be saved: {error}").format(error=error), failure=True)
			return False
		self.reload(destination.name)
		self.saved.emit()
		# Sans redémarrer MachinCast (https://github.com/dascritch/machincast/issues/788).
		self.shared.tell(
			t(
				"Saved. MachinCast takes it without restarting: what waits leaves to the destination as it is now,"
				" and all its documents leave again at the next change."
			)
		)
		return True

	def _deletion_question(self, name: str) -> str:
		"""La question de la suppression, qui dit les publications qui envoient à cette destination."""
		with self.shared.open_push() as repository:
			senders = model.senders(repository.publications().values(), name)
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
			with self.shared.open_push() as repository:
				repository.delete_destination(name)
		except Unreachable as error:
			self.shared.tell(t("The destination cannot be deleted: {error}").format(error=error))
			return
		self.reload()
		self.saved.emit()

	def test_destination(self) -> None:
		"""Fait envoyer par Machin cast le document d'essai à la destination telle que l'onglet la montre ; une fenêtre dit
		si la communication passe."""
		destination = self.shown_destination()
		if destination.name == "":
			return
		answers = self.shared.answers

		def told(answer: dict[str, Any]) -> None:
			text = f"“{destination.display()}”: {said(answer)}{answer['advice']}"
			answers.notified.emit(text, not answer["success"])

		self.shared.order(orders.trial(destination, self._secret_changes()), told)

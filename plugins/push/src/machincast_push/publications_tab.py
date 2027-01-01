"""L'onglet « Publications » de la fenêtre du plugin « push » (https://github.com/dascritch/machincast/issues/123).

À gauche, les publications ; à droite, celle choisie : active ou non, son déclencheur, les destinations qui la reçoivent,
cochées, et ses documents, chacun un fichier à pousser : son nom, ce que rend son template (le document lui-même, ou le
chemin d'un fichier du poste, une image par exemple), son type de contenu, son encodage et son template, éditable ici ou
dans l'éditeur de texte du poste (« Éditer dans un éditeur externe », que l'onglet relit à chaque enregistrement du
fichier).

- « Tester les documents » rend les documents sur une antenne d'exemple, et montre celui qui est choisi, ou l'erreur et sa
  ligne.
- « Tester l'envoi » fait envoyer par Machin cast (machincast_push.orders) ces documents d'exemple à chaque destination
  cochée, une seule tentative, et dit chaque réponse.
- « Refaire l'envoi » lui fait envoyer les documents de l'antenne du moment ; pour une publication de la grille, les
  émissions et les spéciaux à venir.

« Ajouter un document… » part d'un document vide ou d'un modèle (machincast_push.examples) : l'antenne en XML, la grille
en iCalendar ou en HTML (https://github.com/dascritch/machincast/issues/303).

« Enregistrer » écrit la publication dans la table parameters, au rôle de l'interface ; MachinCast la prend à son
prochain envoi. Un nom de fichier que le mode d'envoi d'une destination cochée refuserait est refusé.
"""

import tempfile
from dataclasses import replace
from itertools import product
from pathlib import Path
from typing import Any

from PySide6.QtCore import QFileSystemWatcher, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QFontDatabase
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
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

from machincast.configuration import PLUGIN_NAME
from machincast.interface import dialogs, intents, sections
from machincast.plugins.repository import Unreachable
from machincast.shared import parameters
from machincast.shared import week as first_day
from machincast.shared.grid import DAY_NAMES
from machincast_push import antenna, charsets, examples, model, orders, rendering
from machincast_push.model import Destination, Document, Publication
from machincast_push.pushing import narrowed
from machincast_push.sharing import Shared, said
from machincast_push.texts import t

DEFAULT_DOCUMENT = examples.EXAMPLES[0].document
TRIGGER_LABELS = (
	(model.ON_AIR, "At each change of event or title"),
	(model.GRID, "At each change of the grid, and every hour"),
	(model.INCIDENT, "At each incident"),
	(model.INCIDENT_END, "At the end of an incident"),
	(model.DAILY, "Every day, the report of the incidents"),
)
EMPTY = "Empty document"
"""Le choix d'un document vide, avant les modèles (machincast_push.examples)."""
SOURCE_LABELS = (
	(model.TEMPLATE, "The document"),
	(model.FILE, "The path of a file of the computer, sent as it is"),
)
ESCAPING_LABELS = (
	(model.MINIMAL_ESCAPING, "Minimal"),
	(model.NO_ESCAPING, "No escaping"),
	(model.EXTENDED_ESCAPING, "Extended"),
)
CONTENT_TYPES = (
	"application/xml",
	"application/json",
	"text/html; charset=utf-8",
	"text/plain; charset=utf-8",
	"text/calendar",
	"image/jpeg",
	"image/svg+xml",
	"text/csv",
)


class PublicationsTab(QWidget):
	sending_answered = Signal(dict)
	"""La réponse de Machin cast à un ordre d'envoi, depuis le fil qui l'attendait."""

	def __init__(self, shared: Shared, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("publications")
		self.shared = shared
		self.stored: dict[str, Publication] = {}
		self.destinations: dict[str, Destination] = {}
		self.drafts: list[Document] = []
		self.document_row = -1
		self.populating = 0
		"""Le formulaire se remplit : ce n'est pas une modification (https://github.com/dascritch/machincast/issues/959)."""
		self.sending_answered.connect(self._show_sending)
		self.watcher = QFileSystemWatcher(self)
		self.watcher.fileChanged.connect(self._reread_template)
		self.edited: Path | None = None
		self.publication_list = QListWidget(self)
		self.publication_list.setObjectName("publication_list")
		self.publication_list.currentTextChanged.connect(self._show)
		new = QPushButton(intents.label(intents.ADD, t("New publication…")), self)
		new.setObjectName("new_publication")
		new.clicked.connect(self._ask_name)
		delete = QPushButton(intents.label(intents.DELETE, t("Delete")), self)
		delete.setObjectName("delete_publication")
		delete.clicked.connect(self.delete_current)
		left = QVBoxLayout()
		left.addWidget(self.publication_list)
		left.addWidget(new)
		left.addWidget(delete)
		self.form = QFormLayout()
		self._build_fields()
		self.buttons: dict[str, QPushButton] = {}
		buttons = QHBoxLayout()
		for name, text, action in (
			("test_file", "Test the documents", self.test_file),
			("test_sending", "Test the sending", self.test_sending),
			("resend", "Send again", self.resend),
			("save_publication", "Save", self.save),
		):
			button = QPushButton(t(text), self)
			button.setObjectName(name)
			button.clicked.connect(action)
			buttons.addWidget(button)
			self.buttons[name] = button
		self.save_button = self.buttons["save_publication"]
		self.save_button.setEnabled(False)
		self.preview = QPlainTextEdit(self)
		self.preview.setObjectName("preview")
		self.preview.setReadOnly(True)
		right = QVBoxLayout()
		right.addLayout(self.form)
		right.addLayout(buttons)
		right.addWidget(QLabel(t("Preview"), self))
		right.addWidget(self.preview)
		# Rien ne se règle avant d'avoir créé ou choisi une publication : le formulaire est caché, une phrase dit quoi faire.
		self.editor = QWidget(self)
		self.editor.setObjectName("publication_editor")
		self.editor.setLayout(right)
		self.empty_hint = QLabel(t("Create a publication with “➕ New publication…”, or choose one, to set it."), self)
		self.empty_hint.setObjectName("publication_hint")
		self.empty_hint.setWordWrap(True)
		self.delete_button = delete
		columns = QHBoxLayout(self)
		columns.addLayout(left, 1)
		columns.addWidget(sections.vertical_line(self))
		columns.addWidget(self.editor, 3)
		columns.addWidget(self.empty_hint, 3)
		# « Enregistrer » n'est disponible qu'une fois un champ changé (https://github.com/dascritch/machincast/issues/959).
		for signal in (
			self.enabled.toggled,
			self.trigger.currentIndexChanged,
			self.days.valueChanged,
			self.reruns.toggled,
			self.gap.valueChanged,
			self.empty.toggled,
			self.destination_checks.itemChanged,
			self.filename.textChanged,
			self.source.currentIndexChanged,
			self.content_type.editTextChanged,
			self.encoding.currentIndexChanged,
			self.escaping.currentIndexChanged,
			self.template.textChanged,
		):
			signal.connect(self._modified)
		self.reload()

	def _modified(self, *_: object) -> None:
		if self.populating == 0:
			self.save_button.setEnabled(True)

	def _build_fields(self) -> None:
		self.enabled = QCheckBox(t("Enabled: MachinCast sends at each trigger"), self)
		self.enabled.setObjectName("enabled")
		self.trigger = QComboBox(self)
		self.trigger.setObjectName("trigger")
		for value, text in TRIGGER_LABELS:
			self.trigger.addItem(t(text), value)
		self.trigger.currentIndexChanged.connect(self._show_trigger_fields)
		self.days = QSpinBox(self)
		self.days.setObjectName("days")
		self.days.setRange(1, model.MOST_GRID_DAYS)
		self.days.setValue(model.GRID_DAYS)
		# Le premier jour de la semaine réglé (https://github.com/dascritch/machincast/issues/762).
		self.days.setSuffix(t(" days ahead, and the current week since {day}").format(day=DAY_NAMES[first_day.first()]))
		self.reruns = QCheckBox(t("Mark the reruns: “(rerun of 02/12/2026)” in the models"), self)
		self.reruns.setObjectName("reruns")
		self.reruns.setToolTip(
			t(
				"show.rerun, the start of the replayed session, for the templates; without it, a rerun is a session like another"
			)
		)
		self.gap = QSpinBox(self)
		self.gap.setObjectName("gap")
		self.gap.setRange(1, model.LONGEST_GAP)
		self.gap.setValue(model.GAP)
		self.gap.setSuffix(t(" minutes"))
		self.gap.setToolTip(t("The incidents of the meantime leave together, in the next sending"))
		self.empty = QCheckBox(t("Send also a day without incident nor warning"), self)
		self.empty.setObjectName("empty")
		self.destination_checks = QListWidget(self)
		self.destination_checks.setObjectName("publication_destinations")
		self.destination_checks.setMaximumHeight(80)
		self.document_list = QListWidget(self)
		self.document_list.setObjectName("documents")
		self.document_list.setMaximumHeight(90)
		self.document_list.currentRowChanged.connect(self._document_chosen)
		add = QPushButton(intents.label(intents.ADD, t("Add a document…")), self)
		add.setObjectName("add_document")
		add.clicked.connect(self._ask_document)
		remove = QPushButton(intents.label(intents.REMOVE, t("Remove the document")), self)
		remove.setObjectName("remove_document")
		remove.clicked.connect(self.remove_current_document)
		document_buttons = QHBoxLayout()
		document_buttons.addWidget(add)
		document_buttons.addWidget(remove)
		self.filename = QLineEdit(self)
		self.filename.setObjectName("filename")
		self.source = QComboBox(self)
		self.source.setObjectName("source")
		for value, text in SOURCE_LABELS:
			self.source.addItem(t(text), value)
		self.source.currentIndexChanged.connect(self._allow)
		self.content_type = QComboBox(self)
		self.content_type.setObjectName("content_type")
		self.content_type.setEditable(True)
		self.content_type.addItems(list(CONTENT_TYPES))
		self.encoding = QComboBox(self)
		self.encoding.setObjectName("encoding")
		for encoding in model.ENCODINGS:
			self.encoding.addItem(t(charsets.LABELS[encoding]), encoding)
		self.escaping = QComboBox(self)
		self.escaping.setObjectName("escaping")
		self.escaping.setToolTip(
			t(
				'What the xml filter of the template escapes: nothing; minimal, only & < > and "; extended, also the'
				" apostrophe and every character outside ASCII as a numeric entity, for a character set that lacks them."
			)
		)
		for escaping, label in ESCAPING_LABELS:
			self.escaping.addItem(t(label), escaping)
		self.template = QPlainTextEdit(self)
		self.template.setObjectName("template")
		self.template.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
		external = QPushButton(t("Edit in an external editor"), self)
		external.setObjectName("external_editor")
		external.clicked.connect(self.edit_outside)
		self.form.addRow(self.enabled)
		self.form.addRow(t("Trigger"), self.trigger)
		self.form.addRow(t("Grid published"), self.days)
		self.form.addRow(self.reruns)
		self.form.addRow(t("At most one sending every"), self.gap)
		self.form.addRow(self.empty)
		self.form.addRow(t("Destinations"), self.destination_checks)
		self.form.addRow(t("Documents"), self.document_list)
		self.form.addRow(document_buttons)
		for label, field in (
			("File name", self.filename),
			("The template gives", self.source),
			("Content type", self.content_type),
			("Encoding", self.encoding),
			("Escaping", self.escaping),
			("Template", self.template),
		):
			self.form.addRow(t(label), field)
		self.form.addRow(external)

	# ─── Liste ──────────────────────────────────────────────

	def reload(self, chosen: str | None = None) -> None:
		"""Relit les publications et les destinations de la base, et choisit celle-ci, ou la première."""
		self.stored = {}
		try:
			with self.shared.open_push() as repository:
				self.stored = repository.publications()
				self.destinations = repository.destinations()
		except (Unreachable, parameters.WrongSecretKey) as error:
			self.shared.tell(t("The publications cannot be read: {error}").format(error=error))
		self.publication_list.blockSignals(True)
		self.publication_list.clear()
		self.publication_list.addItems(sorted(self.stored))
		self.publication_list.blockSignals(False)
		names = sorted(self.stored)
		if (chosen is None) and (names != []):
			chosen = names[0]
		if chosen is not None:
			self.choose(chosen)
		else:
			self._show("")

	def reload_destinations(self) -> None:
		"""Les destinations ont changé : la liste à cocher les reprend, la publication montrée gardant ses choix."""
		shown = self.shown_publication()
		try:
			with self.shared.open_push() as repository:
				self.destinations = repository.destinations()
		except (Unreachable, parameters.WrongSecretKey) as error:
			self.shared.tell(t("The publications cannot be read: {error}").format(error=error))
		self._fill_destinations(shown.destinations)

	def take(self, publication: Publication) -> None:
		"""Une publication que l'onglet « Alertes » a enregistrée : ses destinations changent ici aussi, et ce qu'on y modifiait
		reste."""
		if publication.name not in self.stored:
			self.publication_list.addItem(publication.name)
		self.stored[publication.name] = publication
		if publication.name == self.current_name():
			self._fill_destinations(publication.destinations)

	def choose(self, name: str) -> None:
		found = self.publication_list.findItems(name, Qt.MatchFlag.MatchExactly)
		if found != []:
			self.publication_list.setCurrentItem(found[0])
		self._show(name)

	def current_name(self) -> str:
		item = self.publication_list.currentItem()
		if item is None:
			return ""
		return item.text()

	def _ask_name(self) -> None:
		name = dialogs.ask_text(
			self,
			t("New publication"),
			t("Name of the publication (letters, digits, _ and -):"),
			t("Cancel the creation"),
		)
		if name is not None:
			self.create_publication(name.strip())

	def create_publication(self, name: str) -> None:
		"""Une nouvelle publication, à enregistrer, avec un document XML d'exemple."""
		if (not PLUGIN_NAME.match(name)) or (name in self.stored):
			self.shared.tell(t("“{name}” is not a free name").format(name=name))
			return
		self.stored[name] = Publication(name=name, documents=(DEFAULT_DOCUMENT,))
		self.publication_list.addItem(name)
		self.choose(name)
		self.save_button.setEnabled(True)

	def _fill_destinations(self, ticked: tuple[str, ...]) -> None:
		self.populating += 1
		self.destination_checks.clear()
		shown = list(self.destinations.values())
		shown.sort(key=Destination.display)
		for destination in shown:
			name = destination.name
			item = QListWidgetItem(destination.display(), self.destination_checks)
			item.setData(Qt.ItemDataRole.UserRole, name)
			item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
			state = Qt.CheckState.Unchecked
			if name in ticked:
				state = Qt.CheckState.Checked
			item.setCheckState(state)
		self.populating -= 1

	def tick_destination(self, shown: str, *, ticked: bool = True) -> None:
		"""Coche la destination de ce nom."""
		found = self.destination_checks.findItems(shown, Qt.MatchFlag.MatchExactly)
		state = Qt.CheckState.Unchecked
		if ticked:
			state = Qt.CheckState.Checked
		for item in found:
			item.setCheckState(state)

	def ticked_destinations(self) -> tuple[str, ...]:
		found = []
		for row in range(self.destination_checks.count()):
			item = self.destination_checks.item(row)
			if item.checkState() == Qt.CheckState.Checked:
				found.append(str(item.data(Qt.ItemDataRole.UserRole)))
		return tuple(found)

	def _show(self, name: str) -> None:
		self.editor.setHidden(name == "")
		self.empty_hint.setHidden(name != "")
		self.delete_button.setEnabled(name != "")
		publication = self.stored.get(name, Publication(name=""))
		self.populating += 1
		self.enabled.setChecked(publication.enabled)
		self.trigger.setCurrentIndex(max(self.trigger.findData(publication.trigger), 0))
		self.days.setValue(publication.days)
		self.reruns.setChecked(publication.reruns)
		self.gap.setValue(publication.gap)
		self.empty.setChecked(publication.empty)
		self._show_trigger_fields()
		self._fill_destinations(publication.destinations)
		self.drafts = list(publication.documents)
		self.document_row = -1
		self._fill_documents(0)
		self.preview.clear()
		self.populating -= 1
		self.save_button.setEnabled(False)

	def _show_trigger_fields(self) -> None:
		"""Chaque déclencheur ne montre que ses réglages."""
		trigger = self.trigger.currentData()
		self.form.setRowVisible(self.days, trigger == model.GRID)
		self.form.setRowVisible(self.reruns, trigger == model.GRID)
		self.form.setRowVisible(self.gap, trigger in (model.INCIDENT, model.INCIDENT_END))
		self.form.setRowVisible(self.empty, trigger == model.DAILY)

	# ─── Documents ──────────────────────────────────────────

	def _fill_documents(self, chosen: int) -> None:
		self.document_list.blockSignals(True)
		self.document_list.clear()
		for document in self.drafts:
			self.document_list.addItem(document.filename)
		self.document_list.blockSignals(False)
		self.document_row = -1
		if self.drafts != []:
			self.document_list.setCurrentRow(min(chosen, len(self.drafts) - 1))
		else:
			self._show_document(Document(filename=""))

	def _store_document(self) -> None:
		"""Le document montré, tel que le formulaire le donne, revient dans les brouillons."""
		if not (0 <= self.document_row < len(self.drafts)):
			return
		self.drafts[self.document_row] = Document(
			filename=self.filename.text().strip(),
			template=self.template.toPlainText(),
			source=str(self.source.currentData()),
			content_type=self.content_type.currentText().strip(),
			encoding=str(self.encoding.currentData()),
			escaping=str(self.escaping.currentData()),
		)
		item = self.document_list.item(self.document_row)
		if item is not None:
			item.setText(self.drafts[self.document_row].filename)

	def _document_chosen(self, row: int) -> None:
		self._store_document()
		self.document_row = row
		if 0 <= row < len(self.drafts):
			self._show_document(self.drafts[row])

	def _allow(self) -> None:
		"""L'encodage et l'échappement ne valent que pour un template rendu en document : un fichier du poste part tel quel."""
		self.form.setRowVisible(self.encoding, self.source.currentData() == model.TEMPLATE)
		self.form.setRowVisible(self.escaping, self.source.currentData() == model.TEMPLATE)

	def _show_document(self, document: Document) -> None:
		self.populating += 1
		self.filename.setText(document.filename)
		self.source.setCurrentIndex(max(self.source.findData(document.source), 0))
		self.content_type.setCurrentText(document.content_type)
		self.encoding.setCurrentIndex(max(self.encoding.findData(document.encoding), 0))
		self.escaping.setCurrentIndex(max(self.escaping.findData(document.escaping), 0))
		self.template.setPlainText(document.template)
		self.populating -= 1
		self._allow()

	def choose_document(self, filename: str) -> None:
		self._store_document()
		for row, document in enumerate(self.drafts):
			if document.filename == filename:
				self.document_list.setCurrentRow(row)

	def _ask_document(self) -> None:
		"""Demande un modèle, ou un document vide, puis son nom de fichier, que le modèle propose."""
		labels = [t(EMPTY)]
		for found in examples.EXAMPLES:
			labels.append(t(found.label))
		title, cancel = t("New document"), t("Cancel the addition")
		label = dialogs.ask_text(self, title, t("Start from:"), cancel, labels[0], labels)
		if label is None:
			return
		chosen = examples.example(label)
		proposed = ""
		if chosen is not None:
			proposed = chosen.document.filename
		name = dialogs.ask_text(self, title, t("File name of the document:"), cancel, proposed)
		if name is None:
			return
		if chosen is None:
			self.add_document(name.strip())
			return
		self.add_document_from(chosen.label, name.strip())

	def add_document_from(self, label: str, filename: str = "") -> None:
		"""Un nouveau document du modèle de ce nom, en anglais ou traduit, sous ce nom de fichier, sinon le sien."""
		chosen = examples.example(label)
		if chosen is None:
			return
		self._store_document()
		document = chosen.document
		if filename != "":
			document = replace(document, filename=filename)
		self.drafts.append(document)
		self._fill_documents(len(self.drafts) - 1)
		self._modified()

	def add_document(self, filename: str) -> None:
		"""Un nouveau document, vide, sous ce nom de fichier."""
		self._store_document()
		if filename == "":
			return
		self.drafts.append(Document(filename=filename))
		self._fill_documents(len(self.drafts) - 1)
		self._modified()

	def remove_current_document(self) -> None:
		self._store_document()
		if 0 <= self.document_row < len(self.drafts):
			del self.drafts[self.document_row]
			self._fill_documents(self.document_row)
			self._modified()

	# ─── Enregistrement ─────────────────────────────────────

	def shown_publication(self) -> Publication:
		"""La publication telle que l'onglet la montre."""
		self._store_document()
		return Publication(
			name=self.current_name(),
			enabled=self.enabled.isChecked(),
			trigger=str(self.trigger.currentData()),
			days=self.days.value(),
			reruns=self.reruns.isChecked(),
			gap=self.gap.value(),
			empty=self.empty.isChecked(),
			destinations=self.ticked_destinations(),
			documents=tuple(self.drafts),
		)

	def _refusal(self, publication: Publication) -> str | None:
		"""Pourquoi la publication ne s'enregistre pas : un nom de fichier vide ou en double, ou qu'une destination
		cochée refuserait, par son mode d'envoi ; None si elle s'enregistre."""
		names = [document.filename for document in publication.documents]
		if (len(set(names)) < len(names)) or (not all(map(model.plain_name, names))):
			return t("Each document needs its own file name, without a directory.")
		for filename, destination in product(names, publication.destinations):
			refusal = self._refused_by(destination, filename)
			if refusal != "":
				return refusal
		return None

	def _refused_by(self, name: str, filename: str) -> str:
		"""Pourquoi cette destination ne prendrait pas un fichier de ce nom ; vide si elle le prend, ou n'existe plus."""
		destination = self.destinations.get(name)
		if destination is None:
			return ""
		return self.shared.transports.of(destination).refusal(destination, filename)

	def save(self) -> bool:
		"""Écrit la publication dans la table parameters. Vrai si elle est enregistrée."""
		publication = self.shown_publication()
		if publication.name == "":
			return False
		refusal = self._refusal(publication)
		if refusal is not None:
			self.shared.tell(refusal)
			return False
		try:
			with self.shared.open_push() as repository:
				repository.save_publication(publication)
		except Unreachable as error:
			self.shared.tell(t("The publication cannot be saved: {error}").format(error=error))
			return False
		chosen_row = self.document_row
		self.reload(publication.name)
		self.document_list.setCurrentRow(max(chosen_row, 0))
		self.shared.tell(t("Saved. MachinCast takes it at its next sending."))
		return True

	def delete_current(self) -> None:
		"""Supprime la publication choisie, une fois confirmé."""
		name = self.current_name()
		if name == "":
			return
		question = t(
			"Delete the publication “{name}”?\nIts documents and their templates are deleted with it, and are sent no more."
		).format(name=name)
		if not dialogs.confirm_deletion(self, t("Delete the publication"), question):
			return
		try:
			with self.shared.open_push() as repository:
				repository.delete_publication(name)
		except Unreachable as error:
			self.shared.tell(t("The publication cannot be deleted: {error}").format(error=error))
			return
		self.reload()

	# ─── Essais ─────────────────────────────────────────────

	def test_file(self) -> None:
		"""Rend les documents sur l'antenne d'exemple, et montre celui qui est choisi, ou l'erreur."""
		publication = self.shown_publication()
		sample = narrowed(publication, antenna.sample(self.shared.clock.now(), publication.trigger))
		try:
			rendered = rendering.render_all(publication, sample)
		except rendering.RenderingError as error:
			self.preview.setPlainText(str(error))
			return
		self.preview.clear()
		if 0 <= self.document_row < len(rendered):
			document = publication.documents[self.document_row]
			self.preview.setPlainText(rendering.shown(document, rendered[self.document_row].content))

	def test_sending(self) -> None:
		"""Fait envoyer par Machin cast les documents d'exemple à chaque destination cochée, une seule tentative."""
		self._order_sending(sample=True)

	def resend(self) -> None:
		"""Fait envoyer par Machin cast les documents de l'antenne du moment à chaque destination cochée, une seule
		tentative."""
		self._order_sending(sample=False)

	def _order_sending(self, *, sample: bool) -> None:
		publication = self.shown_publication()
		if self.destinations.keys().isdisjoint(publication.destinations):
			self.shared.tell(t("No destination ticked."))
			return
		self.shared.order(orders.sending_order(publication, sample=sample), self.sending_answered.emit)

	def _show_sending(self, answer: dict[str, Any]) -> None:
		"""Ce qu'a répondu chaque destination, et le document choisi, tel qu'il est parti."""
		self.preview.setPlainText(answer["preview"].get(self.filename.text().strip(), ""))
		self.shared.tell("\n".join(f"“{result['destination']}”: {said(result)}" for result in answer["results"]))

	# ─── Éditeur externe ────────────────────────────────────

	def edit_outside(self) -> None:
		"""Ouvre le template du document dans l'éditeur de texte du poste, dans un fichier temporaire que l'onglet relit
		à chaque enregistrement."""
		directory = Path(tempfile.mkdtemp(prefix="machincast-push-"))
		path = directory / f"{(self.filename.text().strip()) or ('template')}.jinja"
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

"""La saisie d'une étiquette (https://github.com/dascritch/machincast/issues/1096) : elle propose celles qui existent, et
demande son type à une nouvelle."""

from PySide6.QtCore import QStringListModel, Qt, Signal
from PySide6.QtWidgets import QComboBox, QCompleter, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from machincast.database import SHORT_TEXT_LENGTH
from machincast.interface.folding import without_accents
from machincast_tags.sound_tags_repository import KnownTags
from machincast_tags.tag import Tag, Vocabulary, cleaned
from machincast_tags.texts import reserved, t

WIDEST = 150
"""La largeur du nom, au plus, dans le bouton qui crée l'étiquette."""


class TagEntry(QWidget):
	chosen = Signal(object)
	"""L'étiquette à ajouter, qui existe ou non."""

	def __init__(self, parent: QWidget) -> None:
		super().__init__(parent)
		self.vocabulary = Vocabulary()
		self.name = QLineEdit(self)
		self.name.setObjectName("tag_name")
		self.name.setPlaceholderText(t("Add a tag…"))
		self.name.setAccessibleName(t("Add a tag"))
		self.name.setMaxLength(SHORT_TEXT_LENGTH)
		self.proposals = QStringListModel(self)
		self.completer = QCompleter(self.proposals, self)
		# La liste est déjà triée par le vocabulaire, qui cherche aussi sans les accents.
		self.completer.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
		self.name.setCompleter(self.completer)
		self.new = QWidget(self)
		self.kind = QComboBox(self.new)
		self.kind.setObjectName("tag_kind")
		self.kind.setEditable(True)
		self.kind.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
		self.kind.setAccessibleName(t("Type of the new tag"))
		self.create_button = QPushButton(self.new)
		# Dans une fenêtre, Entrée vaut pour le champ, jamais pour ce bouton.
		self.create_button.setAutoDefault(False)
		self._arrange()
		self.name.textEdited.connect(self._typed)
		self.name.returnPressed.connect(self._enter)
		# La proposition choisie s'écrit dans la saisie juste après : la relire attend qu'elle y soit.
		self.completer.activated.connect(self._enter, Qt.ConnectionType.QueuedConnection)
		self.kind.editTextChanged.connect(self._typed_kind)
		self.create_button.clicked.connect(self._create)
		self.empty()

	def _arrange(self) -> None:
		line = self.kind.lineEdit()
		assert line is not None, "liste non modifiable"
		line.setPlaceholderText(t("Choose or type…"))
		line.setMaxLength(SHORT_TEXT_LENGTH)
		line.returnPressed.connect(self.create_button.click)
		row = QHBoxLayout(self.new)
		row.setContentsMargins(0, 0, 0, 0)
		row.addWidget(QLabel(t("New tag, of type"), self.new))
		row.addWidget(self.kind, 1)
		row.addWidget(self.create_button)
		arrangement = QVBoxLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.name)
		arrangement.addWidget(self.new)

	def read(self, repository: KnownTags) -> None:
		self.propose(Vocabulary(frozenset(repository.kinds()), frozenset(repository.tags())))

	def propose(self, vocabulary: Vocabulary) -> None:
		self.vocabulary = vocabulary
		self.kind.clear()
		self.kind.addItems(sorted((kind.name for kind in vocabulary.kinds if kind.owner == ""), key=without_accents))
		self.empty()

	def text(self) -> str:
		return cleaned(self.name.text())

	def empty(self) -> None:
		"""Aucun type n'est choisi d'avance : il est obligatoire, et c'est à l'utilisateur de le dire."""
		self.name.clear()
		self.kind.setCurrentIndex(-1)
		self.kind.clearEditText()
		self.create_button.setEnabled(False)
		self.new.hide()

	def _typed(self) -> None:
		self._propose(self.vocabulary.proposals(self.text()))

	def _propose(self, found: list[Tag]) -> None:
		"""Un nom que rien ne propose est nouveau : son type est demandé aussitôt."""
		self.proposals.setStringList([tag.proposed for tag in found])
		name = self.create_button.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, WIDEST)
		self.create_button.setText(t("Create “{name}”").format(name=name.replace("&", "&&")))
		self.new.setVisible((found == []) and (self.text() != ""))

	def _typed_kind(self, text: str) -> None:
		kind = self.vocabulary.kind(cleaned(text))
		self.create_button.setEnabled((kind.name != "") and (kind.owner == ""))
		self.create_button.setToolTip(reserved(kind))

	def _enter(self) -> None:
		"""Ajoute l'étiquette qui porte ce nom ; plusieurs se proposent, et une nouvelle demande son type."""
		found = self.vocabulary.named(self.text())
		if len(found) == 1:
			self._choose(found[0])
			return
		self._propose(found)
		self.completer.complete()
		if not self.new.isHidden():
			self.kind.setFocus()

	def _create(self) -> None:
		self._choose(self.vocabulary.tag(self.text(), cleaned(self.kind.currentText())))

	def _choose(self, tag: Tag) -> None:
		self.propose(self.vocabulary.including(tag))
		self.name.setFocus()
		self.chosen.emit(tag)

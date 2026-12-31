"""Les types et les étiquettes (https://github.com/dascritch/machincast/issues/1098), dans la fenêtre du plugin, menu
« Plugins » (point « interface.plugin_window »).

Chaque type, puis ses étiquettes, avec le nombre de sonores de chacune. Un double-clic, F2 ou « Renommer » renomme sur
place ; le nom d'une autre étiquette du même type propose de les réunir. La case d'un type dit s'il n'accepte qu'une
étiquette par sonore. Chaque changement s'enregistre aussitôt, et se dit sous la liste. Un type réservé à un plugin est
grisé, et son infobulle dit lequel.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import partial

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
	QHBoxLayout,
	QHeaderView,
	QLabel,
	QPushButton,
	QTreeWidget,
	QTreeWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import dialogs, intents
from machincast.plugins.repository import Opener, Unreachable
from machincast.shared.result import Err
from machincast_tags.pills import described
from machincast_tags.tag import Kind, Tag, cleaned
from machincast_tags.texts import reserved, t
from machincast_tags.vocabulary_repository import KindRefusal, KindUse, NameTaken, VocabularyRepository

NAME, SOUNDS, SINGLE = 0, 1, 2
"""Les colonnes."""
LINE = Qt.ItemDataRole.UserRole
CHECKED = {True: Qt.CheckState.Checked, False: Qt.CheckState.Unchecked}


@dataclass(frozen=True)
class Line:
	"""Ce que montre une ligne : un type, ou l'une de ses étiquettes."""

	use: KindUse
	tag: Tag | None = None
	count: int = 0

	@property
	def name(self) -> str:
		if self.tag is None:
			return self.use.kind.name
		return self.tag.name

	@property
	def deletable(self) -> bool:
		return (self.use.kind.owner == "") and ((self.tag is not None) or (self.use.tags == ()))


class TagManager(QWidget):
	def __init__(self, open_vocabulary: Opener[VocabularyRepository], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("tags")
		self.open_vocabulary = open_vocabulary
		explanation = QLabel(
			t("The types of tags, and their tags. A double click renames; each change is saved at once."), self
		)
		explanation.setWordWrap(True)
		self.tree = QTreeWidget(self)
		self.tree.setObjectName("vocabulary")
		self.tree.setHeaderLabels([t("Tag"), t("Sounds"), t("Only one per sound")])
		self.tree.header().setStretchLastSection(False)
		self.tree.header().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
		self.tree.header().setSectionResizeMode(NAME, QHeaderView.ResizeMode.Stretch)
		self.tree.setMinimumHeight(300)
		self.rename_button = QPushButton(t("Rename"), self)
		self.delete_button = QPushButton(intents.label(intents.DELETE, t("Delete…")), self)
		self.message = QLabel(self)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		row = QHBoxLayout()
		for button in (self.rename_button, self.delete_button):
			button.setAutoDefault(False)
			row.addWidget(button)
		row.addStretch()
		arrangement = QVBoxLayout(self)
		for widget in (explanation, self.tree):
			arrangement.addWidget(widget)
		arrangement.addLayout(row)
		arrangement.addWidget(self.message)
		self.tree.itemChanged.connect(self._changed)
		self.tree.currentItemChanged.connect(self._enable)
		self.rename_button.clicked.connect(lambda: self.tree.editItem(self.tree.currentItem(), NAME))
		self.delete_button.clicked.connect(self._delete)
		self._tell(lambda _repository: "")

	# ─── La liste ──────────────────────────────────────────

	def _show(self, repository: VocabularyRepository) -> str:
		"""Relit tout : la ligne choisie le reste, et les types repliés aussi."""
		kept, folded = self._line(), self._folded()
		self.tree.blockSignals(True)
		self.tree.clear()
		for use in repository.vocabulary():
			line = Line(use)
			item = self._item(self.tree.invisibleRootItem(), line)
			item.setCheckState(SINGLE, CHECKED[use.kind.single])
			item.setToolTip(SINGLE, t("Ticked, a sound carries only one tag of this type: another one replaces it"))
			for tag, count in use.tags:
				self._item(item, Line(use, tag, count)).setText(SOUNDS, str(count))
			item.setExpanded(use.kind.name not in folded)
			if use.kind.owner != "":
				self._grey(item, reserved(use.kind))
		self.tree.blockSignals(False)
		self._choose(kept)
		return ""

	def _item(self, parent: QTreeWidgetItem, line: Line) -> QTreeWidgetItem:
		item = QTreeWidgetItem(parent, [line.name])
		item.setData(NAME, LINE, line)
		item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
		item.setTextAlignment(SOUNDS, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
		return item

	def _grey(self, item: QTreeWidgetItem, reason: str) -> None:
		for greyed in (item, *(item.child(rank) for rank in range(item.childCount()))):
			greyed.setFlags(Qt.ItemFlag.NoItemFlags)
			for column in (NAME, SOUNDS, SINGLE):
				greyed.setToolTip(column, reason)

	def _items(self) -> list[QTreeWidgetItem]:
		return self.tree.findItems("", Qt.MatchFlag.MatchContains | Qt.MatchFlag.MatchRecursive)

	def _folded(self) -> set[str]:
		return {item.text(NAME) for item in self._items() if (item.childCount() > 0) and (not item.isExpanded())}

	def _line(self) -> Line | None:
		item = self.tree.currentItem()
		if item is None:
			return None
		line = item.data(NAME, LINE)
		assert isinstance(line, Line)
		return line

	def _choose(self, kept: Line | None) -> None:
		for item in self._items():
			line = item.data(NAME, LINE)
			if (kept is not None) and ((line.use.kind.name, line.tag) == (kept.use.kind.name, kept.tag)):
				self.tree.setCurrentItem(item)
		self._enable()

	def _enable(self) -> None:
		line = self._line()
		self.rename_button.setEnabled(line is not None)
		self.delete_button.setEnabled((line is not None) and (line.deletable))
		self.delete_button.setToolTip("")
		if (line is not None) and (not line.deletable):
			self.delete_button.setToolTip((reserved(line.use.kind)) or (t("A type is deleted once its tags are")))

	# ─── Les changements ───────────────────────────────────

	def _tell(self, make: Callable[[VocabularyRepository], str]) -> None:
		"""Fait l'action, et la dit sous la liste, relue."""
		try:
			with self.open_vocabulary() as repository:
				said = make(repository)
				self._show(repository)
		except Unreachable as error:
			said = t("Tags: {error}").format(error=error)
		self.message.setText(said)

	def _changed(self, item: QTreeWidgetItem, column: int) -> None:
		"""Fait le changement une fois la ligne quittée : relire la liste l'efface, et Qt s'en sert encore."""
		line = item.data(NAME, LINE)
		assert isinstance(line, Line)
		change = partial(self._rename, line, cleaned(item.text(NAME)))
		if column == SINGLE:
			single = item.checkState(SINGLE) == Qt.CheckState.Checked
			change = partial(self._tell, partial(settled, kind=line.use.kind, single=single))
		QTimer.singleShot(0, self, change)

	def _rename(self, line: Line, name: str) -> None:
		if name in {"", line.name}:
			self._tell(lambda _repository: "")
			return
		if line.tag is None:
			kind = line.use.kind
			self._tell(lambda repository: renamed_kind(repository, kind, name))
			return
		tag = line.tag
		same = [known for known, _count in line.use.tags if (known.name.lower() == name.lower()) and (known != tag)]
		if same == []:
			self._tell(lambda repository: renamed(repository, tag, name))
			return
		self._merge(tag, same[0], line.count)

	def _merge(self, tag: Tag, into: Tag, count: int) -> None:
		question = t(
			"“{into}” already exists in “{kind}”. Merge “{tag}” into it? Its sounds ({count}) will get “{into}”."
		).format(into=into.name, kind=tag.kind, tag=tag.name, count=count)
		make = {True: merged, False: unchanged}[
			dialogs.confirm_action(self, t("Merge the tags"), question, cancel=t("Keep both tags"))
		]
		self._tell(lambda repository: make(repository, tag, into))

	def _delete(self) -> None:
		line = self._line()
		assert line is not None
		if line.tag is None:
			self._tell(lambda repository: deleted_kind(repository, line.use.kind))
			return
		tag = line.tag
		question = t("Delete “{tag}”? The sounds that carry it ({count}) will lose it.").format(
			tag=described(tag), count=line.count
		)
		if (line.count == 0) or (dialogs.confirm_action(self, t("Delete the tag"), question, cancel=t("Keep the tag"))):
			self._tell(lambda repository: deleted(repository, tag))


# ─── Chaque action, et ce qu'elle dit ──────────────────────


def renamed(repository: VocabularyRepository, tag: Tag, name: str) -> str:
	repository.rename(tag, name)
	return t("“{old}” is now called “{new}”").format(old=tag.name, new=name)


def merged(repository: VocabularyRepository, tag: Tag, into: Tag) -> str:
	repository.merge(tag, into)
	return t("“{tag}” merged into “{into}”").format(tag=tag.name, into=into.name)


def unchanged(_repository: VocabularyRepository, _tag: Tag, _into: Tag) -> str:
	return ""


def deleted(repository: VocabularyRepository, tag: Tag) -> str:
	repository.delete(tag)
	return t("“{tag}” deleted").format(tag=described(tag))


def deleted_kind(repository: VocabularyRepository, kind: Kind) -> str:
	repository.delete_kind(kind.name)
	return t("“{name}” deleted").format(name=kind.name)


def renamed_kind(repository: VocabularyRepository, kind: Kind, name: str) -> str:
	found = repository.save_kind(kind.name, replace(kind, name=name))
	if isinstance(found, Err):
		return refused(found.error, name)
	return t("“{old}” is now called “{new}”").format(old=kind.name, new=name)


def settled(repository: VocabularyRepository, kind: Kind, *, single: bool) -> str:
	found = repository.save_kind(kind.name, replace(kind, single=single))
	if isinstance(found, Err):
		return refused(found.error, kind.name)
	said = {
		True: t("A sound now carries only one tag of the type “{kind}”."),
		False: t("A sound can now carry several tags of the type “{kind}”."),
	}
	return said[single].format(kind=kind.name)


def refused(reason: KindRefusal, name: str) -> str:
	if isinstance(reason, NameTaken):
		return t("Another type is already called “{name}”.").format(name=name)
	return t("Still several tags of the type “{kind}” on some sounds ({count}): remove some first.").format(
		kind=name, count=reason.sounds
	)

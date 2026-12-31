"""Les types et les étiquettes (https://github.com/dascritch/machincast/issues/1098), dans la fenêtre du plugin, menu
« Plugins » (point « interface.plugin_window »).

Chaque type, puis ses étiquettes, avec le nombre de sonores de chacune. Un double-clic, F2 ou « Renommer » renomme sur
place ; le nom d'une autre étiquette du même type propose de les réunir. La case d'un type dit s'il n'accepte qu'une
étiquette par sonore. Chaque changement s'enregistre aussitôt, et se dit sous la liste. Un type réservé à un plugin est
grisé, et son infobulle dit lequel. Sous la liste, une case fait du genre des fichiers une étiquette
(https://github.com/dascritch/machincast/issues/1100).
"""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import partial

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
	QCheckBox,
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
type Make = Callable[[VocabularyRepository], str]
"""Une action sur les étiquettes, qui rend ce qu'elle en dit."""
CHECKED = {True: Qt.CheckState.Checked, False: Qt.CheckState.Unchecked}


@dataclass(frozen=True)
class Line:
	"""Ce que montre une ligne : un type, ou l'une de ses étiquettes. Relue, elle reste égale à elle-même."""

	name: str
	kind: str
	use: KindUse = field(compare=False)
	tag: Tag | None = None
	count: int = field(default=0, compare=False)

	@property
	def deletable(self) -> bool:
		return (self.tag is not None) or (self.use.tags == ())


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
		self.delete_button.setToolTip(t("A type is deleted once its tags are"))
		self.genres = QCheckBox(t("Tag each file read with the genre written in it"), self)
		self.genres.setObjectName("file_genres")
		self.genres.setToolTip(
			t("When it is indexed, or fully audited. The file is never changed; a tag you remove does not come back.")
		)
		self.message = QLabel(self)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		row = QHBoxLayout()
		for button in (self.rename_button, self.delete_button):
			button.setAutoDefault(False)
			row.addWidget(button)
		row.addStretch()
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(explanation)
		arrangement.addWidget(self.tree)
		arrangement.addLayout(row)
		arrangement.addWidget(self.genres)
		arrangement.addWidget(self.message)
		self.tree.itemChanged.connect(self._changed)
		self.tree.currentItemChanged.connect(self._enable)
		self.rename_button.clicked.connect(lambda: self.tree.editItem(self.tree.currentItem(), NAME))
		self.delete_button.clicked.connect(self._delete)
		self.genres.clicked.connect(lambda on: self._tell(lambda repository: followed(repository, on=on)))
		self._tell(unchanged)

	# ─── La liste ──────────────────────────────────────────

	def _show(self, repository: VocabularyRepository) -> str:
		"""Relit tout : la ligne choisie le reste, et les types repliés aussi."""
		kept, folded = self._line(), self._folded()
		self.tree.blockSignals(True)
		self.tree.clear()
		for use in repository.vocabulary():
			kind = use.kind
			ticked = t("Ticked, a sound carries only one tag of this type: another one replaces it")
			item = self._item(self.tree.invisibleRootItem(), Line(kind.name, kind.name, use))
			item.setCheckState(SINGLE, CHECKED[kind.single])
			item.setToolTip(SINGLE, (reserved(kind)) or (ticked))
			for tag, count in use.tags:
				self._item(item, Line(tag.name, kind.name, use, tag, count)).setText(SOUNDS, str(count))
			item.setExpanded(kind.name not in folded)
		self.tree.blockSignals(False)
		self.genres.setChecked(repository.file_genres_kind() != "")
		self._choose(kept)
		return ""

	def _item(self, parent: QTreeWidgetItem, line: Line) -> QTreeWidgetItem:
		"""Celle d'un type réservé à un plugin est grisée, et dit lequel."""
		kind = line.use.kind
		item = QTreeWidgetItem(parent, [line.name])
		item.setData(NAME, LINE, line)
		item.setFlags(
			{True: item.flags() | Qt.ItemFlag.ItemIsEditable, False: Qt.ItemFlag.NoItemFlags}[kind.owner == ""]
		)
		for column in (NAME, SOUNDS, SINGLE):
			item.setToolTip(column, reserved(kind))
		item.setTextAlignment(SOUNDS, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
		return item

	def _items(self) -> list[QTreeWidgetItem]:
		return self.tree.findItems("", Qt.MatchFlag.MatchContains | Qt.MatchFlag.MatchRecursive)

	def _folded(self) -> set[str]:
		return {item.text(NAME) for item in self._items() if (item.childCount() > 0) and (not item.isExpanded())}

	def _line(self) -> Line | None:
		"""La ligne choisie ; None, aucune."""
		line: Line | None = self.tree.currentIndex().siblingAtColumn(NAME).data(LINE)
		return line

	def _choose(self, kept: Line | None) -> None:
		for item in self._items():
			if item.data(NAME, LINE) == kept:
				self.tree.setCurrentItem(item)
		self._enable()

	def _enable(self) -> None:
		line = self._line()
		self.rename_button.setEnabled(line is not None)
		self.delete_button.setEnabled((line is not None) and (line.deletable))

	# ─── Les changements ───────────────────────────────────

	def _tell(self, make: Make) -> None:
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
		line: Line = item.data(NAME, LINE)
		change = partial(self._rename, line, cleaned(item.text(NAME)))
		if column == SINGLE:
			single = item.checkState(SINGLE) == Qt.CheckState.Checked
			change = partial(self._tell, partial(settled, kind=line.use.kind, single=single))
		QTimer.singleShot(0, self, change)

	def _rename(self, line: Line, name: str) -> None:
		if name in {"", line.name}:
			self._tell(unchanged)
			return
		if line.tag is None:
			kind = line.use.kind
			self._tell(lambda repository: renamed_kind(repository, kind, name))
			return
		tag = line.tag
		others = {known.name.lower(): known for known, _count in line.use.tags if known != tag}
		into = others.get(name.lower())
		if into is None:
			self._tell(lambda repository: renamed(repository, tag, name))
			return
		self._merge(tag, into, line.count)

	def _merge(self, tag: Tag, into: Tag, count: int) -> None:
		question = t(
			"“{into}” already exists in “{kind}”. Merge “{tag}” into it? Its sounds ({count}) will get “{into}”."
		).format(into=into.name, kind=tag.kind, tag=tag.name, count=count)
		confirmed = dialogs.confirm_action(self, t("Merge the tags"), question, cancel=t("Keep both tags"))
		choices: dict[bool, Make] = {True: partial(merged, tag=tag, into=into), False: unchanged}
		self._tell(choices[confirmed])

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


def unchanged(_repository: VocabularyRepository) -> str:
	return ""


def deleted(repository: VocabularyRepository, tag: Tag) -> str:
	repository.delete(tag)
	return t("“{tag}” deleted").format(tag=described(tag))


def deleted_kind(repository: VocabularyRepository, kind: Kind) -> str:
	repository.delete_kind(kind.name)
	return t("“{name}” deleted").format(name=kind.name)


def renamed_kind(repository: VocabularyRepository, kind: Kind, name: str) -> str:
	said = t("“{old}” is now called “{new}”").format(old=kind.name, new=name)
	return saved(repository, kind.name, replace(kind, name=name), said)


def settled(repository: VocabularyRepository, kind: Kind, *, single: bool) -> str:
	said = {
		True: t("A sound now carries only one tag of the type “{kind}”."),
		False: t("A sound can now carry several tags of the type “{kind}”."),
	}
	return saved(repository, kind.name, replace(kind, single=single), said[single].format(kind=kind.name))


def saved(repository: VocabularyRepository, name: str, kind: Kind, said: str) -> str:
	found = repository.save_kind(name, kind)
	if isinstance(found, Err):
		return refused(found.error, kind.name)
	return said


def followed(repository: VocabularyRepository, *, on: bool) -> str:
	"""Le type réservé à un plugin ne reçoit rien (https://github.com/dascritch/machincast/issues/1098)."""
	repository.tag_file_genres(on=on)
	kind = repository.file_genres_kind()
	if kind == "":
		return t("The genre of the files does not become a tag.")
	return t("The genre of the files read from now on becomes a tag of the type “{kind}”.").format(kind=kind)


def refused(reason: KindRefusal, name: str) -> str:
	if isinstance(reason, NameTaken):
		return t("Another type is already called “{name}”.").format(name=name)
	return t("Still several tags of the type “{kind}” on some sounds ({count}): remove some first.").format(
		kind=name, count=reason.sounds
	)

"""Une étiquette pour plusieurs sonores à la fois (https://github.com/dascritch/machincast/issues/1097) : les entrées du
plugin au clic droit sur les sonores choisis, dans la liste des sonores, la fiche d'une banque ou une recherche, par le
point « interface.context_menu ».

« Ajouter une étiquette… » ouvre la saisie de la fiche d'un sonore ; « Retirer une étiquette » propose celles que
portent les sonores choisis. La barre d'état dit combien de sonores ont changé.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QMenu, QPushButton, QVBoxLayout, QWidget

from machincast.interface import dialogs
from machincast.plugins.repository import Opener, Unreachable
from machincast_tags.entry import TagEntry
from machincast_tags.pills import described
from machincast_tags.sound_tags_repository import SelectionTagsRepository
from machincast_tags.tag import Tag
from machincast_tags.texts import counted, t


def offer(open_tags: Opener[SelectionTagsRepository], data: Mapping[str, Any]) -> None:
	if data["category"] != "sound":
		return
	selection = Selection(open_tags, data["identifiers"], data["parent"], data["announce"])
	menu: QMenu = data["menu"]
	menu.addAction(t("Add a tag…")).triggered.connect(lambda: selection.ask())
	removal = QMenu(t("Remove a tag"), menu)
	menu.addMenu(removal)
	# La base n'est lue que si le sous-menu s'ouvre.
	removal.aboutToShow.connect(lambda: selection.list_carried(removal))


class TagDialog(QDialog):
	"""La saisie d'une étiquette pour ces sonores : l'étiquette choisie la ferme."""

	def __init__(self, count: int, repository: SelectionTagsRepository, parent: QWidget) -> None:
		super().__init__(parent)
		self.setObjectName("tag_dialog")
		self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
		self.setWindowTitle(t("Add a tag"))
		self.reach = QLabel(counted("To {count} sound", "To {count} sounds", count), self)
		self.entry = TagEntry(self)
		self.entry.read(repository)
		self.cancel = QPushButton(t("Add no tag"), self)
		self.cancel.setAutoDefault(False)
		self.cancel.clicked.connect(self.reject)
		self.entry.chosen.connect(self.accept)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self.reach)
		arrangement.addWidget(self.entry)
		arrangement.addStretch()
		arrangement.addWidget(self.cancel, 0, Qt.AlignmentFlag.AlignRight)
		self.setMinimumWidth(480)


@dataclass(frozen=True)
class Selection:
	"""Les sonores choisis, et ce qu'on leur fait."""

	open_tags: Opener[SelectionTagsRepository]
	sounds: Sequence[int]
	parent: QWidget
	announce: Callable[[str], None]

	def ask(self) -> None:
		def opened(tags: SelectionTagsRepository) -> str:
			dialog = TagDialog(len(self.sounds), tags, self.parent)
			dialog.entry.chosen.connect(self.add)
			dialog.open()
			return ""

		self._tell(opened)

	def add(self, tag: Tag) -> None:
		self._tell(lambda tags: added(tag, tags.add(self.sounds, tag), len(self.sounds)))

	def list_carried(self, menu: QMenu) -> None:
		def listed(tags: SelectionTagsRepository) -> str:
			for tag, count in tags.carried(self.sounds):
				text = f"{described(tag)} ({count})".replace("&", "&&")
				menu.addAction(text).triggered.connect(partial(self.remove, tag, count))
			return ""

		menu.clear()
		self._tell(listed)
		if menu.actions() == []:
			menu.addAction(t("no tag")).setEnabled(False)

	def remove(self, tag: Tag, count: int, _ticked: bool = False) -> None:  # noqa: FBT001, FBT002
		"""D'un seul sonore, sans question : sa fiche la rend aussi vite."""
		question = t("Remove “{tag}” from {count} sounds?").format(tag=described(tag), count=count)
		if (count == 1) or (dialogs.confirm_action(self.parent, t("Remove a tag"), question, cancel=t("Keep the tag"))):
			self._tell(lambda tags: removed(tag, tags.remove(self.sounds, tag)))

	def _tell(self, make: Callable[[SelectionTagsRepository], str]) -> None:
		"""Fait l'action, et la dit une fois validée ; un texte vide n'annonce rien."""
		try:
			with self.open_tags() as tags:
				said = make(tags)
		except Unreachable as error:
			said = t("Tags: {error}").format(error=error)
		if said != "":
			self.announce(said)


def added(tag: Tag, changed: int, total: int) -> str:
	"""Ce qu'en dit la barre d'état."""
	name = described(tag)
	if changed == 0:
		return t("“{tag}”: no sound changed, all had it already").format(tag=name)
	said = counted("“{tag}” added to {count} sound", "“{tag}” added to {count} sounds", changed, tag=name)
	if changed == total:
		return said
	return said + counted("; one had it already", "; {count} had it already", total - changed)


def removed(tag: Tag, changed: int) -> str:
	return counted(
		"“{tag}” removed from {count} sound", "“{tag}” removed from {count} sounds", changed, tag=described(tag)
	)

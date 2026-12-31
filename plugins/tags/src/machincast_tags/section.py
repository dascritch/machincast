"""Les étiquettes d'un sonore, dans sa fiche, dans Machin interface (https://github.com/dascritch/machincast/issues/1096),
par le point « interface.sound_card » (https://github.com/dascritch/machincast/issues/591).

L'encart « Étiquettes », dépliable comme les autres encarts de la fiche, se place sous l'encart « Métadonnées », pour un
fichier comme pour un stream ; la section elle-même reste cachée. Tout s'écrit avec la fiche, l'étiquette et le type
nouveaux compris : une fiche abandonnée ne laisse rien. La copie d'un sonore reprend ses étiquettes.
"""

from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QWidget

from machincast.interface import expandable
from machincast.interface.card import CardSection, Refusal
from machincast.interface.sound_card import COLLAPSED_PANELS, SoundCard
from machincast_tags.entry import TagEntry
from machincast_tags.pills import Pills, described
from machincast_tags.sound_tags_repository import SoundTagsRepository
from machincast_tags.tag import Tag, in_order
from machincast_tags.texts import t

GROUP = "tags_group"
"""Le nom de l'encart : la fiche retient s'il est replié, comme ses autres encarts."""


class TagSection(CardSection):
	def __init__(
		self, repository: SoundTagsRepository, parent: QWidget | None = None, card: SoundCard | None = None
	) -> None:
		super().__init__(parent)
		self.setObjectName("tags")
		self.repository = repository
		self.tags: list[Tag] = []
		self._known: tuple[int | None, list[Tag]] = (None, [])
		"""Le sonore lu, et ses étiquettes telles que la base les avait."""
		self.group = QGroupBox(t("Tags"), self)
		self.group.setObjectName(GROUP)
		self.pills = Pills(self.group)
		self.entry = TagEntry(self.group)
		arrangement = QVBoxLayout(self.group)
		arrangement.addWidget(self.pills)
		arrangement.addWidget(self.entry)
		if card is None:
			QVBoxLayout(self).addWidget(self.group)
		else:
			self.hide()
			column = card.ui.left_column
			column.insertWidget(column.indexOf(card.ui.metadata_group) + 1, self.group)
			expandable.make_expandable(self.group, COLLAPSED_PANELS, expanded=True)
		self.pills.removed.connect(self._remove)
		self.entry.chosen.connect(self._add)

	def read(self, identifier: int | None) -> None:
		self.entry.read(self.repository)
		self._show([])
		if identifier is not None:
			self._show(in_order(self.repository.tags_of(identifier)))
		self._known = (identifier, self.tags)

	def write(self, identifier: int) -> None:
		"""Un nom tapé, mais pas ajouté, serait perdu sans un mot : la fiche le dit. Des étiquettes que la fiche n'a pas
		changées ne se réécrivent pas : elles ont pu changer ailleurs, pour plusieurs sonores à la fois
		(https://github.com/dascritch/machincast/issues/1097)."""
		if self.entry.text() != "":
			raise Refusal(
				t("The tag “{name}” is not added: Enter adds it, or clear it.").format(name=self.entry.text()),
				self.entry.name,
			)
		if (identifier, self.tags) != self._known:
			self.repository.write(identifier, self.tags)

	def _show(self, tags: list[Tag]) -> None:
		self.tags = tags
		self.pills.show_tags(tags, self.entry.vocabulary)
		expandable.summarize(self.group, ", ".join(described(tag) for tag in tags))

	def _add(self, tag: Tag) -> None:
		if tag not in self.tags:
			self._show(self.entry.vocabulary.beside(self.tags, tag))
			self.changed.emit()

	def _remove(self, tag: Tag) -> None:
		self._show([known for known in self.tags if known != tag])
		self.entry.name.setFocus()
		self.changed.emit()

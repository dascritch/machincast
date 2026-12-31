"""Le champ des étiquettes de l'onglet Recherche (https://github.com/dascritch/machincast/issues/1099), par le point
« interface.search_fields » : une étiquette, ou les sonores qui n'en ont aucune.

La liste se relit quand l'onglet revient au premier plan. L'étiquette choisie le reste, même renommée ; supprimée, le champ
revient à toutes les étiquettes.
"""

import logging
from dataclasses import replace

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QWidget

from machincast.interface.search import SearchField
from machincast.interface.search_repository import Criteria, Tagging
from machincast.plugins.repository import Opener, Unreachable
from machincast_tags.pills import described
from machincast_tags.sound_tags_repository import KnownTags
from machincast_tags.tag import in_order
from machincast_tags.texts import t

log = logging.getLogger(__name__)
VISIBLE = 20
"""Les étiquettes montrées sans défiler."""
UNTAGGED = 0
"""« Sans étiquette », à la place d'un identifiant, qui commence à 1 ; « Toutes les étiquettes » n'a rien."""


class TagSearchField(SearchField):
	def __init__(self, open_tags: Opener[KnownTags], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.open_tags = open_tags
		self.choice = QComboBox(self)
		self.choice.setObjectName("searched_tag")
		self.choice.setAccessibleName(t("Tag"))
		self.choice.setMaxVisibleItems(VISIBLE)
		arrangement = QHBoxLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.choice)
		self.reread()
		self.choice.currentIndexChanged.connect(self.changed)

	def tagging(self) -> Tagging | None:
		found: int | None = self.choice.currentData()
		return {None: None, UNTAGGED: Tagging(None)}.get(found, Tagging(found))

	def complete(self, criteria: Criteria) -> Criteria:
		return replace(criteria, tagging=self.tagging())

	def said(self) -> str:
		if self.tagging() is None:
			return ""
		return self.choice.currentText()

	def reread(self) -> None:
		"""Une base injoignable laisse la liste telle qu'elle était : la recherche elle-même le dit."""
		try:
			with self.open_tags() as repository:
				tags = in_order(repository.tags())
		except Unreachable as error:
			log.warning(t("Tags: {error}").format(error=error))
			return
		kept = self.choice.currentData()
		self.choice.blockSignals(True)
		self.choice.clear()
		self.choice.addItem(t("All the sounds, tagged or not"), None)
		self.choice.addItem(t("Without any tag"), UNTAGGED)
		for tag in tags:
			self.choice.addItem(described(tag), tag.identifier)
		self.choice.setCurrentIndex(max(0, self.choice.findData(kept)))
		self.choice.blockSignals(False)

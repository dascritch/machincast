"""Le critère des étiquettes, dans l'entonnoir de tout tableau qui montre des sonores
(https://github.com/dascritch/machincast/issues/1099, https://github.com/dascritch/machincast/issues/827), par le point
« interface.sound_criteria » : ceux qui portent une étiquette, ou qui n'en ont aucune, à montrer seuls ou à cacher.
"""

import logging
from functools import partial

from PySide6.QtWidgets import QComboBox

from machincast.interface.filters import Operator
from machincast.interface.sound_criteria import Criterion, Field
from machincast.plugins.repository import Opener, Unreachable
from machincast_tags.pills import described
from machincast_tags.sound_tags_repository import KnownTags
from machincast_tags.tag import Tag, in_order
from machincast_tags.texts import t

log = logging.getLogger(__name__)
VISIBLE = 20
"""Les étiquettes montrées sans défiler."""


def criterion(open_tags: Opener[KnownTags]) -> Criterion:
	return Criterion(
		"tag", t("Tag…"), t("Filter by tag"), t("the sounds"), {"": Operator.CARRIES}, partial(_choice, open_tags)
	)


def _known(open_tags: Opener[KnownTags]) -> list[Tag]:
	"""Aucune, si la base ne répond pas : le journal le dit."""
	try:
		with open_tags() as repository:
			return in_order(repository.tags())
	except Unreachable as error:
		log.warning(t("Tags: {error}").format(error=error))
		return []


def _choice(open_tags: Opener[KnownTags]) -> Field:
	"""« Sans étiquette », puis chacune ; la première d'entre elles est proposée."""
	choice = QComboBox()
	choice.setMaxVisibleItems(VISIBLE)
	choice.addItem(t("Without any tag"), "")
	for tag in _known(open_tags):
		choice.addItem(described(tag), str(tag.identifier))
	choice.setCurrentIndex(min(1, choice.count() - 1))
	return choice, lambda: (choice.currentData(), choice.currentText())

"""Encarts dépliables (https://github.com/dascritch/machincast/issues/190).

Un encart (QGroupBox) devient dépliable : son contenu passe dans un conteneur intérieur, qu'un clic sur le titre, ou
Espace et Entrée quand l'encart a le focus, montre ou cache. Le titre commence par « ▾ » déplié, « ▸ » replié. Ce
que la fiche cache ou montre dans l'encart, selon le sonore, n'est pas touché : seul le conteneur l'est. Une fonction
retenir, facultative, apprend chaque dépliage ou repliage fait à la main, pour que d'autres fiches s'en souviennent
(https://github.com/dascritch/machincast/issues/223) ; retain_in en donne une qui les garde dans les réglages des
vues du compte (machincast.interface.columns), et retenus les y relit. summarize donne à un encart ce que son titre dit de
lui quand il est replié (https://github.com/dascritch/machincast/issues/728).

Déplié comme replié, il a l'aspect des autres blocs titrés, un titre puis un trait (machincast.interface.sections).
"""

from typing import Protocol, cast

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QWidget

from machincast.i18n import _
from machincast.interface import columns, sections

EXPANDED, COLLAPSED = "▾", "▸"
CONTENT = "expandable_content"
"""Nom du conteneur intérieur d'un encart dépliable."""
TITLE = "titre_depliable"
"""Propriété de l'encart qui garde son titre, sans flèche."""
SUMMARY = "resume_depliable"
"""Propriété de l'encart qui garde ce qu'il dit, replié, à la suite de son titre."""
KEYS = (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter)
"""Les touches qui déplient ou replient l'encart qui a le focus."""
FREE_HEIGHT = 16777215
"""La hauteur maximale d'un widget de Qt (QWIDGETSIZE_MAX) : celle d'un encart déplié."""


class Retain(Protocol):
	"""Retient l'encart déplié ou replié."""

	def __call__(self, group: QGroupBox, *, expanded: bool) -> None: ...


"""Ce qui retient un encart déplié (True) ou replié (False) à la main."""


def retained(key: str) -> set[str]:
	"""Les noms des encarts gardés sous cette clé des réglages des vues du compte."""
	value = columns.settings().value(key)
	if isinstance(value, str):
		return {value}
	if isinstance(value, list):
		retained = set()
		for name in value:
			retained.add(str(name))
		return retained
	return set()


def retain_in(key: str, *, expanded_list: bool = True) -> Retain:
	"""Garde sous cette clé les noms des encarts dépliés, ou, deplies faux, ceux des encarts repliés."""

	def retain(group: QGroupBox, *, expanded: bool) -> None:
		names = retained(key)
		if expanded is expanded_list:
			names.add(group.objectName())
		else:
			names.discard(group.objectName())
		columns.settings().setValue(key, sorted(names))

	return retain


def make_expandable(group: QGroupBox, *, expanded: bool = False, retain: Retain | None = None) -> None:
	content = QWidget(group)
	content.setObjectName(CONTENT)
	arrangement = group.layout()
	if arrangement is not None:
		# La disposition de l'encart, et ses champs, passent dans le conteneur.
		content.setLayout(arrangement)
	external = QVBoxLayout(group)
	external.setContentsMargins(0, 0, 0, 0)
	external.addWidget(content)
	group.setProperty(TITLE, group.title())
	group.setFocusPolicy(Qt.FocusPolicy.TabFocus)
	group.setToolTip(_("Click on the title to expand or collapse"))
	group.installEventFilter(_Title(group, retain))
	sections.make_section(group)
	display(group, expanded=expanded)


def _content(group: QGroupBox) -> QWidget:
	content = group.findChild(QWidget, CONTENT)
	assert content is not None, "encart non dépliable"
	return content


def is_collapsed(group: QGroupBox) -> bool:
	"""Un encart qui n'est pas dépliable n'est jamais replié."""
	content = group.findChild(QWidget, CONTENT)
	return (content is not None) and (content.isHidden())


def display(group: QGroupBox, *, expanded: bool) -> None:
	"""Replié, il ne reste de l'encart que son titre."""
	_content(group).setVisible(expanded)
	height = FREE_HEIGHT
	if not expanded:
		height = sections.title_height(group)
	group.setMaximumHeight(height)
	group.setTitle(_heading(group, expanded=expanded))


def _heading(group: QGroupBox, *, expanded: bool) -> str:
	"""Le titre et sa flèche, puis, replié, le résumé de l'encart s'il en a un."""
	title, summary = group.property(TITLE), group.property(SUMMARY)
	if expanded:
		return f"{EXPANDED} {title}"
	if summary:
		title = _("{title}: {summary}").format(title=title, summary=summary)
	return f"{COLLAPSED} {title}"


def summarize(group: QGroupBox, summary: str) -> None:
	"""Ce que l'encart, replié, dit à la suite de son titre ; vide, il n'a que son titre."""
	group.setProperty(SUMMARY, summary)
	display(group, expanded=not is_collapsed(group))


def switch(group: QGroupBox) -> None:
	display(group, expanded=is_collapsed(group))


class _Title(QObject):
	"""Le clic sur le titre de l'encart, ou Espace et Entrée, le déplie ou le replie."""

	def __init__(self, group: QGroupBox, retain: Retain | None) -> None:
		super().__init__(group)
		self.group = group
		self.retain = retain

	def _switch(self) -> None:
		switch(self.group)
		if self.retain is not None:
			self.retain(self.group, expanded=not is_collapsed(self.group))

	def _asked(self, event: QEvent) -> bool:
		"""Un clic gauche sur le titre, ou Espace et Entrée."""
		if event.type() == QEvent.Type.MouseButtonPress:
			click = cast(QMouseEvent, event)
			on_title = click.position().y() <= sections.title_height(self.group)
			return (click.button() == Qt.MouseButton.LeftButton) and (on_title)
		return (event.type() == QEvent.Type.KeyPress) and (cast(QKeyEvent, event).key() in KEYS)

	def eventFilter(self, _object: QObject, event: QEvent) -> bool:
		asked = self._asked(event)
		if asked:
			self._switch()
		return asked

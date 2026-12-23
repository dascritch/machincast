"""Encarts dépliables (https://github.com/dascritch/machincast/issues/190).

Un encart (QGroupBox) devient dépliable : son contenu passe dans un conteneur intérieur, qu'un clic sur le titre, ou
Espace et Entrée quand l'encart a le focus, montre ou cache. Une flèche, devant le titre, dit s'il est déplié. Ce
que la fiche cache ou montre dans l'encart, selon le sonore, n'est pas touché : seul le conteneur l'est. Un encart déplié
ou replié à la main le reste pour le compte, sur les fiches ouvertes ensuite
(https://github.com/dascritch/machincast/issues/223), dans les réglages des vues (machincast.interface.columns). summarize
donne à un encart ce que son titre dit de lui quand il est replié (https://github.com/dascritch/machincast/issues/728).

Déplié comme replié, il a l'aspect des autres blocs titrés, un titre puis un trait (machincast.interface.sections).
"""

from typing import cast

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QWidget

from machincast.i18n import _
from machincast.interface import columns, sections

CONTENT = "expandable_content"
"""Nom du conteneur intérieur d'un encart dépliable."""
KEYS = (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter)
"""Les touches qui déplient ou replient l'encart qui a le focus."""
FREE_HEIGHT = 16777215
"""La hauteur maximale d'un widget de Qt (QWIDGETSIZE_MAX) : celle d'un encart déplié."""


def make_expandable(group: QGroupBox, key: str, *, expanded: bool = False) -> None:
	"""expanded : l'état de l'encart tant que personne n'y touche. La clé des réglages des vues du compte garde les noms de
	ceux qu'on a mis à la main dans l'autre."""
	content = QWidget(group)
	content.setObjectName(CONTENT)
	arrangement = group.layout()
	if arrangement is not None:
		# La disposition de l'encart, et ses champs, passent dans le conteneur.
		content.setLayout(arrangement)
	external = QVBoxLayout(group)
	external.setContentsMargins(0, 0, 0, 0)
	external.addWidget(content)
	group.setFocusPolicy(Qt.FocusPolicy.TabFocus)
	group.setToolTip(_("Click on the title to expand or collapse"))
	group.installEventFilter(_Title(group, key, usual=expanded))
	sections.make_section(group)
	display(group, expanded=expanded is (group.objectName() not in _changed(key)))


def _changed(key: str) -> set[str]:
	"""Les noms gardés sous cette clé : QSettings rend un seul nom sans liste, et rien pour une clé absente."""
	value = columns.settings().value(key)
	if isinstance(value, str):
		return {value}
	return set(cast(list[str], (value) or ([])))


def is_collapsed(group: QGroupBox) -> bool:
	"""Un encart qui n'est pas dépliable n'est jamais replié."""
	return group.property(sections.EXPANDED) is False


def display(group: QGroupBox, *, expanded: bool) -> None:
	"""Replié, il ne reste de l'encart que son titre."""
	content = group.findChild(QWidget, CONTENT)
	assert content is not None, "encart non dépliable"
	content.setVisible(expanded)
	height = FREE_HEIGHT
	if not expanded:
		height = sections.title_height(group)
	group.setMaximumHeight(height)
	group.setProperty(sections.EXPANDED, expanded)
	group.update()


def summarize(group: QGroupBox, summary: str) -> None:
	"""Ce que l'encart, replié, dit à la suite de son titre ; vide, il n'a que son titre."""
	group.setProperty(sections.SUMMARY, summary)
	group.update()


class _Title(QObject):
	"""Le clic sur le titre de l'encart, ou Espace et Entrée, le déplie ou le replie."""

	def __init__(self, group: QGroupBox, key: str, *, usual: bool) -> None:
		super().__init__(group)
		self.group = group
		self.key = key
		self.usual = usual

	def _switch(self) -> None:
		expanded = is_collapsed(self.group)
		display(self.group, expanded=expanded)
		names = _changed(self.key) - {self.group.objectName()}
		if expanded is not self.usual:
			names.add(self.group.objectName())
		columns.settings().setValue(self.key, sorted(names))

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

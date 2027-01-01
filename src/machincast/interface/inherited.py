"""Ce qu'un écran trouve en remontant ses parents, sans que chaque fenêtre ait à le passer : ce que la fenêtre principale
offre à tous les tableaux (https://github.com/dascritch/machincast/issues/391,
https://github.com/dascritch/machincast/issues/827)."""

from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import QWidget


def inherited[T: QObject](widget: QWidget, kind: type[T]) -> T | None:
	"""Le premier objet de ce genre, du plus proche parent au plus lointain ; None hors de la fenêtre principale."""
	above: QWidget | None = widget
	while above is not None:
		found = above.findChild(kind, options=Qt.FindChildOption.FindDirectChildrenOnly)
		if isinstance(found, kind):
			return found
		above = above.parentWidget()
	return None

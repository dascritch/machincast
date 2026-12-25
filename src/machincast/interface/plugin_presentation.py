"""Ce qui présente un plugin, une fois déplié : ses illustrations et le lien vers sa documentation
(https://github.com/dascritch/machincast/issues/940).

L'onglet « Plugins » des paramètres du service et l'écran « Autres plugins » de Machin prepare le montrent tous deux,
par machincast.interface.plugins_page.PluginEntry. Un plugin l'apporte dans son répertoire :

- illustrations/ : son icône, icon.svg, puis des captures d'écran, screen-<sujet>.png, dans l'ordre de leurs noms, et
  screen-<sujet>.en.png, qui la remplace en anglais ; une image plus haute que HEIGHT se réduit, une moins haute garde
  sa taille ;
- doc/ : son guide d'utilisation, <guide>.md en français et <guide>.en.md en anglais.
"""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QScrollArea, QVBoxLayout, QWidget

from machincast.i18n import _, documented
from machincast.interface import version

HEIGHT = 100
"""La hauteur d'une illustration à l'écran, au plus, en pixels : celle de l'icône et des captures d'écran."""
WIDEST = 100 * HEIGHT
"""Aucune limite à sa largeur : la galerie défile."""
ENGLISH = ".en"


def in_language(directory: Path, pattern: str) -> list[Path]:
	"""Ces fichiers du répertoire, dans l'ordre de leurs noms ; en anglais, <nom>.en.png à la place de <nom>.png."""
	files: dict[str, Path] = {}
	# <nom>.en.png vient avant <nom>.png : le premier fichier d'un nom est le bon.
	for path in sorted(directory.glob(pattern)):
		if (documented() == "en") or (not path.stem.endswith(ENGLISH)):
			files.setdefault(path.stem.removesuffix(ENGLISH), path)
	return list(files.values())


def address(path: Path) -> str:
	"""L'adresse de ce guide : sur GitHub, à la version installée, pour un plugin livré avec MachinCast ; celle du
	fichier pour un autre."""
	if path.is_relative_to(version.DROP):
		return version.page(path.relative_to(version.DROP).as_posix())
	return path.as_uri()


class PluginPresentation(QWidget):
	"""Sous la description d'un plugin, le lien vers son guide, puis la galerie de ses illustrations, côte à côte."""

	def __init__(self, directory: Path | None, name: str, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.name = name
		self.link = QLabel(f'<a href="#">{_("Documentation of the plugin")}</a>', self)
		self.link.setObjectName("documentation")
		self.link.setTextInteractionFlags(
			Qt.TextInteractionFlag.LinksAccessibleByMouse | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
		)
		self.gallery = QScrollArea(self)
		self.gallery.setObjectName("gallery")
		self.gallery.setFrameShape(QFrame.Shape.NoFrame)
		self.gallery.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
		self.illustrations: list[QLabel] = []
		column = QVBoxLayout(self)
		column.setContentsMargins(0, 0, 0, 0)
		column.addWidget(self.link)
		column.addWidget(self.gallery)
		# Un plugin qui n'est plus dans le répertoire des plugins n'a rien à montrer.
		self.setHidden(directory is None)
		if directory is not None:
			self._document(in_language(directory / "doc", "*.md"))
			self._illustrate(in_language(directory / "illustrations", "*"))

	def _document(self, guides: list[Path]) -> None:
		self.link.setHidden(guides == [])
		# L'adresse ne se cherche qu'au clic : elle demande à git la version installée.
		self.link.linkActivated.connect(lambda _href: QDesktopServices.openUrl(QUrl(address(guides[0]))))

	def _illustrate(self, files: list[Path]) -> None:
		"""Ces images, réduites à HEIGHT de haut au plus, nettes sur l'écran ; sans celles qui ne se lisent pas."""
		inside = QWidget(self.gallery)
		row = QHBoxLayout(inside)
		row.setContentsMargins(0, 0, 0, 0)
		row.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
		for path in files:
			pixmap = QIcon(str(path)).pixmap(QSize(WIDEST, HEIGHT), self.devicePixelRatioF())
			if not pixmap.isNull():
				image = QLabel(inside)
				image.setPixmap(pixmap)
				image.setAccessibleName(_("Illustration of the plugin “{name}”").format(name=self.name))
				row.addWidget(image, 0, Qt.AlignmentFlag.AlignTop)
				self.illustrations.append(image)
		self.gallery.setWidget(inside)
		# Sur le fond de la page, comme le texte au-dessus.
		inside.setAutoFillBackground(False)
		self.gallery.viewport().setAutoFillBackground(False)
		self.gallery.setFixedHeight(row.sizeHint().height() + self.gallery.horizontalScrollBar().sizeHint().height())
		self.gallery.setHidden(self.illustrations == [])

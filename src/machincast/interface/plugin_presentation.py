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
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap, QResizeEvent, QWheelEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QScrollArea, QVBoxLayout, QWidget

from machincast.configuration import ICON_EXTENSIONS
from machincast.i18n import _, documented
from machincast.interface import version

HEIGHT = 100
"""La hauteur d'une illustration à l'écran, au plus, en pixels : celle de l'icône et des captures d'écran."""
WIDEST = 100 * HEIGHT
"""Aucune limite à sa largeur : la galerie défile."""
ENGLISH = ".en"


def illustrations(directory: Path) -> list[Path]:
	"""Les images du répertoire illustrations/ de ce plugin, dans l'ordre de leurs noms ; en anglais, <nom>.en.png à la
	place de <nom>.png."""
	files: dict[str, Path] = {}
	# Dans cet ordre, <nom>.en.png vient avant <nom>.png : la première image d'un nom est la bonne.
	for path in sorted((directory / "illustrations").glob("*"), key=lambda path: path.name.lower()):
		shown = (not path.stem.endswith(ENGLISH)) or (documented() == "en")
		if (shown) and (path.suffix.lower() in ICON_EXTENSIONS):
			files.setdefault(path.stem.removesuffix(ENGLISH), path)
	return list(files.values())


def pixmaps(files: list[Path], ratio: float) -> list[QPixmap]:
	"""Ces images, réduites à HEIGHT de haut au plus, nettes sur un écran de ce ratio de pixels ; sans celles qui ne se
	lisent pas."""
	drawn = []
	for path in files:
		pixmap = QIcon(str(path)).pixmap(QSize(WIDEST, HEIGHT), ratio)
		if not pixmap.isNull():
			drawn.append(pixmap)
	return drawn


def guide(directory: Path) -> Path | None:
	"""Le guide de ce plugin dans la langue de la session ; None s'il n'en a pas."""
	english = documented() == "en"
	for path in sorted((directory / "doc").glob("*.md")):
		if path.name.endswith(".en.md") == english:
			return path
	return None


def address(path: Path) -> str:
	"""L'adresse de ce guide : sur GitHub, à la version installée, pour un plugin livré avec MachinCast ; celle du
	fichier pour un autre."""
	if path.is_relative_to(version.DROP):
		return version.page(path.relative_to(version.DROP).as_posix())
	return path.as_uri()


class Gallery(QScrollArea):
	"""Les illustrations d'un plugin, côte à côte ; plus large que la place qu'elle a, elle défile d'un bord à l'autre."""

	def __init__(self, images: list[QLabel], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("gallery")
		self.setFrameShape(QFrame.Shape.NoFrame)
		self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
		self.inside = QWidget(self)
		row = QHBoxLayout(self.inside)
		row.setContentsMargins(0, 0, 0, 0)
		row.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
		for image in images:
			row.addWidget(image, 0, Qt.AlignmentFlag.AlignTop)
		self.setWidget(self.inside)
		# Sur le fond de la page, comme le texte au-dessus.
		self.inside.setAutoFillBackground(False)
		self.viewport().setAutoFillBackground(False)
		self._fit()

	def _fit(self) -> None:
		"""Sa hauteur est celle de ses images, et de sa barre de défilement quand elle en a une."""
		images = self.inside.sizeHint()
		height = images.height()
		if images.width() > self.width():
			height += self.horizontalScrollBar().sizeHint().height()
		self.setFixedHeight(height)

	def resizeEvent(self, event: QResizeEvent) -> None:
		self._fit()
		super().resizeEvent(event)

	def wheelEvent(self, event: QWheelEvent) -> None:
		"""La molette fait défiler la page, pas la galerie, sauf d'un bord à l'autre : pavé tactile, molette avec Alt."""
		if event.angleDelta().x() == 0:
			event.ignore()
			return
		super().wheelEvent(event)


class PluginPresentation(QWidget):
	"""Les textes d'un plugin, déjà faits, le lien vers son guide, puis, dessous, la galerie de ses illustrations."""

	def __init__(self, directory: Path | None, name: str, texts: list[QLabel], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.illustrations: list[QLabel] = []
		self.gallery: Gallery | None = None
		self.link: QLabel | None = None
		self.column = QVBoxLayout(self)
		self.column.setContentsMargins(0, 0, 0, 0)
		for text in texts:
			self.column.addWidget(text)
		if directory is not None:
			self._document(directory)
			self._illustrate(directory, name)

	def _illustrate(self, directory: Path, name: str) -> None:
		for pixmap in pixmaps(illustrations(directory), self.devicePixelRatioF()):
			image = QLabel(self)
			image.setPixmap(pixmap)
			image.setAccessibleName(_("Illustration of the plugin “{name}”").format(name=name))
			self.illustrations.append(image)
		if self.illustrations != []:
			self.gallery = Gallery(self.illustrations, self)
			self.column.addWidget(self.gallery)

	def _document(self, directory: Path) -> None:
		"""Le lien vers le guide ; rien pour un plugin sans guide."""
		path = guide(directory)
		if path is None:
			return
		self.link = QLabel(f'<a href="#">{_("Documentation of the plugin")}</a>', self)
		self.link.setObjectName("documentation")
		self.link.setTextInteractionFlags(
			Qt.TextInteractionFlag.LinksAccessibleByMouse | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
		)
		# L'adresse ne se cherche qu'au clic : elle demande à git la version installée.
		self.link.linkActivated.connect(lambda _href: QDesktopServices.openUrl(QUrl(address(path))))
		self.column.addWidget(self.link)

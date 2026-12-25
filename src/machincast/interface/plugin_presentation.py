"""Ce qui présente un plugin, une fois déplié : ses illustrations et le lien vers sa documentation
(https://github.com/dascritch/machincast/issues/940).

L'onglet « Plugins » des paramètres du service et l'écran « Autres plugins » de Machin prepare le montrent tous deux,
par machincast.interface.plugins_page.PluginEntry. Un plugin l'apporte dans son répertoire :

- illustrations/ : une icône, ou une ou plusieurs captures d'écran, dans l'ordre de leurs noms ; une image plus grande
  que SIDE se réduit, une plus petite garde sa taille ;
- doc/ : son guide d'utilisation, <guide>.md en français et <guide>.en.md en anglais.
"""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from machincast.configuration import ICON_EXTENSIONS
from machincast.i18n import _, documented
from machincast.interface import version

SIDE = 100
"""Le plus grand côté d'une illustration à l'écran, en pixels."""


def illustrations(directory: Path) -> list[Path]:
	"""Les images du répertoire illustrations/ de ce plugin, dans l'ordre de leurs noms."""
	files = []
	for path in sorted((directory / "illustrations").glob("*")):
		if path.suffix.lower() in ICON_EXTENSIONS:
			files.append(path)
	return files


def pixmaps(files: list[Path], ratio: float) -> list[QPixmap]:
	"""Ces images, réduites à SIDE au plus, nettes sur un écran de ce ratio de pixels ; sans celles qui ne se lisent
	pas."""
	drawn = []
	for path in files:
		pixmap = QIcon(str(path)).pixmap(QSize(SIDE, SIDE), ratio)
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


class PluginPresentation(QWidget):
	"""Les illustrations d'un plugin, puis, à leur droite, ses textes, déjà faits, et le lien vers son guide."""

	def __init__(self, directory: Path | None, name: str, texts: list[QLabel], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		row = QHBoxLayout(self)
		row.setContentsMargins(0, 0, 0, 0)
		row.setSpacing(2 * row.spacing())
		self.illustrations: list[QLabel] = []
		self.link: QLabel | None = None
		if directory is not None:
			self._illustrate(directory, name)
			self._document(directory)
		for image in self.illustrations:
			row.addWidget(image, 0, Qt.AlignmentFlag.AlignTop)
		column = QVBoxLayout()
		for text in texts:
			column.addWidget(text)
		if self.link is not None:
			column.addWidget(self.link)
		column.addStretch(1)
		row.addLayout(column, 1)

	def _illustrate(self, directory: Path, name: str) -> None:
		for pixmap in pixmaps(illustrations(directory), self.devicePixelRatioF()):
			image = QLabel(self)
			image.setPixmap(pixmap)
			image.setAccessibleName(_("Illustration of the plugin “{name}”").format(name=name))
			self.illustrations.append(image)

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

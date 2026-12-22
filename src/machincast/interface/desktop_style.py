"""Le style du bureau KDE (https://github.com/dascritch/machincast/issues/728).

KDE dessine ses applications par deux greffons de Qt : son style (Breeze, ou celui choisi dans la configuration du
système), et son thème, plasma-integration, qui donne les icônes, les espacements et le sélecteur de fichiers. Le Qt de
PySide6, installé par pip, n'a ni l'un ni l'autre, et ne regarde pas dans le système : il se rabat sur Fusion, dont les
menus et les tableaux ne réagissent pas au survol comme ceux de KDE.

install lui montre les greffons du système, avant la création de l'application. Ils viennent après les siens : il ne
leur prend que ce qui lui manque.

Ces greffons se lient à l'ABI interne de Qt, qui change à chaque version, correctif compris : ceux d'une autre version ne
se chargent pas, ou empêchent l'application de s'ouvrir. Ils ne servent donc qu'à la version exacte du Qt de PySide6, que
pyproject.toml fixe à celle de Kubuntu ; sinon, l'interface garde Fusion, et le journal le dit. Les autres bureaux gardent
toujours Fusion.
"""

import logging
import os
import platform
from pathlib import Path

from PySide6.QtCore import QCoreApplication, qVersion

from machincast.i18n import _

log = logging.getLogger(__name__)
LIBRARIES = Path(f"/usr/lib/{platform.machine()}-linux-gnu")
"""Les bibliothèques du système, dans Ubuntu et Debian."""
CORE = "libQt6Core.so."
PLUGINS = Path("qt6") / "plugins"


def system_version(libraries: Path) -> str | None:
	"""La version du Qt du système, d'après le nom du fichier que désigne sa bibliothèque ; None sans lui."""
	core = libraries / f"{CORE}6"
	if not core.exists():
		return None
	return core.resolve().name.removeprefix(CORE)


def plugins(desktop: str, libraries: Path, version: str) -> Path | None:
	"""Les greffons du système, pour ce bureau (XDG_CURRENT_DESKTOP) et cette version de Qt ; None s'ils ne servent pas."""
	if "KDE" not in desktop.split(":"):
		return None
	found = system_version(libraries)
	if found == version:
		return libraries / PLUGINS
	if found is not None:
		log.info(
			_("KDE style not loaded: Qt {version} here, {system} in the system").format(version=version, system=found)
		)
	return None


def install() -> None:
	"""À appeler avant la création de l'application, qui charge alors son style et son thème."""
	found = plugins(os.environ.get("XDG_CURRENT_DESKTOP", ""), LIBRARIES, qVersion())
	if found is not None:
		QCoreApplication.setLibraryPaths([*QCoreApplication.libraryPaths(), str(found)])

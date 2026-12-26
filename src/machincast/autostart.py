"""Démarrer l'interface à la connexion du compte (https://github.com/dascritch/machincast/issues/1104).

Le bureau lance, à l'ouverture d'une session, les raccourcis de $XDG_CONFIG_HOME/autostart, ~/.config/autostart par défaut
(Desktop Application Autostart Specification). Celui de MachinCast est son raccourci (machincast.shortcut), avec une clé de
plus, Hidden : vraie, le bureau l'ignore. Une case des préférences de l'interface l'écrit.

Le service de diffusion installé, install.sh le crée s'il n'existe pas (python -m machincast.installation autostart) :
l'interface démarre par défaut sur le poste d'antenne, et une case décochée, qui garde le fichier, le reste.
"""

import os
from pathlib import Path

from machincast import created_files, shortcut

HIDDEN = "Hidden=true"
"""La ligne d'un raccourci que le bureau ignore."""


def path() -> Path:
	"""Le raccourci que le bureau lance à la connexion de ce compte."""
	configuration = (os.environ.get("XDG_CONFIG_HOME")) or (Path.home() / ".config")
	return Path(configuration) / "autostart" / shortcut.NAME


def enabled() -> bool:
	return (path().is_file()) and (HIDDEN not in path().read_text(encoding="utf-8").splitlines())


def write(icon: Path | None, *, start: bool) -> None:
	"""Le raccourci, lancé ou ignoré ; lève OSError s'il ne peut pas être écrit, ou si MachinCast ne l'a pas créé."""
	path().parent.mkdir(parents=True, exist_ok=True)
	created_files.write_text(path(), f"{shortcut.write(icon=icon)}Hidden={str(not start).lower()}\n")


def by_default(icon: Path | None) -> None:
	"""L'interface démarre à la connexion, tant que personne n'en a décidé autrement."""
	if not path().exists():
		write(icon, start=True)

"""Les images des métadonnées, copiées dans le répertoire des documents (https://github.com/dascritch/machincast/issues/649).

Une image choisie, pour une émission ou pour la radio, est copiée dans le répertoire réglé dans la fenêtre du plugin,
sous le nom du champ et de l'émission (« logo-12.png ») ou de la radio (« logo-radio.png ») : l'original n'est jamais
touché, et la copie est inscrite dans la liste des fichiers que MachinCast crée (machincast.created_files). Une copie
remplacée par une image d'une autre extension est effacée, seulement si MachinCast l'a créée.
"""

import shutil
from pathlib import Path

from machincast import created_files, protection

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
RADIO = "radio"
"""Le nom de la copie d'une image de la radio, à la place de l'identifiant d'une émission."""


def copy_name(field: str, owner: int | str, source: Path) -> str:
	return f"{field}-{owner}{source.suffix.lower()}"


def copy_image(source: Path, directory: Path, name: str) -> Path:
	"""Copie l'image dans le répertoire, sous ce nom, et rend le chemin de la copie ; une copie déjà là, de MachinCast,
	est remplacée. Lève OSError, ou NotCreatedByMachinCast pour un fichier du même nom que MachinCast n'a pas créé."""
	copy = directory / name
	if source.resolve() == copy.resolve():
		return copy
	protection.check_writing(copy)
	created_files.check(copy)
	directory.mkdir(parents=True, exist_ok=True)
	shutil.copyfile(source, copy)
	created_files.record([copy])
	return copy


def drop_previous(previous: str, kept: Path, directory: Path) -> None:
	"""Efface l'ancienne copie d'une image, quand elle n'est plus la valeur, qu'elle est dans le répertoire et que
	MachinCast l'a créée ; jamais un autre fichier."""
	if previous == "":
		return
	old = Path(previous)
	if (old == kept) or (old.parent != directory) or (not old.exists()) or (not created_files.listed(old)):
		return
	created_files.delete(old)

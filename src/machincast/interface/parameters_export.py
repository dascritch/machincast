"""« Exporter le fichier de paramètres… », du menu « Maintenance » (https://github.com/dascritch/machincast/issues/853).

Une copie horodatée du machincast.toml de l'interface, dans le répertoire des sauvegardes de sa configuration, à côté de
celles de la base : la sauvegarde des réglages d'un poste, pour une reprise d'activité. C'est la copie du bouton
« Copier machincast.toml… » des paramètres du service (machincast.interface.preferences.copy_configuration), sans
sélecteur de répertoire.
"""

from pathlib import Path

from machincast.configuration import default_file
from machincast.i18n import _
from machincast.interface.preferences import copy_configuration

TITLE = _("Export the parameters file…")
"""L'entrée du menu « Maintenance »."""
EXPORTED = _("Parameters file exported into {copy}.")
FAILED = _("Parameters file export impossible: {error}")


def run(configuration: Path | None, directory: Path) -> str:
	"""Copie le fichier de paramètres dans le répertoire des sauvegardes, créé au besoin ; ce que la barre d'état en dit,
	réussi ou non."""
	source = default_file()
	if configuration is not None:
		source = configuration
	try:
		directory.mkdir(parents=True, exist_ok=True)
		return EXPORTED.format(copy=copy_configuration(source, directory))
	except OSError as error:
		return FAILED.format(error=error)

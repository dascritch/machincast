"""La sauvegarde sur un support externe : Machin backup-db --external (https://github.com/dascritch/machincast/issues/828), pour
un plan de reprise d'activité.

Un nouveau dossier du support, « sauvegarde machincast <date> », reçoit la sauvegarde de la base, le fichier de
paramètres et le document « Votre installation », chacun copié tel quel. Il s'appelle « … (en cours) » jusqu'à ce que
tout soit écrit sur le support : une sauvegarde interrompue ne passe jamais pour une bonne. Un dossier incomplet reste
là, à effacer à la main.

Aucun fichier sonore n'est copié : MachinCast n'en écrit jamais (https://github.com/dascritch/machincast/issues/96).
"""

import logging
import shutil
import subprocess
from pathlib import Path

from machincast import created_files, maintenance, notes
from machincast.configuration import Configuration
from machincast.i18n import _
from machincast.maintenance import BACKUP_DELAY, BackupFailure
from machincast.protection import check_writing

# Nom explicite : la commande garde le journal « machincast ».
log = logging.getLogger("machincast.external_backup")


def save(configuration: Configuration, medium: Path) -> None:
	"""Sauvegarde dans un nouveau dossier daté du support ; lève BackupFailure."""
	instant = f"{maintenance.CLOCK.now().astimezone():%Y-%m-%dT%H-%M-%S}"
	done = medium / _("machincast backup {instant}").format(instant=instant)
	ongoing = medium / _("{name} (in progress)").format(name=done.name)
	if not medium.is_dir():
		raise BackupFailure(_("{medium}: no such medium").format(medium=medium))
	try:
		ongoing.mkdir()
		files = _fill(configuration, ongoing)
		_flush(ongoing)
		# fichier de MachinCast : le dossier que cette sauvegarde vient de créer.
		ongoing.rename(done)
		_flush(done)
		written = [done / file.name for file in files]
		for file in written:
			# Lève OSError pour un fichier que le support a perdu : la sauvegarde ne s'annonce pas finie.
			file.stat()
	except (BackupFailure, OSError, subprocess.SubprocessError) as error:
		raise BackupFailure(
			_("{error} ({backup} incomplete, to be deleted)").format(error=error, backup=done.name)
		) from error
	created_files.forget(files)
	created_files.record(written)
	log.info(_("external backup done: {directory}").format(directory=done))


def _fill(configuration: Configuration, directory: Path) -> list[Path]:
	"""Les fichiers de la sauvegarde, écrits et inscrits dans la liste des fichiers de MachinCast."""
	files = [
		maintenance.back_up(configuration, directory),
		maintenance.copy_configuration(configuration.path, directory),
	]
	document = notes.document(configuration.interface.notes)
	if not document.is_file():
		log.warning(_("“Your installation” document missing from the backup: {path} not found").format(path=document))
		return files
	copy = directory / document.name
	check_writing(copy)
	shutil.copyfile(document, copy)
	created_files.record([copy])
	return [*files, copy]


def _flush(directory: Path) -> None:
	"""Rend la main une fois tout écrit sur le support, qui peut alors s'éjecter."""
	subprocess.run(["sync", "--file-system", str(directory)], check=True, timeout=BACKUP_DELAY)

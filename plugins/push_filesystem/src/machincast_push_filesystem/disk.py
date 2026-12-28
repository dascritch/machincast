"""L'adaptateur des répertoires du poste (machincast_push_filesystem.shelf).

Publié, un fichier suit les règles de MachinCast (doc/fr/regles/fichiers.md) : il s'inscrit à la liste de ses fichiers, et un
fichier qui n'y est pas n'est jamais remplacé, un sonore jamais écrit.
"""

import contextlib
import os
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path

from machincast import created_files
from machincast.protection import check_writing

MOUNTS = Path("/proc/self/mounts")
NETWORKS = ("nfs", "nfs4", "cifs", "smb3", "fuse.sshfs")
"""Les systèmes de fichiers d'un partage réseau, tels que le noyau les nomme."""
READABLE = 0o644
"""Un fichier publié se lit de tous, comme un serveur web, même si le service crée les siens pour son seul groupe."""


class Disk:
	def __init__(self, mounts: Path = MOUNTS) -> None:
		self.mounts = mounts

	def publish(self, directory: Path, files: Mapping[str, bytes]) -> None:
		if not directory.is_dir():
			raise NotADirectoryError(directory)
		for name in files:
			check_writing(directory / name)
			created_files.check(directory / name)
		_write(directory, files, enrol=created_files.record)

	def try_out(self, directory: Path, files: Mapping[str, bytes]) -> None:
		directory.mkdir(parents=True, exist_ok=True)
		_write(directory, files, enrol=lambda _paths: None)

	def on_network(self, directory: Path) -> bool:
		# Y aller d'abord : un partage monté à la demande, par autofs, ne l'est qu'à ce moment.
		directory.is_dir()
		found, kind = Path(), ""
		for line in self.mounts.read_text(encoding="utf-8").splitlines():
			_device, where, name = line.split(" ")[:3]
			# Le noyau écrit une espace \\040.
			point = Path(where.encode().decode("unicode_escape").encode("latin-1").decode("utf-8"))
			if (directory.resolve().is_relative_to(point)) and (len(point.parts) >= len(found.parts)):
				found, kind = point, name
		return kind in NETWORKS


def _write(directory: Path, files: Mapping[str, bytes], *, enrol: Callable[[list[Path]], None]) -> None:
	"""Chaque fichier d'un coup, par un renommage : un lecteur a l'ancien ou le nouveau, jamais un morceau. enrol inscrit
	le fichier une fois le droit d'écrire éprouvé : refusé, il n'est pas à MachinCast, ni celui qu'un autre y poserait."""
	for name, content in files.items():
		descriptor, temporary = tempfile.mkstemp(dir=directory, prefix=f".{name}.")
		try:
			with os.fdopen(descriptor, "wb") as file:
				file.write(content)
				with contextlib.suppress(PermissionError):
					# Un partage Windows n'a pas ces droits.
					os.fchmod(file.fileno(), READABLE)
			enrol([directory / name])
			os.replace(temporary, directory / name)  # fichier de MachinCast : de sa liste, ou un essai dans /tmp
		except BaseException:
			Path(temporary).unlink(missing_ok=True)  # fichier de MachinCast : temporaire, que cet envoi vient de créer
			raise

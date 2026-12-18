"""Cache disque des formes d'onde (https://github.com/dascritch/machincast/issues/945).

Décoder tout un fichier pour en tracer la frise coûte de quelques secondes à plusieurs minutes, sur un Raspberry Pi
surtout : les mesures d'un sonore déjà décodé sont gardées dans le cache de l'utilisateur, `$XDG_CACHE_HOME/machincast/
waveforms/ab/cd/<sha256 du chemin>.npz`, où `ab` et `cd` sont les quatre premiers caractères du hachage. Les crêtes
et le niveau moyen n'y tiennent que sur 8 bits : c'est de l'affichage, et la frise fait moins de 256 points de haut.

Une entrée n'est reprise que si la taille et la date du fichier, le pas de mesure et la teinte sont les mêmes : sinon
elle est supprimée, et le sonore décodé de nouveau. Le cache tient dans un plafond de Mo, et laisse au moins 10 %
d'espace libre à son point de montage : les entrées les moins récemment lues partent d'abord, une lecture mettant leur
date à jour. Absent, illisible ou plein, il ne gêne rien, le sonore est décodé comme sans cache.

Ce module ne touche ni aux sonores, ni à la base, ni aux droits : il n'écrit que dans son répertoire.
"""

import contextlib
import hashlib
import json
import os
import shutil
import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import numpy

from machincast import protection

FREE_SPACE = 0.10
"""La part du disque que le cache laisse toujours libre."""
LEVELS = 255
"""Les niveaux de 0 à 1 se gardent sur un octet."""
VERSION = 1
"""Le format des entrées : une autre version est une entrée périmée."""
MEGABYTE = 1024 * 1024
DISABLED = "disabled"
SHORT_OF_SPACE = "short of space"
READ_ONLY = "read only"
"""Les raisons pour lesquelles le cache n'écrit pas, que dit la fenêtre « Espace disque »
(https://github.com/dascritch/machincast/issues/947)."""


@dataclass
class Measures:
	"""Ce que le cache garde d'une forme d'onde : le niveau crête et le niveau moyen de chaque mesure, de 0 à 1, et le
	niveau de chaque bande de la teinte d'un plugin."""

	peaks: list[float] = field(default_factory=list)
	means: list[float] = field(default_factory=list)
	bands: list[tuple[float, ...]] = field(default_factory=list)


def default_directory() -> Path:
	"""Le cache de l'utilisateur : $XDG_CACHE_HOME, sinon ~/.cache."""
	base = os.environ.get("XDG_CACHE_HOME")
	if not base:
		base = str(Path.home() / ".cache")
	return Path(base) / "machincast" / "waveforms"


class WaveformCache:
	def __init__(self, directory: Path, megabytes: int, *, free: float = FREE_SPACE) -> None:
		self.directory = directory
		self.megabytes = megabytes
		self.free = free

	def entry(self, sound: Path) -> Path:
		"""L'entrée du sonore, nommée d'après le sha256 de son chemin complet."""
		digest = hashlib.sha256(str(sound).encode("utf-8")).hexdigest()
		return self.directory / digest[:2] / digest[2:4] / f"{digest}.npz"

	def load(self, sound: Path, step: float, tint: Sequence[Sequence[float]] | None) -> Measures | None:
		"""Les mesures gardées du sonore, ou None : sans entrée, périmée ou illisible (supprimée alors)."""
		entry = self.entry(sound)
		try:
			with numpy.load(entry, allow_pickle=False) as stored:
				if json.loads(str(stored["meta"])) != _meta(sound, step, tint):
					raise ValueError("périmée")
				peaks, means, bands = stored["peaks"], stored["means"], stored["bands"]
			# Lue : sa date passe à maintenant, elle partira la dernière.
			os.utime(entry, None)
		except (OSError, ValueError, KeyError, EOFError):
			with contextlib.suppress(OSError):
				# fichier de MachinCast : une entrée de son cache des formes d'onde, périmée ou illisible.
				entry.unlink(missing_ok=True)
			return None
		return Measures(
			(peaks / LEVELS).tolist(), (means / LEVELS).tolist(), [tuple(map(float, line)) for line in bands]
		)

	def store(self, sound: Path, step: float, tint: Sequence[Sequence[float]] | None, measures: Measures) -> None:
		"""Garde les mesures du sonore ; sans espace libre à rendre, ou sans droit d'écriture, rien."""
		if not measures.peaks:
			return
		with contextlib.suppress(OSError):
			if (self.short_of_space()) and (self.trim()):
				return
			entry = self.entry(sound)
			protection.check_writing(entry)
			entry.parent.mkdir(parents=True, exist_ok=True)
			bands = numpy.zeros((0, 0), dtype=numpy.float16)
			if measures.bands:
				bands = numpy.array(measures.bands, dtype=numpy.float16)
			# Écrit à part, puis posé d'un coup : une lecture ne voit jamais une entrée à demi écrite.
			temporary = entry.with_name(f"{entry.name}.{os.getpid()}.{threading.get_ident()}.tmp")
			with temporary.open("wb") as written:
				numpy.savez(
					written,
					meta=json.dumps(_meta(sound, step, tint)),
					peaks=_quantized(measures.peaks),
					means=_quantized(measures.means),
					bands=bands,
				)
			# fichier de MachinCast : l'entrée de son cache des formes d'onde, posée d'un coup.
			os.replace(temporary, entry)

	def trim(self) -> bool:
		"""Supprime les entrées les moins récemment lues jusqu'à tenir dans le plafond, avec 10 % d'espace libre ; vrai
		si l'espace libre manque encore, faute d'entrée à supprimer. Ne lève rien : un cache qu'on ne peut pas élaguer
		ne gêne pas."""
		with contextlib.suppress(OSError):
			return self._trim()
		return False

	def _trim(self) -> bool:
		entries = []
		for found in self.directory.rglob("*.npz"):
			with contextlib.suppress(OSError):
				status = found.stat()
				entries.append((status.st_mtime, status.st_blocks * 512, found))
		entries.sort()
		total = sum(size for _moment, size, _found in entries)
		free = self._free_space()
		for _moment, size, found in entries:
			if (total <= self.megabytes * MEGABYTE) and (free >= self.free):
				break
			with contextlib.suppress(OSError):
				# fichier de MachinCast : une entrée de son cache des formes d'onde, la moins récemment lue.
				found.unlink()
				total -= size
				free = self._free_space()
		return free < self.free

	def refusal(self) -> str | None:
		"""Pourquoi le cache n'écrit pas : DISABLED, SHORT_OF_SPACE ou READ_ONLY ; None s'il écrit."""
		if self.megabytes <= 0:
			return DISABLED
		if self.short_of_space():
			return SHORT_OF_SPACE
		if not self.writable():
			return READ_ONLY
		return None

	def short_of_space(self) -> bool:
		"""Moins de 10 % d'espace libre sur le point de montage du cache."""
		return self._free_space() < self.free

	def writable(self) -> bool:
		"""Le répertoire du cache, ou son plus proche parent qui existe, s'écrit."""
		return os.access(self._place(), os.W_OK | os.X_OK)

	def _place(self) -> Path:
		"""Le répertoire du cache, ou son plus proche parent qui existe."""
		place = self.directory
		while not place.exists():
			place = place.parent
		return place

	def _free_space(self) -> float:
		"""La part libre du point de montage du cache, même si son répertoire n'existe pas encore."""
		usage = shutil.disk_usage(self._place())
		return usage.free / usage.total


class NoCache(WaveformCache):
	"""Pas de cache : un plafond de 0 Mo, ou un fichier de durée inconnue."""

	def __init__(self) -> None:
		super().__init__(Path(), 0)

	def load(self, sound: Path, step: float, tint: Sequence[Sequence[float]] | None) -> Measures | None:
		return None

	def store(self, sound: Path, step: float, tint: Sequence[Sequence[float]] | None, measures: Measures) -> None:
		return None

	def trim(self) -> bool:
		return False


NO_CACHE = NoCache()


def trim_later(cache: WaveformCache) -> None:
	"""Élague en tâche de fond, sans attendre : un répertoire de cache de milliers d'entrées se parcourt lentement."""
	threading.Thread(target=cache.trim, name="cache des formes d'onde", daemon=True).start()


def _meta(sound: Path, step: float, tint: Sequence[Sequence[float]] | None) -> dict[str, object]:
	"""Ce dont une entrée dépend : le fichier tel qu'il est, le pas de mesure, la définition de la teinte."""
	status = sound.stat()
	return {
		"version": VERSION,
		"size": status.st_size,
		"modified": status.st_mtime_ns,
		"step": step,
		"tint": [list(band) for band in (tint or ())],
	}


def _quantized(levels: list[float]) -> numpy.ndarray:
	quantized: numpy.ndarray = numpy.round(numpy.clip(numpy.array(levels), 0, 1) * LEVELS).astype(numpy.uint8)
	return quantized

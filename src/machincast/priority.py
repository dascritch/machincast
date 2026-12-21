"""Priorité des processus de MachinCast (https://github.com/dascritch/machincast/issues/514).

Sur un poste de faible capacité, Machin player ne doit jamais attendre une tâche de fond. Installé en service, son
unité systemd lui donne, ainsi qu'au PipeWire du service, une priorité plus haute que les autres applicatifs
(machincast.installation.ON_AIR_PRIORITY), et celles de l'indexation et des tâches régulières une plus basse
(machincast.installation.BACKGROUND_PRIORITY).

Hors de systemd, Machin indexer s'efface lui-même (to_background) : il n'est lancé ni plus haut que BACKGROUND_NICE, ni
autrement qu'en classe d'entrées-sorties « idle », qui ne lit le disque que quand personne d'autre ne le demande.
C'est aussi le cas des analyses que lance Machin player (machincast.player.analysis), qui sinon hériteraient de sa
priorité. Un processus peut toujours baisser sa priorité, jamais la remonter sans droit particulier : rien ici ne
demande de droit.
"""

import ctypes
import ctypes.util
import os
import platform

BACKGROUND_NICE = 10
"""La gentillesse (nice) d'une tâche de fond : au-dessus de celle des applicatifs ordinaires, 0."""

IOPRIO_WHO_PROCESS = 1
IOPRIO_CLASS_SHIFT = 13
IOPRIO_CLASS_IDLE = 3
"""La classe d'entrées-sorties « idle » de Linux (ioprio_set(2))."""

IOPRIO_SYSCALLS = {
	"x86_64": (251, 252),
	"aarch64": (30, 31),
	"riscv64": (30, 31),
	"armv7l": (314, 315),
	"i686": (289, 290),
	"ppc64le": (273, 274),
	"s390x": (282, 283),
}
"""Les numéros des appels système ioprio_set et ioprio_get, par architecture : Python ne les expose pas."""


def _syscall(rank: int, *arguments: int) -> int | None:
	"""L'appel système ioprio de ce rang (0 : ioprio_set, 1 : ioprio_get) ; None sur une architecture inconnue."""
	numbers = IOPRIO_SYSCALLS.get(platform.machine())
	if numbers is None:
		return None
	libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
	result = libc.syscall(numbers[rank], *arguments)
	if result < 0:
		return None
	return int(result)


def io_class() -> int | None:
	"""La classe d'entrées-sorties du processus, 0 s'il n'en a pas choisi ; None si elle ne se lit pas."""
	value = _syscall(1, IOPRIO_WHO_PROCESS, 0)
	if value is None:
		return None
	return value >> IOPRIO_CLASS_SHIFT


def to_background() -> None:
	"""Le processus passe en tâche de fond : sa gentillesse monte à BACKGROUND_NICE, jamais ne descend, et ses
	entrées-sorties en classe « idle ». À appeler avant de lancer des fils : sous Linux, chacun a sa priorité, que
	les fils suivants héritent. Rien n'échoue : une priorité qui ne change pas laisse le processus tel quel."""
	try:
		if os.getpriority(os.PRIO_PROCESS, 0) < BACKGROUND_NICE:
			os.setpriority(os.PRIO_PROCESS, 0, BACKGROUND_NICE)
	except OSError:
		pass
	_syscall(0, IOPRIO_WHO_PROCESS, 0, IOPRIO_CLASS_IDLE << IOPRIO_CLASS_SHIFT)

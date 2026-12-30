"""Le sonore à l'antenne qui ne donne plus de son : l'événement, et ce qu'il fait du sonore
(https://github.com/dascritch/machincast/issues/774, doc/fr/developpement/adr-774-sonore-sans-son.md).

En Python pur, sans état : observed lit la voie et donne au plus un événement par pas, transition dit ce qui en découle.
Seule la diffusion (machincast.player.broadcast), dans son fil, applique une transition à l'antenne.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING

from machincast.i18n import N_

if TYPE_CHECKING:
	from machincast.player.broadcast_types import Parameters, Playback

GUARD_DELAY = timedelta(seconds=10)
"""Le même délai de garde dans tous les cas, celui d'un flux HTTP/1.1 qui ne répond plus (DELAI_CONNEXION_SECONDES) :
une voie qui n'a pas atteint l'état PLAYING au bout de ce délai est bloquée
(https://github.com/dascritch/machincast/issues/281) ; un stream qui ne donne plus de son pendant ce délai est gelé
(https://github.com/dascritch/machincast/issues/278). Le moteur (machincast.player.engine) le mesure."""

DROPPED_STREAM = N_("dropped stream")
FROZEN_STREAM = N_(
	"no sound for {guard_delay:g} seconds, without a player error: the connection stays open, "
	"but nothing arrives any more"
).format(guard_delay=GUARD_DELAY.total_seconds())
"""Le message d'un stream gelé (https://github.com/dascritch/machincast/issues/278)."""
BLOCKED_PLAYBACK = N_("blocked playback")
"""Incident d'un sonore dont le lecteur n'a pas démarré (https://github.com/dascritch/machincast/issues/281)."""
BLOCKED_PLAYER = N_("no sound {guard_delay:g} seconds after its start, the next sound is played").format(
	guard_delay=GUARD_DELAY.total_seconds()
)
DEAD_AIR_IN_SOUND = N_("dead air in a sound")
"""Incident d'un sonore qui ne donne plus de son à l'antenne (https://github.com/dascritch/machincast/issues/122)."""


@dataclass(frozen=True)
class Blocked:
	"""Le lecteur d'un fichier n'a pas démarré dans le délai de garde : il ne jouera rien
	(https://github.com/dascritch/machincast/issues/281). Un stream a son propre délai de connexion."""


@dataclass(frozen=True)
class Frozen:
	"""Un stream ne donne plus de son depuis le délai de garde, même si le lecteur ne le dit pas
	(https://github.com/dascritch/machincast/issues/278)."""


@dataclass(frozen=True)
class DeadAir:
	"""Un blanc dans un sonore (https://github.com/dascritch/machincast/issues/122)."""

	position: timedelta
	"""Position de son début dans le fichier ; depuis le début de la voie pour un stream."""
	duration: timedelta
	"""Durée mesurée quand il a été constaté : la durée d'un blanc, au moins."""
	level: float | None
	"""Niveau moyen (RMS), en dB ; None pour un silence numérique."""


type Loss = Blocked | Frozen | DeadAir
"""L'événement : pourquoi le sonore à l'antenne ne donne plus de son."""


@dataclass(frozen=True)
class Stays:
	"""Le sonore garde l'antenne ; l'incident est noté."""

	kind: str
	message: str


@dataclass(frozen=True)
class Leaves:
	"""Le sonore laisse l'antenne, son passage terminé en incident : au sonore suivant pour un fichier, à son secours pour
	un stream, que la sonde reconnectera."""

	kind: str
	error: str
	listening: bool = False
	"""La voie du stream reste ouverte, muette : elle sert de sonde, et reprendra l'antenne avec son son."""


def observed(playback: Playback) -> Loss | None:
	"""Ce qui arrive à ce sonore, s'il lui arrive quelque chose. Un lecteur bloqué ou un stream gelé passe avant un blanc,
	que leur silence donne aussi : leur voie est perdue, et ne servirait pas de sonde. À demander à chaque pas, une seule
	fois : le moteur y note l'avance d'un stream, et ne donne chaque blanc qu'une fois."""
	track = playback.track
	expired: Callable[[], bool] = track.blocked
	loss: Loss = Blocked()
	if playback.parameters.stream:
		expired, loss = track.frozen, Frozen()
	if expired():
		return loss
	return track.dead_air()


def transition(loss: Loss, parameters: Parameters, *, fallback: bool) -> Leaves | Stays:
	"""Ce que l'événement fait du sonore ; fallback : un blanc fait passer au secours (DeadAirSettings.fallback)."""
	match loss:
		case Blocked():
			return Leaves(
				BLOCKED_PLAYBACK, N_("{path}: {error}").format(path=parameters.location, error=BLOCKED_PLAYER)
			)
		case Frozen():
			return Leaves(DROPPED_STREAM, N_("{path}: {error}").format(path=parameters.address, error=FROZEN_STREAM))
		case DeadAir():
			return _after_dead_air(dead_air_message(loss, parameters), stream=parameters.stream, fallback=fallback)


def _after_dead_air(message: str, *, stream: bool, fallback: bool) -> Leaves | Stays:
	if not fallback:
		return Stays(DEAD_AIR_IN_SOUND, message)
	if not stream:
		return Leaves(DEAD_AIR_IN_SOUND, N_("{message}, the next sound is played").format(message=message))
	return Leaves(
		DEAD_AIR_IN_SOUND,
		N_("{message}, the stream leaves the on-air output until its sound comes back").format(message=message),
		listening=True,
	)


def dead_air_message(dead_air: DeadAir, parameters: Parameters) -> str:
	"""« <fichier> : blanc de 10 s à 1:23,4 du sonore, niveau moyen -95,2 dB » ; un stream compte depuis le début de
	sa lecture (https://github.com/dascritch/machincast/issues/122)."""
	level = N_("digital silence")
	if dead_air.level is not None:
		level = N_("average level {level:.1f} dB").format(level=dead_air.level)
	duration = f"{dead_air.duration.total_seconds():.1f}".removesuffix(".0")
	ou = N_("of the sound")
	if parameters.stream:
		ou = N_("of its playback")
	sound = (parameters.location) or (parameters.address)
	return N_("{sound}: dead air of {duration} s at {timecode} {ou}, {level}").format(
		sound=sound, duration=duration, timecode=timecode(dead_air.position), ou=ou, level=level
	)


def timecode(position: timedelta) -> str:
	"""« 1:23.4 », ou « 1:02:03.4 » au-delà d'une heure : minutes, secondes et dixièmes, pour le log, en anglais."""
	tenths = round(position.total_seconds() * 10)
	hours, rest = divmod(tenths, 36000)
	minutes, rest = divmod(rest, 600)
	seconds = f"{rest // 10:02d}.{rest % 10}"
	if hours > 0:
		return f"{hours}:{minutes:02d}:{seconds}"
	return f"{minutes}:{seconds}"

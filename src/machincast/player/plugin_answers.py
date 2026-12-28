"""Les réponses des plugins, vérifiées avant que la diffusion s'en serve (https://github.com/dascritch/machincast/issues/1155).

None, ou un texte vide, veut dire que le plugin n'a rien à répondre. Une réponse d'un autre type, ou qui n'a pas de sens, est
consignée avec le nom du plugin, et laissée : la diffusion fait comme s'il n'avait pas répondu. Chaque réponse acceptée est
un nombre ou un texte : le cœur peut la garder.
"""

import logging
import math
import reprlib
from collections.abc import Callable, Iterable, Iterator

from machincast.i18n import _

log = logging.getLogger(__name__)

MINIMUM_GAIN = -60.0
"""Le plus petit gain, en dB : plus bas, on n'entend plus rien."""
MAXIMUM_GAIN = 20.0
"""Le plus grand gain, en dB : un volume de 10, le maximum de l'élément volume de GStreamer."""
LARGEST_IDENTIFIER = 2**63 - 1
"""Le plus grand identifiant de PostgreSQL, un bigint."""


def accepted[A](answers: Iterable[tuple[str, object]], point: str, read: Callable[[object], A | None]) -> Iterator[A]:
	"""Les réponses valides à ce point, dans leur ordre, telles que read les comprend ; None de read refuse la réponse."""
	for plugin, answer in answers:
		if (answer is not None) and ((not isinstance(answer, str)) or (answer != "")):
			value = read(answer)
			if value is None:
				log.error(
					_("plugin “{plugin}”: answer refused at the extension point “{point}”: {answer}").format(
						plugin=plugin, point=point, answer=reprlib.repr(answer)
					)
				)
			else:
				yield value


def gain(answer: object) -> float | None:
	"""Un nombre fini, ramené entre MINIMUM_GAIN et MAXIMUM_GAIN."""
	if (isinstance(answer, bool)) or (not isinstance(answer, (int, float))) or (not math.isfinite(answer)):
		return None
	return max(MINIMUM_GAIN, min(float(answer), MAXIMUM_GAIN))


def effects(answer: object) -> str | None:
	"""Une description d'éléments GStreamer ; GStreamer la lit, et refuse celle qu'il ne comprend pas."""
	if (not isinstance(answer, str)) or (answer.strip() == ""):
		return None
	return answer.strip()


def bank(answer: object) -> int | None:
	"""L'identifiant d'une banque, qui peut ne pas exister : elle ne fournit alors aucun sonore."""
	if (isinstance(answer, bool)) or (not isinstance(answer, int)):
		return None
	if (answer < 1) or (answer > LARGEST_IDENTIFIER):
		return None
	return answer

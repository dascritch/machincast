"""Les tentatives d'envoi des documents d'une publication à une destination
(https://github.com/dascritch/machincast/issues/123).

Le mode d'envoi de la destination (machincast_push.transport) fait une tentative, tous les documents à la fois ; deliver
les répète, séparées de l'attente de la destination, jusqu'au premier succès.
"""

import dataclasses
import json
from collections.abc import Callable, Sequence

from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import Outcome

TEST_FILE = "machincast_test.json"
"""Le document d'essai de « Tester la destination », d'un nom que tout mode d'envoi accepte."""

type Attempt = Callable[[Destination, Sequence[Rendered]], Outcome]
"""Une tentative d'envoi, par le mode de la destination."""


def trial_document(instant: str) -> Rendered:
	"""Le document d'essai de « Tester la destination »."""
	body = json.dumps({"machincast": "test", "time": instant}) + "\n"
	return Rendered(TEST_FILE, "application/json", body.encode("utf-8"))


def deliver(
	destination: Destination, documents: Sequence[Rendered], wait: Callable[[float], bool], trying: Attempt
) -> Outcome:
	"""Les tentatives de la destination, séparées de son attente (wait rend vrai pour arrêter d'attendre et d'essayer),
	jusqu'au premier succès ; le résultat de la dernière."""
	outcome = Outcome(success=False, reason="no attempt")
	count = 0
	while count < destination.attempts:
		if (count > 0) and (wait(destination.delay)):
			return outcome
		count += 1
		found = trying(destination, documents)
		outcome = dataclasses.replace(found, attempts=count)
		if outcome.success:
			return outcome
	return outcome

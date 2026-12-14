"""L'historique simulé de la diffusion, sans base (https://github.com/dascritch/machincast/issues/772).

SimulatedHistory lit l'airplay de la base et y ajoute les passages simulés. Ce module ne touche pas à la base : les
requêtes d'un dernier élément sont résolues par les passages simulés, avant tout appel à la connexion.
"""

import uuid
from datetime import UTC, datetime

from machincast.player.airplay_repository import Play
from machincast.player.simulation import SimulatedHistory, SimulatedPlay


def test_dernier_element_simule_saute_un_passage_sans_element() -> None:
	"""Un passage simulé sans élément (flux de feed) ne masque pas le dernier élément joué (https://github.com/dascritch/machincast/issues/530)."""
	first_start = datetime(2026, 10, 14, 20, 10, 0, tzinfo=UTC)
	second_start = datetime(2026, 10, 14, 20, 11, 0, tzinfo=UTC)
	with_item = Play(uuid.uuid4(), sound=1, bank=None, event=7, item=5, start=first_start)
	without_item = Play(uuid.uuid4(), sound=2, bank=None, event=7, item=None, start=second_start)
	history = SimulatedHistory(
		simulated_plays=[
			SimulatedPlay(play=with_item, artist=None, title=None, location=None),
			SimulatedPlay(play=without_item, artist=None, title=None, location=None),
		]
	)

	assert history.last_item(None, 7, None) == 5

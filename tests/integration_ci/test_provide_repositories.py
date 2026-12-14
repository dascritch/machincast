"""_provide avec les dépôts de sonores, sans base (https://github.com/dascritch/machincast/issues/772).

Ce chemin est celui de la production depuis le port : la jouabilité d'un sonore posé dans une liste doit être vérifiée
par le dépôt, comme par la connexion. Sans ces cas, un sonore expiré passait à l'antenne sans que rien ne le voie.
"""

import uuid
from collections.abc import Collection
from datetime import UTC, datetime, timedelta
from typing import cast

from machincast.player.airplay_repository import InMemoryRepository as InMemoryAirplay
from machincast.player.airplay_repository import Play
from machincast.player.broadcast_types import Parameters
from machincast.player.history import History, PlannedHistory
from machincast.player.rundown import _provide
from machincast.player.sound_repository import InMemoryRepository as InMemorySounds
from machincast.randomness import create_randomness

INSTANT = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)


class SansHistorique:
	"""Un historique sans passage : seuls les passages prévus comptent."""

	def plays(self, connection: object, sounds: Collection[int]) -> dict[int, int]:
		return dict.fromkeys(sounds, 0)

	def played_via_bank(self, connection: object, bank: int) -> list[int]:
		return []


def sounds_with(*identifiers: int, bank: int | None = None) -> InMemorySounds:
	repository = InMemorySounds()
	for identifier in identifiers:
		path = f"/path/f{identifier}.flac"
		repository.add_sound(identifier, location=path, bank=bank)
		repository.set_play_parameters(
			identifier,
			Parameters(
				duration=timedelta(seconds=60),
				start_crossfade=timedelta(0),
				end_crossfade=timedelta(0),
				location=path,
			),
			path=path,
		)
	return repository


def provide(
	sound: int | None,
	bank: int | None,
	repository: InMemorySounds,
	history: History | None = None,
	excluded: frozenset[int] = frozenset(),
) -> int | None:
	used: History = cast(History, SansHistorique())
	if history is not None:
		used = history
	return _provide(
		None,
		sound,
		bank,
		INSTANT,
		create_randomness(0),
		excluded,
		used,
		sound_repository=repository,
		airplay_repository=InMemoryAirplay(),
	)


def test_sonore_pose_dans_une_liste_et_expire_n_est_pas_rendu() -> None:
	repository = sounds_with(1)
	repository.expire(1)

	assert provide(1, None, repository) is None


def test_sonore_pose_dans_une_liste_et_actif_est_rendu() -> None:
	repository = sounds_with(1)

	assert provide(1, None, repository) == 1


def test_sonore_exclu_n_est_pas_rendu() -> None:
	repository = sounds_with(1)

	assert provide(1, None, repository, excluded=frozenset({1})) is None


def test_prevision_sur_deux_creneaux_par__provide() -> None:
	"""Le second créneau de la banque ne reprend pas le sonore prévu par le premier : _provide transmet l'historique
	du moment au dépôt."""
	repository = sounds_with(1, 2, bank=7)
	prevision = PlannedHistory(
		cast(History, SansHistorique()),
		planned_list=[Play(id=uuid.uuid4(), sound=1, bank=7, event=None, item=None, start=INSTANT)],
	)

	assert provide(None, 7, repository) == 1
	assert provide(None, 7, repository, history=prevision) == 2

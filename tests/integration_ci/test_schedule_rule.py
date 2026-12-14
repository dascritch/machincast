"""Règle « ne pas répéter » de l'ordonnanceur, sur le dépôt en mémoire (https://github.com/dascritch/machincast/issues/773).

Ces tests tournent sans serveur de base : l'ordonnanceur ne touche à la base que par son dépôt, ici InMemoryRepository.
"""

import uuid

from machincast.player.history import LastPlay
from machincast.player.rundown import Repetition, repetition_of
from machincast.player.schedule_repository import InMemoryRepository

ACCROCHE = 1
MUSIQUE = 2


def test_banque_marquee_qui_vient_de_jouer_ne_peut_pas_fournir_la_suivante() -> None:
	repository = InMemoryRepository(marked={ACCROCHE: "Accroche"})
	play = uuid.uuid4()

	repetition = repetition_of(repository, LastPlay(id=play, bank=ACCROCHE))

	assert repetition == Repetition(play=play, bank=ACCROCHE, name="Accroche")


def test_banque_non_marquee_ne_bloque_rien() -> None:
	repository = InMemoryRepository(marked={ACCROCHE: "Accroche"})

	assert repetition_of(repository, LastPlay(id=uuid.uuid4(), bank=MUSIQUE)) is None


def test_dernier_passage_sans_banque_ne_bloque_rien() -> None:
	repository = InMemoryRepository(marked={ACCROCHE: "Accroche"})

	assert repetition_of(repository, LastPlay(id=uuid.uuid4(), bank=None)) is None


def test_aucun_dernier_passage_ne_bloque_rien() -> None:
	repository = InMemoryRepository(marked={ACCROCHE: "Accroche"})

	assert repetition_of(repository, None) is None

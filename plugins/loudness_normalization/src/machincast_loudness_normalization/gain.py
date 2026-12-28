"""Le gain de chaque sonore, dans Machin player, et la vérification de son ajustement manuel, dans Machin indexer
(https://github.com/dascritch/machincast/issues/43).

- Au point « player.sound_gain » (https://github.com/dascritch/machincast/issues/643) : le gain du sonore, d'après
  sa mesure et son ajustement manuel, borné par le plafond de crête (machincast_loudness_normalization.rule).
- Au point « indexer.sound_detailed » : un audit complet vient de mesurer le sonore, par exemple après une mise à jour
  de son fichier. Si son ajustement manuel le ferait dépasser le plafond, il est ramené à la plus forte valeur
  permise, et une ligne « incident » le dit dans le log.

Le point de Machin player donne encore la connexion : sound_gain en construit l'adaptateur lui-même, jusqu'à
https://github.com/dascritch/machincast/issues/848.
"""

import logging
from collections.abc import Callable, Mapping
from typing import Any

from machincast.i18n import decimal
from machincast.plugins.repository import Opener, Unreachable
from machincast_loudness_normalization.levels_postgres import PostgresLevels
from machincast_loudness_normalization.levels_repository import LevelsRepository
from machincast_loudness_normalization.rule import (
	Current,
	Settings,
	applied,
	automatic,
	half_below,
	manual,
	measure,
	overridden,
	strictest,
)
from machincast_loudness_normalization.texts import t

log = logging.getLogger(__name__)

BATCH = 500
"""Sonores mis à jour par transaction : un verrou ne dure que le temps d'un lot, l'antenne n'attend jamais plus."""
LOCK_TIMEOUT = 2.0
"""Secondes qu'un lot attend le verrou d'un sonore qu'une autre transaction tient, avant de renoncer."""


def signed(value: float) -> str:
	"""« +2,5 », « −0,7 », au dixième, avec la virgule de la langue."""
	return decimal(f"{value:+.1f}").replace("-", "−")


def sound_gain(current: Current) -> Callable[[Mapping[str, Any]], float | None]:
	def answer(data: Mapping[str, Any]) -> float | None:
		"""La cible et le plafond de la banque qui a fourni le sonore, s'ils lui sont propres, sinon ceux du plugin."""
		settings = current.settings
		properties = data.get("properties")
		if (settings is None) or (not isinstance(properties, Mapping)):
			return None
		bank = data.get("bank")
		connection = data.get("connection")
		if (isinstance(bank, int)) and (connection is not None):
			with connection.transaction():
				settings = overridden(settings, PostgresLevels(connection).own(bank))
		return applied(settings, measure(properties), manual(properties))

	return answer


def store(levels: LevelsRepository, settings: Settings | None, sound: int) -> None:
	"""Range le gain appliqué au sonore, d'après les réglages du plugin seuls : le cœur compte le seuil des pics de
	dynamique après lui (https://github.com/dascritch/machincast/issues/823). Sans réglages, rien n'est appliqué."""
	value = 0.0
	if settings is not None:
		level = levels.level(sound)
		value = applied(settings, level.measured, level.manual)
	levels.write_applied({sound: value})


def store_in_batches(
	open_levels: Opener[LevelsRepository], settings: Settings, advance: Callable[[int, int], None]
) -> None:
	"""Le gain appliqué de chaque sonore mesuré, après un changement des réglages du plugin : par lots de BATCH sonores,
	chacun dans sa transaction, qui n'attend un verrou que LOCK_TIMEOUT secondes. advance reçoit le nombre de sonores
	faits et le total, après chaque lot (https://github.com/dascritch/machincast/issues/959)."""
	with open_levels() as levels:
		sounds = levels.measured()
	for start in range(0, len(sounds), BATCH):
		batch = sounds[start : start + BATCH]
		with open_levels() as levels:
			levels.wait_at_most(LOCK_TIMEOUT)
			found = levels.levels(batch)
			levels.write_applied(
				{sound: applied(settings, level.measured, level.manual) for sound, level in found.items()}
			)
		advance(start + len(batch), len(sounds))


def detailed(current: Current, open_levels: Opener[LevelsRepository]) -> Callable[[Mapping[str, Any]], None]:
	"""Dans le fil des plugins de Machin indexer : son dépôt, ouvert sur sa propre connexion."""

	def check(data: Mapping[str, Any]) -> None:
		settings = current.settings
		measured = data.get("loudness")
		if (settings is None) or (not isinstance(measured, Mapping)):
			return
		sound = int(data["sound"])
		try:
			with open_levels() as levels:
				lower(levels, settings, sound, str(data.get("location")))
				store(levels, settings, sound)
		except Unreachable as error:
			log.error(t("loudness_normalization: {error}").format(error=error))

	return check


def lower(levels: LevelsRepository, settings: Settings, sound: int, location: str) -> None:
	"""Un ajustement manuel qui ferait dépasser le plafond d'un des réglages qui peuvent jouer le sonore est ramené, et
	une ligne « incident » le dit."""
	level = levels.level(sound)
	adjustment = level.manual
	now = level.measured
	bound = strictest(variants(levels, settings, sound), now)
	if (adjustment == 0) or (bound is None) or (now.peak is None) or (adjustment <= bound[1]):
		return
	settings, limit = bound
	lowered = half_below(limit)
	levels.write_manual(sound, lowered)
	message = t(
		"“{location}”: its peak of {peak} dBFS would exceed the ceiling of {ceiling} dBFS with a gain of"
		" {gain} dB: manual adjustment brought from {before} to {after} dB"
	).format(
		location=location,
		peak=signed(now.peak),
		ceiling=signed(settings.ceiling),
		gain=signed(automatic(settings, now) + adjustment),
		before=signed(adjustment),
		after=signed(lowered),
	)
	levels.record_incident(t("level adjusted"), message, sound)


def variants(levels: LevelsRepository, settings: Settings, sound: int) -> list[Settings]:
	"""Les réglages qui peuvent jouer le sonore : ceux du plugin, et ceux de chaque banque qui le contient."""
	found = [settings]
	for _name, own in levels.banks_of(sound):
		found.append(overridden(settings, own))
	return found

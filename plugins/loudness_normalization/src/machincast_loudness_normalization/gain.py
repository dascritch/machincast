"""Le gain de chaque sonore, dans Machin player, et la vérification de son ajustement manuel, dans Machin indexer
(https://github.com/dascritch/machincast/issues/43).

- Au point « player.sound_gain » (https://github.com/dascritch/machincast/issues/643) : le gain du sonore, d'après
  sa mesure et son ajustement manuel, borné par le plafond de crête (machincast_loudness_normalization.rule).
- Au point « indexer.sound_detailed » : un audit complet vient de mesurer le sonore, par exemple après une mise à jour
  de son fichier. Si son ajustement manuel le ferait dépasser le plafond, il est ramené à la plus forte valeur
  permise, et une ligne « incident » le dit dans le log.
"""

import logging
from collections.abc import Callable, Mapping
from typing import Any

import psycopg

from machincast.i18n import decimal
from machincast_loudness_normalization import queries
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
		if (settings is None) or (not isinstance(properties, dict)):
			return None
		bank = data.get("bank")
		connection = data.get("connection")
		if (isinstance(bank, int)) and (connection is not None):
			with connection.transaction():
				settings = overridden(settings, queries.bank_properties(connection, bank))
		return applied(settings, measure(properties), manual(properties))

	return answer


def store(connection: queries.Connection, settings: Settings | None, sound: int) -> None:
	"""Range le gain appliqué au sonore, d'après les réglages du plugin seuls, dans ses propriétés : le cœur compte le
	seuil des pics de dynamique après lui (https://github.com/dascritch/machincast/issues/823). Sans réglages, rien n'est
	appliqué."""
	value = 0.0
	if settings is not None:
		found = queries.properties(connection, sound)
		value = applied(settings, measure(found), manual(found))
	queries.write_applied(connection, sound, value)


def store_in_batches(connection: queries.Connection, settings: Settings, advance: Callable[[int, int], None]) -> None:
	"""Le gain appliqué de chaque sonore mesuré, après un changement des réglages du plugin : par lots de BATCH sonores,
	chacun dans sa transaction, qui n'attend un verrou que LOCK_TIMEOUT secondes ; les sonores dont le gain ne change
	pas ne sont pas réécrits. advance reçoit le nombre de sonores faits et le total, après chaque lot. La connexion est
	en autocommit : seule la transaction d'un lot la fait écrire (https://github.com/dascritch/machincast/issues/959)."""
	sounds = queries.measured_sounds(connection)
	for start in range(0, len(sounds), BATCH):
		batch = sounds[start : start + BATCH]
		with connection.transaction():
			connection.execute("SELECT set_config('lock_timeout', %s, true)", (f"{round(LOCK_TIMEOUT * 1000)}ms",))
			found = queries.measured_properties(connection, batch)
			queries.write_applied_batch(
				connection, {sound: applied(settings, measure(item), manual(item)) for sound, item in found}
			)
		advance(start + len(batch), len(sounds))


def detailed(current: Current, connect: Callable[[], queries.Connection]) -> Callable[[Mapping[str, Any]], None]:
	"""Dans le fil des plugins de Machin indexer : sa propre connexion, au rôle de l'indexation."""

	def check(data: Mapping[str, Any]) -> None:
		settings = current.settings
		measured = data.get("loudness")
		if (settings is None) or (not isinstance(measured, dict)):
			return
		sound = int(data["sound"])
		try:
			with connect() as connection, connection.transaction():
				lower(connection, settings, sound, str(data.get("location")))
				store(connection, settings, sound)
		except psycopg.Error as error:
			log.error(t("loudness_normalization: {error}").format(error=error))

	return check


def lower(connection: queries.Connection, settings: Settings, sound: int, location: str) -> None:
	"""Un ajustement manuel qui ferait dépasser le plafond d'un des réglages qui peuvent jouer le sonore est ramené, et
	une ligne « incident » le dit."""
	found = queries.properties(connection, sound)
	adjustment = manual(found)
	now = measure(found)
	bound = strictest(variants(connection, settings, sound), now)
	if (adjustment == 0) or (bound is None) or (now.peak is None) or (adjustment <= bound[1]):
		return
	settings, limit = bound
	lowered = half_below(limit)
	queries.write_manual(connection, sound, lowered)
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
	queries.record_incident(connection, t("level adjusted"), message, sound)


def variants(connection: queries.Connection, settings: Settings, sound: int) -> list[Settings]:
	"""Les réglages qui peuvent jouer le sonore : ceux du plugin, et ceux de chaque banque qui le contient."""
	found = [settings]
	for _name, properties in queries.banks_of_sound(connection, sound):
		found.append(overridden(settings, properties))
	return found

"""Pas de crossfade là où un sonore est en crête (https://github.com/dascritch/machincast/issues/823).

L'audit complet range la crête de chacune des dix premières et dix dernières secondes d'un sonore sous
properties → loudness (start_peaks, end_peaks, en dBFS, machincast.indexer.loudness). Si la crête d'une des secondes que
couvre un crossfade dépasse le seuil, ce crossfade vaut 0. Le seuil est celui du sonore (properties →
crossfade_peak_limit), sinon celui de la configuration (crossfades.peak_limit). Un sonore dont la crête n'est pas
mesurée garde ses crossfades. Une banque ne règle que son fade-in et son fade-out, chacun par une règle (properties →
fade_in_rule et fade_out_rule) : « force » garde le crossfade quelle que soit la crête, « forbid » le supprime, et sans
règle le sonore et la configuration décident.
"""

import math
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

LIMIT_KEY = "crossfade_peak_limit"
"""La clé du seuil, dans les propriétés d'un sonore, en dBFS."""
ENTRY_RULE_KEY = "fade_in_rule"
OUTPUT_RULE_KEY = "fade_out_rule"
"""Les clés de la règle d'une banque pour son fade-in et son fade-out, dans ses propriétés."""
FORCE = "force"
FORBID = "forbid"
RULES = (FORCE, FORBID)
"""Les règles d'une banque ; sans règle, le sonore et la configuration décident."""


def _level(value: object) -> float | None:
	"""Un niveau en dBFS : un nombre, qui n'est pas un booléen."""
	if (isinstance(value, (int, float))) and (not isinstance(value, bool)):
		return float(value)
	return None


def _object(value: object) -> Mapping[str, Any]:
	if isinstance(value, dict):
		return value
	return {}


def _exceeds(peak: object, level: float) -> bool:
	found = _level(peak)
	return (found is not None) and (found > level)


def limit(sound: Mapping[str, Any], default: float) -> float:
	"""Le seuil du sonore, sinon celui de la configuration."""
	level = _level(sound.get(LIMIT_KEY))
	if level is not None:
		return level
	return default


def allowed(crossfade: timedelta, peaks: object, level: float, rule: object = None) -> timedelta:
	"""Le crossfade, selon la règle de la banque : forcé, il reste ; interdit, il vaut 0 ; sinon il vaut 0 si la crête
	d'une des secondes qu'il couvre, même entamée, dépasse le seuil."""
	if rule == FORCE:
		return crossfade
	if rule == FORBID:
		return timedelta(0)
	if not isinstance(peaks, list):
		return crossfade
	covered = peaks[: math.ceil(crossfade.total_seconds())]
	if any(_exceeds(peak, level) for peak in covered):
		return timedelta(0)
	return crossfade


def limited(
	sound: object, bank: object, default: float, start: timedelta, end: timedelta
) -> tuple[timedelta, timedelta]:
	"""Les crossfades de début et de fin d'un sonore, selon les règles de sa banque et le seuil du sonore ou de la
	configuration ; sound et bank sont les propriétés lues en base, ou None sans banque."""
	properties = _object(sound)
	rules = _object(bank)
	level = limit(properties, default)
	loudness = _object(properties.get("loudness"))
	return (
		allowed(start, loudness.get("start_peaks"), level, rules.get(ENTRY_RULE_KEY)),
		allowed(end, loudness.get("end_peaks"), level, rules.get(OUTPUT_RULE_KEY)),
	)

"""Un crossfade ne recouvre pas un pic de dynamique (https://github.com/dascritch/machincast/issues/823).

L'audit complet range la crête de chacune des dix secondes qui suivent le silence du début, et de celles qui précèdent le
silence de la fin, sous properties → loudness (start_peaks et start_from, end_peaks et end_from, en dBFS,
machincast.indexer.loudness). Le premier pic est la première de ces secondes dont la crête dépasse le seuil : le fade-in
finit avant lui, et le fade-out commence après le dernier, sans changer de durée (machincast.shared.fades.put). Le seuil
est celui du sonore (properties → crossfade_peak_limit), sinon celui de la configuration (crossfades.peak_limit). Un
sonore dont la crête n'est pas mesurée n'a pas de pic. Une banque ne règle que son fade-in et son fade-out, chacun par
une règle (properties → fade_in_rule et fade_out_rule) : « force » ignore les pics, « forbid » supprime le crossfade, et
sans règle le sonore et la configuration décident.
"""

from collections.abc import Mapping
from dataclasses import dataclass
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


def _peak(peaks: object, level: float, origin: object) -> timedelta | None:
	"""L'instant, en secondes depuis l'origine, de la première seconde dont la crête dépasse le seuil ; None sans pic."""
	start = _level(origin)
	if (not isinstance(peaks, list)) or (start is None):
		return None
	for index, peak in enumerate(peaks):
		if _exceeds(peak, level):
			return timedelta(seconds=start + index)
	return None


@dataclass(frozen=True)
class Peaks:
	"""Ce qui borne les fondus d'un sonore : les crossfades que sa banque laisse, et ses pics."""

	start: timedelta
	"""Le crossfade de début ; nul si sa banque l'interdit."""
	end: timedelta
	"""Le crossfade de fin, de même."""
	first: timedelta | None = None
	"""L'instant du premier pic, depuis le début du fichier ; None sans pic, ou si sa banque force le fade-in."""
	last: timedelta | None = None
	"""L'instant du dernier pic, depuis la fin du fichier ; None sans pic, ou si sa banque force le fade-out."""


def _kept(crossfade: timedelta, rule: object) -> timedelta:
	if rule == FORBID:
		return timedelta(0)
	return crossfade


def limited(sound: object, bank: object, default: float, start: timedelta, end: timedelta) -> Peaks:
	"""Les crossfades et les pics qui bornent les fondus d'un sonore, selon les règles de sa banque et le seuil du sonore ou
	de la configuration ; sound et bank sont les propriétés lues en base, ou None sans banque."""
	properties = _object(sound)
	rules = _object(bank)
	level = limit(properties, default)
	loudness = _object(properties.get("loudness"))
	entry_rule, output_rule = rules.get(ENTRY_RULE_KEY), rules.get(OUTPUT_RULE_KEY)
	first = last = None
	if entry_rule not in RULES:
		first = _peak(loudness.get("start_peaks"), level, loudness.get("start_from"))
	if output_rule not in RULES:
		last = _peak(loudness.get("end_peaks"), level, loudness.get("end_from"))
	return Peaks(_kept(start, entry_rule), _kept(end, output_rule), first, last)

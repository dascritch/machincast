"""Un crossfade ne recouvre pas un pic de dynamique (https://github.com/dascritch/machincast/issues/823).

L'audit complet range la crête de chacune des dix secondes qui suivent le silence du début, et de celles qui précèdent le
silence de la fin, sous properties → loudness (start_peaks et start_from, end_peaks et end_from, en dBFS,
machincast.indexer.loudness). Le premier pic est la première de ces secondes dont la crête dépasse le seuil : le fade-in
finit avant lui, et le fade-out commence après le dernier, sans changer de durée (machincast.shared.fades.put). Le seuil
est celui du sonore (properties → crossfade_peak_limit), sinon celui de la configuration (crossfades.peak_limit). La
crête jouée est la crête mesurée plus le gain que le plugin de normalisation du niveau range dans les propriétés du
sonore (properties → applied_gain, en dB) : le seuil se compte après ce gain. Un sonore dont la crête n'est pas mesurée
n'a pas de pic. Une banque ne règle que son fade-in et son fade-out, chacun par
une règle (properties → fade_in_rule et fade_out_rule) : « force » ignore les pics, « forbid » supprime le crossfade, et
sans règle le sonore et la configuration décident.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

LIMIT_KEY = "crossfade_peak_limit"
"""La clé du seuil, dans les propriétés d'un sonore, en dBFS."""
GAIN_KEY = "applied_gain"
"""La clé du gain appliqué au sonore, dans ses propriétés, en dB : un plugin la range, le seuil se compte après lui."""
ENTRY_RULE_KEY = "fade_in_rule"
OUTPUT_RULE_KEY = "fade_out_rule"
"""Les clés de la règle d'une banque pour son fade-in et son fade-out, dans ses propriétés."""
FORCE = "force"
FORBID = "forbid"
RULES = (FORCE, FORBID)
"""Les règles d'une banque ; sans règle, le sonore et la configuration décident."""


def limit(sound: Mapping[str, Any], default: float) -> float:
	"""Le seuil du sonore, sinon celui de la configuration."""
	own = sound.get(LIMIT_KEY)
	if own is None:
		return default
	return float(own)


def gain(properties: Mapping[str, Any]) -> float:
	"""Le gain appliqué au sonore, en dB ; 0 sans plugin qui le range."""
	return float((properties.get(GAIN_KEY)) or (0.0))


def _peak(peaks: list[float | None] | None, level: float, origin: float | None) -> timedelta | None:
	"""L'instant, en secondes depuis l'origine, de la première seconde dont la crête dépasse le seuil ; None sans pic."""
	for index, peak in enumerate((peaks) or ([])):
		if (peak is not None) and (peak > level):
			return timedelta(seconds=((origin) or (0)) + index)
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


def limited(
	sound: Mapping[str, Any] | None, bank: Mapping[str, Any] | None, default: float, start: timedelta, end: timedelta
) -> Peaks:
	"""Les crossfades et les pics qui bornent les fondus d'un sonore, selon les règles de sa banque et le seuil du sonore ou
	de la configuration ; sound et bank sont les propriétés lues en base, ou None sans banque."""
	properties = (sound) or ({})
	rules = (bank) or ({})
	level = limit(properties, default) - gain(properties)
	loudness = (properties.get("loudness")) or ({})
	entry_rule, output_rule = rules.get(ENTRY_RULE_KEY), rules.get(OUTPUT_RULE_KEY)
	first = last = None
	if entry_rule not in RULES:
		first = _peak(loudness.get("start_peaks"), level, loudness.get("start_from"))
	if output_rule not in RULES:
		last = _peak(loudness.get("end_peaks"), level, loudness.get("end_from"))
	return Peaks(_kept(start, entry_rule), _kept(end, output_rule), first, last)

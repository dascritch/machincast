"""La règle de la normalisation du niveau (https://github.com/dascritch/machincast/issues/43).

Les réglages sont la section [plugins.loudness_normalization] de machincast.toml :

- mode : « loudness », par défaut, vers une sonie visée, ou « peak », le « maximum de dynamique »
  (https://github.com/dascritch/machincast/issues/677) : sans sonie visée, la crête de chaque sonore est portée au
  plafond, le plus fort possible sans compresser sa dynamique ;
- target : la sonie visée, en LUFS, −23 par défaut (EBU R128) ; sans effet en « peak » ;
- ceiling : le plafond de crête, en dBFS, −1 par défaut : la crête d'un sonore, gain compris, ne le dépasse jamais.

Une banque peut avoir sa propre cible, ou son propre plafond, rangés dans sa colonne properties, sous la clé du plugin :
ils remplacent ceux du plugin pour les sonores qu'elle fournit (overridden) ; une banque qui a sa propre cible la
garde, même au « maximum de dynamique ».

Le gain d'un sonore est le gain automatique, la cible moins sa sonie intégrée mesurée par l'audit complet
(https://github.com/dascritch/machincast/issues/642), ou, sans cible, le plafond moins sa crête mesurée, plus son
ajustement manuel, rangé dans sa colonne properties ; il est borné pour que sa crête mesurée, gain compris, reste
sous le plafond. Sans la mesure qu'il lui faut, seul l'ajustement manuel compte ; sans crête mesurée, rien ne le
borne.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from machincast_loudness_normalization.texts import t

KEY = "loudness_normalization"
"""La clé du plugin, dans la colonne properties des sonores : {"loudness_normalization": {"gain": 2.5}}."""
MEASURE = "loudness"
"""La clé de la mesure du cœur, dans la colonne properties des sonores."""
LOWEST_TARGET = -40.0
HIGHEST_TARGET = -5.0
LOWEST_CEILING = -12.0
HIGHEST_CEILING = 0.0
MANUAL = 20.0
"""L'ajustement manuel le plus fort, en dB, dans un sens ou dans l'autre."""
LOUDNESS, PEAK = "loudness", "peak"
"""Les modes : vers une sonie visée, ou la crête portée au plafond (https://github.com/dascritch/machincast/issues/677)."""
EBU_TARGET = -23.0
"""La sonie visée de la recommandation UER/EBU R128."""


@dataclass(frozen=True)
class Settings:
	target: float | None = EBU_TARGET
	"""La sonie visée ; None au « maximum de dynamique » : la crête de chaque sonore est portée au plafond."""
	ceiling: float = -1.0


@dataclass
class Current:
	"""Les réglages en vigueur dans le binaire, ou None s'ils sont refusés : dans Machin interface, la fenêtre du
	plugin les remplace à l'enregistrement ; Machin player et Machin indexer les relisent à leur démarrage."""

	settings: Settings | None = None


@dataclass(frozen=True)
class Measure:
	integrated: float | None = None
	peak: float | None = None


@dataclass(frozen=True)
class Level:
	"""Ce que la base sait du niveau d'un sonore : sa mesure, et son ajustement manuel, en dB, 0 sans ajustement."""

	measured: Measure = Measure()
	manual: float = 0.0


@dataclass(frozen=True)
class Own:
	"""La cible et le plafond propres à une banque ; None pour celui qu'elle n'a pas."""

	target: float | None = None
	ceiling: float | None = None


def _number(value: object) -> float | None:
	if (isinstance(value, bool)) or (not isinstance(value, (int, float))):
		return None
	return float(value)


def read_settings(section: dict[str, Any]) -> Settings | str:
	"""Les réglages de la section du plugin, ou pourquoi ils sont refusés."""
	defaults = Settings()
	mode = section.get("mode", LOUDNESS)
	if mode not in (LOUDNESS, PEAK):
		return t("mode is “loudness” or “peak”")
	ceiling = _number(section.get("ceiling", defaults.ceiling))
	if mode == PEAK:
		if (ceiling is None) or (ceiling < LOWEST_CEILING) or (ceiling > HIGHEST_CEILING):
			return t("ceiling is a peak in dBFS, from -12 to 0")
		return Settings(None, ceiling)
	target = _number(section.get("target", defaults.target))
	if (target is None) or (target < LOWEST_TARGET) or (target > HIGHEST_TARGET):
		return t("target is a loudness in LUFS, from -40 to -5")
	if (ceiling is None) or (ceiling < LOWEST_CEILING) or (ceiling > HIGHEST_CEILING):
		return t("ceiling is a peak in dBFS, from -12 to 0")
	return Settings(target, ceiling)


def as_section(settings: Settings) -> dict[str, Any]:
	"""La section du plugin : la sonie visée et le plafond, ou, au « maximum de dynamique », le mode et le plafond."""
	if settings.target is None:
		return {"mode": PEAK, "ceiling": settings.ceiling}
	return {"target": settings.target, "ceiling": settings.ceiling}


def measure(properties: Mapping[str, Any]) -> Measure:
	"""La mesure de l'audit complet, dans les properties du sonore."""
	found = properties.get(MEASURE)
	if not isinstance(found, Mapping):
		return Measure()
	return Measure(_number(found.get("integrated")), _number(found.get("peak")))


def manual(properties: Mapping[str, Any]) -> float:
	"""L'ajustement manuel du sonore, en dB ; 0 sans ajustement."""
	found = properties.get(KEY)
	if not isinstance(found, Mapping):
		return 0.0
	return (_number(found.get("gain"))) or (0.0)


def automatic(settings: Settings, measured: Measure) -> float:
	"""Le gain qui porte la sonie mesurée à la cible, ou, sans cible, la crête mesurée au plafond ; 0 sans la mesure
	qu'il lui faut."""
	if settings.target is None:
		if measured.peak is None:
			return 0.0
		return settings.ceiling - measured.peak
	if measured.integrated is None:
		return 0.0
	return settings.target - measured.integrated


def headroom(settings: Settings, measured: Measure) -> float | None:
	"""Le plus fort ajustement manuel qui garde la crête sous le plafond ; None sans crête mesurée."""
	if measured.peak is None:
		return None
	return settings.ceiling - measured.peak - automatic(settings, measured)


def applied(settings: Settings, measured: Measure, adjustment: float) -> float:
	"""Le gain du sonore, en dB : automatique plus manuel, borné par le plafond de crête."""
	gain = automatic(settings, measured) + adjustment
	if measured.peak is not None:
		gain = min(gain, settings.ceiling - measured.peak)
	return round(gain, 1)


def half_below(value: float) -> float:
	"""Au demi-décibel, le pas du curseur, sans dépasser la valeur : un ajustement qui garde la crête sous le plafond."""
	return math.floor(value * 2 + 1e-9) / 2


def bank_values(properties: Mapping[str, Any]) -> Own:
	"""La cible et le plafond propres à une banque, dans ses properties ; une valeur hors des bornes est ignorée."""
	found = properties.get(KEY)
	if not isinstance(found, Mapping):
		return Own()
	target = _number(found.get("target"))
	if (target is not None) and ((target < LOWEST_TARGET) or (target > HIGHEST_TARGET)):
		target = None
	ceiling = _number(found.get("ceiling"))
	if (ceiling is not None) and ((ceiling < LOWEST_CEILING) or (ceiling > HIGHEST_CEILING)):
		ceiling = None
	return Own(target, ceiling)


def overridden(settings: Settings, own: Own) -> Settings:
	"""Les réglages du plugin, avec la cible et le plafond propres à la banque, si elle en a."""
	found = settings
	if own.target is not None:
		found = replace(found, target=own.target)
	if own.ceiling is not None:
		found = replace(found, ceiling=own.ceiling)
	return found


def strictest(variants: list[Settings], measured: Measure) -> tuple[Settings, float] | None:
	"""Parmi les réglages qui peuvent jouer un sonore, le plugin et chaque banque qui le contient, ceux qui laissent le
	plus faible ajustement manuel, et cet ajustement ; None sans crête mesurée."""
	found: tuple[Settings, float] | None = None
	for settings in variants:
		limit = headroom(settings, measured)
		if (limit is not None) and ((found is None) or (limit < found[1])):
			found = (settings, limit)
	return found

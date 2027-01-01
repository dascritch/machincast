"""Ce que lisent les auditeurs d'un passage (https://github.com/dascritch/machincast/issues/19, spec § 4.8), sur toutes les
sorties publiques : la page publique, les streams, les envois, et ce que l'interface en montre.

Le nom public d'un événement, d'une séquence ou d'une banque est de deux sortes :

- un texte fixe : il remplace l'artiste et le titre masqués ;
- un format, qui cite {artiste} ou {titre} (https://github.com/dascritch/machincast/issues/170) : il les met en forme
  quand ils ne sont pas masqués, et seulement si tout ce qu'il cite est connu. Masqués, il ne sert jamais : il les
  montrerait.
"""

import re
from collections.abc import Iterable, Mapping
from typing import Protocol

FIELD = re.compile(r"\{(artiste|artist|titre|title)\}")
"""Un champ d'un format, en français ou en anglais, quelle que soit la langue de MachinCast."""


class Station(Protocol):
	"""Ce que la radio a réglé pour tous ses passages (machincast.configuration.Metadata)."""

	@property
	def hide(self) -> bool: ...

	@property
	def public_text(self) -> str: ...


def hides(hidings: Iterable[bool | None], *, default: bool) -> bool:
	"""Premier niveau renseigné, dans l'ordre événement, séquence, banque, sonore ; sinon la valeur de la
	configuration."""
	return next((hiding for hiding in hidings if hiding is not None), default)


def fixed_name(public_name: str | None) -> str | None:
	"""Le nom public, s'il est un texte fixe : un format ne nomme pas une émission dans une grille."""
	if FIELD.search((public_name) or ("")):
		return None
	return public_name


def _formatted(name: str, known: Mapping[str, str | None]) -> str | None:
	"""Le format rempli ; None pour un texte fixe, ou si un champ cité n'est pas connu."""
	cited = FIELD.findall(name)
	if (cited == []) or (not all(known[field] for field in cited)):
		return None
	return FIELD.sub(lambda field: str(known[field[1]]), name)


def shown_text(
	artist: str | None,
	title: str | None,
	names: Iterable[str | None],
	hidings: Iterable[bool | None],
	station: Station,
) -> str:
	"""Ce que la sortie publique affiche d'un passage, passé ou à venir : l'artiste et le titre, mis en forme par le
	premier format qui leur convient ; masqués ou inconnus, le premier texte fixe, sinon le texte public de la
	configuration. Les noms publics et les masquages vont de l'événement à la banque, puis au sonore."""
	text = " – ".join(filter(None, (artist, title)))
	given = list(filter(None, names))
	if (text == "") or (hides(hidings, default=station.hide)):
		return next(filter(None, map(fixed_name, given)), station.public_text)
	known = {"artiste": artist, "artist": artist, "titre": title, "title": title}
	return next(filter(None, (_formatted(name, known) for name in given)), text)

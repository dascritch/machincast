"""Les fiches vierges : les valeurs que prend une nouvelle fiche, section [blank_cards] de la configuration
(https://github.com/dascritch/machincast/issues/667).

Réglées dans l'onglet « Réglages par défaut » des préférences de l'interface (machincast.interface.blank_cards_page).
Une nouvelle fiche d'événement, de séquence, de banque ou de stream les prend ; un nouveau fichier indexé par
Machin indexer prend celles des sonores. Une fiche existante, ou une copie, ne change pas.

	[blank_cards]
	event_hiding = "inherited"          # « Artiste et titre » : inherited, hidden ou shown
	event_end_of_list = "replay"        # replay, background_programming, fallback ou lend_name
	sequence_hiding = "inherited"
	bank_mode = "sequential"            # l'ordre de lecture de la banque
	bank_hiding = "inherited"
	bank_silence_detection = false
	bank_minimum_duration = 2.0         # secondes ; 0 : sans durée minimale
	bank_maximum_duration = 0.0         # secondes ; 0 : sans durée maximale
	sound_silence_detection = false     # « Toujours jouer sans les silences en début et en fin »
	sound_start_crossfade = 1.5         # secondes ; sans la clé : pas de crossfade de début
	sound_end_crossfade = 1.5           # secondes ; sans la clé : pas de crossfade de fin

Ce module n'emploie que la bibliothèque standard : machincast.configuration le lit, sans Qt.
"""

from dataclasses import dataclass
from datetime import timedelta

HIDINGS: dict[str, bool | None] = {"inherited": None, "hidden": True, "shown": False}
"""« Artiste et titre » : hérité de ce que la fiche appelle, masqué par son nom public, ou affiché ; la colonne
hide_metadata des événements, séquences et banques."""
END_OF_LIST = ("replay", "background_programming", "fallback", "lend_name")
"""Les valeurs de events.end_of_list (machincast.interface.event_card.END_OF_LIST)."""
BANK_MODES = ("sequential", "sequential_ascending", "random", "filename_ascending", "filename_descending")
"""Les valeurs de banks.mode (machincast.interface.bank_card.MODES)."""
MINIMUM_DURATION = 2.0
"""La durée minimale des sonores d'une nouvelle banque, en secondes, par défaut : un sonore plus court est un
fichier raté (https://github.com/dascritch/machincast/issues/667)."""


@dataclass(frozen=True)
class BlankCards:
	event_hiding: str = "inherited"
	event_end_of_list: str = "replay"
	sequence_hiding: str = "inherited"
	bank_mode: str = "sequential"
	bank_hiding: str = "inherited"
	bank_silence_detection: bool = False
	bank_minimum_duration: float = MINIMUM_DURATION
	"""En secondes ; 0 : sans durée minimale."""
	bank_maximum_duration: float = 0.0
	"""En secondes ; 0 : sans durée maximale."""
	sound_silence_detection: bool = False
	sound_start_crossfade: float | None = None
	"""En secondes ; None : pas de crossfade de début."""
	sound_end_crossfade: float | None = None
	"""En secondes ; None : pas de crossfade de fin."""


KEYS = frozenset(
	{
		"event_hiding",
		"event_end_of_list",
		"sequence_hiding",
		"bank_mode",
		"bank_hiding",
		"bank_silence_detection",
		"bank_minimum_duration",
		"bank_maximum_duration",
		"sound_silence_detection",
		"sound_start_crossfade",
		"sound_end_crossfade",
	}
)
CHOICES: dict[str, tuple[str, ...]] = {
	"event_hiding": tuple(HIDINGS),
	"event_end_of_list": END_OF_LIST,
	"sequence_hiding": tuple(HIDINGS),
	"bank_mode": BANK_MODES,
	"bank_hiding": tuple(HIDINGS),
}
"""Les clés à choix, et leurs valeurs possibles."""
BOOLEANS = ("bank_silence_detection", "sound_silence_detection")
DURATIONS = ("bank_minimum_duration", "bank_maximum_duration")
CROSSFADES = ("sound_start_crossfade", "sound_end_crossfade")


def hiding(value: str) -> bool | None:
	"""La valeur de hide_metadata d'un choix « Artiste et titre »."""
	return HIDINGS[value]


def bound(seconds: float) -> timedelta | None:
	"""Une durée de banque : None pour 0, sans borne."""
	if seconds <= 0:
		return None
	return timedelta(seconds=seconds)


def crossfade(seconds: float | None) -> timedelta | None:
	if seconds is None:
		return None
	return timedelta(seconds=seconds)


def section(blank: BlankCards) -> dict[str, object]:
	"""La section [blank_cards] des réglages : un crossfade absent n'y est pas."""
	written: dict[str, object] = {
		"event_hiding": blank.event_hiding,
		"event_end_of_list": blank.event_end_of_list,
		"sequence_hiding": blank.sequence_hiding,
		"bank_mode": blank.bank_mode,
		"bank_hiding": blank.bank_hiding,
		"bank_silence_detection": blank.bank_silence_detection,
		"bank_minimum_duration": blank.bank_minimum_duration,
		"bank_maximum_duration": blank.bank_maximum_duration,
		"sound_silence_detection": blank.sound_silence_detection,
	}
	if blank.sound_start_crossfade is not None:
		written["sound_start_crossfade"] = blank.sound_start_crossfade
	if blank.sound_end_crossfade is not None:
		written["sound_end_crossfade"] = blank.sound_end_crossfade
	return written

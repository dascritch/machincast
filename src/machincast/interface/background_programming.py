"""Fil musical garanti (https://github.com/dascritch/machincast/issues/39, spec § 8.10).

Sans événement de priorité fil musical, l'antenne n'a rien à jouer quand aucun autre événement ne la tient.
L'interface le vérifie au lancement, après la suppression d'un événement et après l'enregistrement d'un événement
(machincast.interface.window) : s'il n'en existe aucun, elle crée « Fil musical », permanent (sans début ni fin), et
sans élément, sa liste restant à remplir dans sa fiche. Si ce nom est déjà pris par un autre événement, le fil prend le
premier libre parmi « Fil musical 2 », « Fil musical 3 »…
"""

from machincast.i18n import N_, _
from machincast.interface.background_repository import BackgroundRepository

CANONICAL_NAME = N_("Background programming")
"""Le nom canonique, en anglais, que le fil musical créé porte en base, dans properties.automatically_created_for
(https://github.com/dascritch/machincast/issues/825)."""
NAME = _(CANONICAL_NAME)


def guarantee(repository: BackgroundRepository) -> str | None:
	"""Crée un fil musical permanent et vide s'il n'en existe aucun ; son nom, ou None s'il en existait un."""
	with repository.together():
		if repository.exists():
			return None
		taken = repository.names_like(NAME)
		name, number = NAME, 1
		while name in taken:
			number += 1
			name = f"{NAME} {number}"
		repository.insert(name, CANONICAL_NAME)
	return name

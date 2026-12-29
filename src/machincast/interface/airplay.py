"""Ce que l'onglet Antenne (https://github.com/dascritch/machincast/issues/23, spec § 8.1) et l'onglet Airplay
(https://github.com/dascritch/machincast/issues/244) montrent de l'airplay récent, que leurs ports leur lisent
(machincast.interface.on_air_repository, machincast.interface.plays_repository).

Lu avec le rôle de l'interface, qui lit l'airplay sans pouvoir l'écrire. L'écran ne le relit qu'à chaque changement de
sonore annoncé par la socket d'état, jamais en boucle (doc/fr/regles/interface.md). L'interface est privée : l'artiste
et le titre sont toujours affichés, même masqués.
"""

from machincast.configuration import Metadata

WITHOUT_METADATA = Metadata(hide=False, public_text="")
"""Sans la configuration : rien n'est masqué, et sans texte public par défaut."""

HOURS = 12
"""Heures de l'airplay que montre l'onglet Airplay, sans réglage du compte."""
LAST_LIST = 10
"""Passages de l'airplay que montre l'onglet Antenne."""

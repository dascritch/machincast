"""L'audit des rotations : le temps estimé entre deux passages d'un même titre de chaque banque de la liste d'un
événement, le fil musical par défaut, comparé à la rotation visée (https://github.com/dascritch/machincast/issues/433).
Le plugin n'est qu'un indicateur : il ne force rien.

- Dans Machin interface, la fenêtre du plugin, menu « Plugins », qui estime les rotations et règle les rotations
  visées (machincast_rotation_audit.settings), et l'avertissement de la fiche d'une banque surveillée dont la rotation
  sort de sa marge (machincast_rotation_audit.section).
"""

from typing import Any

from machincast.plugins import Plugin
from machincast_rotation_audit.rotations_postgres import PostgresRotations


def register(plugin: Plugin) -> None:
	"""S'abonne aux points de Machin interface, seul binaire qui le charge ; ses écrans, qui importent Qt, ne s'importent
	qu'ici."""
	from machincast_rotation_audit import section, settings

	open_rotations = plugin.repository(PostgresRotations)

	def card_section(data: Any) -> object:
		return section.RotationSection(data["repository"], data["parent"])

	def window(data: Any) -> object:
		return settings.RotationSettings(open_rotations, data.get("parent"))

	plugin.on("interface.bank_card", card_section)
	plugin.on("interface.plugin_window", window)

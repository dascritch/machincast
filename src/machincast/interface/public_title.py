"""Le plugin virtuel « public_title » (https://github.com/dascritch/machincast/issues/374) : le titrage public, soit le
masquage de l'artiste et du titre et le nom public qui les remplace, que les fiches n'offrent que s'il est activé."""

from PySide6.QtWidgets import QFormLayout, QWidget

from machincast import plugins


def conceal(form: QFormLayout, *fields: QWidget) -> None:
	"""Cache les lignes du formulaire de ces champs quand le plugin n'est pas activé ; leurs valeurs sont lues et
	réécrites telles quelles."""
	if not plugins.active().enabled("public_title"):
		for field in fields:
			form.setRowVisible(field, False)

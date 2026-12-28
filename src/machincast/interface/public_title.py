"""Le titrage public (https://github.com/dascritch/machincast/issues/374) : le masquage de l'artiste et du titre et le nom
public qui les remplace, que les fiches n'offrent que si un plugin active cette fonction."""

from PySide6.QtWidgets import QFormLayout, QWidget


def conceal(offered: frozenset[str], form: QFormLayout, *fields: QWidget) -> None:
	"""Cache les lignes du formulaire de ces champs, sauf si la fonction « public_titles » est offerte ; leurs valeurs
	sont lues et réécrites telles quelles."""
	if "public_titles" not in offered:
		for field in fields:
			form.setRowVisible(field, False)

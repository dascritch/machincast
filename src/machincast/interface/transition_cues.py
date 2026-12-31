"""Les deux sonores que l'onglet Antenne (https://github.com/dascritch/machincast/issues/1288), ou la fiche d'un sonore
(https://github.com/dascritch/machincast/issues/1304), donne à essayer à l'onglet « Enchaînements » (spec § 8.16)."""

from dataclasses import dataclass

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QPushButton

from machincast.i18n import _
from machincast.interface.state import DisplayedSound

TRY = _("⌤ crossfade")
TOOLTIP = _("Try how one sound follows the other, in the Transitions tab")
MISSING = _("Two sounds of the database are needed: one is missing, or was deleted")
STREAM = _("A stream cannot be tried: it has neither start nor end")


@dataclass(frozen=True)
class Cue:
	"""Un sonore à essayer, et ce qui le fait jouer."""

	sound: int
	bank: int | None
	"""La banque dont il sort ; None : il est placé directement dans l'événement ou la séquence."""
	refusal: str = ""
	"""Pourquoi il ne s'essaie pas ; vide s'il s'essaie."""


NO_CUE = Cue(0, None, MISSING)
"""Aucun sonore, ou un sonore supprimé depuis."""


def cue(sound: DisplayedSound | None) -> Cue:
	"""Un sonore de l'antenne, s'il y en a un."""
	if sound is None:
		return NO_CUE
	return Cue(sound.sound, sound.id_bank, STREAM * sound.stream)


def offer(control: QAction | QPushButton, outgoing: Cue, incoming: Cue) -> None:
	"""Une commande qui les essaie, grisée avec sa raison si l'un d'eux ne s'essaie pas."""
	reason = (outgoing.refusal) or (incoming.refusal)
	control.setEnabled(reason == "")
	control.setToolTip((reason) or (TOOLTIP))

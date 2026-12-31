"""Les deux sonores que l'onglet Antenne donne à essayer à l'onglet « Enchaînements »
(https://github.com/dascritch/machincast/issues/1288, spec § 8.16)."""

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
	stream: bool


def cue(sound: DisplayedSound | None) -> Cue | None:
	"""Un sonore de l'antenne, s'il y en a un."""
	if sound is None:
		return None
	return Cue(sound.sound, sound.id_bank, sound.stream)


def refusal(outgoing: Cue | None, incoming: Cue | None) -> str:
	"""Pourquoi ces deux sonores ne s'essaient pas ; vide s'ils s'essaient."""
	if (outgoing is None) or (incoming is None):
		return MISSING
	return STREAM * ((outgoing.stream) or (incoming.stream))


def offer(control: QAction | QPushButton, outgoing: Cue | None, incoming: Cue | None) -> None:
	"""Une commande qui les essaie, grisée avec sa raison s'ils ne s'essaient pas."""
	reason = refusal(outgoing, incoming)
	control.setEnabled(reason == "")
	control.setToolTip((reason) or (TOOLTIP))

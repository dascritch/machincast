"""Ce que l'onglet « Enchaînements » dit de l'enchaînement qu'il montre (spec § 8.16) : la durée de la superposition, ou pourquoi
les sonores se jouent bout à bout, et ce qui raccourcit un fondu."""

from dataclasses import replace
from typing import Any

from machincast.i18n import _
from machincast.interface.fine_settings_repository import Edge
from machincast.interface.timeline import Plan, seconds
from machincast.interface.transition_fields import INSIDE
from machincast.interface.transition_rules import Transition

SEPARATE = _("The two sounds do not overlap, they are played end to end, at full volume: {reasons}.")
OUTGOING_UNHEARD = {
	(False, False): _("the outgoing sound has no end crossfade"),
	(True, False): _("the end crossfade of the outgoing sound falls after the end of its playback"),
}
INCOMING_UNHEARD = {
	(False, False): _("the incoming sound has no start crossfade"),
	(True, False): _("the start crossfade of the incoming sound falls before the start of its playback"),
}
"""Pourquoi un fondu ne s'entend pas, selon qu'il est réglé, et qu'il s'entend : placé après la fin détectée, ou avant le
début détecté, il n'a rien où s'entendre sans silence de ce côté."""
REMEDIES: dict[Edge, tuple[tuple[dict[str, Any], str], ...]] = {
	"start": (
		(
			{"entry_position": INSIDE["start"]},
			_(
				"The fade-in of the incoming sound has only {heard} to play in: its position “starts”, or the fades moved "
				"back, would give it {possible}."
			),
		),
		(
			{"first_peak": None},
			_(
				"A peak above the peak limit reduces the fade-in of the incoming sound to {heard}, instead of {possible}."
			),
		),
	),
	"end": (
		(
			{"output_position": INSIDE["end"]},
			_(
				"The fade-out of the outgoing sound has only {heard} to play in: its position “ends”, or the fades moved "
				"back, would give it {possible}."
			),
		),
		(
			{"last_peak": None},
			_(
				"A peak above the peak limit reduces the fade-out of the outgoing sound to {heard}, instead of {possible}."
			),
		),
	),
}
"""Ce qui rallongerait un fondu raccourci, faute de silence où se jouer ou à cause d'un pic, et ce que l'onglet en dit."""


def summary(played: Transition, outgoing: Plan, incoming: Plan) -> str:
	"""La durée de la superposition, ou pourquoi les deux sonores se jouent bout à bout."""
	if played.overlaps:
		return _("The two sounds overlap for {seconds}.").format(seconds=seconds(played.outgoing.end))
	reasons = (
		OUTGOING_UNHEARD.get((outgoing.end_crossfade > 0, bool(outgoing.placement().output_fade))),
		INCOMING_UNHEARD.get((incoming.start_crossfade > 0, bool(incoming.placement().entry_fade))),
	)
	return SEPARATE.format(reasons=_(" and ").join(filter(None, reasons)))


def heard(plan: Plan, edge: Edge) -> float:
	"""Les secondes que dure à l'antenne le fondu de ce côté."""
	placement = plan.placement()
	return {"start": placement.entry_fade, "end": placement.output_fade}[edge].total_seconds()


def shortened(plan: Plan, edge: Edge) -> str:
	"""Pourquoi l'antenne raccourcit ce fondu, s'il l'est."""
	lasts = heard(plan, edge)
	for changes, text in REMEDIES[edge]:
		possible = heard(replace(plan, **changes), edge)
		if possible > lasts:
			return text.format(heard=seconds(lasts), possible=seconds(possible))
	return ""

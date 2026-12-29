"""Suppression d'un élément depuis sa fiche (https://github.com/dascritch/machincast/issues/33, spec § 8.9).

Supprimer un sonore, une banque, une séquence ou un événement le retire des listes où il figure, et le marque
« supprimé », avec l'instant de la demande (deleted_at) : il reste en base jusqu'à sa péremption, hors des listes, de
la recherche et de la grille, et se restaure depuis sa fiche (restaurer,
https://github.com/dascritch/machincast/issues/267). Restauré, il ne revient pas dans les listes d'où il avait été
retiré. Un événement supprimé ne secourt plus aucun stream. Un feed quitte la base. Jamais un fichier sonore ni un
répertoire, qui restent à leur place, intacts (https://github.com/dascritch/machincast/issues/96). L'historique de
diffusion garde ses passages.

La question de confirmation dit où l'élément figure, et quelle liste n'aurait plus rien après son retrait. Elle se
compose sans la base, de ce qu'en dit machincast.interface.deletion_repository
(https://github.com/dascritch/machincast/issues/1159).
"""

from dataclasses import astuple, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from machincast.i18n import _, date_and_hour, pgettext, short_date
from machincast.interface import display
from machincast.interface.deletion_repository import StoredDeletion
from machincast.shared import grid
from machincast.shared.grid_repository import GridRepository


@dataclass(frozen=True)
class Category:
	"""Un genre d'élément, et ses phrases de suppression : chacune entière, pour que sa traduction s'accorde au genre
	de l'élément (https://github.com/dascritch/machincast/issues/360)."""

	title: str
	"""Le titre de la question : « Supprimer le sonore »."""
	ask: str
	"""La question, à champ {name} : « Supprimer le sonore « {name} » ? »."""
	removed: str
	"""L'annonce des listes d'où il sera retiré : « Il en sera retiré : »."""
	restorable: str
	"""« Marqué « supprimé », il se restaure depuis sa fiche. »"""
	marks: str
	"""Ce que dit la fiche de l'élément supprimé, à champs {deleted} et {erased}."""
	other: str
	"""Un autre élément du même genre a son nom, ou son fichier, à champ {name} : « une autre banque s'appelle déjà
	« {name} » »."""
	no: str
	"""Phrase pour un élément qui ne figure nulle part."""
	history: bool = True
	"""L'historique de diffusion le cite : la question rappelle qu'il garde ses passages."""


CATEGORIES = {
	"sound": Category(
		_("Delete the sound"),
		_("Delete the sound “{name}”?"),
		pgettext("sound", "It will be removed from:"),
		pgettext("sound", "Marked “deleted”, it can be restored from its card."),
		pgettext(
			"sound",
			"Deleted on {deleted}, erased from the database after {erased}: “Restore” puts it back into service.",
		),
		_("another sound already has this file, {name}"),
		_("It is in no bank, no sequence and no event."),
	),
	"bank": Category(
		_("Delete the bank"),
		_("Delete the bank “{name}”?"),
		pgettext("bank", "It will be removed from:"),
		pgettext("bank", "Marked “deleted”, it can be restored from its card."),
		pgettext(
			"bank",
			"Deleted on {deleted}, erased from the database after {erased}: “Restore” puts it back into service.",
		),
		_("another bank is already called “{name}”"),
		_("It is in no sequence and no event."),
	),
	"sequence": Category(
		_("Delete the sequence"),
		_("Delete the sequence “{name}”?"),
		pgettext("sequence", "It will be removed from:"),
		pgettext("sequence", "Marked “deleted”, it can be restored from its card."),
		pgettext(
			"sequence",
			"Deleted on {deleted}, erased from the database after {erased}: “Restore” puts it back into service.",
		),
		_("another sequence is already called “{name}”"),
		_("It is in no event."),
	),
	"event": Category(
		_("Delete the event"),
		_("Delete the event “{name}”?"),
		pgettext("event", "It will be removed from:"),
		pgettext("event", "Marked “deleted”, it can be restored from its card."),
		pgettext(
			"event",
			"Deleted on {deleted}, erased from the database after {erased}: “Restore” puts it back into service.",
		),
		_("another event is already called “{name}”"),
		"",
	),
	"feed": Category(
		_("Delete the feed"),
		_("Delete from the database the feed “{name}”?"),
		pgettext("feed", "It will be removed from:"),
		"",
		"",
		_("another feed is already called “{name}”"),
		_("No stream follows it."),
		history=False,
	),
}
CONTAINERS = {
	"bank": (_("of the bank"), _("which will no longer have any sound")),
	"sequence": (_("of the sequence"), _("which will no longer have any element")),
	"event": (_("of the event"), _("which will no longer have anything to play")),
}
"""Pour chaque genre de liste : comment la nommer, et ce qu'elle devient vide."""
HISTORY = _("The broadcast history keeps its plays.")


def _names(names: list[str]) -> str:
	return ", ".join(_("“{line}”").format(line=name) for name in names)


def _removals(stored: StoredDeletion) -> list[str]:
	"""Une ligne par liste qui contient l'élément."""
	lines = []
	for container in stored.containers:
		give_name, empty = CONTAINERS[container.category]
		line = _("• {give_name} “{name}”").format(give_name=give_name, name=container.name)
		if container.emptied:
			line = _("{line}, {empty}").format(line=line, empty=empty)
		lines.append(line)
	return lines


def _file(stored: StoredDeletion) -> list[str]:
	"""Ce que devient le fichier d'un sonore : rien, il reste à sa place ; l'indexation le reprendra s'il est sous
	un répertoire de banque."""
	if (stored.sound is None) or (stored.sound.location is None):
		return []
	file = Path(stored.sound.location)
	text = _("Its file stays in place, intact: {file}.").format(file=file)
	banks = list(dict.fromkeys(found.bank for found in stored.directories if file.is_relative_to(found.directory)))
	if banks == []:
		return [text]
	which = _("of bank “{banks}”").format(banks=banks[0])
	if len(banks) > 1:
		which = _("of banks {list}").format(list=", ".join(_("“{bank}”").format(bank=bank) for bank in banks))
	return [
		_("{text} It is in a directory {which}: the next indexing will record it again, as a new sound.").format(
			text=text, which=which
		)
	]


def _bank_remainder(stored: StoredDeletion) -> str:
	if stored.directories == []:
		return _("Its sounds stay in the database.")
	paths = ", ".join(found.directory for found in stored.directories)
	return _(
		"Its directories stay in place, with their files, intact: {paths}. Its sounds stay in the database."
	).format(paths=paths)


def _event_remainder(stored: StoredDeletion) -> list[str]:
	"""Les streams que l'événement ne secourra plus, et ce que devient sa liste."""
	lines = []
	if len(stored.streams) == 1:
		lines.append(
			_("It is the fallback event of stream {names}, which will have none any more.").format(
				names=_names(stored.streams)
			)
		)
	if len(stored.streams) > 1:
		lines.append(
			_("It is the fallback event of streams {names}, which will have none any more.").format(
				names=_names(stored.streams)
			)
		)
	lines.append(
		_("It no longer plays; its play list stays with it. Its sounds, banks and sequences stay in the database.")
	)
	return lines


def _remainders(category: str, stored: StoredDeletion) -> list[str]:
	"""Ce qui reste après la suppression, propre à chaque genre."""
	match category:
		case "sound":
			return _file(stored)
		case "bank":
			return [_bank_remainder(stored)]
		case "sequence":
			return [_("Its sounds and its banks stay in the database.")]
		case "event":
			return _event_remainder(stored)
	return []


class Prevented(Exception):
	"""L'élément ne peut pas être supprimé : le message dit pourquoi, et ce qu'il faut faire d'abord."""


def _name(stored: StoredDeletion) -> str:
	if stored.sound is None:
		return stored.name
	return display.sound_name(*astuple(stored.sound))


def question(category: str, stored: StoredDeletion) -> tuple[str, str]:
	"""Le titre et le texte de la question de suppression. Lève Prevented pour un feed qu'un stream suit, qui ne peut pas
	être supprimé (feed_id ON DELETE RESTRICT)."""
	if (category == "feed") and (stored.streams != []):
		raise Prevented(
			_("Streams {names} follow this feed: choose another address for them before deleting it.").format(
				names=_names(stored.streams)
			)
		)
	describes = CATEGORIES[category]
	lines = [describes.ask.format(name=_name(stored))]
	removals = _removals(stored)
	if removals != []:
		lines.append(describes.removed)
		lines += [_("{removal};").format(removal=removal) for removal in removals[:-1]]
		lines.append(_("{removal}.").format(removal=removals[-1]))
	else:
		lines.append(describes.no)
	lines += _remainders(category, stored)
	if describes.history:
		lines.append(HISTORY)
	lines.append(describes.restorable)
	return describes.title, "\n".join(line for line in lines if line != "")


def marks(category: str, instant: datetime, retention: int) -> str:
	"""Ce que dit la fiche d'un élément supprimé : quand il l'a été, et après quel jour Machin purge l'efface de la
	base, peremption jours plus tard (https://github.com/dascritch/machincast/issues/268)."""
	describes = CATEGORIES[category]
	erased = (instant + timedelta(days=retention)).astimezone()
	return describes.marks.format(deleted=date_and_hour(instant.astimezone()), erased=short_date(erased))


def refuse_taken(category: str, taken: str | None) -> None:
	"""Un élément dont un autre a repris le nom, ou l'emplacement, ne se restaure pas : lève Prevented."""
	if taken is None:
		return
	raise Prevented(_("Restoring impossible: {who}.").format(who=CATEGORIES[category].other.format(name=taken)))


def refuse_overlap(repository: GridRepository, identifier: int, now: datetime) -> None:
	"""Un événement rétabli, déjà remis en service dans la transaction, ne chevauche pas un événement de même priorité
	qui a pris son créneau à partir de maintenant : lève Prevented (https://github.com/dascritch/machincast/issues/700).
	Un événement qu'un autre fait jouer n'est pas dans la grille, et ne chevauche rien."""
	events = repository.grid()
	others = []
	restored = None
	for event in events:
		if event.id == identifier:
			restored = event
		else:
			others.append(event)
	if restored is None:
		return
	found = grid.overlap(restored, others, since=now)
	if found is not None:
		other, instant = found
		raise Prevented(
			_("Restoring impossible: it overlaps the event “{name}”, of the same priority, on {date}.").format(
				name=other.name, date=date_and_hour(instant)
			)
		)

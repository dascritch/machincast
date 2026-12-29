"""« Vérifier la grille… », du menu « Maintenance » (https://github.com/dascritch/machincast/issues/703).

Les sessions ne sont pas stockées : la grille les recalcule à chaque lecture. Après d'importants changements dans les
événements, il peut rester :

- des restes périmés (Remnant), que la fenêtre retire après confirmation : les sessions annulées, à venir, d'un jour
  qui n'est plus une session de leur événement (stale_skips), et ce que les plugins signalent au point POINT, comme
  les choix faits à la main dans les prochains passages d'une alternance, pour un jour qui n'est plus une session du
  créneau ;
- des chevauchements, à venir, entre événements de même priorité (overlaps), qui se corrigent dans les fiches : un
  double-clic ouvre celle du premier événement.
"""

import functools
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
	QDialog,
	QDialogButtonBox,
	QLabel,
	QPushButton,
	QTreeWidget,
	QTreeWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.i18n import _, date_and_hour, short_date
from machincast.interface import dialogs, intents, scrolling
from machincast.interface.columns import Columns
from machincast.interface.error_frame import error_frame
from machincast.interface.grid_check_repository import GridCheckRepository
from machincast.interface.intents import label
from machincast.interface.plugin_questions import AskPlugins
from machincast.interface.reading import read_or
from machincast.plugins.repository import Unreachable
from machincast.shared import grid
from machincast.shared.grid_repository import GridRepository

log = logging.getLogger(__name__)

POINT = "interface.grid_check"
OPENING_WIDTH = 720
"""Pixels de la fenêtre à son ouverture, au moins."""
TITLE = _("Check the grid")
REMNANTS = _("Out-of-date remnants")
OVERLAPS = _("Overlaps")
NO_REMNANT = _("No out-of-date remnant.")
NO_OVERLAP = _("No overlap to come.")
REMOVE = _("Remove the out-of-date remnants")
REMNANT_VIEW = "verifier-la-grille-restes"
OVERLAP_VIEW = "verifier-la-grille-chevauchements"
"""Les noms sous lesquels les colonnes de ses tableaux sont gardées (machincast.interface.columns)."""
HORIZON = timedelta(weeks=26)
"""Jusqu'où les chevauchements à venir sont cherchés."""


@dataclass(frozen=True)
class Remnant:
	"""Un reste périmé : ce que la fenêtre en dit, et comment le retirer, dans la transaction de la fenêtre ; celui d'un
	plugin s'en charge par son dépôt, construit sur la même connexion."""

	label: str
	remove: Callable[[], None]


@dataclass(frozen=True)
class Overlap:
	"""Deux événements de même priorité qui se chevauchent, et le premier instant commun."""

	first: grid.Event
	second: grid.Event
	instant: datetime


def _held(event: grid.Event, day: date) -> bool:
	"""Une session de l'événement commence-t-elle ce jour, sautée ou non ?"""
	return grid.sessions(event, day, day + timedelta(days=1)) != []


def stale_skips(checks: GridCheckRepository, repository: GridRepository, now: datetime) -> list[Remnant]:
	"""Les sessions annulées, à venir, d'un jour qui n'est plus une session de leur événement non supprimé."""
	today = grid.wall_hour(now).date()
	by_id = {event.id: event for event in repository.own_events()}
	found = []
	for session in checks.cancelled_sessions(today):
		known = by_id.get(session.event)
		if (known is not None) and (not _held(known, session.day)):
			found.append(
				Remnant(
					_("Cancelled session of {day} of “{name}”, which no longer has a session that day").format(
						day=short_date(session.day), name=known.name
					),
					functools.partial(checks.reinstate, session),
				)
			)
	return found


def plugin_remnants(ask_plugins: AskPlugins, now: datetime) -> list[Remnant]:
	"""Les restes que signalent les plugins ; une réponse d'un autre type est consignée, et laissée."""
	found: list[Remnant] = []
	for plugin, answer in ask_plugins(POINT, {"now": now}):
		if isinstance(answer, list):
			found += [remnant for remnant in answer if isinstance(remnant, Remnant)]
		else:
			log.warning(_("plugin “{plugin}”: a list of remnants of the grid is expected").format(plugin=plugin))
	return found


def overlaps(repository: GridRepository, now: datetime) -> list[Overlap]:
	"""Les chevauchements à venir entre événements de même priorité de la grille, chacun une fois."""
	events = repository.grid()
	found = []
	for index, event in enumerate(events):
		overlapped = grid.overlap(event, events[index + 1 :], since=now)
		if (overlapped is not None) and (overlapped[1] < grid.wall_hour(now + HORIZON)):
			found.append(Overlap(event, overlapped[0], overlapped[1]))
	return found


def _table(window: QDialog, name: str, title: str, view: str) -> QTreeWidget:
	"""Un tableau d'une colonne, aux colonnes retenues et aux lignes alternées, comme tout tableau de l'interface
	(https://github.com/dascritch/machincast/issues/710)."""
	table = QTreeWidget(window)
	table.setObjectName(name)
	table.setRootIsDecorated(False)
	table.setHeaderLabels([title])
	table.setAlternatingRowColors(True)
	Columns(table, view)
	return table


class GridCheckWindow(QDialog):
	"""Les restes périmés, à retirer, puis les chevauchements, à corriger dans les fiches."""

	opened = Signal(str, int)
	"""Le genre et l'identifiant de l'élément dont ouvrir la fiche."""
	modified_grid = Signal()
	"""Les restes retirés ont changé la grille : Machin player la relit
	(https://github.com/dascritch/machincast/issues/710)."""

	def __init__(
		self,
		checks: GridCheckRepository,
		repository: GridRepository,
		ask_plugins: AskPlugins,
		clock: Clock,
		parent: QWidget | None = None,
	) -> None:
		super().__init__(parent)
		self.setWindowTitle(TITLE)
		self.checks = checks
		self.repository = repository
		self.ask_plugins = ask_plugins
		self.clock = clock
		self.found: list[Remnant] = []
		arrangement = QVBoxLayout(self)
		self.error = error_frame(self)
		arrangement.addWidget(self.error)
		self.remnant_list = _table(self, "restes-perimes", REMNANTS, REMNANT_VIEW)
		arrangement.addWidget(self.remnant_list, 1)
		self.no_remnant = QLabel(NO_REMNANT, self)
		self.no_remnant.hide()
		arrangement.addWidget(self.no_remnant)
		self.remove_button = QPushButton(label(intents.REMOVE, REMOVE), self)
		self.remove_button.setObjectName("retirer-les-restes")
		self.remove_button.setEnabled(False)
		self.remove_button.clicked.connect(self._confirm_removal)
		arrangement.addWidget(self.remove_button)
		hint = QLabel(_("They are corrected in the cards: double-click one to open the card of its first event."), self)
		hint.setWordWrap(True)
		arrangement.addWidget(hint)
		self.overlap_list = _table(self, "chevauchements", OVERLAPS, OVERLAP_VIEW)
		self.overlap_list.itemDoubleClicked.connect(self._open)
		arrangement.addWidget(self.overlap_list, 1)
		self.no_overlap = QLabel(NO_OVERLAP, self)
		self.no_overlap.hide()
		arrangement.addWidget(self.no_overlap)
		buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
		buttons.rejected.connect(self.reject)
		arrangement.addWidget(buttons)
		# Ses deux tableaux se partagent la fenêtre : chacun s'agrandit (https://github.com/dascritch/machincast/issues/1032).
		scrolling.Fitted(self, OPENING_WIDTH)
		self.reread()

	def reread(self) -> None:
		"""Relit les restes périmés, dont ceux des plugins, et les chevauchements à venir, à l'heure de l'interface. Sans
		réponse de la base, tout reste tel quel (https://github.com/dascritch/machincast/issues/1245)."""
		found = read_or(None, self._read, _("remnants and overlaps of the grid"))
		if found is None:
			return
		self.found, found_overlaps = found
		self.remnant_list.clear()
		self.remnant_list.addTopLevelItems([QTreeWidgetItem([remnant.label]) for remnant in self.found])
		self.no_remnant.setVisible(self.found == [])
		self.remove_button.setEnabled(self.found != [])
		self.overlap_list.clear()
		for overlap in found_overlaps:
			item = QTreeWidgetItem(
				self.overlap_list,
				[
					_("“{first}” overlaps “{second}”, of the same priority, on {date}").format(
						first=overlap.first.name, second=overlap.second.name, date=date_and_hour(overlap.instant)
					)
				],
			)
			item.setData(0, Qt.ItemDataRole.UserRole, overlap.first.id)
		self.no_overlap.setVisible(found_overlaps == [])

	def _read(self) -> tuple[list[Remnant], list[Overlap]]:
		"""Tout ensemble : la grille se lit sur la même connexion, et son erreur devient aussi Unreachable."""
		now = self.clock.now()
		with self.checks.together():
			found = stale_skips(self.checks, self.repository, now) + plugin_remnants(self.ask_plugins, now)
			return found, overlaps(self.repository, now)

	def _confirm_removal(self) -> None:
		"""Après confirmation, retire les restes périmés, tous ensemble, relit, et fait relire la grille à Machin
		player. Un retrait impossible se dit dans la fenêtre (https://github.com/dascritch/machincast/issues/1245)."""
		confirmed = dialogs.confirm_action(
			self,
			REMOVE,
			_("Remove these {count} out-of-date remnants? The grid does not change.").format(count=len(self.found)),
			label(intents.REMOVE, REMOVE),
		)
		if not confirmed:
			return
		try:
			with self.checks.together():
				for remnant in self.found:
					remnant.remove()
		except Unreachable as error:
			text = _("{title}: impossible: {error}").format(title=REMOVE, error=error)
			log.error(text)
			self.error.setText(text)
			self.error.show()
			return
		self.error.hide()
		self.reread()
		self.modified_grid.emit()

	def _open(self, item: QTreeWidgetItem) -> None:
		self.opened.emit("event", int(item.data(0, Qt.ItemDataRole.UserRole)))

"""Onglet Airplay (https://github.com/dascritch/machincast/issues/244, spec § 8.1).

L'historique de diffusion, dans un onglet à part, fermé au lancement, que le menu « Affichage » ouvre
(MainWindow._ouvrir_airplay). Il montre les passages des dernières heures, du plus récent au plus ancien, avec
les colonnes de l'airplay de l'onglet Antenne (DefaultScreen.AIRPLAY_COLUMNS). Le nombre d'heures se règle en haut de
l'onglet, de 1 à HOURS_AT_MOST ; il est retenu pour le compte, dans les réglages des vues
(machincast.interface.columns). Comme dans l'onglet Antenne, un double-clic demande la fiche du sonore, de l'événement,
de la séquence ou de la banque (ouverte), et le clic droit sur une ligne propose « Pré-écoute… » de son sonore
(requested_preview).

« Exporter… » enregistre les passages que l'onglet montre, filtres compris, relus en base, en CSV, en HTML ou en M3U
(machincast.interface.export_airplay), selon le filtre choisi dans le sélecteur de fichier (dialogs.choose_export).
Le nom reçoit l'extension du format s'il ne l'a pas déjà : un export ne remplace jamais un fichier sonore
(https://github.com/dascritch/machincast/issues/96, machincast.protection). La barre d'état de la fenêtre dit où
l'export est enregistré (annonce).

« Aujourd'hui », à gauche du nombre d'heures, coché au départ, montre les dernières heures ; décoché, il montre à la
place du nombre d'heures deux moments du passé, un début, pas plus loin que la durée de péremption, au-delà de
laquelle Machin purge efface l'airplay, et une fin, entre le début et maintenant ; la table et l'export montrent les
passages commencés entre eux, le début et la fin de chaque passage en ISO 8601, date et heure
(https://github.com/dascritch/machincast/issues/629).

La fenêtre lit l'onglet quand il passe au premier plan ; il se relit à chaque réglage, et, tant qu'il y est, quand
l'onglet Antenne voit un nouveau sonore (follow) : jamais en boucle.

Un filtre, comme celui de l'onglet Incidents, garde les passages dont une colonne contient le texte tapé, sans tenir
compte des majuscules ni des accents ; un clic sur un titre de colonne trie les passages, le début et la fin dans
l'ordre du temps, même sur plusieurs jours, la durée dans l'ordre des durées ; avant, ils gardent l'ordre de la base,
le plus récent en tête (https://github.com/dascritch/machincast/issues/393, machincast.interface.plays_table). S'y ajoutent
les filtres d'une colonne (https://github.com/dascritch/machincast/issues/827, machincast.interface.table_filters).
"""

import logging
from datetime import datetime, timedelta
from typing import cast

from PySide6.QtCore import QDate, QDateTime, QModelIndex, Qt, QTime, Signal
from PySide6.QtWidgets import (
	QAbstractItemView,
	QCheckBox,
	QDateTimeEdit,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QMenu,
	QPushButton,
	QSpinBox,
	QTableView,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.configuration import Metadata
from machincast.i18n import _, counted, ngettext
from machincast.interface import answering_sounds, columns, dialogs, kinds, preferences
from machincast.interface.airplay import HOURS, WITHOUT_METADATA
from machincast.interface.columns import Columns
from machincast.interface.default_screen import (
	ITEM,
	DefaultScreen,
	EventStripe,
	line_menu,
)
from machincast.interface.export_airplay import in_tables, written
from machincast.interface.filters import HIDDEN, Filter, Sieve
from machincast.interface.plays_repository import DisplayedPlay, PlaysRepository
from machincast.interface.plays_table import PlaysTable
from machincast.interface.search_repository import SearchRepository
from machincast.interface.table_filters import TableFilters
from machincast.interface.table_formats import offered, save, with_extension
from machincast.plugins.repository import Unreachable
from machincast.shared.colours import event_colour

log = logging.getLogger(__name__)

HOURS_AT_MOST = 24 * 31
"""Le plus grand nombre d'heures que l'onglet propose : un mois."""
HOUR_SETTING = "onglet-airplay/heures"
"""Dans les réglages des vues du compte : le nombre d'heures montré."""
FILTERED = ("artist", "title", "event", "sequence", "bank")
"""Les colonnes que filtre leur valeur même."""
MOMENT = "yyyy-MM-dd HH:mm"
"""L'affichage des deux moments des archives, ISO 8601 (https://github.com/dascritch/machincast/issues/629)."""


def retained_hours() -> int:
	value = columns.settings().value(HOUR_SETTING)
	try:
		hours = int(str(value))
	except ValueError:
		return HOURS
	return min(HOURS_AT_MOST, max(1, hours))


class AirplayScreen(QWidget):
	opened = Signal(str, int, str)
	"""Fiche demandée : genre, identifiant et nom de l'élément."""
	requested_preview = Signal(int)
	"""« Pré-écoute… » choisi au clic droit sur une ligne : son sonore."""
	announces = Signal(str)
	"""Ce que la barre d'état de la fenêtre dit d'un export."""
	COLUMNS = DefaultScreen.AIRPLAY_COLUMNS

	def __init__(
		self,
		repository: PlaysRepository,
		searches: SearchRepository,
		clock: Clock,
		metadata: Metadata = WITHOUT_METADATA,
		parent: QWidget | None = None,
	) -> None:
		"""searches : pour les filtres sur les sonores (machincast.interface.answering_sounds). metadata : le masquage et
		le texte public de la configuration, pour le texte public des exports."""
		super().__init__(parent)
		self.repository = repository
		self.searches = searches
		self.clock = clock
		self.metadata = metadata
		self.hours = QSpinBox(self)
		self.hours.setObjectName("hours")
		self.hours.setRange(1, HOURS_AT_MOST)
		self.hours.setSuffix(" h")
		self.hours.setValue(retained_hours())
		self.hours.setToolTip(_("The plays started within this number of hours; kept for the next openings"))
		caption = QLabel(_("&Last hours"), self)
		caption.setBuddy(self.hours)
		self.hours_caption = caption
		self.today = QCheckBox(_("&Today"), self)
		self.today.setObjectName("today")
		self.today.setChecked(True)
		self.today.setToolTip(_("Ticked: the last hours; unticked: the plays started between two moments of the past"))
		self.since = self._moment("since", _("The plays started from this moment, within the expiry duration"))
		self.until = self._moment("until", _("The plays started until this moment, between the start and now"))
		self.since_caption = QLabel(_("&From"), self)
		self.since_caption.setBuddy(self.since)
		self.until_caption = QLabel(_("t&o"), self)
		self.until_caption.setBuddy(self.until)
		self.export = QPushButton(_("&Export…"), self)
		self.export.setToolTip(_("Save what the tab shows, as CSV, HTML or M3U"))
		self.table = QTableView(self)
		self.table.setObjectName("table_airplay")
		self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setAlternatingRowColors(True)
		self.table.verticalHeader().setVisible(False)
		self.table.horizontalHeader().setStretchLastSection(True)
		self.table.setToolTip(_("Double-click on a sound, an event, a sequence or a bank: open its card"))
		self.model = PlaysTable([title for _key, title in self.COLUMNS], self)
		self.table.setModel(self.model)
		# La couleur d'un événement, d'un plugin, par un trait dans sa cellule (https://github.com/dascritch/machincast/issues/635).
		self.table.setItemDelegate(EventStripe(self.table))
		self.columns = Columns(self.table, "onglet-airplay")
		# Un clic sur un titre de colonne trie les passages ; avant, ils gardent l'ordre de la base.
		self.table.setSortingEnabled(True)
		self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
		self.filter_ = QLineEdit(self)
		self.filter_.setObjectName("filter_airplay")
		self.filter_.setPlaceholderText(_("Filter…"))
		self.filter_.setClearButtonEnabled(True)
		self.filter_.setToolTip(_("The plays of which a column contains this text, whatever the case and the accents"))
		self.count = QLabel(self)
		self.filters = TableFilters(self.filter_, self.columns, self._cell_filters, self, "airplay")
		top = QHBoxLayout()
		top.addWidget(self.today)
		top.addWidget(caption)
		top.addWidget(self.hours)
		top.addWidget(self.since_caption)
		top.addWidget(self.since)
		top.addWidget(self.until_caption)
		top.addWidget(self.until)
		top.addWidget(self.filter_, 1)
		top.addWidget(self.count)
		top.addWidget(self.export)
		arrangement = QVBoxLayout(self)
		arrangement.addLayout(top)
		arrangement.addWidget(self.filters.bar)
		arrangement.addWidget(self.table, 1)
		self.hours.valueChanged.connect(self._set)
		self.today.toggled.connect(self._show_period)
		self.today.toggled.connect(self.refresh)
		self.since.dateTimeChanged.connect(self._bound_until)
		self.until.dateTimeChanged.connect(self.refresh)
		self._show_period(checked=True)
		self.filter_.textChanged.connect(self._apply_filter)
		self.filters.changed.connect(self._apply_filter)
		self.export.clicked.connect(self._export)
		self.table.activated.connect(self._open_cell)
		self.columns.line_menu = lambda position: self.line_menu(self.table.indexAt(position))

	def _moment(self, name: str, tooltip: str) -> QDateTimeEdit:
		field = QDateTimeEdit(self)
		field.setObjectName(name)
		field.setDisplayFormat(MOMENT)
		field.setCalendarPopup(True)
		field.setToolTip(tooltip)
		return field

	def _show_period(self, checked: bool) -> None:  # noqa: FBT001  # le booléen du signal
		"""Coché, le nombre d'heures ; décoché, le début et la fin, d'abord les dernières heures, bornés par la durée de
		péremption et maintenant (https://github.com/dascritch/machincast/issues/629)."""
		hours: tuple[QWidget, ...] = (self.hours_caption, self.hours)
		moments: tuple[QWidget, ...] = (self.since_caption, self.since, self.until_caption, self.until)
		for widget in hours:
			widget.setVisible(checked)
		for widget in moments:
			widget.setVisible(not checked)
		if not checked:
			now = self.clock.now().astimezone().replace(second=0, microsecond=0)
			for field in (self.since, self.until):
				field.blockSignals(True)
			self.since.setDateTimeRange(_qt_moment(now - timedelta(days=preferences.retention())), _qt_moment(now))
			self.since.setDateTime(_qt_moment(now - timedelta(hours=self.hours.value())))
			self.until.setDateTimeRange(self.since.dateTime(), _qt_moment(now))
			self.until.setDateTime(_qt_moment(now))
			for field in (self.since, self.until):
				field.blockSignals(False)

	def _bound_until(self) -> None:
		"""La fin ne précède jamais le début : elle le suit au besoin."""
		self.until.setMinimumDateTime(self.since.dateTime())
		self.refresh()

	def period(self) -> tuple[datetime, datetime | None]:
		"""Le début et la fin des passages montrés : les dernières heures, sans fin, ou les deux moments choisis."""
		if self.today.isChecked():
			return self.clock.now() - timedelta(hours=self.hours.value()), None
		return _python_moment(self.since), _python_moment(self.until)

	def refresh(self) -> None:
		"""Relit les passages ; une base injoignable laisse la table telle qu'elle était."""
		since, until = self.period()
		self.columns.absent(kinds.read(self.repository).missing([key for key, _title in self.COLUMNS]))
		try:
			plays = self.repository.displayed_plays(since, until)
		except Unreachable as error:
			log.error(_("unreadable airplay: {error}").format(error=error))
			return
		self.model.show(plays, self._sieve(plays), dated=until is not None)
		self._count()

	def follow(self) -> None:
		"""L'onglet Antenne a vu un nouveau sonore. Sous un autre onglet, celui-ci attend sa réouverture, qui le relit
		(https://github.com/dascritch/machincast/issues/780)."""
		if self.isVisible():
			self.refresh()

	def _apply_filter(self) -> None:
		self.model.apply_filter(self.filter_.text(), self._sieve(self.model.plays()))
		self._count()

	def _sieve(self, plays: list[DisplayedPlay]) -> Sieve:
		return answering_sounds.sieve(self.searches, self.filters.filters, [play.id_sound for play in plays])

	def _cell_filters(self, index: QModelIndex) -> list[Filter]:
		"""Ce que filtrerait une cellule : son artiste, son titre, son événement, sa séquence, sa banque, ou, pour son nom
		public, qu'il soit masqué."""
		if not index.isValid():
			return []
		values = self.model.line(index.row()).values
		key, _title = self.COLUMNS[index.column()]
		cells = {column: [Filter(column, str((values[column]) or ("")))] for column in FILTERED}
		return {**cells, "public": [HIDDEN]}.get(key, [])

	def _count(self) -> None:
		"""Combien de passages l'onglet montre ; avec un filtre, sur combien."""
		total = self.model.overall
		shown = self.model.rowCount()
		text = counted("{count} play", "{count} plays", total)
		if (self.filter_.text() != "") or (self.filters.filters != ()):
			text = ngettext("{count} play out of {total}", "{count} plays out of {total}", shown).format(
				count=shown, total=total
			)
		self.count.setText(text)

	def _set(self, hours: int) -> None:
		columns.settings().setValue(HOUR_SETTING, hours)
		self.refresh()

	def _open_cell(self, index: QModelIndex) -> None:
		item = index.data(ITEM)
		if item is not None:
			category, identifier, name = item
			self.opened.emit(category, identifier, name)

	def line_menu(self, index: QModelIndex) -> QMenu | None:
		"""« Pré-écoute… » du sonore de la ligne, puis son emplacement, comme l'airplay de l'onglet Antenne ; aucun
		menu hors d'une ligne."""
		return line_menu(self, self.model, index, self.requested_preview.emit)

	def _colours(self) -> dict[str | None, str | None]:
		"""La couleur que les plugins donnent à chaque événement montré, par son nom."""
		return {name: event_colour(event, None) for name, event in self.model.events().items()}

	def _export(self) -> None:
		now = self.clock.now()
		hours = self.hours.value()
		since, until = self.period()
		offers = f"airplay-{now.astimezone():%Y-%m-%d-%H%M}-{hours}h.csv"
		title = _("Airplay of the last {hours} hours, at {now:%d/%m/%Y %H:%M}").format(
			hours=hours, now=now.astimezone()
		)
		if until is not None:
			offers = f"airplay-{since.astimezone():%Y-%m-%d-%H%M}-{until.astimezone():%Y-%m-%d-%H%M}.csv"
			title = _("Airplay from {since:%Y-%m-%d %H:%M} to {until:%Y-%m-%d %H:%M}").format(
				since=since.astimezone(), until=until.astimezone()
			)
		formats = {
			**written(self.metadata, title, now),
			**in_tables(offered(self), self.metadata, self._colours),
		}
		choice = dialogs.choose_export(self, offers, list(formats), _("Export the airplay"))
		if choice is None:
			return
		path, filter_ = choice
		extension, write = formats[filter_]
		destination = with_extension(path, extension)
		shown = self.model.shown()
		try:
			lines = self.repository.exported_plays(since, until)
			save(destination, write([line for line in lines if (line.start, line.location) in shown]))
		except (OSError, Unreachable) as error:
			self.announces.emit(_("Export impossible: {error}").format(error=error))
			return
		self.announces.emit(_("Airplay exported to {destination}.").format(destination=destination))


def _qt_moment(moment: datetime) -> QDateTime:
	return QDateTime(QDate(moment.year, moment.month, moment.day), QTime(moment.hour, moment.minute))


def _python_moment(field: QDateTimeEdit) -> datetime:
	"""Le moment d'un champ, en heure du poste, avec son fuseau ; à la fin de sa minute pour la fin, au début pour le
	début : un passage commencé à 19:00:30 est dans « jusqu'à 19:00 »."""
	moment = cast(datetime, field.dateTime().toPython()).astimezone()
	if field.objectName() == "until":
		return moment + timedelta(seconds=59)
	return moment

"""Fiche d'un événement (https://github.com/dascritch/machincast/issues/32, spec § 8.5).

La fiche s'ouvre dans un onglet de la fenêtre (machincast.interface.window), depuis la liste des événements, ou vide
pour un nouvel événement. Enregistrement, annulation et fermeture : machincast.interface.card.

- Les noms sont enregistrés conformés (machincast.conformation, https://github.com/dascritch/machincast/issues/108) ; un
  nom public vide n'en est pas un (NULL). Deux événements n'ont pas le même nom interne.
- Le masquage « selon la séquence, la banque ou le sonore » (NULL) laisse décider le niveau suivant ; « masqués » et
  « affichés » l'imposent.
- Grille (spec § 3.1) : le début et la fin de la première occurrence, chacun à cocher, et les jours où elle revient.
  Sans début, ni fin ni jours : un fil musical sans début est permanent. Un événement de secours n'a ni dates ni
  jours : il ne joue qu'à la place d'un stream tombé. Une émission ou un spécial a un début ; une fin suit le début.
  Une date cochée part de l'heure de l'horloge, à la minute ; une fin, d'une heure après le début.
- Un événement ne chevauche pas un autre événement de même priorité (machincast.shared.grid.overlap) ; une
  session sautée ne chevauche rien (https://github.com/dascritch/machincast/issues/273), ni un événement qu'un autre
  fait jouer (https://github.com/dascritch/machincast/issues/702).
- Un événement de secours qu'un stream désigne reste de priorité secours : la base le refuserait aussi.
- La liste de lecture : sonores, banques et séquences (machincast.interface.items). Un événement vide
  s'enregistre, pour être complété plus tard, avec un avertissement qui dit ce qu'en fait la diffusion selon sa
  priorité ; la liste des événements le montre en anomalie (https://github.com/dascritch/machincast/issues/140).
  L'avertissement d'une banque « ne pas répéter » appelée juste après elle-même suit la boucle de la
  liste : elle boucle, sauf pour une émission ou un spécial sans fin.
- Session sautée (https://github.com/dascritch/machincast/issues/295) : la prochaine session sautée de l'événement,
  en cours ou à venir (machincast.interface.sessions.next_skipped), s'annonce en haut de la fiche, sous l'erreur,
  sur un liseré orange (skipped_session, SESSION_OUTLINE) : un avertissement, qui ne refuse rien. Le saut tient au
  jour : il suit l'heure de l'événement quand elle change. Son bouton « Rétablir » la rétablit, comme le clic droit du
  calendrier, sans toucher aux champs de la fiche ; il est inactif, avec une infobulle qui dit pourquoi, pour une
  session commencée, ou dont un événement de même priorité a pris la place. Rétablie, la session s'annonce
  (restored_session) et Machin player relit la grille.
- Sa copie (https://github.com/dascritch/machincast/issues/130) garde sa priorité, ses noms, son masquage et sa liste
  de lecture, sans dates ni jours : son créneau est à choisir, une émission ou un spécial ne s'enregistrant pas sans
  début.
- Les sections des plugins (https://github.com/dascritch/machincast/issues/611) : à son ouverture, la fiche demande
  aux plugins abonnés au point « interface.event_card » leur CardSection, montrée à côté de la liste de lecture. Elle
  lit l'événement avec la fiche, la rend modifiée à chaque changement (changed), s'écrit dans la même transaction que
  lui, et peut le refuser (Refusal) ; replaces_items cache la liste, qu'elle remplace ; grid_widget, sa case par
  exemple, se place sous les jours de la récurrence ; replaces_settings cache les réglages de l'événement que la
  section fixe, sa liste et les sections des autres plugins, qui ne s'écrivent plus
  (https://github.com/dascritch/machincast/issues/693).
"""

import logging
from datetime import date, datetime, timedelta
from typing import cast

from PySide6.QtCore import QDateTime, Qt, Signal
from PySide6.QtWidgets import (
	QBoxLayout,
	QDateTimeEdit,
	QFormLayout,
	QFrame,
	QHBoxLayout,
	QLabel,
	QPushButton,
	QWidget,
)

from machincast import blank_cards
from machincast.clock import Clock
from machincast.conformation import conform
from machincast.i18n import _, date_and_hour
from machincast.interface import background_programming, deletion, display, preferences, public_title, scrolling
from machincast.interface.calendar import day_and_month, long_date
from machincast.interface.card import ORANGE, Card, CardSection, Refusal, card_point, rank_of
from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.event_sessions_postgres import PostgresEventSessions
from machincast.interface.items import CATEGORY, FEED, ITEM, Buttons, ItemList
from machincast.interface.items_postgres import list_ports
from machincast.interface.lists import EMPTY_EVENT, FALLBACK_NOT_LOCAL
from machincast.interface.lists_postgres import calls_stream
from machincast.interface.queries import events as queries
from machincast.interface.sessions import Session, next_skipped, overlapped, started
from machincast.interface.ui.event_card import Ui_EventCard
from machincast.shared import week
from machincast.shared.grid import DAYS, overlap
from machincast.shared.grid_repository import GridRepository

log = logging.getLogger(__name__)

POINT = card_point("event")
"""Le point d'extension des sections de la fiche (machincast.plugins.points.CORE)."""


PRIORITIES: tuple[tuple[str, str], ...] = (
	("fallback", _("Fallback")),
	("background_programming", _("Background programming")),
	("show", _("Show")),
	("special", _("Special")),
)
"""Valeurs de events.priority, dans l'ordre du choix de la fiche : de la plus basse à la plus haute, comme le type
event_priority (https://github.com/dascritch/machincast/issues/253)."""
BREAKING = ("breaking", _("Breaking"))
"""L'imprévu, au-dessus de tout, ne se choisit pas : la fiche d'un imprévu en base le montre, grisé
(https://github.com/dascritch/machincast/issues/402)."""
BREAKING_TOOLTIP = _("A breaking event is not scheduled: its priority is not chosen.")
NEW = "show"
"""Priorité d'un nouvel événement."""
ENDLESS_DOES_NOT_LOOP = ("show", "special", "breaking")
"""Priorités dont la liste ne boucle pas, sans fin : l'occurrence se termine au bout de sa liste."""
HIDINGS: tuple[tuple[bool | None, str], ...] = (
	(None, _("According to the sequence, the bank or the sound")),
	(True, _("Hidden by the public name of the event")),
	(False, _("Shown")),
)
"""Valeurs de events.hide_metadata, dans l'ordre du choix de la fiche."""
REPETITION = _("A sound, a bank or a sequence may come back several times in an event.")
"""Remarque des choix d'éléments."""
DATE_AND_HOUR = "dd/MM/yyyy HH:mm"
HOUR_ONLY = "HH:mm"
NEXT_DAY = _("the next day")
"""À côté de l'heure de fin d'un événement qui revient, quand elle est celle du lendemain de son début
(https://github.com/dascritch/machincast/issues/671)."""
"""Le format de « Début » et « Fin » d'un événement qui revient (https://github.com/dascritch/machincast/issues/535)."""
END_OF_LIST: tuple[tuple[str, str], ...] = (
	("replay", _("Replay the list")),
	("background_programming", _("Switch to the background programming")),
	("fallback", _("Switch to a fallback")),
	("lend_name", _("Lend its name to the background programming")),
)
"""Valeurs de events.end_of_list, dans l'ordre du choix de la fiche (https://github.com/dascritch/machincast/issues/350).
Le choix n'a de sens que pour une émission ou un spécial qui a une fin : sans fin, sa liste ne boucle pas ; un fil
musical et un secours rejouent toujours la leur. Prêter son nom (https://github.com/dascritch/machincast/issues/399) :
l'événement en dessous, le plus souvent le fil musical, joue sous son nom jusqu'à sa fin, dès son début si sa liste
est vide."""
LENDS_NAME = _("Empty list: the event below, most often the background programming, plays in its name during its slot.")
"""L'infobulle du choix « Prêter son nom au fil musical » : une liste vide qui prête son nom n'est pas une anomalie, et
la fiche n'en avertit pas (https://github.com/dascritch/machincast/issues/669)."""
CHOOSE_FALLBACK = _("Choose a fallback…")
EACH_STREAM = _("The fallback of each stream")
"""Sans secours d'un stream tombé dans l'événement : celui de chaque stream, comme avant."""
WITHOUT_END = _("Only for a show or a special that has an end: otherwise, its list does not replay.")
WITHOUT_STREAM = _("Only for an event whose list has a stream.")
DEFAULT_DURATION = timedelta(hours=1)
"""Écart entre le début et une fin qui se coche."""
SESSION_OUTLINE = f"QFrame#session_sautee {{ border: 4px solid {ORANGE}; }}"
"""Le liseré d'une session sautée : un avertissement, de l'orange de ceux de la fiche."""
REINSTATE = _("Reinstate")
STARTED = _("It has already started: it can no longer be reinstated.")


def _show(date: QDateTimeEdit, instant: datetime) -> None:
	date.setDateTime(QDateTime.fromSecsSinceEpoch(int(instant.timestamp())))


class EventCard(Card):
	category = "event"
	CLOSES_AFTER_SAVE = True
	restored_session = Signal(str)
	"""Une session sautée a été rétablie depuis la fiche : ce que la barre d'état en annonce. Machin player doit
	relire la grille (https://github.com/dascritch/machincast/issues/295)."""

	def __init__(
		self,
		connection: Connection,
		identifier: int | None,
		clock: Clock,
		parent: QWidget | None = None,
		*,
		repository: GridRepository,
		offered: frozenset[str] = frozenset(),
	) -> None:
		super().__init__(card_ports(connection, self.category), identifier, clock, parent)
		self.connection = connection
		self.repository = repository
		self.items_replaced = False
		"""Une section remplace la liste (https://github.com/dascritch/machincast/issues/661)."""
		self.list_replaced = False
		"""La section qui remplace la liste le demande."""
		self.settings_replaced: CardSection | None = None
		"""La section qui fixe les réglages de l'événement (https://github.com/dascritch/machincast/issues/693)."""
		self.section_widgets: dict[int, list[QWidget]] = {}
		"""Ce que chaque section place hors d'elle-même dans la fiche, par son id() : sa case sous les jours, ce qui
		remplace l'encadré de la grille."""
		self.hidden_by_settings: list[QWidget] = []
		self.hidden_rows: list[int] = []
		"""Ce que la section qui fixe les réglages a caché, et qui était visible : ce qui revient quand elle le rend."""
		self.ui = Ui_EventCard()
		self.ui.setupUi(self)
		ui = self.ui
		public_title.conceal(offered, ui.form, ui.public_name, ui.hiding)
		self.plug(ui.save, ui.cancel, ui.delete, ui.message, ui.duplicate)
		scrolling.separate(ui.top, ui.lists)
		self._build_session_announcement()
		for _value, text in PRIORITIES:
			ui.priority.addItem(text)
		for _mask, text in HIDINGS:
			ui.hiding.addItem(text)
		day_list = []
		for day in DAYS:
			day_list.append(getattr(ui, day))
		self.days = day_list
		# Les cases des jours, dans l'ordre de la semaine, du lundi ou du dimanche ; self.days reste dans celui de
		# datetime.weekday() (https://github.com/dascritch/machincast/issues/762).
		for index in week.ordered_days():
			ui.day_layout.removeWidget(self.days[index])
		for position, index in enumerate(week.ordered_days()):
			ui.day_layout.insertWidget(position, self.days[index])
		self.read_end_of_list = "replay"
		"""La fin de liste lue, ou celle des fiches vierges : celle que reprend le choix dégrisé."""
		self.next_day = QLabel(NEXT_DAY, ui.grid_group)
		"""À côté de « Fin » d'un événement qui revient : sa fin est le lendemain de son début
		(https://github.com/dascritch/machincast/issues/671)."""
		self.next_day.setObjectName("next_day")
		self.next_day.hide()
		ui.grid_layout.addWidget(self.next_day, 1, 2)
		self._name = ""
		buttons = Buttons(
			{
				"sound": ui.add_sounds,
				"bank": ui.add_banks,
				"sequence": ui.add_sequences,
				"feed": ui.add_feeds,
			},
			ui.remove_item,
			ui.raise_,
			ui.go_down,
		)
		self.items = ItemList(self, list_ports(connection, self.category), ui.items, buttons, REPETITION, ui.item_group)
		self.items.changed.connect(self._modify)
		self.items.changed.connect(self._warn)
		self.items.loaded.connect(self._warn)
		ui.internal_name.textChanged.connect(self._modify)
		ui.public_name.textChanged.connect(self._modify)
		ui.hiding.currentIndexChanged.connect(self._modify)
		ui.priority.currentIndexChanged.connect(self._grid)
		ui.priority.currentIndexChanged.connect(self._modify)
		ui.priority.currentIndexChanged.connect(self._warn)
		ui.has_start.toggled.connect(self._grid)
		ui.has_start.toggled.connect(self._modify)
		ui.has_end.toggled.connect(self._tick_end)
		ui.has_end.toggled.connect(self._follow_start)
		ui.has_end.toggled.connect(self._grid)
		ui.has_end.toggled.connect(self._modify)
		ui.has_end.toggled.connect(self._warn)
		for value, text in END_OF_LIST:
			ui.end_of_list.addItem(text, value)
		# Prêter son nom n'est pas une anomalie, même sans liste : le choix le dit, sans avertir
		# (https://github.com/dascritch/machincast/issues/669).
		ui.end_of_list.setItemData(ui.end_of_list.findData("lend_name"), LENDS_NAME, Qt.ItemDataRole.ToolTipRole)
		ui.end_of_list.currentIndexChanged.connect(self._end_of_list)
		ui.end_of_list.currentIndexChanged.connect(self._modify)
		ui.end_of_list.currentIndexChanged.connect(self._warn)
		ui.end_fallback.currentIndexChanged.connect(self._modify)
		ui.stream_fallback.currentIndexChanged.connect(self._modify)
		ui.priority.currentIndexChanged.connect(self._end_of_list)
		ui.has_end.toggled.connect(self._end_of_list)
		self.items.changed.connect(self._end_of_list)
		self.items.loaded.connect(self._end_of_list)
		for field in (ui.start, ui.end):
			field.dateTimeChanged.connect(self._follow_start)
			field.dateTimeChanged.connect(self._modify)
		for day in self.days:
			day.toggled.connect(self._modify)
			day.toggled.connect(self._hour_only)
			day.toggled.connect(self._follow_start)
			day.toggled.connect(self._tell_days)
			# Un clic seulement : le chargement d'un événement coche ses jours sans déplacer ses dates.
			day.clicked.connect(self._align_first_occurrence)
		ui.start.dateTimeChanged.connect(self._tell_days)
		ui.has_start.toggled.connect(self._tell_days)
		self.load()

	def place_section(self, section: CardSection) -> None:
		"""À côté de la liste ; son grid_widget sous les jours de la récurrence ; elle peut cacher la liste."""
		self.ui.lists.insertWidget(0, section)
		placed: list[QWidget] = []
		under_days = section.grid_widget()
		self._under_days(under_days)
		if under_days is not None:
			placed.append(under_days)
		self.section_widgets[id(section)] = placed
		section.replaces_items.connect(self._replace_items)
		section.modified_grid.connect(self.restored_session.emit)
		section.replaces_settings.connect(lambda replaced: self._replace_settings(section, replaced))
		replacement = section.grid_replacement()
		if replacement is not None:
			self._replacing_grid(replacement)
			placed.append(replacement)
			section.replaces_grid.connect(lambda replaced: self._replace_grid(replacement, replaced))

	def _replacing_grid(self, widget: QWidget) -> None:
		"""Ce qu'une section met à la place de l'encadré de la grille, à côté de lui, caché tant qu'elle ne le
		demande pas."""
		widget.setParent(self)
		widget.hide()
		top = self.ui.top
		top.insertWidget(top.indexOf(self.ui.grid_group) + 1, widget)

	def _replace_grid(self, widget: QWidget, replaced: bool) -> None:  # noqa: FBT001  # le booléen du signal
		"""Vrai : le widget de la section prend la place de l'encadré de la grille, caché ; faux, l'encadré revient."""
		widget.setVisible(replaced)
		self.ui.grid_group.setVisible(not replaced)

	def _tell_days(self) -> None:
		"""Les jours de la récurrence cochés, et le jour du début, dits à chaque section
		(https://github.com/dascritch/machincast/issues/661)."""
		ticked = set()
		for index, day in enumerate(self.days):
			if day.isChecked():
				ticked.add(index)
		start = None
		if self.ui.has_start.isChecked():
			start = cast(date, self.ui.start.date().toPython())
		for section in self.sections:
			section.days_changed(frozenset(ticked))
			section.start_changed(start)

	def _under_days(self, widget: QWidget | None) -> None:
		"""Le widget d'une section, sous les jours de la récurrence : l'explication des dates descend d'une ligne."""
		if widget is None:
			return
		layout = self.ui.grid_layout
		explanation = self.ui.grid_explanation
		position = layout.getItemPosition(layout.indexOf(explanation))
		assert isinstance(position, tuple)
		row = int(position[0])
		layout.removeWidget(explanation)
		widget.setParent(self.ui.grid_group)
		layout.addWidget(widget, row, 0, 1, 2)
		layout.addWidget(explanation, row + 1, 0, 1, 2)

	def _replace_items(self, replaced: bool) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		"""Une section remplace la liste : la fiche n'avertit plus qu'elle est vide
		(https://github.com/dascritch/machincast/issues/661)."""
		self.list_replaced = replaced
		self._show_items()

	def _show_items(self) -> None:
		"""La liste, cachée quand une section la remplace, ou qu'une section fixe les réglages."""
		self.items_replaced = (self.list_replaced) or (self.settings_replaced is not None)
		self.ui.item_group.setVisible(not self.items_replaced)
		self._warn()

	def _replace_settings(self, section: CardSection, replaced: bool) -> None:  # noqa: FBT001  # le booléen du signal
		"""Une section fixe les réglages de l'événement : la fiche cache les lignes de son formulaire, sauf le nom
		interne, sa liste et les sections des autres plugins, qui ne s'écrivent plus ; rendus, ils reviennent tels
		qu'ils étaient (https://github.com/dascritch/machincast/issues/693)."""
		if (replaced) and (self.settings_replaced is None):
			self.settings_replaced = section
			self._hide_settings(section)
		if (not replaced) and (self.settings_replaced is section):
			self.settings_replaced = None
			for widget in self.hidden_by_settings:
				widget.show()
			for row in self.hidden_rows:
				self.ui.form.setRowVisible(row, True)
			self.hidden_by_settings = []
			self.hidden_rows = []
		self._show_items()

	def _hide_settings(self, kept: CardSection) -> None:
		form = self.ui.form
		for row in range(form.rowCount()):
			field = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
			own_name = (field is not None) and (field.widget() is self.ui.internal_name)
			if (not own_name) and (form.isRowVisible(row)):
				form.setRowVisible(row, False)
				self.hidden_rows.append(row)
		for other in self.sections:
			if other is not kept:
				for widget in (other, *self.section_widgets.get(id(other), [])):
					if not widget.isHidden():
						widget.hide()
						self.hidden_by_settings.append(widget)

	def writing_sections(self) -> list[CardSection]:
		"""Les sections qui s'écrivent : celle qui fixe les réglages, seule, quand il y en a une."""
		if self.settings_replaced is not None:
			return [self.settings_replaced]
		return list(self.sections)

	def title(self) -> str:
		if self.is_copy():
			return _("New event, copy of {name}").format(name=self._name)
		if self.identifier is None:
			return _("New event")
		return _("Event: {name}").format(name=self._name)

	def _priority(self) -> str:
		return (*PRIORITIES, BREAKING)[self.ui.priority.currentIndex()][0]

	def _offer_breaking(self, *, breaking: bool) -> None:
		"""Le choix de la priorité : les priorités qui se choisissent, et, pour un imprévu, le sien, grisé."""
		choice = self.ui.priority
		if (breaking) and (choice.count() == len(PRIORITIES)):
			choice.addItem(BREAKING[1])
		if (not breaking) and (choice.count() > len(PRIORITIES)):
			choice.removeItem(len(PRIORITIES))
		choice.setEnabled(not breaking)
		tooltip = ""
		if breaking:
			tooltip = BREAKING_TOOLTIP
		choice.setToolTip(tooltip)

	def _read(self) -> None:
		"""Lit l'événement en base, ou celui qu'il copie, sans ses dates ni ses jours ; un nouvel événement est une
		émission, sans dates."""
		# Une nouvelle fiche prend le masquage et la fin de liste des fiches vierges
		# (https://github.com/dascritch/machincast/issues/667).
		blank = preferences.blank_cards()
		masked = blank_cards.hiding(blank.event_hiding)
		event: tuple[object, ...] = ("", None, NEW, None, None, [], masked, blank.event_end_of_list, None, None)
		lu = self.lu()
		with self.connection.transaction():
			if lu is not None:
				line = queries.read_event(self.connection, lu)
				assert line is not None, f"événement {lu} absent"
				event = line
			fallbacks = queries.fallbacks(self.connection, lu)
			self.items.load(lu, copies=self.is_copy())
		name, public_name, priority, start, end, days, hiding, end_of_list, end_fallback, stream_fallback = event
		if self.is_copy():
			start, end, days = None, None, []
		ui = self.ui
		self._name = str(name)
		ui.internal_name.setText(self._name)
		if self.is_copy():
			ui.internal_name.setText(self.name_of_copy(self._name))
		ui.public_name.setText(str((public_name) or ("")))
		self._offer_breaking(breaking=priority == BREAKING[0])
		ui.priority.setCurrentIndex(rank_of((*PRIORITIES, BREAKING), priority))
		ui.hiding.setCurrentIndex(rank_of(HIDINGS, hiding))
		now = self.clock.now().replace(second=0, microsecond=0)
		departure = now
		if isinstance(start, datetime):
			departure = start
		# Une fin qui se coche part d'une heure après le début (_cocher_fin).
		arrival = departure
		if isinstance(end, datetime):
			arrival = end
		_show(ui.start, departure)
		_show(ui.end, arrival)
		# Chaque case met la grille à jour quand elle change d'état (toggled) : le début d'abord, qui permet le reste.
		ui.has_start.setChecked(isinstance(start, datetime))
		ui.has_end.setChecked(isinstance(end, datetime))
		ticked_list: set[str] = set()
		if isinstance(days, list):
			for day in days:
				ticked_list.add(str(day))
		for day_name, day in zip(DAYS, self.days, strict=True):
			day.setChecked(day_name in ticked_list)
		self._fill_fallbacks(fallbacks, end_of_list, end_fallback, stream_fallback)
		# Une priorité déjà choisie ne change pas l'index : l'avertissement ne suit pas de lui-même.
		self._grid()
		self._warn()
		self._end_of_list()
		self._announce_session()

	# ─── Session sautée (https://github.com/dascritch/machincast/issues/295) ───

	def _build_session_announcement(self) -> None:
		"""L'annonce, sous l'erreur de la fiche, cachée sans session sautée."""
		self.skipped_session = QFrame(self)
		self.skipped_session.setObjectName("skipped_session")
		self.skipped_session.setStyleSheet(SESSION_OUTLINE)
		self.skipped_session.setAccessibleName(_("Skipped session"))
		self.session_text = QLabel(self.skipped_session)
		self.session_text.setWordWrap(True)
		self.reinstate_session = QPushButton(REINSTATE, self.skipped_session)
		self.reinstate_session.clicked.connect(self._reinstate_session)
		line = QHBoxLayout(self.skipped_session)
		line.setContentsMargins(10, 6, 6, 6)
		line.addWidget(self.session_text, 1)
		line.addWidget(self.reinstate_session)
		self.skipped_session.hide()
		arrangement = self.layout()
		assert isinstance(arrangement, QBoxLayout)
		arrangement.insertWidget(arrangement.indexOf(self.error) + 1, self.skipped_session)
		self._session: Session | None = None

	def _put_back(self, identifier: int) -> None:
		super()._put_back(identifier)
		deletion.refuse_overlap(self.repository, identifier, self.clock.now())

	def _next_skipped(self) -> Session | None:
		"""Celle de l'événement en base ; aucune pour une fiche nouvelle, une copie, qui n'est pas en base, ou un
		événement supprimé."""
		if self.identifier is None:
			return None
		event = None
		for lu in self.repository.grid():
			if lu.id == self.identifier:
				event = lu
				break
		if event is None:
			return None
		return next_skipped(event, self.clock.now())

	def _announce_session(self) -> None:
		"""Montre la prochaine session sautée, et si elle se rétablit ; cache l'annonce sans session sautée."""
		now = self.clock.now()
		hindrance = None
		with self.connection.transaction():
			self._session = self._next_skipped()
			if self._session is not None:
				hindrance = self._hindrance(self._session, now)
		session = self._session
		if session is None:
			self.skipped_session.hide()
			return
		will_play = _("will not play")
		if started(session, now):
			will_play = _("does not play")
		self.session_text.setText(
			_("The session of {long_date} at {start:%H:%M} is skipped: it {will_play}.").format(
				long_date=long_date(session.start.date()), start=session.start, will_play=will_play
			)
		)
		self.reinstate_session.setEnabled(hindrance is None)
		self.reinstate_session.setToolTip(
			(hindrance) or (_("Reinstate the session: it will play again, without touching the fields of the form."))
		)
		self.skipped_session.show()

	def _hindrance(self, session: Session, now: datetime) -> str | None:
		"""Pourquoi la session ne se rétablit pas, comme au calendrier ; None si elle le peut. Dans une transaction."""
		if started(session, now):
			return STARTED
		found = overlapped(self.repository, session, now)
		if found is None:
			return None
		other, instant = found
		return _("“{name}”, of the same priority, took its place on {day_and_month} at {instant:%H:%M}.").format(
			name=other.name, day_and_month=day_and_month(instant.date()), instant=instant
		)

	def _reinstate_session(self) -> None:
		"""Rétablit la session annoncée, relue en base, sans toucher aux champs de la fiche ; ce qui l'empêche, apparu
		depuis l'annonce, s'affiche en erreur."""
		now = self.clock.now()
		with self.connection.transaction():
			session = self._next_skipped()
			if session is None:
				hindrance = None
			else:
				hindrance = self._hindrance(session, now)
				if hindrance is None:
					PostgresEventSessions(self.connection).reinstate(session)
		self._announce_session()
		if session is None:
			return
		if hindrance is not None:
			self.flag_error(_("Session not reinstated: {hindrance}").format(hindrance=hindrance))
			return
		name, day = session.event.name, session.start.date()
		self.restored_session.emit(
			_("Session of “{name}” of {day_and_month} at {start:%H:%M} reinstated.").format(
				name=name, day_and_month=day_and_month(day), start=session.start
			)
		)

	def prefill(self, preset: str, now: datetime) -> None:
		"""Une nouvelle fiche préremplie par le bouton d'une invitation
		(https://github.com/dascritch/machincast/issues/882) : « continuous », le fil musical ; « show », une émission
		régulière, de la prochaine heure pleine, chaque semaine ce jour-là ; rien d'autre, la fiche vierge."""
		ui = self.ui
		if preset == "continuous":
			ui.priority.setCurrentIndex(rank_of((*PRIORITIES, BREAKING), "background_programming"))
			ui.internal_name.setText(background_programming.NAME)
		if preset == "show":
			start = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
			self.plan(start, start + timedelta(hours=1))
			self.days[start.weekday()].setChecked(True)

	def plan(self, start: datetime, end: datetime) -> None:
		"""Les dates d'un nouvel événement demandé depuis le calendrier
		(https://github.com/dascritch/machincast/issues/36) : la fiche est modifiée, rien n'est enregistré avant
		« Enregistrer »."""
		ui = self.ui
		_show(ui.start, start.astimezone())
		_show(ui.end, end.astimezone())
		ui.has_start.setChecked(True)
		# Cocher les dates modifie la fiche (_modifier).
		ui.has_end.setChecked(True)

	def _grid(self) -> None:
		"""Ce qui se saisit de la grille : rien pour un événement de secours ; ni fin ni jours sans début."""
		ui = self.ui
		fallback = self._priority() == "fallback"
		if fallback:
			ui.has_start.setChecked(False)
		with_start = ui.has_start.isChecked()
		if not with_start:
			ui.has_end.setChecked(False)
			for day in self.days:
				day.setChecked(False)
		ui.has_start.setEnabled(not fallback)
		ui.start.setEnabled(with_start)
		ui.has_end.setEnabled(with_start)
		ui.end.setEnabled(ui.has_end.isChecked())
		for day in self.days:
			day.setEnabled(with_start)

	def _align_first_occurrence(self) -> None:
		"""La première occurrence va au premier jour coché de la semaine de son début, du premier jour de la semaine au
		dernier (https://github.com/dascritch/machincast/issues/762), à l'heure du début, s'il n'est pas encore passé ;
		sinon, au premier jour coché qui suit. La fin la suit
		(https://github.com/dascritch/machincast/issues/606) : posé le jeudi 4 depuis la grille, un lundi 1, puis coché
		le mercredi, l'événement commence le mercredi 3, et toutes ses sessions avec lui. Un début déjà passé, celui
		d'un événement enregistré avant, va au premier jour coché de sa semaine, sans sauter au présent."""
		ui = self.ui
		ticked = set()
		for index, day in enumerate(self.days):
			if day.isChecked():
				ticked.add(index)
		if (not ticked) or (not ui.has_start.isChecked()):
			return
		start = cast(datetime, ui.start.dateTime().toPython())
		now = self.clock.now().astimezone().replace(tzinfo=None)
		first = week.start(start.date())
		chosen = start.date()
		for offset in range(2 * len(self.days)):
			day = first + timedelta(days=offset)
			candidate = datetime.combine(day, start.time())
			if (day.weekday() in ticked) and ((start < now) or (candidate > now)):
				chosen = day
				break
		shift = (chosen - start.date()).days
		if shift == 0:
			return
		ui.start.setDateTime(ui.start.dateTime().addDays(shift))
		ui.end.setDateTime(ui.end.dateTime().addDays(shift))

	def _hour_only(self) -> None:
		"""Un jour de récurrence coché : « Début » et « Fin » ne montrent que l'heure, celle de chaque occurrence
		(https://github.com/dascritch/machincast/issues/535) ; sans jour, la date et l'heure de l'occurrence unique."""
		shown = DATE_AND_HOUR
		for day in self.days:
			if day.isChecked():
				shown = HOUR_ONLY
		for field in (self.ui.start, self.ui.end):
			field.setDisplayFormat(shown)

	def _follow_start(self) -> None:
		"""Un événement qui revient ne montre que l'heure de sa fin : avant celle du début, elle est celle du lendemain,
		« 00:00 le lendemain » comprise, moins de 24 heures après le début, et la fiche le dit à côté
		(https://github.com/dascritch/machincast/issues/671). Les dates ne changent qu'à l'enregistrement (_next_day)."""
		ui = self.ui
		shown = (self._recurring()) and (ui.has_end.isChecked()) and (ui.end.time() < ui.start.time())
		self.next_day.setVisible(shown)

	def _recurring(self) -> bool:
		recurring = False
		for day in self.days:
			if day.isChecked():
				recurring = True
		return recurring

	def _next_day(self, start: datetime | None, end: datetime | None) -> datetime | None:
		"""La fin d'un événement qui revient, à l'heure saisie, le jour de son début, ou le lendemain si elle ne suit pas
		son heure ; celle d'une occurrence unique, telle quelle."""
		if (not self._recurring()) or (start is None) or (end is None):
			return end
		# À l'heure murale du poste, comme ticked_date : un changement d'heure ne décale pas la fin.
		moved = datetime.combine(start.astimezone().date(), end.astimezone().time())
		if end.astimezone().time() < start.astimezone().time():
			moved += timedelta(days=1)
		return moved.astimezone()

	# ─── Fin de liste et secours (https://github.com/dascritch/machincast/issues/350) ───

	def _fill_fallbacks(
		self, fallbacks: list[tuple[object, ...]], end_of_list: object, end_fallback: object, stream_fallback: object
	) -> None:
		"""Les secours proposés, ceux de priorité secours qui ne sont pas supprimés, et les choix de l'événement."""
		ui = self.ui
		for combo, first in ((ui.end_fallback, CHOOSE_FALLBACK), (ui.stream_fallback, EACH_STREAM)):
			combo.blockSignals(True)
			combo.clear()
			combo.addItem(first, None)
			for identifier, fallback_name in fallbacks:
				combo.addItem(str(fallback_name), int(str(identifier)))
			combo.blockSignals(False)
		self.read_end_of_list = str(end_of_list)
		ui.end_of_list.setCurrentIndex(max(ui.end_of_list.findData(self.read_end_of_list), 0))
		ui.end_fallback.setCurrentIndex(max(ui.end_fallback.findData(end_fallback), 0))
		ui.stream_fallback.setCurrentIndex(max(ui.stream_fallback.findData(stream_fallback), 0))

	def _end_of_list(self) -> None:
		"""La fin de liste ne se choisit que pour une émission ou un spécial qui a une fin, grisée sinon sur
		« Rejouer la liste » ; son secours, que pour « Basculer vers un secours ». Le secours d'un stream tombé, que
		pour une liste qui a un stream. Dégrisée, elle reprend celle lue, ou celle des fiches vierges
		(https://github.com/dascritch/machincast/issues/667)."""
		ui = self.ui
		with_end = (self._priority() in ENDLESS_DOES_NOT_LOOP) and (ui.has_end.isChecked())
		if not with_end:
			ui.end_of_list.setCurrentIndex(0)
		if (with_end) and (not ui.end_of_list.isEnabled()):
			ui.end_of_list.setCurrentIndex(max(ui.end_of_list.findData(self.read_end_of_list), 0))
		ui.end_of_list.setEnabled(with_end)
		tooltip = WITHOUT_END
		if with_end:
			tooltip = ""
		ui.end_of_list.setToolTip(tooltip)
		ui.end_fallback.setEnabled((with_end) and (ui.end_of_list.currentData() == "fallback"))
		stream = self._has_stream()
		ui.stream_fallback.setEnabled(stream)
		tooltip = WITHOUT_STREAM
		if stream:
			tooltip = ""
		ui.stream_fallback.setToolTip(tooltip)

	def _has_stream(self) -> bool:
		"""Un stream dans la liste : un feed ajouté, ou un sonore de type stream, parmi les éléments pas encore lus
		compris (https://github.com/dascritch/machincast/issues/383)."""
		if self.items.tail_stream:
			return True
		sounds = []
		for line in self.items.lines():
			if line.data(0, CATEGORY) == "sound":
				if line.data(0, FEED) is not None:
					return True
				if line.data(0, ITEM) is not None:
					sounds.append(int(line.data(0, ITEM)))
		if sounds == []:
			return False
		with self.connection.transaction():
			return queries.any_stream(self.connection, sounds)

	def _tick_end(self) -> None:
		"""Une fin cochée qui ne suit pas le début part d'une heure après lui."""
		ui = self.ui
		if ui.end.dateTime() <= ui.start.dateTime():
			ui.end.setDateTime(ui.start.dateTime().addSecs(int(DEFAULT_DURATION.total_seconds())))

	def _warn(self) -> None:
		"""Un événement vide, selon sa priorité, ou une banque « ne pas répéter » appelée juste après elle-même : cet
		appel sera sauté. La liste boucle, sauf pour une émission ou un spécial sans fin."""
		loop = (self._priority() not in ENDLESS_DOES_NOT_LOOP) or (self.ui.has_end.isChecked())
		self.ui.warning.setText("\n".join(self.items.warnings(loop=loop)))
		empty = ""
		if (
			(self.items.lines() == [])
			and (self.ui.end_of_list.currentData() != "lend_name")
			and (not self.items_replaced)
		):
			empty = EMPTY_EVENT[self._priority()]
		if (self._priority() == "fallback") and (self._calls_stream()):
			empty = FALLBACK_NOT_LOCAL
		self.warn(empty)

	def _calls_stream(self) -> bool:
		"""La liste fait appel à un stream : un feed ajouté, ou un stream, directement, par une banque ou par une
		séquence (https://github.com/dascritch/machincast/issues/403)."""
		if self.items.tail_stream:
			return True
		ids: dict[str, list[int]] = {"sound": [], "bank": [], "sequence": []}
		for line in self.items.lines():
			if line.data(0, FEED) is not None:
				return True
			category = line.data(0, CATEGORY)
			if (category in ids) and (line.data(0, ITEM) is not None):
				ids[category].append(int(line.data(0, ITEM)))
		if ids == {"sound": [], "bank": [], "sequence": []}:
			return False
		return calls_stream(self.connection, ids["sound"], ids["bank"], ids["sequence"])

	def _write(self) -> int:
		ui = self.ui
		name = conform(ui.internal_name.text())
		if name == "":
			raise Refusal(_("The internal name is required."), ui.internal_name)
		if queries.name_taken(self.connection, name, self.identifier):
			raise Refusal(_("Another event is already called “{name}”.").format(name=name), ui.internal_name)
		priority = self._priority()
		self._align_first_occurrence()
		start, end = display.ticked_date(ui.has_start, ui.start), display.ticked_date(ui.has_end, ui.end)
		end = self._next_day(start, end)
		if (priority in ENDLESS_DOES_NOT_LOOP) and (start is None):
			raise Refusal(_("A show or a special has a start."), ui.priority, ui.has_start)
		if (start is not None) and (end is not None) and (end <= start):
			raise Refusal(_("The end must follow the start."), ui.has_start, ui.has_end)
		days = []
		for day_name, day in zip(DAYS, self.days, strict=True):
			if day.isChecked():
				days.append(day_name)
		if (priority == BREAKING[0]) and (days):
			raise Refusal(_("A breaking event does not repeat: no day is ticked."), *self.days)
		self._refuse_designated_fallback(priority)
		end_of_list = str(ui.end_of_list.currentData())
		end_fallback = None
		if end_of_list == "fallback":
			end_fallback = ui.end_fallback.currentData()
			if end_fallback is None:
				raise Refusal(_("Choose the fallback that follows the end of the list."), ui.end_of_list_caption)
		stream_fallback = None
		# isEnabledTo : la fiche est grisée pendant son enregistrement (https://github.com/dascritch/machincast/issues/382).
		if ui.stream_fallback.isEnabledTo(self):
			stream_fallback = ui.stream_fallback.currentData()
		values = (
			name,
			(conform(ui.public_name.text())) or (None),
			priority,
			start,
			end,
			days,
			HIDINGS[ui.hiding.currentIndex()][0],
			end_of_list,
			end_fallback,
			stream_fallback,
		)
		if self.identifier is None:
			identifier = queries.insert(self.connection, values)
		else:
			identifier = self.identifier
			queries.update(self.connection, identifier, values)
		self.items.write(identifier)
		return identifier

	def _check_written(self, identifier: int) -> None:
		"""Refuse un chevauchement avec un événement de même priorité (https://github.com/dascritch/machincast/issues/32),
		sur la grille relue dans la transaction de l'enregistrement : l'événement tel qu'écrit, avec ses sessions
		sautées et le rythme que lui donne un plugin, que sa section vient d'écrire
		(https://github.com/dascritch/machincast/issues/712). Un événement qu'un autre fait jouer, une émission d'un
		créneau en alternance, n'est pas dans la grille : il ne joue jamais son propre créneau, et ne chevauche rien
		(https://github.com/dascritch/machincast/issues/702)."""
		place = None
		others = []
		for planned in self.repository.grid():
			if planned.id == identifier:
				place = planned
			else:
				others.append(planned)
		if place is None:
			return
		found = overlap(place, others, since=self.clock.now())
		if found is not None:
			other, instant = found
			raise Refusal(
				_("Overlaps the event “{name}”, of the same priority, on {date}.").format(
					name=other.name, date=date_and_hour(instant)
				),
				self.ui.priority,
				self.ui.has_start,
				self.ui.has_end,
			)

	def _refuse_designated_fallback(self, priority: str) -> None:
		"""Un événement de secours qu'un stream désigne garde sa priorité."""
		if (self.identifier is None) or (priority == "fallback"):
			return
		streams = queries.streams_with_fallback(self.connection, self.identifier)
		events = queries.events_with_fallback(self.connection, self.identifier)
		if events != []:
			event_list = []
			for (event,) in events:
				event_list.append(_("“{event}”").format(event=event))
			names = ", ".join(event_list)
			raise Refusal(
				_("Events have this event as fallback: {names}. It stays of priority “Fallback”.").format(names=names),
				self.ui.priority,
			)
		if streams != []:
			stream_list = []
			for (stream,) in streams:
				stream_list.append(_("“{stream}”").format(stream=stream))
			names = ", ".join(stream_list)
			raise Refusal(
				_("Streams have this event as fallback: {names}. It stays of priority “Fallback”.").format(names=names),
				self.ui.priority,
			)

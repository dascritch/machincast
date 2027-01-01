"""Captures d'écran des plugins, dans leur répertoire illustrations/ (https://github.com/dascritch/machincast/issues/940).

« bin/Machin dev-screenshots » les refait après celles du guide (tests.screenshots) : la même démonstration, à la même
heure, avec tous les plugins livrés activés. Chacune se concentre sur ce que le plugin ajoute à l'interface, un champ,
un bloc, une entrée de menu, jamais sur toute la fenêtre. Seuls les plugins qui changent l'interface en ont : la liste
est CAPTURES.

L'onglet « Plugins » les montre à la hauteur de l'icône (machincast.interface.plugin_presentation.HEIGHT). Une capture
est donc le cadre d'une zone de l'écran, de cette hauteur au moins, enregistrée au double, pour un écran à haute
densité : <nom>.png en français, <nom>.en.png en anglais.
"""

import logging
import sys
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager, nullcontext
from datetime import timedelta
from pathlib import Path
from typing import Any

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QRegion
from PySide6.QtWidgets import (
	QAbstractItemView,
	QCheckBox,
	QComboBox,
	QFileDialog,
	QFormLayout,
	QGroupBox,
	QLineEdit,
	QListWidget,
	QMenu,
	QPushButton,
	QSpinBox,
	QTableView,
	QTableWidget,
	QToolButton,
	QTreeWidget,
	QWidget,
)

from machincast import created_files
from machincast.clock import FixedClock, SystemClock
from machincast.configuration import load as load_configuration
from machincast.database import url_yoyo
from machincast.i18n import _
from machincast.interface import sound_criteria
from machincast.interface.airplay_tab import AirplayScreen
from machincast.interface.calendar import Calendar
from machincast.interface.card import Card, CardSection
from machincast.interface.plugin_presentation import HEIGHT
from machincast.interface.plugins_page import PluginWindow
from machincast.interface.search import SearchScreen
from machincast.interface.simulation import SimulationScreen
from machincast.interface.table_formats import CSV, offered
from machincast.interface.timeline import Timeline
from machincast.interface.transitions import TransitionScreen
from machincast.plugins import schema
from tests import screenshots
from tests.database_fixtures import sample_database_parameters
from tests.screenshots import Demonstration, Opened

log = logging.getLogger(__name__)

RATIO = 2
"""Une capture a deux pixels par pixel d'écran, pour un écran à haute densité."""
MARGIN = 5
"""Autour des éléments ajoutés, en pixels d'écran."""
FRAME = "#9a9a9a"
WIDTH = 480
"""La largeur d'une zone, au plus, quand un champ est plus large que ce qu'il contient."""
WIDEST = 540
"""La largeur à l'écran, au plus, de la première capture d'un plugin, coupée à droite : elle tient à côté de l'icône,
sans défiler."""
SIZE = (1000, 1500)
"""La fenêtre principale : plus étroite que celle du guide, pour des blocs plus resserrés, et assez haute pour montrer
toute une fiche sans défiler."""

CAPTURES = {
	"alternation": ("screen-rotation", "screen-slot"),
	"api": ("screen-accounts",),
	"backup_reminder": ("screen-delays", "screen-reminder"),
	"bank_as_an_emoji": ("screen-name",),
	"breaking_feed": ("screen-menu", "screen-window"),
	"calendar": ("screen-export",),
	"cartwall": ("screen-buttons",),
	"color_the_banks": ("screen-airplay", "screen-colour"),
	"color_the_shows": ("screen-calendar", "screen-genres"),
	"crossfades": ("screen-tracks",),
	"feed": ("screen-list",),
	"live_recording": ("screen-settings",),
	"loudness_normalization": ("screen-bank", "screen-settings"),
	"metadata": ("screen-event", "screen-fields"),
	"php_implant": ("screen-implant",),
	"public_title": ("screen-event",),
	"push": ("screen-alerts", "screen-destination"),
	"push_bluesky": ("screen-destination",),
	"push_email": ("screen-destination",),
	"push_filesystem": ("screen-destination",),
	"push_mastodon": ("screen-destination",),
	"push_s3": ("screen-destination",),
	"push_samba": ("screen-destination",),
	"push_sftp": ("screen-destination",),
	"push_signal": ("screen-destination",),
	"push_slack": ("screen-destination",),
	"rerun": ("screen-event",),
	"rotation_audit": ("screen-intervals",),
	"simulation": ("screen-plays",),
	"spectrum_wave": ("screen-wave",),
	"spreadsheets": ("screen-formats",),
	"streaming": ("screen-destinations",),
	"tags": ("screen-sound", "screen-tag-search", "screen-vocabulary"),
	"timely_station_id": ("screen-event", "screen-settings"),
}
"""Les captures de chaque plugin qui change l'interface graphique, dans l'ordre de la galerie, celui de leurs noms."""

SENDING_MODES: dict[str, tuple[str, dict[str, str]]] = {
	"push_bluesky": ("bluesky", {"bluesky_handle": "radio-exemple.bsky.social", "bluesky_password": "secret"}),
	"push_email": ("email", {"email_host": "smtp.radio-exemple.test"}),
	"push_filesystem": ("local", {"local_directory": "/srv/www/antenne"}),
	"push_mastodon": ("mastodon", {"url": "https://mastodon.exemple.test", "mastodon_token": "secret"}),
	"push_s3": ("s3", {"url": "https://s3.exemple.test/radio/antenne", "s3_region": "fr-par"}),
	"push_samba": ("samba", {"url": "smb://nas.exemple.test/partage/antenne", "samba_username": "radio"}),
	"push_sftp": ("sftp", {"url": "sftp://sftp.exemple.test/antenne", "sftp_username": "radio"}),
	"push_signal": ("signal", {"signal_number": "+33 6 39 98 00 00", "signal_recipients": "+33 6 39 98 00 11"}),
	"push_slack": ("slack", {"slack_webhook": "secret"}),
}
"""Les modes d'envoi que des plugins ajoutent à « push » : le nom du mode, et des champs à montrer, avec leur contenu
(https://github.com/dascritch/machincast/issues/1152)."""

CONTACTS = (("Astreinte", "push_signal"), ("Canal technique", "push_slack"), ("Direction d'antenne", "push_email"))
"""Les contacts de l'onglet « Alertes » de « push », et le plugin qui leur écrit."""


ENGLISH = {
	"Astreinte": "On-call technician",
	"Canal technique": "Technical channel",
	"Direction d'antenne": "Station management",
	"presentation": "about",
	"Une matinale musicale et locale": "A musical and local morning show",
	"https://radio-exemple.test": "https://example-radio.test",
	"antenne@radio-exemple.test": "studio@example-radio.test",
	"grand-public": "main",
	"secours": "backup",
	"http://relais.radio-exemple.test:8000/antenne.mp3": "http://relay.example-radio.test:8000/live.mp3",
	"http://relais2.radio-exemple.test:8000/antenne.ogg": "http://relay2.example-radio.test:8000/live.ogg",
	"Mercredi soir": "Wednesday evening",
	"calme": "calm",
	"Ambiance": "Mood",
	"nappes": "ambient",
	"lent": "slow",
	"Pub": "Ads",
	"Jingle": "Jingle",
	"Secours": "Fallback",
	"Site web": "Website",
	"https://radio-exemple.test/antenne": "https://example-radio.test/live",
	"radio-exemple.bsky.social": "example-radio.bsky.social",
	"smtp.radio-exemple.test": "smtp.example-radio.test",
	"/srv/www/antenne": "/srv/www/antenna",
	"https://mastodon.exemple.test": "https://mastodon.example.test",
	"https://s3.exemple.test/radio/antenne": "https://s3.example.test/radio/antenna",
	"smb://nas.exemple.test/partage/antenne": "smb://nas.example.test/share/antenna",
	"sftp://sftp.exemple.test/antenne": "sftp://sftp.example.test/antenna",
}
"""Les textes ajoutés à la démonstration, en français, et leur traduction."""


def local(french: str) -> str:
	if screenshots.LANGUAGE == "fr":
		return french
	# Une région, un numéro ou un identifiant se dit pareil.
	return ENGLISH.get(french, french)


def path_of(root: Path, plugin: str, name: str, language: str = screenshots.LANGUAGE) -> Path:
	"""La place de cette capture dans cette langue."""
	suffix = ".png"
	if language != "fr":
		suffix = f".{language}.png"
	return root / plugin / "illustrations" / f"{name}{suffix}"


def around(window: QWidget, *widgets: QWidget, width: int = 0) -> QRect:
	"""La zone de la fenêtre qui contient ces éléments et leur marge ; coupée à « width » s'il est donné, pour un champ
	plus large que ce qu'il contient."""
	zone = QRect()
	for widget in widgets:
		zone = zone.united(QRect(widget.mapTo(window, QPoint(0, 0)), widget.size()))
	return trimmed(window, zone, width)


def rows(window: QWidget, table: QTableView, count: int, *widgets: QWidget, width: int = 0) -> QRect:
	"""La zone des premières lignes d'un tableau, sous son en-tête, et de ces éléments."""
	header = table.horizontalHeader()
	size = QSize(min(header.length(), table.width()), header.height() + table.rowViewportPosition(count - 1))
	size.setHeight(size.height() + table.rowHeight(count - 1))
	zone = QRect(table.mapTo(window, QPoint(0, 0)), size)
	for widget in widgets:
		zone = zone.united(QRect(widget.mapTo(window, QPoint(0, 0)), widget.size()))
	return trimmed(window, zone, width)


def last_item(window: QWidget, view: QAbstractItemView) -> int:
	"""Le bas de la dernière ligne de cette liste, avec la marge, dans la fenêtre."""
	model = view.model()
	bottom = view.visualRect(model.index(model.rowCount() - 1, 0)).bottomLeft()
	return view.viewport().mapTo(window, bottom).y() + MARGIN


def trimmed(window: QWidget, zone: QRect, width: int) -> QRect:
	zone = zone.adjusted(-MARGIN, -MARGIN, MARGIN, MARGIN)
	if (width > 0) and (zone.width() > width):
		zone.setWidth(width)
	return zone.intersected(window.rect())


def framed(window: QWidget, zone: QRect) -> QPixmap:
	"""Cette zone de la fenêtre, à la hauteur d'une capture, dans un cadre fin. La fenêtre se dessine à l'échelle qu'il
	faut : une petite zone est agrandie sans devenir floue."""
	scale = HEIGHT * RATIO / zone.height()
	taken = QPixmap(round(zone.width() * scale), HEIGHT * RATIO)
	taken.setDevicePixelRatio(scale)
	window.render(taken, QPoint(0, 0), QRegion(zone))
	taken.setDevicePixelRatio(1)
	painter = QPainter(taken)
	painter.setPen(QPen(QColor(FRAME), RATIO))
	painter.drawRect(taken.rect().adjusted(1, 1, -1, -1))
	painter.end()
	return taken


def fill(connection: screenshots.Connection, demonstration: Demonstration) -> None:
	"""Des réglages d'exemple, dans la base de test : des genres, des champs, des boutons, des destinations."""
	from machincast_cartwall.buttons import Fields
	from machincast_cartwall.buttons_postgres import PostgresButtons
	from machincast_color_the_shows.genres_postgres import PostgresGenres
	from machincast_metadata import fields
	from machincast_metadata.metadata_postgres import PostgresMetadata
	from machincast_streaming.destinations import OGG, Destination
	from machincast_streaming.streams_postgres import PostgresStreams
	from machincast_tags.sound_tags_postgres import PostgresSoundTags
	from machincast_tags.tag import Tag

	events = demonstration.events
	with connection.transaction():
		# Le nom d'une banque qui a son emoji, comme après l'enregistrement de sa fiche.
		connection.execute(
			"UPDATE banks SET internal_name = '🌙 ' || internal_name WHERE id = %s", (demonstration.banks["nuit"],)
		)
		events["mercredi"] = screenshots._un(
			connection,
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
			" VALUES (%s, 'show', '2026-10-07 20:00', '2026-10-07 21:00', '{wednesday}') RETURNING id",
			(local("Mercredi soir"),),
		)
		colours = PostgresGenres(connection)
		genres = {name: identifier for identifier, name, _colour in colours.genres()}
		for event, genre in (("matinale", "talk"), ("journal", "jazz"), ("marche", "reggae")):
			colours.write_genre(events[event], genres[genre])
		tags = [("calme", "Ambiance"), ("nappes", "Genre"), ("lent", "Tempo")]
		PostgresSoundTags(connection).write(
			demonstration.sounds["respiration"], [Tag(local(name), local(kind)) for name, kind in tags]
		)
		metadata = PostgresMetadata(connection)
		metadata.save(
			[
				fields.Field(local("presentation")),
				fields.Field("site", fields.URL, True, local("https://radio-exemple.test")),
				fields.Field("contact", fields.EMAIL, True, local("antenne@radio-exemple.test")),
			],
			None,
		)
		described = {local("presentation"): local("Une matinale musicale et locale")}
		metadata.write_values(events["matinale"], described)
		streams = PostgresStreams(connection)
		main = Destination(
			local("grand-public"), local("http://relais.radio-exemple.test:8000/antenne.mp3"), bitrate=192
		)
		backup = Destination(local("secours"), local("http://relais2.radio-exemple.test:8000/antenne.ogg"), format=OGG)
		for destination in (main, backup):
			streams.save(destination, None)
	with connection.transaction():
		buttons = PostgresButtons(connection)
		account = buttons.accounts()[0][0]
		for button in (
			Fields(local("Pub"), "#c62828", "insert_sequence", demonstration.sequence),
			Fields(local("Jingle"), "#2e7d32", "insert_bank", demonstration.banks["identifiant"]),
			Fields(local("Secours"), "#3a6ea5", "cut_by_fallback", events["secours"]),
		):
			buttons.add(account, button)


class Studio:
	"""Les captures des plugins, une méthode par plugin, sur la démonstration ouverte avec tous les plugins. Le module
	d'un plugin ne s'importe qu'une fois celui-ci chargé, dans la méthode qui s'en sert."""

	def __init__(self, opened: Opened, root: Path) -> None:
		self.window = opened.window
		self.connection = opened.connection
		self.audio = opened.audio
		self.configuration = opened.configuration
		self.demonstration = opened.demonstration
		self.root = root

	def take(self, plugin: str, name: str, window: QWidget, zone: QRect) -> None:
		screenshots.searched()
		screenshots.pause(0.2)
		if name == CAPTURES[plugin][0]:
			zone.setWidth(min(zone.width(), zone.height() * WIDEST // HEIGHT))
		path = path_of(self.root, plugin, name)
		path.parent.mkdir(parents=True, exist_ok=True)
		assert framed(window, zone).save(str(path), "PNG"), path
		log.info(f"capture : {path}")

	def exported(self, database: int, parameters: int) -> None:
		"""Les derniers exports de la démonstration, d'il y a ce nombre de jours : le bandeau du plugin « backup_reminder »
		ne se montre que sur ses captures."""
		now = SystemClock().now()
		names = []
		for days, extension in ((database, "sql"), (parameters, "toml")):
			names.append(f"/sauvegardes/machincast-{now - timedelta(days=days):%Y-%m-%dT%H-%M-%S}.{extension}\n")
		created_files.use(self.configuration)
		assert created_files.LIST is not None
		created_files.LIST.write_text("".join(names), encoding="utf-8")
		self.window.plugin_banners.refresh()

	def show(self) -> None:
		self.exported(0, 0)
		self.window.resize(*SIZE)
		self.window.show()
		screenshots.wait(lambda: self.window.home.ui.playback_state.text() == _("Broadcasting"))

	@contextmanager
	def card(self, category: str, identifier: int) -> Iterator[Card]:
		"""Une fiche de la démonstration, refermée ensuite sans l'enregistrer."""
		self.window._open(category, identifier, "")
		screenshots.pause(0.3)
		card = self.window.ui.tabs.currentWidget()
		assert isinstance(card, Card)
		try:
			yield card
		finally:
			# Relue, elle n'a plus de modification : sa fermeture ne demande rien.
			card.load()
			screenshots._close_tab(self.window)

	@contextmanager
	def settings(self, name: str) -> Iterator[PluginWindow]:
		"""La fenêtre de ce plugin."""
		(plugin,) = [offered for offered in self.window._offered_plugins() if offered.name == name]
		window = PluginWindow(plugin, self.window, load_configuration(self.configuration))
		window.show()
		screenshots.pause(0.3)
		try:
			yield window
		finally:
			window.close()
			window.deleteLater()

	def child[T: QWidget](self, parent: QWidget, category: type[T], name: str) -> T:
		found = parent.findChild(category, name)
		assert found is not None, name
		return found

	def section(self, card: Card, name: str) -> CardSection:
		"""La section d'un plugin dans la fiche."""
		(found,) = [section for section in card.sections if section.objectName() == name]
		return found

	# ─── Les captures ──────────────────────────────────────

	def alternation(self) -> None:
		"""« Créneau en alternance », et la rotation des émissions qui se le partagent."""
		with self.card("event", self.demonstration.events["mercredi"]) as card:
			section = self.section(card, "alternation")
			recurrence = self.child(card, QComboBox, "recurrence")
			recurrence.setCurrentIndex(recurrence.findData("slot"))
			candidates = self.child(section, QListWidget, "candidates")
			for row in range(candidates.count()):
				candidates.item(row).setCheckState(Qt.CheckState.Checked)
			boxes = [self.child(section, QComboBox, f"rotation_{rank}") for rank in (1, 2, 3)]
			for rank, box in enumerate(boxes):
				box.setCurrentIndex(1 + rank % 2)
			screenshots.pause(0.2)
			line = recurrence.parentWidget()
			assert line is not None
			self.take("alternation", "screen-slot", self.window, around(self.window, card.ui.monday, line, width=400))
			zone = around(self.window, *self.labelled(section, boxes), width=WIDTH)
			self.take("alternation", "screen-rotation", self.window, zone)

	def api(self) -> None:
		screenshots.show_kind(self.window, self.connection, "api")
		screenshots.pause(0.3)
		users = self.child(self.window, QTreeWidget, "users")
		zone = around(self.window, users, width=users.header().sectionPosition(3) + MARGIN)
		zone.setBottom(last_item(self.window, users))
		self.take("api", "screen-accounts", self.window, zone)
		screenshots._close_tab(self.window)

	def backup_reminder(self) -> None:
		self.exported(34, 41)
		screenshots.pause(0.2)
		self.take("backup_reminder", "screen-reminder", self.window, around(self.window, self.window.plugin_banners))
		with self.settings("backup_reminder") as window:
			delays = (self.child(window, QSpinBox, "first"), self.child(window, QSpinBox, "later"))
			group = delays[0].parentWidget()
			assert group is not None
			self.take("backup_reminder", "screen-delays", window, around(window, *self.labelled(group, delays)))
		self.exported(0, 0)

	def bank_as_an_emoji(self) -> None:
		with self.card("bank", self.demonstration.banks["nuit"]) as card:
			emoji = self.child(card, QToolButton, "emoji")
			field = emoji.parentWidget()
			assert field is not None
			tabs = self.window.ui.tabs.tabBar()
			zone = around(self.window, *self.labelled(card, [field]), width=WIDTH)
			zone.setTop(tabs.mapTo(self.window, tabs.rect().topLeft()).y())
			self.take("bank_as_an_emoji", "screen-name", self.window, zone)

	def breaking_feed(self) -> None:
		from machincast_breaking_feed.breakings_postgres import PostgresBreakings
		from machincast_breaking_feed.window import BreakingWindow

		self.window.broadcast_menu.aboutToShow.emit()
		menu = self.window.on_air_menu.fallback.parent()
		assert isinstance(menu, QMenu)
		menu.popup(self.window.mapToGlobal(QPoint(200, 60)))
		menu.setActiveAction(menu.actions()[-1])
		screenshots.pause(0.2)
		self.take("breaking_feed", "screen-menu", menu, menu.rect())
		menu.hide()
		requests = (lambda: None, lambda _text: None, lambda *_: None)
		window = BreakingWindow(
			lambda: nullcontext(PostgresBreakings(self.connection)),
			FixedClock(screenshots.NOW),
			self.audio,
			requests,
			self.window,
		)
		window.show()
		# Le vumètre, puis le message du feed, l'élargissent peu après son ouverture.
		screenshots.pause(1)
		zone = around(window, *self.labelled(window, [window.public_name]), window.feed, window.preview_button)
		self.take("breaking_feed", "screen-window", window, zone)
		window.close()
		window.deleteLater()

	def calendar(self) -> None:
		with self.settings("calendar") as window:
			shown = [self.attribute(window, name) for name in ("layout_choice", "names")]
			ticked = [self.attribute(window, name) for name in ("cancelled", "reruns")]
			self.take("calendar", "screen-export", window, around(window, *self.labelled(window, shown), *ticked))

	def cartwall(self) -> None:
		with self.settings("cartwall") as window:
			account = self.attribute(window, "account")
			buttons = self.child(window, QListWidget, "buttons")
			zone = around(window, *self.labelled(window, [account]), buttons)
			zone.setBottom(last_item(window, buttons))
			self.take("cartwall", "screen-buttons", window, zone)

	def color_the_banks(self) -> None:
		"""Les couleurs ne restent pas : les autres captures gardent leurs tableaux."""
		banks = self.demonstration.banks
		colours = {"identifiant": "#e07b39", "lourde": "#5b8def", "normale": "#8fd19e", "rare": "#f2c14e"}
		self.coloured({banks[bank]: colour for bank, colour in colours.items()})
		with self.card("bank", banks["lourde"]) as card:
			section: Any = self.section(card, "color_the_banks")
			section.written()
			fields = [self.child(card, QComboBox, "mode"), section.choice.parentWidget()]
			zone = around(self.window, *self.labelled(card, fields), width=WIDTH)
			self.take("color_the_banks", "screen-colour", self.window, zone)
		screenshots.show_kind(self.window, self.connection, "airplay")
		screenshots.pause(0.3)
		table = screenshots._screen(self.window, AirplayScreen).table
		for column in (0, 1, 2, 5, 6, 8, 9):
			table.setColumnHidden(column, True)
		self.take("color_the_banks", "screen-airplay", self.window, rows(self.window, table, 6))
		screenshots._close_tab(self.window)
		self.coloured({banks[bank]: "" for bank in colours})
		section.written()

	def coloured(self, colours: Mapping[int, str]) -> None:
		from machincast_color_the_banks.banks_postgres import PostgresColours

		with self.connection.transaction():
			for bank, colour in colours.items():
				PostgresColours(self.connection).write_colour(bank, colour)

	def color_the_shows(self) -> None:
		self.window._open_calendar()
		screenshots.pause(0.5)
		calendar = screenshots._screen(self.window, Calendar)
		zone = around(self.window, calendar.header, calendar.scrolling, width=620)
		zone.setHeight(150)
		self.take("color_the_shows", "screen-calendar", self.window, zone)
		screenshots._close_tab(self.window)
		with self.settings("color_the_shows") as window:
			table = self.child(window, QTableWidget, "genres")
			self.take("color_the_shows", "screen-genres", window, rows(window, table, 4))

	def feed(self) -> None:
		screenshots.show_kind(self.window, self.connection, "list:feed")
		screenshots.pause(0.3)
		screen = self.window.ui.tabs.currentWidget()
		assert screen is not None
		tabs = self.window.ui.tabs.tabBar()
		zone = rows(self.window, screen.findChildren(QTableView)[0], 1, tabs, width=WIDTH)
		self.take("feed", "screen-list", self.window, zone)

	def live_recording(self) -> None:
		"""Un feed coché, et un répertoire du poste ; rien ne s'enregistre."""
		with self.settings("live_recording") as window:
			window.resize(WIDTH, 0)
			sources = self.child(window, QListWidget, "sources")
			sources.item(0).setCheckState(Qt.CheckState.Checked)
			sources.setMaximumHeight(4 * sources.sizeHintForRow(0))
			directory = self.child(window, QLineEdit, "directory")
			directory.setText("/srv/studio")
			fields = (self.child(window, QWidget, name) for name in ("format", "rate", "estimate", "save"))
			window.adjustSize()
			screenshots.pause(0.2)
			zone = around(window, *self.labelled(window, [sources, directory, *fields]))
			self.take("live_recording", "screen-settings", window, zone)

	def loudness_normalization(self) -> None:
		with self.card("bank", self.demonstration.banks["lourde"]) as card:
			group = self.section(card, "loudness_normalization").findChildren(QGroupBox)[0]
			group.setMaximumWidth(WIDTH)
			screenshots.pause(0.2)
			self.take("loudness_normalization", "screen-bank", self.window, around(self.window, group))
		with self.settings("loudness_normalization") as window:
			shown = [self.attribute(window, name) for name in ("preset", "has_target", "ceiling")]
			zone = around(window, *self.labelled(window, shown))
			self.take("loudness_normalization", "screen-settings", window, zone)

	def metadata(self) -> None:
		with self.card("event", self.demonstration.events["matinale"]) as card:
			group = self.child(card, QGroupBox, "metadata_group")
			self.take("metadata", "screen-event", self.window, around(self.window, group, width=WIDTH))
		with self.settings("metadata") as window:
			window.resize(760, window.height())
			screenshots.pause(0.2)
			(table,) = window.findChildren(QTableWidget)
			self.take("metadata", "screen-fields", window, rows(window, table, 3))

	def php_implant(self) -> None:
		with self.settings("push") as window:
			tab = self.destinations(window)
			mode = self.child(tab, QComboBox, "transport")
			mode.setCurrentIndex(mode.findData("implant"))
			url = self.child(tab, QLineEdit, "url")
			url.setText(local("https://radio-exemple.test/antenne"))
			screenshots.pause(0.2)
			button = self.child(tab, QPushButton, "generate_implant")
			zone = around(window, *self.labelled(tab, [mode, url]), button)
			self.take("php_implant", "screen-implant", window, zone)

	def destinations(self, window: PluginWindow) -> Any:
		"""L'onglet « Destinations » de « push », sur une nouvelle destination."""
		push: Any = self.child(window, QWidget, "push")
		push.tabs.setCurrentWidget(push.destinations)
		push.destinations.create_destination(local("Site web"))
		return push.destinations

	def sending_mode(self, plugin: str) -> None:
		"""Une destination de « push » au mode d'envoi de ce plugin, et quelques-uns de ses champs."""
		mode, values = SENDING_MODES[plugin]
		with self.settings("push") as window:
			tab = self.destinations(window)
			box = self.child(tab, QComboBox, "transport")
			box.setCurrentIndex(box.findData(mode))
			shown: list[QWidget] = [box]
			for name, value in values.items():
				line = self.child(tab, QLineEdit, name)
				line.setText(local(value))
				line.setCursorPosition(0)
				shown.append(line)
			screenshots.pause(0.2)
			zone = around(window, *self.labelled(tab, shown))
			self.take(plugin, "screen-destination", window, zone)

	def public_title(self) -> None:
		with self.card("event", self.demonstration.events["matinale"]) as card:
			shown = [card.ui.public_name, card.ui.hiding]
			zone = around(self.window, *self.labelled(card, shown), width=WIDTH)
			self.take("public_title", "screen-event", self.window, zone)

	def alerts(self) -> None:
		"""L'onglet « Alertes » de « push » : trois contacts, et quand les prévenir."""
		from machincast_push.model import Destination

		with self.settings("push") as window:
			push: Any = self.child(window, QWidget, "push")
			with push.shared.open_push() as repository:
				for label, plugin in CONTACTS:
					mode = SENDING_MODES[plugin][0]
					repository.save_destination(Destination(mode, label=local(label), transport=mode), {}, None)
			push.alerts.reload()
			table = push.alerts.table
			for row, column in ((0, 2), (0, 3), (1, 2), (1, 3), (2, 2), (2, 4)):
				table.item(row, column).setCheckState(Qt.CheckState.Checked)
			table.setFixedHeight(table.horizontalHeader().height() + 3 * table.rowHeight(0) + 4)
			table.clearSelection()
			screenshots.pause(0.2)
			shown = [self.child(window, QWidget, name) for name in ("alerts_hint", "alerts_table", "new_contact")]
			self.take("push", "screen-alerts", window, around(window, *shown))

	def push(self) -> None:
		self.alerts()
		with self.settings("push") as window:
			tab = self.destinations(window)
			url = self.child(tab, QLineEdit, "url")
			url.setText(local("https://radio-exemple.test/antenne"))
			screenshots.pause(0.2)
			fields = [self.child(tab, QLineEdit, "label"), self.child(tab, QComboBox, "transport"), url]
			zone = around(window, *self.labelled(tab, fields))
			self.take("push", "screen-destination", window, zone)

	def rerun(self) -> None:
		with self.card("event", self.demonstration.events["marche"]) as card:
			section = self.section(card, "rerun")
			section.add_line()
			section.box.setMaximumWidth(700)
			# De quoi montrer son explication sur deux lignes, dans chaque langue et chaque style.
			section.box.setMinimumHeight(165)
			screenshots.pause(0.2)
			self.take("rerun", "screen-event", self.window, around(self.window, section.box))

	def rotation_audit(self) -> None:
		with self.settings("rotation_audit") as window:
			window.resize(760, window.height())
			table = self.child(window, QTableWidget, "rotations")
			screenshots.pause(0.2)
			self.take("rotation_audit", "screen-intervals", window, rows(window, table, 3))

	def simulation(self) -> None:
		screenshots.show_kind(self.window, self.connection, "simulation")
		screen = screenshots._screen(self.window, SimulationScreen)
		self.take(
			"simulation", "screen-plays", self.window, rows(self.window, screen.table, 2, screen.simulate, width=620)
		)
		screenshots._close_tab(self.window)

	def crossfades(self) -> None:
		screenshots.show_kind(self.window, self.connection, "transitions")
		screen = screenshots._screen(self.window, TransitionScreen)
		self.take("crossfades", "screen-tracks", self.window, around(self.window, screen.outgoing, screen.incoming))
		screenshots._close_tab(self.window)

	def spectrum_wave(self) -> None:
		with self.card("sound", self.demonstration.sounds["respiration"]) as card:
			timeline = card.findChild(Timeline)
			assert timeline is not None
			timeline.setMaximumWidth(380)
			screenshots.wait(lambda: (timeline.shape is not None) and (timeline.shape.finished))
			screenshots.wait(lambda: not timeline.is_drawing())
			self.take("spectrum_wave", "screen-wave", self.window, around(self.window, timeline))

	def spreadsheets(self) -> None:
		"""Les formats de la fenêtre d'enregistrement d'un export, ceux du plugin après le CSV. Celle de Qt : celle du
		bureau est un autre programme."""
		dialog = QFileDialog(self.window)
		dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
		dialog.setNameFilters([CSV.filter, *offered(self.window)])
		dialog.show()
		box = self.child(dialog, QComboBox, "fileTypeCombo")
		box.showPopup()
		screenshots.pause(0.3)
		choices = box.view().window()
		self.take("spreadsheets", "screen-formats", choices, choices.rect())
		box.hidePopup()
		dialog.close()
		dialog.deleteLater()

	def streaming(self) -> None:
		with self.settings("streaming") as window:
			window.resize(820, window.height())
			table = self.child(window, QTableWidget, "destinations")
			screenshots.pause(0.2)
			self.take("streaming", "screen-destinations", window, rows(window, table, 2))

	def tags(self) -> None:
		with self.card("sound", self.demonstration.sounds["respiration"]) as card:
			group = self.child(card, QGroupBox, "tags_group")
			group.setMaximumWidth(WIDTH)
			screenshots.pause(0.2)
			self.take("tags", "screen-sound", self.window, around(self.window, group))
		self.window._open_search("")
		search = self.window.ui.tabs.currentWidget()
		assert isinstance(search, SearchScreen)
		(tag,) = [found for found in sound_criteria.offered(search.field) if found.column == "tag"]
		dialog = sound_criteria.CriterionDialog(tag, search)
		search.filters.add(dialog.chosen())
		dialog.reject()
		screenshots.searched()
		around_pill = rows(self.window, search.table, 1, search.field, search.filters.bar)
		self.take("tags", "screen-tag-search", self.window, around_pill)
		screenshots._close_tab(self.window)
		with self.settings("tags") as window:
			tree = self.child(window, QTreeWidget, "vocabulary")
			tree.setMinimumHeight(tree.header().height() + 7 * tree.sizeHintForRow(0))
			option = self.child(window, QCheckBox, "file_genres")
			option.click()
			screenshots.pause(0.2)
			window.adjustSize()
			screenshots.pause(0.2)
			self.take("tags", "screen-vocabulary", window, around(window, tree, option))

	def timely_station_id(self) -> None:
		with self.card("event", self.demonstration.events["matinale"]) as card:
			box = self.child(card, QCheckBox, "regular_station_id")
			box.setChecked(True)
			zone = around(self.window, *self.labelled(card, [card.ui.stream_fallback]), box, width=WIDTH)
			self.take("timely_station_id", "screen-event", self.window, zone)
		with self.settings("timely_station_id") as window:
			shown = [self.attribute(window, name) for name in ("minimum", "maximum", "placement")]
			self.take("timely_station_id", "screen-settings", window, around(window, *self.labelled(window, shown)))

	def labelled(self, parent: QWidget, fields: Sequence[QWidget]) -> list[QWidget]:
		"""Ces champs, et leurs intitulés dans leur formulaire."""
		found = list(fields)
		for form in parent.findChildren(QFormLayout):
			for field in fields:
				label = form.labelForField(field)
				if label is not None:
					found.append(label)
		return found

	def attribute(self, window: PluginWindow, name: str) -> QWidget:
		"""Le champ de ce nom dans les réglages du plugin."""
		(settings,) = window.settings
		found = getattr(settings, name)
		assert isinstance(found, QWidget)
		return found

	def everything(self) -> None:
		self.show()
		for plugin in CAPTURES:
			if plugin in SENDING_MODES:
				self.sending_mode(plugin)
			else:
				getattr(self, plugin)()


@contextmanager
def migrated(directories: list[Path]) -> Iterator[None]:
	"""Les tables des plugins, dans la base de test, le temps des captures."""
	url = url_yoyo(*sample_database_parameters())
	applied = []
	try:
		for directory in directories:
			if schema.apply(url, directory) > 0:
				applied.append(directory)
		yield
	finally:
		for directory in applied:
			schema.cancel(url, directory)


def produce(root: Path) -> None:
	"""Les captures de CAPTURES, sous « root », le répertoire des plugins, sur la base de test déjà migrée."""
	directories = [path.parent for path in sorted((screenshots.ROOT / "plugins").glob("*/manifest.json"))]
	screenshots.ready_application()
	names = [directory.name for directory in directories]
	with migrated(directories), screenshots.opened_demonstration(names, fill) as opened:
		Studio(opened, root).everything()


def main(arguments: list[str]) -> int:
	"""Les captures dans la langue du processus, sous le répertoire donné : tests.screenshots le lance une fois par
	langue."""
	logging.basicConfig(level=logging.INFO, format="{message}", style="{")
	if not screenshots.prepare_database():
		return 1
	produce(Path(arguments[0]))
	return 0


if __name__ == "__main__":
	sys.exit(main(sys.argv[1:]))

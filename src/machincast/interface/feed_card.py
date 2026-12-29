"""Fiche d'un feed de stream (https://github.com/dascritch/machincast/issues/34, spec § 8.13).

Un feed est une adresse de flux réutilisable, souvent en ligne par intermittence : plusieurs streams peuvent le
suivre, et jouent son adresse (machincast.player.broadcast). La fiche s'ouvre dans un onglet de la fenêtre
(machincast.interface.window), depuis la liste des feeds, ou vide pour un nouveau feed.
Enregistrement, annulation et fermeture : machincast.interface.card.

- Le nom est obligatoire, propre au feed ; l'adresse est obligatoire. Les deux sont enregistrés sans les
  espaces qui les entourent. Une nouvelle adresse vaut pour tous les streams qui le suivent.
- La mémoire tampon, de 2 à 10 secondes, 2 par défaut (https://github.com/dascritch/machincast/issues/351) : le
  stream attend qu'elle soit pleine pour jouer. Elle vaut pour tous les streams qui suivent le feed, à leur prochain
  démarrage.
- « Pré-écoute… » (https://github.com/dascritch/machincast/issues/803) ouvre la fenêtre de pré-écoute sur le flux tel
  que la fiche le règle, même pas encore enregistré : son adresse et sa mémoire tampon (requested_source). Elle y montre
  la jauge de la mémoire tampon, et l'erreur d'une connexion ratée. Elle remplace le test du flux de la fiche.
- Un feed d'entrée audio (https://github.com/dascritch/machincast/issues/623), d'adresse « input: » suivie du
  périphérique, que seuls les Paramètres du service donnent, montre son périphérique, sans adresse,
  ni mémoire tampon ; sa pré-écoute capte l'entrée ; son nom se change dans les Paramètres du service
  (machincast.interface.input_feeds). Une entrée retirée de ces paramètres garde son feed, et la fiche le signale.
- L'authentification de son flux (https://github.com/dascritch/machincast/issues/804, machincast.shared.feed_access) :
  aucune, un compte et son mot de passe, ou un en-tête HTTP et sa valeur, « Authorization: Bearer … ». Le secret est
  chiffré en base par la clé parameters.key de machincast.toml (secrets_key, que la fenêtre donne) ; le champ vide,
  marqué « inchangé », garde celui en base, tant que la sorte ne change pas. L'œil à côté le révèle : le service
  installé, une fenêtre explique qu'il faut le mot de passe de la session, puis polkit le demande
  (org.machincast.reveal-secret) ; sans le service, il se révèle sans rien demander.
- Ses adresses de secours (https://github.com/dascritch/machincast/issues/805, machincast.shared.feed_access) : une
  liste éditable, ordonnée par les flèches. Machin player et la pré-écoute les essaient dans l'ordre quand l'adresse du
  feed ne donne aucun son, et restent sur la première qui en donne. Elles s'enregistrent sans les espaces qui les
  entourent, sans les vides ; une adresse d'entrée audio y est refusée.
- Les streams qui le suivent sont montrés ; ouvrir l'un d'eux ouvre sa fiche. Un feed qu'un stream suit ne se
  supprime pas (machincast.interface.deletion) : la base le refuserait aussi.
"""

import json
from collections.abc import Sequence
from datetime import timedelta

import psycopg
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QLineEdit, QListWidgetItem, QWidget

from machincast import service
from machincast.clock import Clock
from machincast.conformation import conform
from machincast.devices import INPUT_ADDRESS, input_device
from machincast.i18n import _
from machincast.interface import dialogs, display, icons
from machincast.interface.administrator import Administrator
from machincast.interface.card import Card, Refusal
from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.preview import Source
from machincast.interface.queries import feeds as queries
from machincast.interface.ui.feed_card import Ui_FeedCard
from machincast.service import REVEAL_SECRET_ACTION
from machincast.shared.feed_access import (
	BASIC,
	DEFAULT_HEADER,
	HEADER,
	NONE,
	SCOPE,
	Authentication,
	Stored,
	fallback_urls,
	stored,
	with_authentication,
	with_fallback_urls,
)
from machincast.shared.parameters import MissingSecretKey, WrongSecretKey
from machincast.shared.result import Err, Ok, Result
from machincast.shared.sealed import unseal

DEFAULT_BUFFER = 2
"""Secondes de mémoire tampon d'un nouveau feed, comme la valeur par défaut de feeds.buffer_duration."""
SOUND = Qt.ItemDataRole.UserRole
"""Rôle qui porte l'identifiant d'un stream, dans la liste des streams."""
INPUT_CAPTION = _("Audio input:")
NAMED_IN_SETTINGS = _("The name of an audio input changes in File → Broadcast service settings…, Audio page.")
RESERVED_ADDRESS = _(
	"An address starting with “{prefix}” is reserved for the audio inputs of the broadcast service settings."
)
RETIRED = _("Audio input removed from the broadcast service settings: its streams no longer play anything.")


KINDS = ((NONE, _("None")), (BASIC, _("Account and password")), (HEADER, _("HTTP header with a token")))
SECRET_CAPTIONS = {BASIC: _("&Password"), HEADER: _("&Value")}
SECRET_TOOLTIPS = {
	BASIC: _("The password of the account on the server of the stream"),
	HEADER: _("The value of the header, such as “Bearer” followed by the token"),
}
UNCHANGED = _("unchanged")
REVEAL_ICON = "view-reveal-symbolic"
REVEAL_EXPLANATION = _(
	"To reveal the secret of the feed, type the password of your session, the one you use to log in to this computer,"
	" in the window that opens next: not the password of the stream."
)
NOT_REVEALED = _("Secret not revealed: the password of the session was not given.")


PREVIEW = _("Listen to the stream of the feed as set here, even unsaved, on the pre-listen output, never on air")
NO_ADDRESS = _("Type the address of the feed to pre-listen to it")


class FeedCard(Card):
	category = "feed"
	CLOSES_AFTER_SAVE = True
	requested_source = Signal(object)
	"""« Pré-écoute… » : la source à pré-écouter, une machincast.interface.preview.Source
	(https://github.com/dascritch/machincast/issues/803)."""

	def __init__(
		self, connection: Connection, identifier: int | None, clock: Clock, parent: QWidget | None = None
	) -> None:
		super().__init__(card_ports(connection, self.category), identifier, clock, parent)
		self.connection = connection
		self.ui = Ui_FeedCard()
		self.ui.setupUi(self)
		self.plug(self.ui.save, self.ui.cancel, self.ui.delete, self.ui.message)
		self._name = ""
		self.device: str | None = None
		"""Le périphérique d'un feed d'entrée audio ; None pour un feed d'adresse."""
		self.configured: tuple[str, ...] | None = None
		"""Les périphériques des entrées des Paramètres du service, quand la fenêtre les donne (show_inputs)."""
		self.secrets_key: str | None = None
		"""La clé parameters.key de machincast.toml, que la fenêtre donne : elle chiffre et déchiffre le secret de
		l'authentification (https://github.com/dascritch/machincast/issues/804)."""
		self._stored = Stored()
		"""L'authentification en base, son secret chiffré."""
		ui = self.ui
		for kind, label in KINDS:
			ui.authentication.addItem(label, kind)
		ui.reveal.setIcon(QIcon.fromTheme(REVEAL_ICON))
		self.administrator = Administrator(self, REVEAL_SECRET_ACTION)
		self.administrator.decided.connect(lambda allowed: self._revealed(allowed=allowed))
		ui.reveal.toggled.connect(lambda checked: self._reveal(checked=checked))
		ui.authentication.currentIndexChanged.connect(self._show_authentication)
		ui.authentication.currentIndexChanged.connect(self._modify)
		for field in (ui.user, ui.header, ui.secret):
			field.textChanged.connect(self._modify)
		self.ui.preview.setIcon(icons.icon("preview"))
		self.ui.preview.clicked.connect(self._preview)
		self.ui.name.textChanged.connect(self._modify)
		self.ui.url.textChanged.connect(self._modify)
		self.ui.url.textChanged.connect(self.follow_preview)
		self.ui.buffer.valueChanged.connect(self._show_buffer)
		self.ui.buffer.valueChanged.connect(self._modify)
		self.ui.streams.itemActivated.connect(self._open_stream)
		ui.fallback_urls.itemChanged.connect(self._modify)
		ui.add_fallback.clicked.connect(self.add_fallback)
		ui.remove_fallback.clicked.connect(self.remove_fallback)
		ui.raise_fallback.clicked.connect(lambda: self.move_fallback(-1))
		ui.lower_fallback.clicked.connect(lambda: self.move_fallback(1))
		self.load()

	def title(self) -> str:
		if self.identifier is None:
			return _("New feed")
		return _("Feed: {name}").format(name=self._name)

	def _read(self) -> None:
		marks: tuple[object, ...] = ("", "", timedelta(seconds=DEFAULT_BUFFER), {})
		streams: list[tuple[object, ...]] = []
		with self.connection.transaction():
			if self.identifier is not None:
				line = queries.read_feed(self.connection, self.identifier)
				assert line is not None, f"feed {self.identifier} absent"
				marks = line
				streams = queries.streams(self.connection, self.identifier, str(marks[1]))
		name, url, buffer, properties = marks
		self._show_stored(stored(properties))
		self._show_fallbacks(fallback_urls(properties))
		self._name = str(name)
		self.device = input_device(url)
		self.ui.name.setText(self._name)
		self.ui.url.setText((self.device) or (str(url)))
		self._show_kind()
		if isinstance(buffer, timedelta):
			self.ui.buffer.setValue(round(buffer.total_seconds()))
		self._show_buffer()
		self.follow_preview()
		self.ui.streams.clear()
		for identifier, title in streams:
			item = QListWidgetItem(str(title))
			item.setData(SOUND, int(str(identifier)))
			self.ui.streams.addItem(item)

	def _show_kind(self) -> None:
		"""Un feed d'entrée audio : son périphérique à la place de l'adresse, sans mémoire tampon ni test."""
		of_input = self.device is not None
		for widget in (
			self.ui.buffer_caption,
			self.ui.buffer,
			self.ui.buffer_value,
			self.ui.buffer_explanation,
			self.ui.authentication_group,
			self.ui.fallback_group,
		):
			widget.setVisible(not of_input)
		self.ui.name.setReadOnly(of_input)
		self.ui.url.setReadOnly(of_input)
		if of_input:
			self.ui.url_caption.setText(INPUT_CAPTION)
			self.ui.name.setToolTip(NAMED_IN_SETTINGS)
		self._show_retirement()

	def show_inputs(self, devices: Sequence[str]) -> None:
		"""Les périphériques des entrées des Paramètres du service : une entrée qui n'y est plus est signalée."""
		self.configured = tuple(devices)
		self._show_retirement()

	def _show_retirement(self) -> None:
		retired = (self.device is not None) and (self.configured is not None) and (self.device not in self.configured)
		if retired:
			self.warn(RETIRED)
		else:
			self.warn("")

	def _write(self) -> int:
		if (self.device is not None) and (self.identifier is not None):
			# Son nom se change dans les Paramètres du service ; rien d'autre ne s'y règle.
			return self.identifier
		name = conform(self.ui.name.text())
		url = self.ui.url.text().strip()
		if name == "":
			raise Refusal(_("The name is required."), self.ui.name)
		if queries.name_taken(self.connection, name, self.identifier):
			raise Refusal(_("Another feed is already called “{name}”.").format(name=name), self.ui.name)
		if url == "":
			raise Refusal(_("The address is required."), self.ui.url)
		if input_device(url) is not None:
			raise Refusal(RESERVED_ADDRESS.format(prefix=INPUT_ADDRESS), self.ui.url)
		wanted = self.wanted_authentication()
		self._check_authentication(wanted)
		fallbacks = self.fallbacks()
		for fallback in fallbacks:
			if input_device(fallback) is not None:
				raise Refusal(RESERVED_ADDRESS.format(prefix=INPUT_ADDRESS), self.ui.fallback_urls)
		buffer = timedelta(seconds=self.ui.buffer.value())
		feed = self.identifier
		if feed is None:
			feed = queries.insert(self.connection, name, url, buffer)
		else:
			queries.update(self.connection, feed, name, url, buffer)
		self._write_properties(feed, wanted, fallbacks)
		return feed

	def _show_buffer(self) -> None:
		self.ui.buffer_value.setText(_("{seconds} s").format(seconds=self.ui.buffer.value()))

	# ─── Authentification (https://github.com/dascritch/machincast/issues/804) ───

	def _show_stored(self, found: Stored) -> None:
		self._stored = found
		ui = self.ui
		ui.authentication.setCurrentIndex(max(ui.authentication.findData(found.kind), 0))
		ui.user.setText(found.user)
		ui.header.setText(found.header)
		ui.secret.clear()
		self._hide_secret()
		self._show_authentication()

	def kind(self) -> str:
		return str((self.ui.authentication.currentData()) or (NONE))

	def _show_authentication(self) -> None:
		"""Le compte pour un mot de passe, le nom de l'en-tête pour un jeton, et le secret pour les deux ; « inchangé »
		quand la base en a un de la même sorte."""
		ui = self.ui
		kind = self.kind()
		rows: tuple[tuple[tuple[QWidget, ...], bool], ...] = (
			((ui.user_caption, ui.user), kind == BASIC),
			((ui.header_caption, ui.header), kind == HEADER),
			((ui.secret_caption, ui.secret, ui.reveal), kind != NONE),
		)
		for widgets, shown in rows:
			for widget in widgets:
				widget.setVisible(shown)
		if kind == NONE:
			return
		ui.secret_caption.setText(SECRET_CAPTIONS[kind])
		ui.secret.setToolTip(SECRET_TOOLTIPS[kind])
		ui.secret.setPlaceholderText("")
		if self._kept_secret():
			ui.secret.setPlaceholderText(UNCHANGED)

	def _kept_secret(self) -> bool:
		"""Le champ du secret vide garde celui en base : il y en a un, de la même sorte."""
		return (self._stored.sealed is not None) and (self._stored.kind == self.kind())

	def wanted_authentication(self) -> Authentication | None:
		"""L'authentification telle que la fiche la règle, son secret tel que saisi ; None : aucune."""
		ui = self.ui
		kind = self.kind()
		if kind == NONE:
			return None
		header = (ui.header.text().strip()) or (DEFAULT_HEADER)
		return Authentication(kind, ui.user.text().strip(), header, ui.secret.text())

	def _check_authentication(self, wanted: Authentication | None) -> None:
		if wanted is None:
			return
		if (wanted.kind == BASIC) and (wanted.user == ""):
			raise Refusal(_("The account is required."), self.ui.user)
		if (wanted.secret == "") and (not self._kept_secret()):
			raise Refusal(_("The secret is required."), self.ui.secret)

	def _write_properties(self, feed: int, wanted: Authentication | None, fallbacks: tuple[str, ...]) -> None:
		"""L'authentification et les adresses de secours, dans les propriétés du feed, sans toucher aux autres."""
		line = queries.properties(self.connection, feed)
		current = {}
		if (line is not None) and (isinstance(line[0], dict)):
			current = line[0]
		try:
			written = with_authentication(self.connection, current, wanted, self.secrets_key)
		except MissingSecretKey as error:
			raise Refusal(str(error), self.ui.secret) from error
		queries.write_properties(self.connection, feed, json.dumps(with_fallback_urls(written, fallbacks)))

	def _stored_secret(self) -> Result[str, WrongSecretKey]:
		"""Le secret en base, déchiffré par la clé : Ok vide sans lui ou sans clé, Err pour une clé qui ne le déchiffre pas."""
		if not self._kept_secret():
			return Ok("")
		with self.connection.transaction():
			return unseal(self.connection, self._stored.sealed, self.secrets_key, SCOPE)

	def _secret_or_none(self) -> str | None:
		"""Le secret en base, ou None après un avertissement quand la base ou la clé le refusent."""
		try:
			outcome = self._stored_secret()
		except psycopg.Error as error:
			self.warn(str(error))
			return None
		match outcome:
			case Ok(value=secret):
				return secret
			case Err(error=refusal):
				self.warn(str(refusal))
				return None

	def _reveal(self, *, checked: bool) -> None:
		"""Masque le secret, ou le révèle : le service installé, avec le mot de passe de la session, que polkit
		demande après une explication."""
		if not checked:
			self.ui.secret.setEchoMode(QLineEdit.EchoMode.Password)
			return
		if not service.read_state().installed:
			self._revealed(allowed=True)
			return
		if not dialogs.confirm_action(self, _("Reveal the secret"), REVEAL_EXPLANATION, _("Continue")):
			self._hide_secret()
			return
		self.administrator.ask()

	def _revealed(self, *, allowed: bool) -> None:
		if not allowed:
			self._hide_secret()
			self.warn(NOT_REVEALED)
			return
		if self.ui.secret.text() == "":
			secret = self._secret_or_none()
			if secret is None:
				self._hide_secret()
				return
			self.ui.secret.blockSignals(True)
			self.ui.secret.setText(secret)
			self.ui.secret.blockSignals(False)
		self.ui.secret.setEchoMode(QLineEdit.EchoMode.Normal)

	def _hide_secret(self) -> None:
		ui = self.ui
		ui.reveal.blockSignals(True)
		ui.reveal.setChecked(False)
		ui.reveal.blockSignals(False)
		ui.secret.setEchoMode(QLineEdit.EchoMode.Password)

	def _source_authentication(self) -> Authentication | None:
		"""L'authentification de la pré-écoute : le secret saisi, sinon celui en base, déchiffré si possible."""
		wanted = self.wanted_authentication()
		if (wanted is None) or (wanted.secret != ""):
			return wanted
		secret = self._secret_or_none()
		if secret is None:
			secret = ""
		return Authentication(wanted.kind, wanted.user, wanted.header, secret)

	def source(self) -> Source | None:
		"""Le flux tel que la fiche le règle, même pas encore enregistré ; None sans adresse."""
		title = (conform(self.ui.name.text())) or (_("New feed"))
		if self.device is not None:
			return Source(title, INPUT_ADDRESS + self.device, True, None, input_device=self.device)
		address = self.ui.url.text().strip()
		if address == "":
			return None
		return Source(
			title,
			address,
			True,
			None,
			buffer=float(self.ui.buffer.value()),
			authentication=self._source_authentication(),
			fallback_urls=self.fallbacks(),
		)

	# ─── Adresses de secours (https://github.com/dascritch/machincast/issues/805) ───

	def _show_fallbacks(self, urls: tuple[str, ...]) -> None:
		self.ui.fallback_urls.clear()
		for url in urls:
			self._append_fallback(url)

	def _append_fallback(self, url: str) -> QListWidgetItem:
		item = QListWidgetItem(url)
		item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
		self.ui.fallback_urls.addItem(item)
		return item

	def fallbacks(self) -> tuple[str, ...]:
		"""Les adresses de secours telles que la fiche les règle, dans l'ordre, sans les espaces ni les vides."""
		urls = []
		listing = self.ui.fallback_urls
		for row in range(listing.count()):
			url = listing.item(row).text().strip()
			if url != "":
				urls.append(url)
		return tuple(urls)

	def add_fallback(self) -> None:
		"""Une adresse vide en fin de liste, prête à saisir."""
		item = self._append_fallback("")
		self.ui.fallback_urls.setCurrentItem(item)
		self.ui.fallback_urls.editItem(item)
		self._modify()

	def remove_fallback(self) -> None:
		listing = self.ui.fallback_urls
		row = listing.currentRow()
		if row < 0:
			return
		listing.takeItem(row)
		self._modify()

	def move_fallback(self, offset: int) -> None:
		"""L'adresse choisie, essayée plus tôt (-1) ou plus tard (1)."""
		listing = self.ui.fallback_urls
		row = listing.currentRow()
		target = row + offset
		if (row < 0) or (target < 0) or (target >= listing.count()):
			return
		item = listing.takeItem(row)
		listing.insertItem(target, item)
		listing.setCurrentRow(target)
		self._modify()

	def _preview(self) -> None:
		source = self.source()
		if (source is not None) and (not display.disabled_preview()):
			self.requested_source.emit(source)

	def follow_preview(self) -> None:
		"""« Pré-écoute… » demande une adresse, et sert sauf sur l'entrée « Sortie factice » de la pré-écoute
		(https://github.com/dascritch/machincast/issues/339)."""
		ready = (self.device is not None) or (self.ui.url.text().strip() != "")
		tooltip = PREVIEW
		if not ready:
			tooltip = NO_ADDRESS
		display.set_preview(self.ui.preview, active=ready, tooltip=tooltip)

	def _open_stream(self, item: QListWidgetItem) -> None:
		self.requested_opening.emit("sound", int(item.data(SOUND)), item.text())

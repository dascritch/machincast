"""La fiche d'une destination de la diffusion en stream (https://github.com/dascritch/machincast/issues/797).

Une fiche par destination, plutôt qu'une ligne à éditer dans le tableau de la fenêtre :

- son nom, et si elle est active, une case à cocher ;
- son adresse, que le texte d'attente montre au format attendu, http(s)://relais:port/point ;
- le compte de la source, « source » le plus souvent, proposé pour une nouvelle destination ;
- son mot de passe, masqué : le champ vide garde celui en base. L'œil à côté le révèle ; le service installé, polkit
  demande d'abord le mot de passe de la session (org.machincast.reveal-secret), et une fenêtre explique que ce n'est pas
  celui du stream. Sans le service, il se révèle sans rien demander ;
- son format, parmi ceux dont l'encodeur GStreamer est installé ;
- son débit, toujours constant (CBR), parmi BITRATES ; un débit hors de la liste, réglé par Ansible, reste proposé ;
- son nom public, vide : le texte public de la radio, que montre le texte d'attente ;
- en MP3 et en AAC, si ses titres partent translittérés en ISO-8859-1, une case à cocher, cachée en Ogg Vorbis, dont le
  titre est dans le flux (https://github.com/dascritch/machincast/issues/813).

- son URL de sortie, facultative, où les auditeurs écoutent le flux : proposée d'après l'adresse d'envoi, selon les
  réglages par défaut d'Icecast, tant qu'on n'y a pas touché (https://github.com/dascritch/machincast/issues/822) ;
- après un refus du relais, erreur 4xx, le nombre de tentatives et leur délai, 3 et 30 secondes par défaut ; après une
  panne, le délai entre deux essais, 60 secondes par défaut (https://github.com/dascritch/machincast/issues/1115) ;
- « Alerter les échecs dans l'interface », une case à cocher : le bandeau de l'interface montre les échecs et les
  reconnexions de ce flux.

« Tester la connexion » ouvre une source sur le relais, sans rien envoyer, puis la ferme ; le test ne bloque pas
l'interface. « Tester la diffusion », grisé sans URL de sortie valable, ouvre l'application de l'environnement qui
écoute le flux s'il est déjà ouvert ; sinon, envoie un blanc et le titre « Test de diffusion » au relais, vérifie qu'ils
arrivent à l'écoute, puis ferme (machincast_streaming.broadcast_test). « Enregistrer » vérifie la destination, puis, si elle n'a pas été testée depuis sa dernière modification,
propose de la tester d'abord ; sinon, il l'écrit en base, au rôle machincast_interface, le mot de passe chiffré par la
clé parameters.key de machincast.toml.
"""

import threading
from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDialog,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QSpinBox,
	QToolButton,
	QVBoxLayout,
	QWidget,
)

from machincast import service
from machincast.interface import dialogs, forms
from machincast.interface.administrator import Administrator
from machincast.plugins.repository import Opener, Unreachable
from machincast.service import REVEAL_SECRET_ACTION
from machincast.shared import parameters
from machincast_streaming import broadcast_test, encoding, icecast
from machincast_streaming.destinations import (
	BITRATES,
	CBR,
	DEFAULT_USER,
	FORMATS,
	MP3,
	Destination,
	default_output_url,
	refusal,
	valid_output_url,
)
from machincast_streaming.streams_repository import PasswordLost, StreamsRepository
from machincast_streaming.texts import t

ADDRESS_EXAMPLE = "https://relais.example:8000/radio.mp3"
"""Le format attendu de l'adresse, en texte d'attente."""
REVEAL_ICON = "view-reveal-symbolic"
"""L'œil du thème, qui révèle le mot de passe ; sans lui, le bouton montre REVEAL_TEXT."""
REVEAL_TEXT = "👁"


class Trial(QObject):
	"""Le test de connexion au relais, dans un fil à lui ; done donne l'erreur, ou une chaîne vide."""

	done = Signal(str)

	def start(self, destination: Destination, stream_name: str) -> None:
		threading.Thread(target=self._run, args=(destination, stream_name), daemon=True).start()

	def _run(self, destination: Destination, stream_name: str) -> None:
		try:
			icecast.trial(destination, stream_name)
		except icecast.Refused as refused:
			self.done.emit(_explained(refused))
			return
		self.done.emit("")


class BroadcastTrial(QObject):
	"""Le test de diffusion, dans un fil à lui ; done donne LISTENING si le flux est déjà ouvert, l'erreur, ou une chaîne
	vide si le test a réussi."""

	done = Signal(str)

	def start(self, destination: Destination, stream_name: str) -> None:
		threading.Thread(target=self._run, args=(destination, stream_name), daemon=True).start()

	def _run(self, destination: Destination, stream_name: str) -> None:
		try:
			if broadcast_test.active(destination):
				self.done.emit(LISTENING)
				return
			broadcast_test.run(destination, stream_name)
		except (icecast.Refused, encoding.EncodingFailed) as failure:
			self.done.emit(str(failure))
			return
		self.done.emit("")


LISTENING = "\0listening"
"""Le flux est déjà ouvert à l'écoute : un lecteur l'ouvre, sans test."""


def _explained(refused: icecast.Refused) -> str:
	"""L'erreur du relais, et ce qu'elle veut dire le plus souvent."""
	message = str(refused)
	if refused.status == 401:
		return message + "\n" + t("Check the account and the password of the source.")
	if refused.status in (403, 409):
		return (
			message
			+ "\n"
			+ t("The mount may already be taken, by Machin player itself if the destination is active and on air.")
		)
	if refused.status == 404:
		return message + "\n" + t("Check the mount, after the relay in the address.")
	return message


class DestinationCard(QDialog):
	"""La fiche d'une destination : stored, celle en base, ou None pour une nouvelle ; others, les noms des autres."""

	def __init__(
		self,
		open_streams: Opener[StreamsRepository],
		key: str | None,
		stored: Destination | None,
		others: set[str],
		public_text: str = "",
		parent: QWidget | None = None,
	) -> None:
		super().__init__(parent)
		self.setObjectName("streaming-destination")
		self.open_streams = open_streams
		self.key = key
		self.stored = stored
		self.others = others
		self.public_text = public_text
		self.tested = False
		"""La destination a été testée depuis sa dernière modification."""
		destination = stored
		if destination is None:
			destination = Destination("", "", DEFAULT_USER)
		title = t("New destination")
		if stored is not None:
			title = t("Destination “{name}”").format(name=stored.name)
		self.setWindowTitle(title)
		self.name = QLineEdit(destination.name, self)
		self.name.setObjectName("name")
		self.name.setPlaceholderText(t("letters without accent, digits, - and _"))
		self.active = QCheckBox(t("Machin player sends it"), self)
		self.active.setObjectName("active")
		self.active.setChecked(destination.active)
		self.address = QLineEdit(destination.address, self)
		self.address.setObjectName("address")
		self.address.setPlaceholderText(ADDRESS_EXAMPLE)
		self.address.setToolTip(
			t("http:// or https://, the relay, its port (8000 without a port), then the mount: {example}").format(
				example=ADDRESS_EXAMPLE
			)
		)
		self.user = QLineEdit(destination.user, self)
		self.user.setObjectName("user")
		self.user.setPlaceholderText(DEFAULT_USER)
		self.user.setToolTip(
			t("The account of the source on the relay, most often “{user}”.").format(user=DEFAULT_USER)
		)
		self.password = QLineEdit(self)
		self.password.setObjectName("password")
		self.password.setEchoMode(QLineEdit.EchoMode.Password)
		if stored is not None:
			self.password.setPlaceholderText(t("unchanged"))
		self.reveal = QToolButton(self)
		self.reveal.setObjectName("reveal")
		self.reveal.setCheckable(True)
		self.reveal.setIcon(QIcon.fromTheme(REVEAL_ICON))
		self.reveal.setText(REVEAL_TEXT)
		self.reveal.setToolTip(t("Reveal the password"))
		self.administrator = Administrator(self, REVEAL_SECRET_ACTION)
		self.administrator.decided.connect(lambda allowed: self._revealed(allowed=allowed))
		self.format = QComboBox(self)
		self.format.setObjectName("format")
		for value, format_ in FORMATS.items():
			if (encoding.available(value)) or (value == destination.format):
				self.format.addItem(format_.label, value)
		self.format.setCurrentIndex(max(self.format.findData(destination.format), 0))
		self.bitrate = QComboBox(self)
		self.bitrate.setObjectName("bitrate")
		rates = list(BITRATES)
		if destination.bitrate not in rates:
			rates.append(destination.bitrate)
			rates.sort()
		for rate in rates:
			self.bitrate.addItem(t("{bitrate} kb/s").format(bitrate=rate), rate)
		self.bitrate.setCurrentIndex(self.bitrate.findData(destination.bitrate))
		self.bitrate.setToolTip(t("Always a constant bitrate (CBR)."))
		self.output_url = QLineEdit(destination.output_url, self)
		self.output_url.setObjectName("output_url")
		self.output_url.setPlaceholderText(ADDRESS_EXAMPLE)
		self.output_url.setToolTip(
			t(
				"Where the listeners hear the stream, optional. By default the address of the relay, as Icecast gives"
				" it. It lets the test hear the broadcast, and a refused mount (403) be checked as already taken."
			)
		)
		self.automatic_url = (destination.output_url == "") and (stored is None)
		"""L'URL de sortie suit l'adresse, tant qu'on n'y a pas touché."""
		self.retry_delay = QSpinBox(self)
		self.retry_delay.setObjectName("retry_delay")
		self.retry_delay.setRange(1, 3600)
		self.retry_delay.setSuffix(t(" s"))
		self.retry_delay.setValue(destination.retry_delay)
		self.retry_delay.setToolTip(
			t(
				"If the relay refuses the source, error 4xx (password, mount already taken): seconds between two attempts."
			)
		)
		self.max_attempts = QSpinBox(self)
		self.max_attempts.setObjectName("max_attempts")
		self.max_attempts.setRange(1, 100)
		self.max_attempts.setValue(destination.max_attempts)
		self.max_attempts.setToolTip(
			t("If the relay refuses the source, error 4xx: refused attempts in a row, before giving up.")
		)
		self.outage_delay = QSpinBox(self)
		self.outage_delay.setObjectName("outage_delay")
		self.outage_delay.setRange(1, 3600)
		self.outage_delay.setSuffix(t(" s"))
		self.outage_delay.setValue(destination.outage_delay)
		self.outage_delay.setToolTip(
			t(
				"If the relay breaks down, error 5xx, does not answer or cuts the stream: seconds between two attempts,"
				" until it comes back."
			)
		)
		self.alert = QCheckBox(t("Alert the failures in the interface"), self)
		self.alert.setObjectName("alert")
		self.alert.setChecked(destination.alert)
		self.alert.setToolTip(t("A banner of the interface tells the failures to connect and the reconnections."))
		self.stream_name = QLineEdit(destination.stream_name, self)
		self.stream_name.setObjectName("stream_name")
		self.stream_name.setPlaceholderText(t("By default: {name}").format(name=public_text))
		self.stream_name.setToolTip(
			t(
				"The public name of the stream, shown by the relay; empty, the public text of the radio, “{name}”."
			).format(name=public_text)
		)
		self.latin1_titles = QCheckBox(t("In ISO-8859-1 (Latin-1)"), self)
		self.latin1_titles.setObjectName("latin1_titles")
		self.latin1_titles.setChecked(destination.latin1_titles)
		self.latin1_titles.setToolTip(
			t(
				"Titles sent in ISO-8859-1 characters, “–” becoming “-”: a relay set by default gives the titles of"
				" an MP3 or AAC stream to the listeners in this character set, and replaces a missing character with"
				" an HTML entity, “&#8211;”. Unnecessary if the mount of the relay is set in UTF-8,"
				" <charset>UTF-8</charset>."
			)
		)
		self.message = QLabel(self)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.test_button = QPushButton(t("Test the connection"), self)
		self.test_button.setObjectName("test")
		self.broadcast_button = QPushButton(t("Test the broadcast"), self)
		self.broadcast_button.setObjectName("test_broadcast")
		self.save_button = QPushButton(t("Save"), self)
		self.save_button.setObjectName("save")
		self.save_button.setDefault(True)
		self.cancel_button = QPushButton(t("Discard the changes"), self)
		self.cancel_button.setObjectName("cancel")
		form = QFormLayout()
		form.addRow(t("Name"), self.name)
		form.addRow(t("Active"), self.active)
		form.addRow(t("Address"), self.address)
		form.addRow(t("Output URL"), self.output_url)
		form.addRow(t("Account"), self.user)
		password_line = QHBoxLayout()
		password_line.addWidget(self.password, 1)
		password_line.addWidget(self.reveal)
		form.addRow(t("Password"), password_line)
		form.addRow(t("Format"), self.format)
		form.addRow(t("Bitrate"), self.bitrate)
		form.addRow(t("Public name"), self.stream_name)
		form.addRow(t("Attempts after a refusal"), self.max_attempts)
		form.addRow(t("Delay after a refusal"), self.retry_delay)
		form.addRow(t("Delay after a breakdown"), self.outage_delay)
		form.addRow(t("Alerts"), self.alert)
		form.addRow(t("Titles"), self.latin1_titles)
		self.form = form
		buttons = QHBoxLayout()
		buttons.addWidget(self.test_button)
		buttons.addWidget(self.broadcast_button)
		buttons.addStretch()
		buttons.addWidget(self.cancel_button)
		buttons.addWidget(self.save_button)
		layout = QVBoxLayout(self)
		layout.addLayout(form)
		layout.addWidget(self.message)
		layout.addLayout(buttons)
		forms.align(self)
		self.trial = Trial(self)
		self.trial.done.connect(self._tried)
		self.broadcast_trial = BroadcastTrial(self)
		self.broadcast_trial.done.connect(self._broadcast_tried)
		self.open_url: Callable[[str], bool] = lambda url: QDesktopServices.openUrl(QUrl(url))
		"""Ouvre l'URL dans l'application de l'environnement ; les scénarios le remplacent."""
		self.reveal.toggled.connect(lambda checked: self._reveal(checked=checked))
		self.test_button.clicked.connect(self.test)
		self.broadcast_button.clicked.connect(self.test_broadcast)
		self.address.textEdited.connect(self._follow_address)
		self.output_url.textEdited.connect(self._output_edited)
		self.output_url.textChanged.connect(self._enable_broadcast)
		self.retry_delay.valueChanged.connect(self._changed)
		self.max_attempts.valueChanged.connect(self._changed)
		self.outage_delay.valueChanged.connect(self._changed)
		self.alert.toggled.connect(self._changed)
		self.save_button.clicked.connect(self.save)
		self.cancel_button.clicked.connect(self.reject)
		for field in (self.name, self.address, self.user, self.password, self.stream_name):
			field.textEdited.connect(self._changed)
		self.active.toggled.connect(self._changed)
		self.format.currentIndexChanged.connect(self._changed)
		self.format.currentIndexChanged.connect(self._show_titles)
		self.bitrate.currentIndexChanged.connect(self._changed)
		self.latin1_titles.toggled.connect(self._changed)
		self._show_titles()
		self._enable_broadcast()

	def _follow_address(self, address: str) -> None:
		"""L'URL de sortie par défaut d'Icecast suit l'adresse d'envoi, tant qu'on n'y a pas touché."""
		if self.automatic_url:
			self.output_url.setText(default_output_url(address.strip()))

	def _output_edited(self, _text: str) -> None:
		self.automatic_url = False
		self._changed()

	def _enable_broadcast(self) -> None:
		"""« Tester la diffusion » est grisé sans URL de sortie valable."""
		self.broadcast_button.setEnabled(valid_output_url(self.output_url.text().strip()))

	def _format(self) -> str:
		return str((self.format.currentData()) or (MP3))

	def _show_titles(self) -> None:
		"""La case des titres en ISO-8859-1, en MP3 et en AAC seulement : en Ogg Vorbis, le titre est dans le flux."""
		self.form.setRowVisible(self.latin1_titles, FORMATS[self._format()].admin_titles)

	def _changed(self) -> None:
		self.tested = False

	# ─── Le mot de passe ───────────────────────────────────

	def _reveal(self, *, checked: bool) -> None:
		"""Masque le mot de passe, ou le révèle : le service installé, avec le mot de passe de la session."""
		if not checked:
			self.password.setEchoMode(QLineEdit.EchoMode.Password)
			return
		if not service.read_state().installed:
			self._revealed(allowed=True)
			return
		if not dialogs.confirm_action(
			self,
			t("Reveal the password"),
			t(
				"To reveal the password of the stream, type the password of your session, the one you use to log in"
				" to this computer, in the window that opens next: not the password of the stream."
			),
			t("Continue"),
		):
			self._hide()
			return
		self.administrator.ask()

	def _revealed(self, *, allowed: bool) -> None:
		if not allowed:
			self._hide()
			self.message.setText(t("Password not revealed: the password of the session was not given."))
			return
		if (self.password.text() == "") and (self.stored is not None):
			try:
				with self.open_streams() as repository:
					self.password.setText(repository.password(self.stored.name, self.key))
			except (Unreachable, parameters.WrongSecretKey) as error:
				self.message.setText(str(error))
		self.password.setEchoMode(QLineEdit.EchoMode.Normal)

	def _hide(self) -> None:
		self.reveal.blockSignals(True)
		self.reveal.setChecked(False)
		self.reveal.blockSignals(False)
		self.password.setEchoMode(QLineEdit.EchoMode.Password)

	# ─── La destination ────────────────────────────────────

	def destination(self) -> Destination:
		"""La destination telle qu'elle est réglée, toujours en débit constant."""
		user = self.user.text().strip()
		if user == "":
			user = DEFAULT_USER
		return Destination(
			self.name.text().strip(),
			self.address.text().strip(),
			user,
			self.password.text(),
			self._format(),
			CBR,
			int(self.bitrate.currentData()),
			self.active.isChecked(),
			self.stream_name.text().strip(),
			(self.latin1_titles.isChecked()) and (FORMATS[self._format()].admin_titles),
			self.output_url.text().strip(),
			self.retry_delay.value(),
			self.max_attempts.value(),
			self.alert.isChecked(),
			self.outage_delay.value(),
		)

	def _refusal(self, destination: Destination) -> str | None:
		reason = refusal(destination)
		if reason is not None:
			return reason
		if destination.name in self.others:
			return t("Two destinations are called “{name}”.").format(name=destination.name)
		return None

	# ─── Le test ───────────────────────────────────────────

	def _ready(self) -> Destination | None:
		"""La destination réglée, avec son mot de passe en base si le champ est vide ; None, et la raison au message, si
		elle est mal réglée ou illisible."""
		destination = self.destination()
		reason = self._refusal(destination)
		if reason is not None:
			self.message.setText(reason)
			return None
		if (destination.password == "") and (self.stored is not None):
			try:
				with self.open_streams() as repository:
					destination = replace(destination, password=repository.password(self.stored.name, self.key))
			except (Unreachable, parameters.WrongSecretKey) as error:
				self.message.setText(str(error))
				return None
		return destination

	def test_broadcast(self) -> bool:
		"""Lance le test de diffusion (https://github.com/dascritch/machincast/issues/822) ; False si la destination est
		mal réglée."""
		destination = self._ready()
		if destination is None:
			return False
		self.broadcast_button.setEnabled(False)
		self.test_button.setEnabled(False)
		self.message.setText(t("Testing the broadcast of {host}…").format(host=destination.host()))
		self.broadcast_trial.start(destination, (destination.stream_name) or (self.public_text))
		return True

	def _broadcast_tried(self, error: str) -> None:
		self._enable_broadcast()
		self.test_button.setEnabled(True)
		if error == LISTENING:
			url = self.output_url.text().strip()
			self.message.setText(
				t("The stream is already on air: opening {url} in the listening application.").format(url=url)
			)
			self.open_url(url)
			return
		self.tested = True
		if error == "":
			self.message.setText(
				t(
					"Broadcast succeeded: the stream opens on the output URL, with a blank and the title “{title}”."
				).format(title=broadcast_test.TITLE)
			)
			return
		self.message.setText(t("Broadcast failed: {error}").format(error=error))

	def test(self) -> bool:
		"""Lance le test de connexion ; False si la destination est mal réglée."""
		destination = self._ready()
		if destination is None:
			return False
		self.test_button.setEnabled(False)
		self.message.setText(t("Testing the connection to {host}…").format(host=destination.host()))
		self.trial.start(destination, (destination.stream_name) or (self.public_text))
		return True

	def _tried(self, error: str) -> None:
		self.test_button.setEnabled(True)
		self.tested = True
		if error == "":
			self.message.setText(t("Connection succeeded: the relay accepts the source."))
			return
		self.message.setText(t("Connection failed: {error}").format(error=error))

	# ─── L'enregistrement ──────────────────────────────────

	def save(self) -> bool:
		"""Vérifie la destination, propose de la tester si elle ne l'a pas été, puis l'écrit en base."""
		destination = self.destination()
		reason = self._refusal(destination)
		if reason is not None:
			self.message.setText(reason)
			return False
		if (not self.tested) and (
			dialogs.confirm_action(
				self,
				t("Test the connection"),
				t("The connection to the relay has not been tested since the last change. Test it before saving?"),
				t("Test the connection"),
				t("Don't test"),
			)
		):
			self.test()
			return False
		former = None
		if self.stored is not None:
			former = self.stored.name
		try:
			with self.open_streams() as repository:
				repository.save(destination, self.key, former)
		except PasswordLost:
			self.message.setText(
				t("Without the key parameters.key, a renamed destination needs its password typed again.")
			)
			return False
		except Unreachable as error:
			self.message.setText(t("Without database: {error}").format(error=error))
			return False
		except (parameters.MissingSecretKey, parameters.WrongSecretKey) as error:
			self.message.setText(str(error))
			return False
		self.accept()
		return True

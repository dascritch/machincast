"""Le port de monitoring de l'antenne, et des entrées audio, en GStreamer seul, sans Qt
(https://github.com/dascritch/machincast/issues/24, https://github.com/dascritch/machincast/issues/624) : le
moniteur et la pré-écoute de Machin interface l'écoutent (machincast.interface.monitor), et Machin player le diffuse en
stream (plugin « streaming », https://github.com/dascritch/machincast/issues/386).

- PipeWire : pipewiresrc sur le nœud de l'antenne, qui en capture la sortie (stream.capture.sink) ; avec le service
  de diffusion, sur son PipeWire, joint par sa socket (propriété fd, https://github.com/dascritch/machincast/issues/381) ;
- PulseAudio : pulsesrc sur son « .monitor » ;
- ALSA n'a pas de port de monitoring : Unavailable ;
- la sortie factice des tests et des essais : un signal de test en stéréo (DUMMY_SIGNAL).

Le port est capté en stéréo (CHANNELS) : sans contrainte, pipewiresrc et pulsesrc se contentent d'un canal.
"""

import socket

import gi

gi.require_version("Gst", "1.0")
from gi.repository import GLib, Gst  # noqa: E402

# Avant la déclaration de _ServiceBin, un type dérivé de Gst.Bin : déclaré plus tôt, il fait échouer l'initialisation de
# GStreamer 1.24 sur « bin », et s'arrêter le processus (https://github.com/dascritch/machincast/issues/650).
Gst.init(None)

from machincast import audio as outputs  # noqa: E402
from machincast import service  # noqa: E402
from machincast.audio import Presentation  # noqa: E402
from machincast.configuration import Audio  # noqa: E402
from machincast.i18n import _  # noqa: E402

DUMMY_SIGNAL = "audiotestsrc is-live=true wave=sine volume=0.1"
"""Le port de monitoring de la sortie factice : un signal de test, que les scénarios choisissent."""
CHANNELS = "audio/x-raw,channels=2"
"""Ce que donne le port de monitoring : les deux canaux de l'antenne."""
WITHOUT_ALSA = _("Unavailable with the ALSA output, which has no monitoring port.")
WITHOUT_ON_AIR = _("Unavailable: on-air device to fill in.")
NO_SERVICE_ACCESS = _(
	"Unavailable: the PipeWire of the broadcast service does not answer ({error}); the account must belong to the "
	"machincast group, from a session opened after ./install.sh --service."
)


class Unavailable(Exception):
	"""Le port de monitoring ne peut pas s'ouvrir : le message dit pourquoi. action : la raison demande une action de
	l'équipe ou de l'administrateur, que la barre d'état annonce (https://github.com/dascritch/machincast/issues/497)."""

	def __init__(self, message: str, *, action: bool = False) -> None:
		super().__init__(message)
		self.action = action


def check(audio: Audio) -> None:
	"""Lève Indisponible si l'antenne n'a pas de port de monitoring."""
	if audio.on_air()[0] == "alsa":
		raise Unavailable(WITHOUT_ALSA, action=True)
	if audio.to_fill_in_on_air():
		raise Unavailable(WITHOUT_ON_AIR, action=True)


def monitor_source(audio: Audio, presentation: Presentation = outputs.MONITORING) -> Gst.Element:
	"""L'élément qui donne le son de l'antenne, présenté au serveur audio comme presentation ; lève Indisponible s'il n'y
	en a pas. Sur l'entrée « sortie factice »
	(https://github.com/dascritch/machincast/issues/339), le signal de test, comme sur la sortie factice."""
	Gst.init(None)
	check(audio)
	output, device = audio.monitored_on_air()
	if output == "dummy":
		try:
			return Gst.parse_bin_from_description(f"{DUMMY_SIGNAL} ! capsfilter caps={CHANNELS}", True)
		except GLib.Error as error:
			raise Unavailable(_("Unavailable: {message}").format(message=error.message)) from None
	if output == "pulseaudio":
		source = _item("pulsesrc")
		source.set_property("device", f"{device}.monitor")
		outputs.present(source, presentation)
		return _in_stereo(source)
	connection = _service_connection()
	source = _item("pipewiresrc")
	if connection is not None:
		# L'antenne joue sur le PipeWire du service (https://github.com/dascritch/machincast/issues/381).
		source.set_property("fd", connection.fileno())
	source.set_property("target-object", device)
	properties, _end = Gst.Structure.from_string("props, stream.capture.sink=(boolean)true")
	source.set_property("stream-properties", properties)
	outputs.present(source, presentation)
	# Jamais l'écoute d'un autre périphérique que l'antenne (https://github.com/dascritch/machincast/issues/345).
	outputs.lock(source)
	return _in_stereo(source, connection)


INPUT_NOT_FOUND = _("Not found: this computer does not see this audio input.")
"""Une entrée audio que le poste ne voit pas (https://github.com/dascritch/machincast/issues/624)."""


def input_source(audio: Audio, device: str) -> Gst.Element:
	"""L'élément qui donne le son d'une entrée audio, en stéréo (https://github.com/dascritch/machincast/issues/624) :
	sous PipeWire, par le PipeWire du service quand il tourne, comme le moniteur de l'antenne, verrouillé sur l'entrée ;
	sous PulseAudio ou ALSA, la source de la sortie ; le signal de test sur la sortie factice. Lève Indisponible pour
	une entrée que le poste ne voit pas."""
	Gst.init(None)
	if audio.output == "dummy":
		try:
			return Gst.parse_bin_from_description(f"{DUMMY_SIGNAL} ! capsfilter caps={CHANNELS}", True)
		except GLib.Error as error:
			raise Unavailable(_("Unavailable: {message}").format(message=error.message)) from None
	seen = False
	for appliance in outputs.input_devices(audio.output):
		if appliance.identifier == device:
			seen = True
	if not seen:
		raise Unavailable(INPUT_NOT_FOUND)
	if audio.output in ("pulseaudio", "alsa"):
		source = _item(outputs.CAPTURES[audio.output].factory)
		source.set_property("device", device)
		outputs.present(source, outputs.INPUT_MONITORING)
		return _in_stereo(source)
	connection = _service_connection()
	source = _item("pipewiresrc")
	if connection is not None:
		source.set_property("fd", connection.fileno())
	source.set_property("target-object", device)
	outputs.present(source, outputs.INPUT_MONITORING)
	outputs.lock(source)
	return _in_stereo(source, connection)


def _service_connection() -> socket.socket | None:
	"""La connexion au PipeWire du service, s'il tourne ; lève Indisponible s'il ne se joint pas."""
	try:
		return service.connect_pipewire()
	except OSError as error:
		raise Unavailable(NO_SERVICE_ACCESS.format(error=error.strerror), action=True) from None


class _ServiceBin(Gst.Bin):
	"""Un bin qui garde la connexion au PipeWire du service le temps de sa vie : pipewiresrc la duplique en
	s'ouvrant."""

	def __init__(self, connection: socket.socket) -> None:
		super().__init__()
		self.connection = connection


def _in_stereo(source: Gst.Element, connection: socket.socket | None = None) -> Gst.Element:
	"""La source, suivie d'un filtre qui lui demande les deux canaux de l'antenne."""
	block: Gst.Bin = Gst.Bin.new(None)
	if connection is not None:
		block = _ServiceBin(connection)
	filter_ = _item("capsfilter")
	filter_.set_property("caps", Gst.Caps.from_string(CHANNELS))
	block.add(source)
	block.add(filter_)
	source.link(filter_)
	output = filter_.get_static_pad("src")
	assert output is not None
	block.add_pad(Gst.GhostPad.new("src", output))
	return block


def _item(factory: str) -> Gst.Element:
	item = Gst.ElementFactory.make(factory, None)
	if item is None:
		raise Unavailable(_("Unavailable: GStreamer element {factory} not found.").format(factory=factory))
	return item

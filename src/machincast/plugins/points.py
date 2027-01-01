"""Les points d'extension, où les plugins s'accrochent (https://github.com/dascritch/machincast/issues/585).

Un point a un nom : ceux du cœur sont dans CORE, chacun décrit ; un plugin peut déclarer les siens, préfixés de son nom
(« cartwall.button »), pour les plugins qui le demandent. Un plugin s'abonne à un point déclaré ; le cœur, ou le
plugin qui l'a déclaré, l'appelle avec ses données, de deux façons :

- notify : prévenir, sans attendre. Chaque abonné est appelé dans un fil à part (un seul fil pour tous, dans l'ordre
  des appels), pour que la diffusion, l'indexation ou l'interface ne l'attendent jamais ;
- collect : demander, et attendre les réponses de chaque abonné, dans l'ordre de chargement des plugins, par exemple
  les pages qu'il ajoute à l'intranet.

Chaque abonné reçoit une photographie des données, figée jusqu'aux feuilles (machincast.plugins.frozen) : un plugin ne
change ni ce que reçoit le suivant, ni ce que garde le cœur (https://github.com/dascritch/machincast/issues/1155).

Un plugin n'a pas la connexion à la base : il dit une fois comment construire son dépôt (repository), et le cœur le lui
donne, sous la clé « repository », construit sur la connexion du moment. Un plugin qui n'en déclare pas n'a rien de la
base (https://github.com/dascritch/machincast/issues/925). Les points auxquels la diffusion attend une réponse donnent un
type figé (machincast.plugins.on_air, https://github.com/dascritch/machincast/issues/1155), que le cœur remplit.

L'exception d'un abonné est consignée, avec le plugin et le point ; elle n'arrête ni l'appelant ni les autres abonnés.
"""

import logging
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from machincast.i18n import N_, _
from machincast.plugins.frozen import frozen
from machincast.plugins.on_air import Candidate, SoundToPlay

log = logging.getLogger(__name__)

Subscriber = Callable[[Any], object]
"""Reçoit les données d'un point : un dictionnaire en lecture seule, ou un type du contrat (machincast.plugins.on_air)."""
Data = Mapping[str, Any] | Candidate | SoundToPlay
RepositoryFactory = Callable[[Any], object]
"""Construit le dépôt d'un plugin, son adaptateur PostgreSQL, sur la connexion que le cœur lui donne."""

CORE: dict[str, str] = {
	"intranet.extensions": (
		"asked by Machin webserver when it starts, without data: the plugin answers its pages, API routes and static "
		"files, a machincast.webserver.extensions.Extension (https://github.com/dascritch/machincast/issues/588)"
	),
	"grid.substitutions": (
		"asked each time a binary reads the grid, without data: the plugin answers a "
		"machincast.shared.grid.Substitution, the events that an event plays, off the grid, and the one that plays "
		"each of its occurrences (https://github.com/dascritch/machincast/issues/608), or the past session of another "
		"event that it replays (https://github.com/dascritch/machincast/issues/691)"
	),
	"grid.event_metadata": (
		"asked when a binary publishes an event, by push or in an exported calendar, with “event”, its identifier, or "
		"None for the fields themselves: the plugin answers an object, the text value of each field by name; for "
		"None, each field with the value of the station, empty without it "
		"(https://github.com/dascritch/machincast/issues/649)"
	),
	"grid.event_colour": (
		"asked when a binary colours an event, in the calendar of Machin interface and of Machin webserver and in the "
		"airplay tables, with “event”, its identifier, or None for the colour of a priority, and “priority”, or None "
		"when unknown: the plugin answers a colour “#rrggbb”, or None to keep that of MachinCast "
		"(https://github.com/dascritch/machincast/issues/635)"
	),
	"interface.bank_colour": (
		"asked when Machin interface draws the cell of a bank in a table, or the timeline of a sound that a bank provides "
		"in the On-air tab, with “bank”, its internal name, and “timeline”, true for the timeline: the plugin answers a "
		"colour “#rrggbb”, or None for none; the waveform keeps the colours of “interface.wave_tint” if a plugin gives "
		"them (https://github.com/dascritch/machincast/issues/1312)"
	),
	"interface.event_card": (
		"asked by Machin interface when the card of an event opens, with “card”, “repository” and “parent”: the "
		"plugin answers a machincast.interface.card.CardSection, its section of the card, saved with the event; "
		"its grid_widget goes under the days of the recurrence, and it may replace the play list "
		"(https://github.com/dascritch/machincast/issues/611)"
	),
	"interface.menu": (
		"asked by Machin interface when its window opens, with “window”, “repository” and “parent”: the plugin "
		"answers a QMenu or a QAction, or a list of them, put in the menu bar before the menu “Help” "
		"(https://github.com/dascritch/machincast/issues/591)"
	),
	"interface.plugin_notice": (
		"asked by Machin interface each time its “Plugins” menu opens, without data: the plugin answers a short text, "
		"what asks for action in its window, shown on its entry with a warning icon, or None or an empty text for "
		"nothing (https://github.com/dascritch/machincast/issues/781)"
	),
	"interface.events_list": (
		"asked by Machin interface each time it reads the list of the Events tab, out of its main thread, with "
		"“repository”: the plugin answers a mapping from event identifiers to machincast.interface.lists.EventNote, "
		"the recurrence it shows, and whether it replaces the play list "
		"(https://github.com/dascritch/machincast/issues/661)"
	),
	"interface.list_columns": (
		"asked by Machin interface when it builds a list, with “category”: the plugin answers a "
		"machincast.interface.lists.ListColumn, or a list of them, the columns it adds after those of the list, whose "
		"values are read with each reading of the list, out of the main thread "
		"(https://github.com/dascritch/machincast/issues/711)"
	),
	"interface.grid_check": (
		"asked by Machin interface when the “Check the grid” window of the Maintenance menu reads, with “repository” "
		"and “now”: the plugin answers a list of machincast.interface.grid_check.Remnant, the out-of-date remnants it "
		"keeps for the grid to come, which the window removes after confirmation "
		"(https://github.com/dascritch/machincast/issues/703)"
	),
	"interface.context_menu": (
		"asked by Machin interface when the context menu of a line opens, in a list, the sounds of a bank or a search, "
		"with “menu”, “category”, “identifiers” (the selection, or the clicked line), “clicked”, “parent” and "
		"“announce”, called with a text for the status bar: the plugin adds its entries "
		"to the menu (https://github.com/dascritch/machincast/issues/591)"
	),
	"interface.table_formats": (
		"asked by Machin interface each time a table is exported, the airplay and the simulation included, without data: "
		"the plugin answers a machincast.plugins.tables.TableFormat, a file format offered after the CSV: its label, its "
		"extension, and the function that writes a machincast.plugins.tables.Table; a plugin with several formats "
		"subscribes once for each (https://github.com/dascritch/machincast/issues/391)"
	),
	"interface.sound_criteria": (
		"asked by Machin interface each time the funnel of a table that shows sounds opens, without data: the plugin "
		"answers a machincast.interface.sound_criteria.Criterion, a filter on the sounds set in a window "
		"(https://github.com/dascritch/machincast/issues/827)"
	),
	"interface.wave_tint": (
		"asked by Machin interface each time it builds the waveform of a file, without data: the plugin answers a "
		"machincast.interface.wave_tint.WaveTint, the frequency bands in Hz whose level the waveform measures by FFT, "
		"and the colour it gives to each column of the timeline from the level of its bands, drawn with the opacities "
		"of the peaks and of the mean level; without answer, the waveform is grey "
		"(https://github.com/dascritch/machincast/issues/807)"
	),
	"player.before_choice": (
		"asked by Machin player before each sound chosen in the list of the active event, forecast of the coming "
		"sounds included, with a machincast.plugins.on_air.Candidate, which gives the last play of the banks that the "
		"plugins watch (Plugin.watch_banks), planned plays included: the plugin answers the identifier of a bank, one "
		"of whose playable sounds plays before the candidate, or None "
		"(https://github.com/dascritch/machincast/issues/640, https://github.com/dascritch/machincast/issues/1155)"
	),
	"player.sound_gain": (
		"asked by Machin player before it plays a file, with a machincast.plugins.on_air.SoundToPlay: the sound, its "
		"bank, its event and their properties, its measured “loudness” included: the plugin answers a gain in dB, at "
		"most +20, applied before the volume envelope of the sound; without answer, the sound plays as it is "
		"(https://github.com/dascritch/machincast/issues/643, https://github.com/dascritch/machincast/issues/1155)"
	),
	"player.sound_effects": (
		"asked by Machin player before it plays a sound, file or stream, with the data of “player.sound_gain”: "
		"the plugin answers a description of GStreamer elements, such as an LV2 compressor, inserted in the "
		"track of the sound between its gain and its volume envelope; the answers of several plugins are chained, an "
		"invalid description is logged and left out (https://github.com/dascritch/machincast/issues/644)"
	),
	"player.service_start": (
		"notified by Machin player when its broadcast starts, with “instant” "
		"(https://github.com/dascritch/machincast/issues/589)"
	),
	"player.service_stop": (
		"notified by Machin player when its broadcast stops, with “instant” and “error”, None for a stop asked for "
		"(https://github.com/dascritch/machincast/issues/589)"
	),
	"player.grid_reread": (
		"notified by Machin player when it is asked to reread the grid, after an event or a session changed, with "
		"“instant” (https://github.com/dascritch/machincast/issues/303)"
	),
	"player.event_start": (
		"notified by Machin player when an event goes on air, with “instant”, “event”, “name”, “public_name”, "
		"“priority”, “start” and “end” of the occurrence, and “playing”, the event it plays when it lends its name "
		"(https://github.com/dascritch/machincast/issues/589)"
	),
	"player.event_stop": (
		"notified by Machin player when the event on air ends, with the data of its start and the “instant” of its "
		"end (https://github.com/dascritch/machincast/issues/589)"
	),
	"player.sequence_start": (
		"notified by Machin player when a sequence starts, with “instant”, “sequence”, “name”, “public_name”, "
		"“event” and “event_name” (https://github.com/dascritch/machincast/issues/589)"
	),
	"player.sequence_stop": (
		"notified by Machin player when the sequence on air ends, with the data of its start and the “instant” of "
		"its end (https://github.com/dascritch/machincast/issues/589)"
	),
	"player.sound_start": (
		"notified by Machin player when a sound starts, with “instant”, “play”, “sound”, “artist”, “title”, "
		"“location”, “stream”, “duration” and “start_position” in seconds, “event”, “lender”, “sequence” and “bank” "
		"(https://github.com/dascritch/machincast/issues/589)"
	),
	"player.sound_stop": (
		"notified by Machin player when a sound ends, with the data of its start, “instant”, “start”, “played” and "
		"“end_position” in seconds, “cut” and “error” (https://github.com/dascritch/machincast/issues/589)"
	),
	"cast.start": (
		"notified by Machin cast when it starts, with “instant”, before it looks for Machin player: for a work that does "
		"not depend on the antenna (https://github.com/dascritch/machincast/issues/687)"
	),
	"cast.stop": (
		"notified by Machin cast when it stops, with “instant”, after “cast.air_stop” "
		"(https://github.com/dascritch/machincast/issues/687)"
	),
	"cast.air_start": (
		"notified by Machin cast when it finds Machin player on air, with “instant” "
		"(https://github.com/dascritch/machincast/issues/1120)"
	),
	"cast.air_back": (
		"notified by Machin cast when Machin player comes back in less than 30 seconds, before the antenna is over, with "
		"“instant”: a sending cut by its absence can start again at once "
		"(https://github.com/dascritch/machincast/issues/1120)"
	),
	"cast.air_stop": (
		"notified by Machin cast when Machin player has been stopped or out of reach for 30 seconds, or when Machin cast "
		"itself stops, with “instant” (https://github.com/dascritch/machincast/issues/1120)"
	),
	"cast.event_start": (
		"notified by Machin cast when the event on air changes, or the one that lends it its name, with “instant”, "
		"“event”, an Event of machincast.plugins.cast, and “lender”, another one, or None "
		"(https://github.com/dascritch/machincast/issues/1120)"
	),
	"cast.sound_start": (
		"notified by Machin cast when a sound starts, with “instant” and “sound”, a Sound of machincast.plugins.cast, its "
		"public text included (https://github.com/dascritch/machincast/issues/1120)"
	),
	"cast.order": (
		"asked by Machin cast, of one plugin, when Machin interface gives it an order "
		"(machincast.shared.cast_orders.ask), with “content”, the JSON text of the order, that only the plugin knows, out "
		"of the thread that follows the antenna: the plugin does it and answers a mapping, that goes back to Machin "
		"interface as JSON (https://github.com/dascritch/machincast/issues/1153)"
	),
	"cast.grid_reread": (
		"notified by Machin cast when Machin player has read the grid again, after a change made in the interface, with "
		"“instant” (https://github.com/dascritch/machincast/issues/1124)"
	),
	"cast.silence_start": (
		"notified by Machin cast when nothing has been heard on the antenna for the duration of a dead air, while a "
		"sound is on air, with “instant”, “since”, the start of the silence, and “reason”, why the monitoring port gives "
		"nothing, empty if the antenna is really silent (https://github.com/dascritch/machincast/issues/1133)"
	),
	"cast.silence_stop": (
		"notified by Machin cast when the sound comes back after “cast.silence_start”, with “instant” and “seconds”, the "
		"duration of the silence (https://github.com/dascritch/machincast/issues/1133)"
	),
	"indexer.sound_spotted": (
		"notified by Machin indexer when it registers a new file, in preview, with “sound”, “location”, “bank” and "
		"“bank_name”, the bank whose directory it was found in (https://github.com/dascritch/machincast/issues/590)"
	),
	"indexer.sound_detailed": (
		"notified by Machin indexer when it has written what it found of a sound, with “sound”, “location”, "
		"“previous_state”, “state”, “duration” in seconds, “artist”, “title”, “metadata”, “file_type”, "
		"“detected_start” and “detected_end” in seconds, “audited”, “problem” and “loudness”, the integrated loudness "
		"and the peak measured by a full audit, or None (https://github.com/dascritch/machincast/issues/590, "
		"https://github.com/dascritch/machincast/issues/642)"
	),
	"log_incident": (
		"notified in each binary for each serious incident: an entry of level “incident” of the log, or an error of "
		"the journal of the binary, with “executable”, “instant”, “level”, “kind”, “message”, “references” (“sound”, "
		"“bank”, “event”) and “origin”; a plugin failing to warn creates no incident in turn "
		"(https://github.com/dascritch/machincast/issues/592)"
	),
	"interface.on_air_outputs": (
		"asked by Machin interface when its block of the sound cards opens, in the Service settings and the window "
		"“Getting started”, with “parent”: the plugin answers a list of "
		"machincast.interface.sound_cards.OnAirOutput, each an output of the antenna it makes, such as a stream, shown "
		"read-only under the on-air sound card (https://github.com/dascritch/machincast/issues/386)"
	),
	"interface.banners": (
		"asked by Machin interface every second, without data, for the banner above the tabs: the plugin answers a "
		"list of messages, one line each, that cannot wait for its window to open, such as a stream failing: a text, or "
		"a machincast.interface.plugin_banners.Banner, with buttons; the banner disappears when no plugin has any "
		"(https://github.com/dascritch/machincast/issues/822, https://github.com/dascritch/machincast/issues/828)"
	),
	"interface.cut_menu": (
		"asked by Machin interface each time it builds the submenu “Cut” of the on-air sound, in the menu “Broadcast” "
		"and at the right click on a sound of the On-air tab, with “menu”, “repository”, “parent”, “modified_grid”, "
		"which makes Machin player reread the grid, “announce”, which writes in the status bar, and “preview”, which "
		"opens the pre-listen of a sound: the plugin adds its entries to the menu (https://github.com/dascritch/machincast/issues/473)"
	),
	"interface.launched": (
		"asked by Machin interface once its window is shown, with “parent”, the window: a plugin may open its own "
		"window to finish its setup, as the streaming plugin does for a first destination "
		"(https://github.com/dascritch/machincast/issues/372)"
	),
	"interface.plugin_window": (
		"asked by Machin interface, of one plugin, when its window opens from the menu “Plugins”, with “parent”, the "
		"window: the plugin answers a QWidget, its settings, shown under its name, version and description "
		"(https://github.com/dascritch/machincast/issues/587)"
	),
}
"""Les points du cœur, et ce qu'ils disent : chaque ticket qui en ajoute un le décrit ici, avec ses données
(https://github.com/dascritch/machincast/issues/348)."""
CARD_CATEGORIES = {"bank": "a bank", "sequence": "a sequence", "sound": "a sound", "feed": "a feed"}
"""Les fiches de l'interface, autres que celle d'un événement, et ce qu'elles montrent."""
for _category, _shown in CARD_CATEGORIES.items():
	CORE[f"interface.{_category}_card"] = (
		f"asked by Machin interface when the card of {_shown} opens, with “card”, “repository” and “parent”: the "
		"plugin answers a machincast.interface.card.CardSection, its section of the card, above its buttons, saved "
		"with it (https://github.com/dascritch/machincast/issues/591); its warning() shows at the top of the card "
		"(https://github.com/dascritch/machincast/issues/433)"
	)
for _category, _shown in {"event": "an event", **CARD_CATEGORIES}.items():
	CORE[f"interface.load_{_category}"] = (
		f"notified by Machin interface when the card of {_shown} has read it, with “category”, “identifier” (None "
		"for a new one) and “copy” (https://github.com/dascritch/machincast/issues/591)"
	)
	CORE[f"interface.presave_{_category}"] = (
		f"asked by Machin interface when the card of {_shown} is written, before the saving is committed, with "
		"“category”, “identifier”, “row” (its line, in JSON), “card” and “repository”: a reason, a non-empty "
		"string, refuses the saving (https://github.com/dascritch/machincast/issues/591)"
	)
	CORE[f"interface.save_{_category}"] = (
		f"notified by Machin interface when {_shown} is saved, with “category”, “identifier” and “row” "
		"(https://github.com/dascritch/machincast/issues/591)"
	)

SUBSTITUTIONS = "grid.substitutions"
"""Le point des substitutions de la grille, que la diffusion lit aussi : le plugin y répond par des fonctions, qu'elle rappelle."""
AWAITED = ("player.", SUBSTITUTIONS)
"""Le début des points dont la diffusion attend la réponse."""
BUDGET = 0.05
"""Secondes laissées à la réponse d'un plugin que Machin player attend : un pas de la diffusion (https://github.com/dascritch/machincast/issues/1155).
Python ne sait pas interrompre un appel : un plugin plus lent est nommé au journal, pas coupé."""
FAILURES = (Exception, SystemExit)
"""Ce qu'un plugin peut lever sans arrêter le binaire : sys.exit() compris."""
CLOSING = 5.0
"""Secondes laissées aux notifications en cours, à la fermeture d'un binaire."""
FAILED = N_("plugin “{plugin}” failed at the extension point “{point}”: {error}")


_calling = threading.local()
"""Le point dont le fil des plugins appelle un abonné, le temps de l'appel."""


def calling() -> str | None:
	"""Le point dont un abonné est en train d'être appelé dans ce fil ; None hors d'un appel notifié."""
	point: str | None = getattr(_calling, "point", None)
	return point


class UnknownPoint(Exception):
	"""Un abonnement à un point que ni le cœur ni aucun plugin chargé ne déclare : une faute de frappe, ou un plugin
	demandé qui manque."""


@dataclass(frozen=True)
class _Subscription:
	plugin: str
	function: Subscriber


class Points:
	"""Le registre des points d'extension d'un binaire."""

	def __init__(self, chronometer: Callable[[], float] = time.perf_counter) -> None:
		"""chronometer : des secondes, dont seul l'écart compte ; il mesure la réponse d'un plugin."""
		self._chronometer = chronometer
		self._slow: set[tuple[str, str]] = set()
		"""Les plugins qui ont fait attendre la diffusion à leur dernière réponse, et à quel point."""
		self._told: set[tuple[str, str, type[BaseException]]] = set()
		"""Les erreurs déjà consignées des fonctions qu'un plugin a répondues."""
		self._declared: dict[str, str] = dict(CORE)
		self._subscriptions: dict[str, list[_Subscription]] = {}
		self._repositories: dict[str, RepositoryFactory] = {}
		self.watched_banks: frozenset[str] = frozenset()
		self._executor: ThreadPoolExecutor | None = None
		self._lock = threading.Lock()

	def declare(self, plugin: str, point: str, description: str) -> None:
		"""Un point d'un plugin, préfixé de son nom."""
		if not point.startswith(f"{plugin}."):
			raise ValueError(
				_("the extension point “{point}” of the plugin “{plugin}” starts with “{plugin}.”").format(
					point=point, plugin=plugin
				)
			)
		self._declared[point] = description

	def declared(self) -> dict[str, str]:
		return dict(self._declared)

	def subscribe(self, plugin: str, point: str, function: Subscriber) -> None:
		if point not in self._declared:
			raise UnknownPoint(_("unknown extension point “{point}”").format(point=point))
		self._subscriptions.setdefault(point, []).append(_Subscription(plugin, function))

	def repository(self, plugin: str, factory: RepositoryFactory) -> None:
		"""Dit comment construire le dépôt de ce plugin (https://github.com/dascritch/machincast/issues/925)."""
		self._repositories[plugin] = factory

	def watch_banks(self, names: Iterable[str]) -> None:
		"""Les banques dont un plugin veut le dernier passage à « player.before_choice », par leur nom interne : le cœur ne
		lit que celles-là (https://github.com/dascritch/machincast/issues/1155)."""
		self.watched_banks |= frozenset(names)

	def access(self, plugin: str, connection: object) -> object | None:
		"""Le dépôt de ce plugin, sur cette connexion ; None s'il n'en déclare pas."""
		if plugin not in self._repositories:
			return None
		return self._repositories[plugin](connection)

	def _given(self, plugin: str, data: Data, connection: object | None) -> Data:
		"""Les données du point, avec le dépôt de ce plugin, s'il en déclare un et si l'appel a une connexion."""
		if (connection is None) or (plugin not in self._repositories) or (not isinstance(data, Mapping)):
			return data
		return MappingProxyType({**data, "repository": self.access(plugin, connection)})

	def forget(self, plugin: str) -> None:
		"""Ce plugin ne répond plus à aucun point, et n'a plus de dépôt."""
		for point, subscriptions in self._subscriptions.items():
			self._subscriptions[point] = [kept for kept in subscriptions if kept.plugin != plugin]
		self._repositories.pop(plugin, None)

	def subscribers(self, point: str) -> list[str]:
		"""Les plugins abonnés au point, dans l'ordre de leur chargement."""
		names = []
		for subscription in self._subscriptions.get(point, []):
			names.append(subscription.plugin)
		return names

	def collect(
		self, point: str, data: Data | None = None, connection: object | None = None
	) -> list[tuple[str, object]]:
		"""La réponse de chaque abonné, avec son plugin ; celui qui échoue n'en donne pas. connection : celle sur laquelle
		construire le dépôt de chacun, pour un point qui en donne un."""
		given: Data = frozen((data) or ({}))
		answers = []
		for subscription in self._subscriptions.get(point, []):
			start = self._chronometer()
			try:
				received = self._given(subscription.plugin, given, connection)
				answers.append((subscription.plugin, subscription.function(received)))
			except FAILURES as error:
				_failed(subscription.plugin, point, error)
			self._timed(subscription.plugin, point, self._chronometer() - start)
		return answers

	def call(self, plugin: str, point: str, function: Callable[[], Any], otherwise: object) -> Any:
		"""La réponse d'une fonction qu'un plugin a donnée à ce point, et que le cœur appelle à son heure ; otherwise si elle
		échoue. Le cœur l'appelle sans cesse : chaque sorte d'erreur n'est consignée qu'une fois."""
		start = self._chronometer()
		try:
			return function()
		except FAILURES as error:
			key = (plugin, point, type(error))
			if key not in self._told:
				self._told.add(key)
				_failed(plugin, point, error)
			return otherwise
		finally:
			self._timed(plugin, point, self._chronometer() - start)

	def _timed(self, plugin: str, point: str, seconds: float) -> None:
		"""Consigne un plugin qui fait attendre la diffusion, une fois, jusqu'à ce qu'il réponde de nouveau à temps ; pour la
		grille, lue sans cesse, une fois pour toutes."""
		key = (plugin, point)
		if (seconds <= BUDGET) and (point != SUBSTITUTIONS):
			self._slow.discard(key)
		if (seconds > BUDGET) and (point.startswith(AWAITED)) and (key not in self._slow):
			self._slow.add(key)
			log.warning(
				_(
					"plugin “{plugin}”: {duration} ms to answer at the extension point “{point}”, more than {budget} ms:"
					" the broadcast waits for this answer"
				).format(plugin=plugin, point=point, duration=round(seconds * 1000), budget=round(BUDGET * 1000))
			)

	def collect_from(self, plugin: str, point: str, data: Mapping[str, Any] | None = None) -> list[object]:
		"""Les réponses d'un seul plugin abonné au point, comme collect : celui dont s'ouvre la fenêtre, par exemple."""
		given: Mapping[str, Any] = frozen((data) or ({}))
		answers = []
		for subscription in self._subscriptions.get(point, []):
			if subscription.plugin == plugin:
				try:
					answers.append(subscription.function(given))
				except FAILURES as error:
					_failed(subscription.plugin, point, error)
		return answers

	def notify(self, point: str, data: Mapping[str, Any] | None = None) -> None:
		"""Prévient chaque abonné, dans le fil des plugins : rendue aussitôt."""
		subscriptions = self._subscriptions.get(point, [])
		if subscriptions == []:
			return
		given: Mapping[str, Any] = frozen((data) or ({}))
		with self._lock:
			if self._executor is None:
				self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="plugins")
			executor = self._executor
		for subscription in subscriptions:
			executor.submit(_call, subscription, point, given)

	def close(self) -> None:
		"""Attend les notifications en cours, CLOSING secondes au plus, à la fermeture du binaire."""
		with self._lock:
			executor, self._executor = self._executor, None
		if executor is None:
			return
		finished = threading.Event()
		executor.submit(finished.set)
		finished.wait(CLOSING)
		executor.shutdown(wait=False, cancel_futures=True)


def _failed(plugin: str, point: str, error: BaseException) -> None:
	log.error(_(FAILED).format(plugin=plugin, point=point, error=error), exc_info=error)


def _call(subscription: _Subscription, point: str, data: Mapping[str, Any]) -> None:
	_calling.point = point
	try:
		subscription.function(data)
	except FAILURES as error:
		_failed(subscription.plugin, point, error)
	finally:
		_calling.point = None

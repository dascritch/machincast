# Writing a plugin

A plugin adds a function to MachinCast without touching the core, nor running its whole test suite again ([#348](https://github.com/dascritch/machincast/issues/348)).
This guide describes the foundation ([#585](https://github.com/dascritch/machincast/issues/585)); the extension points of each binary come with their tickets ([#588](https://github.com/dascritch/machincast/issues/588) to [#592](https://github.com/dascritch/machincast/issues/592)).


> **A refactoring of the architecture of the plugins is needed.** Three things couple the plugins to the core and to the database today: the global registry `plugins.active()`, which the code reads directly; the PostgreSQL connection passed in the payload of several extension points; and plugin tests that require a real database. The report [Plugins and ports: coupling and testability](plugins-et-ports.md) analyses it and gives the detailed work plan. This plan forms [slice 7](plan-de-travail-refactorisation.md#slice-7-decoupling-of-the-plugins) of the epic [#738](https://github.com/dascritch/machincast/issues/738).
>
> This guide describes the current architecture. While waiting for the refactoring, a new or modified plugin:
>
> - keeps its rule in a module without access to the database, tested without PostgreSQL, like `machincast_loudness_normalization.rule`;
> - keeps its SQL in `queries.py`, called only by the code that links the interface or the extension point to the rule;
> - reads the connection of the payload only if it has to;
> - adds no call to `plugins.active()` in the code of a window;
> - does not load the `src/` of another plugin in its tests.

## The directory of a plugin

A plugin is a directory of `plugins/`, at the root of the repository, whose name only contains letters, digits, `_` and `-`:

```text
plugins/horloge/
	README.md
	manifest.json
	check.py                       optional
	install.sh                     its installation, see below
	src/machincast_horloge/__init__.py
	tests/
	bin/
	doc/
```

Its Python package is `machincast_<name>`, the `-` of the name turned into `_`: `src/machincast_horloge/`.
MachinCast imports it from `src/` when it loads the plugin; it is not installed in the venv.

## The manifest

```json
{
	"name": "horloge",
	"version": "1.2.0",
	"description": "Speaks the time",
	"machincast": ">=0.9,<2",
	"binaries": ["Machin_player"],
	"requires": {
		"plugins": {"aiguille": ">=1.0"},
		"python": ["requests"],
		"programs": ["espeak-ng"],
		"tables": ["sounds"]
	},
	"l10n": {
		"en": {"name": "Speaking clock"},
		"fr": {"name": "Horloge parlante", "description": "Dit l'heure"}
	}
}
```

| Key | What it says |
| --- | --- |
| `name` | The name of the directory. |
| `version` | Its version, in the [PEP 440](https://peps.python.org/pep-0440/) format: `1.2.0`. |
| `description` | Its short description, in English, 200 characters at most. |
| `machincast` | The versions of MachinCast where it works, a PEP 440 specifier; without it, all of them. |
| `binaries` | The binaries it hooks into: `Machin_player`, `Machin_indexer`, `Machin_interface`, `Machin_webserver`. It is only loaded in those. |
| `requires` | Everything is optional: the plugins required and their versions, the importable Python modules, the programs of the `PATH`, the tables of the database. |
| `virtual_output` | Optional, false by default: true if the plugin does something of the air without a sound card, like a stream. Enabled, it allows the « Virtual output (name of the plugin) » entry of the air, even with the broadcast service ([#822](https://github.com/dascritch/machincast/issues/822)). |
| `virtual` | Optional, false by default: true for a virtual plugin, see below ([#374](https://github.com/dascritch/machincast/issues/374)). |
| `l10n` | The name and the description in each language of MachinCast. Without an English name, the interface in English shows the identifier, `name`. The guides call the plugin by this name. |

An unknown key is refused, with its reason, as in `machincast.toml`.

## A virtual plugin: a function of the core

([#374](https://github.com/dascritch/machincast/issues/374))

A virtual plugin is a directory of `plugins/` whose manifest says `"virtual": true`: it has neither `src/` nor `register`.
The function stays in the core, which reads the state of the plugin before offering it: a radio technician can thus hide what their radio does not need, to simplify the interface.
The structure of the database does not change, and the documentation of the function stays linked to the general documentation.
A function open to the network, like the API and the pages of the intranet, only opens with its plugin: nothing opens it again because it has already been used ([#999](https://github.com/dascritch/machincast/issues/999)).

Only the entry point of the binary reads the registry. It passes the state of the plugins on to what depends on it, and a window or a service receives it as a parameter ([architecture rules](../regles/architecture.md), rules 9 and 10):

```python
# __main__.py, the entry point: the only place that reads plugins.active()
offered = frozenset(plugins.active().names())
window = MainWindow(configuration, offered=offered)

# window.py: the window receives the state, and a test gives it the set it wants
if "feed" in self.offered:
	...  # the function is offered
```

Machin webserver receives the state of « api » and « web_space » this way. In the interface, the virtual plugins already written (`feed`, `api`, `simulation`, `public_title`) still call `plugins.active().enabled("…")` where they are used. This is the existing code, not to be reproduced. Batch A2 of [slice 7](plugins-et-ports.md#work-plan-of-slice-7) makes them move to the injected state.

- A virtual plugin is disabled by default; it is enabled like the others, in the « Plugins » tab or in `[plugins] enabled`.
- The function hides its interface elements as long as it is not enabled; its scenarios are in the directory of the plugin, `plugins/<name>/tests/`.
- The extension points that a function of the core offers for these plugins have a generic name, to serve other plugins.

## Checking that it can be enabled

Before loading a plugin, each binary checks, in order:

1. that its manifest is valid;
2. that the version of MachinCast is among its own;
3. that the plugins it requires are enabled, in the versions it requires;
4. that its Python modules and its programs are there;
5. that its tables are in the database;
6. then its `check.py`, if it has one.

`check.py` defines `check(context)`, which returns the list of the reasons that prevent it from being enabled, empty if it can be enabled:

```python
def check(context):
	if not context.configuration.intranet.enabled:
		return ["the intranet is off"]
	return []
```

A plugin set aside is noted in the log of the binary, with its reasons; the binary starts anyway.

## Enabling it

In `machincast.toml`, or from the « Plugins » tab of the « Broadcast service settings… » ([#587](https://github.com/dascritch/machincast/issues/587)):

```toml
[plugins]
enabled = ["horloge"]

[plugins.horloge]
# Its settings, which the plugin reads in context.settings.
format = "%H:%M"
```

Enabling takes effect at the start of each binary: restart the broadcasting, the indexing and the interface.
A plugin is loaded after those it requires; plugins that require each other in a circle are set aside.

## Registering it

On loading, MachinCast calls the `register` function of the package of the plugin, with a `machincast.plugins.Plugin` object:

```python
def register(plugin):
	plugin.on("player.sound_start", lambda data: annoncer(plugin.context, data))
	plugin.declare("horloge.sonnerie", "rings: hour")
```

- `plugin.context`: the version of MachinCast, the binary, the configuration, the plugins loaded and their versions, its settings (`settings`), and what is playing (`playing`, the last state published by Machin player, when the binary knows it).
- `plugin.on(point, function)`: subscribes to an extension point; the function receives the data of the point.
- `plugin.declare(point, description)`: declares a point of the plugin, prefixed by its name, for the plugins that require it.

A point is called in two ways (`machincast.plugins.points`):

- **notified**: the binary does not wait; each subscriber is called in the plugins thread, in the order of the notifications;
- **requested**: the binary waits for the answer of each subscriber, for example the pages that a plugin adds.

The exception of a subscriber is noted in the log, with the plugin and the point; it stops neither the binary nor the other plugins.
A subscription to a point that nobody declares is refused: it is a typo, or a required plugin that is missing.

## Being notified of what Machin player plays

([#589](https://github.com/dascritch/machincast/issues/589), `machincast.player.plugin_points`)

Machin player notifies its points, without waiting for the plugins: a slow plugin, or one that fails, neither delays nor stops the broadcast.

```python
def register(plugin):
	plugin.on("player.sound_start", lambda data: publier(data["artist"], data["title"]))
```

| Point | When | Data |
| --- | --- | --- |
| `player.service_start` | the broadcasting starts | `instant` |
| `player.service_stop` | the broadcasting stops | `instant`, `error` (`None` for a requested stop) |
| `player.grid_reread` | the interface asks to read the grid again, after a changed event or session ([#303](https://github.com/dascritch/machincast/issues/303)) | `instant` |
| `player.event_start` | an event takes the air | `instant`, `event`, `name`, `public_name`, `priority`, `start` and `end` of the occurrence, `playing` (the event it plays when it lends its name) |
| `player.event_stop` | it leaves it | those of its start, at the `instant` of its end |
| `player.sequence_start` | a sequence begins | `instant`, `sequence`, `name`, `public_name`, `event`, `event_name` |
| `player.sequence_stop` | it ends | those of its start, at the `instant` of its end |
| `player.sound_start` | a sound begins | `instant`, `play`, `sound`, `artist`, `title`, `location`, `stream`, `duration`, `start_position`, `event`, `lender`, `sequence`, `bank`, `public_text` (what the public page shows, hiding applied, [#123](https://github.com/dascritch/machincast/issues/123)) |
| `player.sound_stop` | it ends | those of its start, `instant`, `start`, `played`, `end_position`, `cut`, `error` |

Times are in ISO 8601, with their offset; durations and positions in the file in seconds, `None` for a stream.
In simulation, none of these points is called.

In Machin player, `plugin.context.playing` is the last published state, as the state socket gives it ([specification, § 5.4](../spec/5-binaire-lecture.md#54-state-socket)): the current sound, the next one, the upcoming sounds and the next event ([#123](https://github.com/dascritch/machincast/issues/123)).
A plugin notified of a change reads it a moment later: Machin player publishes its new state at the next step.

## Its parameters and its secrets in the database

([#123](https://github.com/dascritch/machincast/issues/123), `machincast.shared.parameters`)

A plugin that talks to other services stores its settings in the `parameters` table of the core, under its scope, its name, one row per thing it sets: the plain settings, a JSON object, and the secrets, encrypted with the `parameters.key` key of `machincast.toml`, which the plugin reads in `plugin.context.configuration.parameters.key`.
Machin player reads them; Machin interface writes them; the installation, Machin player and Machin interface, at their start, import those of `machincast.toml` that are more recent than the database.

```python
from machincast.shared import parameters

with connection.transaction():
	destination = parameters.read(connection, "push_destination", "rds", cle)
	parameters.write(connection, ("push_destination", "rds"), {"url": "https://…"}, {"token": "…"}, cle)
```

`write` replaces the plain settings and only changes the secrets given, `None` removing one; without a key, it refuses a secret (`MissingSecretKey`); a key that does not decrypt the secrets in the database raises `WrongSecretKey`.
The plugin declares `"tables": ["parameters"]` in its manifest.

## Listening to the air

([#386](https://github.com/dascritch/machincast/issues/386))

`machincast.antenna_port.monitor_source(audio, presentation)` returns the GStreamer element that captures the monitoring port of the on-air card, in stereo, like the VU meter of Machin interface, without Qt: under PipeWire, through the PipeWire of the service when it runs; under PulseAudio, on its « .monitor »; the test signal on the dummy output.
It raises `machincast.antenna_port.Unavailable` without a monitoring port: in ALSA, or without an on-air card.
`presentation` is what the audio server shows of the stream, `machincast.audio.STREAMING` for the « streaming » plugin, which sends the air to Icecast relays.

## Setting the gain of a sound

([#643](https://github.com/dascritch/machincast/issues/643), `machincast.player.plugin_points.sound_gain`)

The core point « player.sound_gain » is requested by Machin player before playing a file, never a stream; the simulation does not request it.
Its data: `connection`, the connection of the broadcasting, `sound`, `bank` (or `None`), `event`, and `properties`, those of the sound, among which `loudness`, the integrated loudness and the peak measured by the full audit ([#642](https://github.com/dascritch/machincast/issues/642)).
The plugin answers a gain in dB: it applies to the channel of the sound, after the measurement of the silences and before its volume envelope (its fades); the first number answered wins, capped at +20 dB.
Without a plugin, without an answer, or with an answer that is not a number: the sound plays as is.

```python
CIBLE = -23.0


def gain(data):
	mesure = data["properties"].get("loudness") or {}
	sonie = mesure.get("integrated")
	if sonie is None:
		return None
	return CIBLE - sonie


def register(plugin):
	plugin.on("player.sound_gain", gain)
```

## Inserting an effect into the channel of a sound

([#644](https://github.com/dascritch/machincast/issues/644), `machincast.player.plugin_points.sound_effects`)

The core point « player.sound_effects » is requested by Machin player before playing a sound, file or stream; the simulation does not request it.
Its data are those of « player.sound_gain », plus `stream`, true for a stream.
The plugin answers a description of GStreamer elements, as for `gst-launch-1.0`, for example a compressor or a limiter: it is inserted into the channel of the sound, after its gain and before its volume envelope (its fades).
The answers of several plugins are chained, in their loading order; an invalid description is noted in the log, and the sound plays without it.

An LV2 plugin installed on the computer becomes a GStreamer element, thanks to `gstreamer1.0-plugins-bad`: `gst-inspect-1.0 lv2` lists them, under names such as `lv2-http---calf-sourceforge-net-plugins-Compressor`.
GStreamer has no VST host.

```python
def register(plugin):
	plugin.on(
		"player.sound_effects",
		lambda data: "audiodynamic mode=compressor characteristics=soft-knee threshold=0.5 ratio=0.25",
	)
```

## Playing a sound before the next one

([#640](https://github.com/dascritch/machincast/issues/640), `machincast.player.rundown`)

The core point « player.before_choice » is requested before each sound chosen in the list of the active event, in Machin player, in the forecast of the upcoming sounds as on air, and in the simulation of Machin interface.
Neither the rest of a sequence, nor a sound inserted by hand, nor the stream of a feed that cuts the antenna request it.
Its data:

- `instant`, the planned start of the candidate, and `forecast`, true during the forecast of the upcoming sounds;
- `connection`, the connection of the broadcasting, in its transaction: a read by a plugin is done in a `with connection.transaction():`, so that an error does not interrupt the broadcasting;
- `event`, the identifier of the active event, and `priority`, its priority;
- `sound`, the candidate, `bank`, the bank that provided it (or `None`), `sequence`, its sequence (or `None`), and `duration`, its duration (`timedelta`, or `None`);
- `last_play(banks)`, the start of the last play provided by one of these banks, planned plays included, or `None`.

The plugin answers the identifier of a bank: one of its playable sounds goes before the candidate, like an inserted sound, without moving the list forward; the candidate is chosen again at the next turn.
`None`, or a bank without a playable sound, lets the candidate through; the first bank that provides a sound wins.

```python
STATION = 12
"""L'identifiant de la banque des station ID."""


def avant(data):
	dernier_passage = data["last_play"]
	dernier = dernier_passage((STATION,))
	if (dernier is None) or (data["instant"] - dernier > timedelta(minutes=15)):
		return STATION
	return None


def register(plugin):
	plugin.on("player.before_choice", avant)
```

## Being notified of what Machin indexer finds

([#590](https://github.com/dascritch/machincast/issues/590), `machincast.indexer.plugin_points`)

| Point | When | Data |
| --- | --- | --- |
| `indexer.sound_spotted` | the scan records a new file, as a preview | `sound`, `location`, `bank`, `bank_name` |
| `indexer.sound_detailed` | the check wrote what it found about a sound | `sound`, `location`, `previous_state`, `state`, `duration`, `artist`, `title`, `metadata`, `file_type`, `detected_start`, `detected_end`, `audited`, `problem`, `loudness` (`integrated` and `peak`, or `None` without measurement, [#642](https://github.com/dascritch/machincast/issues/642)) |

They are notified: the error of a plugin is noted, and stops neither the scan nor the check.
To complete the sound, the plugin opens its own connection: that of the indexing does not leave its thread.

## Being notified of a serious incident

([#592](https://github.com/dascritch/machincast/issues/592), `machincast.plugins.incidents`)

The `log_incident` point is notified in each binary, for an entry of the log of level « incident » and for any error of its log (ERROR or CRITICAL):

```python
def register(plugin):
	plugin.on("log_incident", lambda data: envoyer_un_courriel(data["executable"], data["kind"], data["message"]))
```

Its data: `executable`, `instant`, `level` (`incident`, `error` or `critical`), `kind`, `message`, `references` (`sound`, `bank` and `event`, or `None`) and `origin`.
What the log notes during the call of a subscriber of `log_incident`, its failure included, is not an incident: a plugin that fails to notify does not notify itself in a loop.

## Having an occurrence played by another event

([#608](https://github.com/dascritch/machincast/issues/608))

The core point « grid.substitutions » is requested at each read of the grid, in each binary.
The plugin answers it with a `machincast.shared.grid.Substitution`:

```python
from machincast.shared.grid import Substitution


def register(plugin):
	plugin.on("grid.substitutions", lambda data: Substitution(cachés, jouant))
```

- `hidden(event)`: the identifiers of the events that this event plays; out of the grid, they only play through it;
- `playing(event, day)`: the identifier of the event that plays its occurrence starting on that day, or `None` for it to play it itself;
- `occurs(event, day)`, optional: for a recurring event, `False` if it does not play on that day, one of its days of the week, `True` if it plays then, `None` if the plugin does not space it ([#661](https://github.com/dascritch/machincast/issues/661)); a day it does not play has no session, and its slot goes back to what is below.

- `replaying(event, day)`, optional: the past session of another event that its occurrence starting on that day replays, a rerun, `Replay(event, day this session started)`, or `None` ([#691](https://github.com/dascritch/machincast/issues/691)), with `sounds=True` to replay the same sounds of it, in the same order, rather than the list ([#692](https://github.com/dascritch/machincast/issues/692)); it is played by what played it, the show that an alternating slot played there, on the slot of the occurrence, and the event played keeps its session, `Event.replaying`.

They read the event, its `properties` included: that is where a plugin stores its choices.
Called at each read of the grid, they do not read the database.

## Colouring an event

([#635](https://github.com/dascritch/machincast/issues/635), `machincast.shared.colours`)

The core point « grid.event_colour » is requested when a binary colours an event: the calendar of Machin interface (its blocks, and the boxes of its priorities), that of Machin webserver (its grid and its JSON) and the airplay tables, of the On air tab and of the Airplay tab.
Its data: `event`, the identifier of the event, or `None` for the colour of a priority, and `priority`, its priority, or `None` when the caller does not know it, in an airplay table.
The plugin answers a `#rrggbb` colour, or `None` to leave that of the core; the first valid colour wins, another answer is ignored.

```python
def register(plugin):
	plugin.on("grid.event_colour", lambda data: {"show": "#8fd19e"}.get(data["priority"]))
```

- In the calendar of the interface, the name of a block is written in black or in white, whichever contrasts most with what is under it (`readable_text`, WCAG 2 contrast); a priority box coloured by a plugin loses the name of its colour in its tooltip.
- In the intranet, the colour goes through the attributes of the SVG (`fill`, `stroke`) and the `colore` class, with no style written in the page; `texte-clair` puts the text in white on a background that is too dark; the JSON of the calendar gives it as `colour`.
- In an airplay table, the colour of an event is a thick line on the left of its cell (`EventStripe`); only the event is known there, without its priority.

The point is requested at each drawing: the plugin answers from memory, without reading the database each time.

## Giving the metadata of an event

([#649](https://github.com/dascritch/machincast/issues/649), `machincast.shared.metadata`)

The core point « grid.event_metadata » is requested when a binary publishes an event: the publications of the « push » plugin, on air as for the grid, and the exported schedules of the « calendar » plugin.
Its data: `event`, the identifier of the event, or `None` for the fields themselves.
The plugin answers an object: the value of each field by its name, as text, without the fields without value; for `None`, each field, with the value of the radio, empty without it.
The first plugin that gives a field wins; an answer that is not an object, or a value that is not a text, is ignored.
`event_metadata(event)` and `fields()` gather them, in an object where a missing field is empty (`Values`), so that a push model writes it without error.

```python
def register(plugin):
	plugin.on("grid.event_metadata", lambda data: {"podcast": "https://radio.example/podcasts"})
```

The point is requested at each publication: the plugin answers from memory, without reading the database each time.

## Its section in a card

([#611](https://github.com/dascritch/machincast/issues/611), [#591](https://github.com/dascritch/machincast/issues/591))

The core point « interface.<kind>_card » is requested when a card opens, in Machin interface, with `card`, the card, `connection`, its connection, and `parent`: « interface.event_card », « interface.bank_card », « interface.sequence_card », « interface.sound_card » and « interface.feed_card ».
The plugin answers it with a `machincast.interface.card.CardSection`, a `QWidget`, shown above the buttons of the card, or next to the playlist in that of an event:

- `read(identifier)` reads the element, or the one the card copies, in a transaction; `None` for a new element;
- `write(identifier)` writes itself in the transaction of the saving of the element, and raises `machincast.interface.card.Refusal(message, *fields)` to refuse it: the card reports it, and nothing is written;
- its `changed` signal makes the card modified;
- in the card of an event only, `replaces_items(True)` hides the playlist, which it replaces, `replaces_items(False)` gives it back, `grid_widget()` returns what it places under the days of the recurrence, above the explanation of the dates, for example the box that shows it; `None` by default; `grid_replacement()` returns what can take the place of the grid frame, which `replaces_grid(True)` hides, and `replaces_grid(False)` gives back; `days_changed(days)` receives the checked days of the recurrence, from 0 (Monday) to 6, at each change ([#609](https://github.com/dascritch/machincast/issues/609)); `start_changed(day)` the day of the start, or `None` without a start; `modified_grid(text)` says that the section changed the grid immediately, without waiting for the saving, for example a cancelled session: the status bar announces it, and Machin player reads the grid again; a section that replaces the playlist spares it the warning of an empty list ([#661](https://github.com/dascritch/machincast/issues/661)); `replaces_settings(True)` fixes the settings of the event: the card hides the rows of its form, except the internal name, its list and the sections of the other plugins, which are no longer written, and `replaces_settings(False)` gives them back ([#693](https://github.com/dascritch/machincast/issues/693)).
- in all the cards, its `opens(kind, identifier, name)` signal opens the card of an element;
- in all the cards, `warning()` returns its warning, shown at the top of the card, on the orange border, under that of the card itself, each on its line: it refuses nothing; empty by default, it is read again after each read of the element, and at each `warned` signal of the section ([#433](https://github.com/dascritch/machincast/issues/433)).

A section that has nothing to show next to the playlist of an event hides itself (`hide()`), so as not to shift it relative to the form and to the other cards: that of the alternating shows only shows when checked, when it replaces the list; those of « Genre » and of « Regular station ID » place their field in the form of the card, under « Fallback of a dropped stream », and stay hidden.

## Following and checking the cards

([#591](https://github.com/dascritch/machincast/issues/591))

For each kind of element, `event`, `bank`, `sequence`, `sound` and `feed`, three core points:

| Point | How | Data |
| --- | --- | --- |
| `interface.load_<kind>` | notified, when the card has read the element | `category`, `identifier` (`None` for a new element), `copy` |
| `interface.presave_<kind>` | requested, when the card is written, before the saving is committed | `category`, `identifier`, `row` (its row, in JSON, as written), `card`, `connection` |
| `interface.save_<kind>` | notified, once the element is saved | `category`, `identifier`, `row` |

At `interface.presave_<kind>`, a non-empty string refuses the saving: the card reports it, and nothing is written.

```python
def register(plugin):
	plugin.on("interface.presave_bank", lambda data: refuser_sans_majuscule(data["row"]["internal_name"]))
```

The notified points are called in the plugins thread: they do not touch the screen, and open their own connection to read the database.

## Its menus

([#591](https://github.com/dascritch/machincast/issues/591))

- « interface.menu » is requested when the window opens, with `window`, `connection` and `parent`: the plugin answers a `QMenu`, a `QAction`, or a list of them, placed in the menu bar before « Help ».
- « interface.events_list » is requested at each read of the Events tab, with `connection`: the plugin answers, by event identifier, a `machincast.interface.lists.EventNote`, the recurrence to show instead of the days (`recurrence`), and whether it plays the slot instead of the playlist, which, empty, is then not an anomaly (`replaces_items`) ([#661](https://github.com/dascritch/machincast/issues/661)).
	For the typical week, `share` says the part of the width of its slot that the block of an event takes when it is alone there, 0.5 for the half, and `slots_share` the same part for a show, per slot where it plays ([#856](https://github.com/dascritch/machincast/issues/856)); the core does not decide when to leave some, it is up to the plugin.
- « interface.list_columns » is requested when a list is built, with `category`, its kind: the plugin answers a `machincast.interface.lists.ListColumn`, or a list of them, the columns it adds after those of the list, each with its title (`title`) and its values (`values`, called with the connection, in a transaction, at each read of the list, which returns the text of each element by identifier); not in the list of sounds, read by pages ([#711](https://github.com/dascritch/machincast/issues/711)).
- « interface.grid_check » is requested at each read of the « Check the grid » window, of the « Maintenance » menu, with `connection` and `now`: the plugin answers a list of `machincast.interface.grid_check.Remnant`, the outdated remnants it keeps for the coming grid, each with its text (`label`) and what removes it (`remove`, called with the connection, in the transaction of the window), after confirmation ([#703](https://github.com/dascritch/machincast/issues/703)).
- « interface.context_menu » is requested on a right click on a row of a list, outside a choice of elements, with `menu`, `category`, `identifiers` (the selection, or the clicked row), `clicked` and `parent`: the plugin adds its entries to the menu.
- « interface.launched » is requested once the window of Machin interface is shown, with `parent`, this window: the plugin can open its own window there to finish its setting, like the `streaming` plugin, which opens the card of a first destination if none exists ([#372](https://github.com/dascritch/machincast/issues/372)).
- « interface.on_air_outputs » is requested when the sound cards block is built, in the « Audio » page of the Broadcast service settings and the Machin prepare assistant, with `parent`: the plugin answers a list of `machincast.interface.sound_cards.OnAirOutput`, the on-air outputs it makes, like a stream, each a read-only row under the on-air card and its level, with its caption (`caption`), its text (`text`) and its tooltip (`tooltip`), hidden with the on-air row ([#386](https://github.com/dascritch/machincast/issues/386)).
- « interface.banners » is requested every second, without data, for the banner above the tabs (`machincast.interface.plugin_banners`): the plugin answers a list of texts, one line each, for what cannot wait for the opening of its window, like a failing stream; the banner disappears when no plugin has anything to say. It answers fast, without network, like « interface.plugin_notice » ([#822](https://github.com/dascritch/machincast/issues/822)).
- « interface.cut_menu » is requested at each build of the « Cut » submenu of the air, in the « Broadcast » menu as on a right click on a sound of the On air tab, with `menu`, `connection`, `parent`, `modified_grid()`, which makes Machin player read the grid again, `announce(text)`, which writes in the status bar, and `preview(sound)`, which opens the pre-listen of a sound: the plugin adds its entries to the menu ([#473](https://github.com/dascritch/machincast/issues/473)).
- The « Plugins » menu opens its window and its settings (below); « interface.plugin_notice » is requested at each opening of this menu, without data: the plugin answers a short text, what asks for action in its window, which its entry shows after its name, with the warning icon, or `None` or an empty text when it has nothing to report ([#781](https://github.com/dascritch/machincast/issues/781)). It is requested in the thread of the interface, at each opening of the menu: it answers quickly, without network.

## Tinting the waveform of a file

([#807](https://github.com/dascritch/machincast/issues/807), `machincast.interface.wave_tint`)

The core point « interface.wave_tint » is requested by Machin interface, without data, at the building of each waveform, in the pre-listen, the card of a sound and the On air tab.
The plugin answers a `machincast.interface.wave_tint.WaveTint`:

```python
from machincast.interface.wave_tint import WaveTint


def register(plugin):
	plugin.on("interface.wave_tint", lambda data: WaveTint(((0.0, 250.0), (250.0, 4000.0)), colour))


def colour(levels, text):
	"""levels: that of each band; text: the colour of the drawing without a plugin. Returns a QColor."""
	return text
```

- `bands`: the frequency bands whose level the plugin wants, in hertz, from the lower bound included to the upper bound excluded; 24 kHz at most.
- `colour(levels, text)`: the colour of a column of the timeline, from the mean level of each band, in the order of the bands, of the measures that fall in it, and the colour of the text, that of the drawing without a plugin.
	The timeline draws it at the opacities of its two curves, peaks and mean level: the plugin gives the hue, not the brightness.
	It is called in the thread of the interface, once per column, then kept: it answers fast, without network; its failure is recorded, and the waveform becomes grey again.
- The level of a band is measured by FFT, at 62.5 Hz per band: a narrower band has no effect.
- The first valid answer wins; without an answer, the waveform is grey.

## The entry points of a new plugin

When each plugin is created, the list of the entry points it offers is reviewed with the project lead ([#348](https://github.com/dascritch/machincast/issues/348)): general menu, context menu, section of a card, check before saving, points of Machin player, of Machin indexer or of Machin webserver, `log_incident`, and the points it declares for other plugins (`plugin.declare`).
A need that no point covers is a ticket of the core, which adds its point to `points.CORE`, described.

## Its settings in the interface

The « Plugins » menu of Machin interface opens the window of each enabled plugin, with its name, its version and its description ([#587](https://github.com/dascritch/machincast/issues/587)).
The window has no « Close » button: the cross and Escape close it, and a plugin that saves closes it at the end of its saving with `self.window().close()`, and its « Save » button is greyed until a field has changed ([#959](https://github.com/dascritch/machincast/issues/959)).
A plugin that hooks into `Machin_interface` adds its settings there by answering the requested point `interface.plugin_window` with a `QWidget`, whose parent is the window (`data["parent"]`):

```python
from PySide6.QtWidgets import QCheckBox


def register(plugin):
	plugin.on("interface.plugin_window", lambda data: QCheckBox("Sonner les heures", data["parent"]))
```

Only the plugin of the window is requested (`Points.collect_from`); its settings are saved where it decides, in its `[plugins.<name>]` section or its tables.

## Its templates in the intranet

The pages of Machin webserver come from Jinja2 templates, in `src/machincast/webserver/templates/` ([#597](https://github.com/dascritch/machincast/issues/597)).
A plugin that hooks into `Machin_webserver` overrides one by providing, in its `templates/`, a file of the same name; the first plugin, in the order of `[plugins] enabled`, wins.
To add to the original rather than replace it, the template extends it under the name `machincast/<name>`:

```jinja
{# plugins/horloge/templates/documentation.html.jinja #}
{% extends "machincast/documentation.html.jinja" %}
{% block main %}{{ super() }}<p>{{ _("Next event") }}</p>{% endblock %}
```

Escaping is automatic; a missing variable is an error. A page of the plugin renders its own templates through `tools.render("horloge.html.jinja", nom=…)`.

The hour grid of the calendar also comes from these templates ([#736](https://github.com/dascritch/machincast/issues/736)): `hour_grid.html.jinja`, the week, `hour_grid_document.html.jinja`, the standalone document that the « calendar » and « push » plugins reuse, `hcalendar.html.jinja` and `vcalendar.html.jinja`, the hCalendar, and `metadata.html.jinja`, a metadata value; a plugin overrides them likewise.
Outside the intranet, in the interface or Machin player, a plugin renders its own templates, those of its package, through `machincast.templating.Templates`:

```python
from machincast import templating
from machincast_horloge.texts import t

TEMPLATES = templating.Templates("machincast_horloge", gettext=t)
TEMPLATES.render("cadran.html.jinja", nom="Matinale")  # machincast_horloge/templates/cadran.html.jinja
```

Its texts are written there `_("…")`, which `t` translates.
A translation is safe there: Jinja2 writes it as is, without escaping its apostrophe; the values it receives through `.format(…)` are escaped.
The « calendar » (`days.html.jinja`) and « cartwall » (`section.html.jinja`, its section of the home page of the intranet) plugins do it this way.

## Its pages in the intranet

A plugin that hooks into `Machin_webserver` adds its pages, its API routes and its static files there ([#588](https://github.com/dascritch/machincast/issues/588)), by answering the requested point `intranet.extensions` with a `machincast.webserver.extensions.Extension`:

```python
from pathlib import Path

from machincast.webserver.extensions import Endpoint, Extension, HomeSection, Page

STATIC = Path(__file__).parent / "static"


async def cadran(tools, request):
	return f'<p id="horloge">{tools.session.user}</p>'


async def cadran_accueil(tools, request):
	return '<section id="horloge"><h2>Horloge</h2></section>'


async def sonner(tools, request):
	answer = await tools.ask(contract.Request(insert=contract.Insert(sequence_id=12)))
	return 200, {"outcome": answer.outcome.value, "reason": answer.reason}


def register(plugin):
	plugin.on(
		"intranet.extensions",
		lambda data: Extension(
			pages=(Page("", "Horloge", cadran, navigation="Horloge", assets=("horloge.css", "horloge.js")),),
			endpoints=(Endpoint("POST", "sonner", sonner, role="actions", summary="Fait sonner l'horloge"),),
			static=STATIC,
			home=(HomeSection(cadran_accueil, assets=("horloge.css",)),),
		),
	)
```

- A page is served in GET under `/plugins/<name>/<path>`, in the template of the intranet; with a label (`navigation`), it enters the banner.
- The pages, the sections of the home page and the static files are only served with the « web_space » plugin; the API routes, with « api » alone ([#999](https://github.com/dascritch/machincast/issues/999)).
- A section of the home page (`HomeSection`) is added under the live on-air block, without a page nor an entry in the banner, for an account of the requested role; empty, it adds nothing.
- An API route is served under `/api/v1/plugins/<name>/<path>`, in GET or in POST, and returns a status and a JSON value.
	The OpenAPI schema of the API, `/api/v1/openapi.json`, describes it with its plugin, its role and its summary, `summary` ([#602](https://github.com/dascritch/machincast/issues/602)).
- The requested role (`role`) is `consult`, by default, or `actions`; without a session, a page leads to the login and a route answers 401; an insufficient role receives 403.
- The static files are those of a single directory (`static`), served under `/plugins/<name>/static/`, of the types `.css`, `.js`, `.svg`, `.png`, `.woff2` and `.json`.
	The intranet refuses the styles and the scripts written in the page: they go into these files, which the page loads through `assets`.
- `tools` gives the session (`tools.session.user`, `tools.session.role`), the plugin repository under the `machincast_webserver` role in a separate thread (`await tools.repository(open_genres, function)`), the last on-air state (`await tools.state()`), the agenda (`await tools.agenda(date)`) and template rendering (`tools.render(...)`).
	Requests to Machin player are made in the name of the account by `await tools.ask(request)`.
	A route that lets its caller send a request again without replaying it puts in `request.id` the identifier the caller gives, a new one for each request: Machin player remembers its answer for one minute, and refuses an identifier already taken by another one ([#1174](https://github.com/dascritch/machincast/issues/1174)).
	It is reserved to sessions with the `actions` role: a `consult` session receives a refusal and sends nothing on the socket, even from a GET route declared `consult` ([#1175](https://github.com/dascritch/machincast/issues/1175)).
	The answer carries an outcome, `answer.outcome`: `done`, `refused` with `answer.reason`, or `unknown` when Machin player did not answer after the request was sent ([#1173](https://github.com/dascritch/machincast/issues/1173)).
	A plugin opens neither the database nor the socket of Machin player itself.

Details: [specification, § 14.3](../spec/14-plugins/14.3-pages-et-routes-intranet.md).

## Its properties, in the properties column

([#607](https://github.com/dascritch/machincast/issues/607))

The elements, `events`, `banks`, `sounds`, `sequences` and `feeds`, as well as `api_users` and `api_sessions`, have a `properties` column, a JSON object.
A plugin stores what is its own there under the key of its name, `{"horloge": {…}}`, without touching the other keys: `properties = properties || jsonb_build_object('horloge', %s::jsonb)`.
It is the first choice, before a table of the plugin, whose creation is first asked of the maintainer.

## Its tables and its install.sh

([#586](https://github.com/dascritch/machincast/issues/586), `machincast.plugins.schema`)

The tables of a plugin come from its migrations, in `migrations/`, in the format of those of the core ([database rules](../regles/base-de-donnees.md#migrations)): `<name>.NNNN.<subject>.sql` and its rollback `<name>.NNNN.<subject>.rollback.sql`.
Prefixed by the name of the plugin, their identifiers never cross those of the core nor those of another plugin.

```sql
-- plugins/horloge/migrations/horloge.0001.sonneries.sql
CREATE TABLE horloge__sonneries (
	id bigserial PRIMARY KEY,
	sound_id bigint REFERENCES sounds (id) ON DELETE CASCADE,
	ring text NOT NULL
);
GRANT SELECT ON horloge__sonneries TO machincast_player;
```

- A table of a plugin can refer to those of the core; never the reverse: the core ignores its plugins.
	A foreign key towards the core cascades (`ON DELETE CASCADE`) or is set to `NULL`, so that the deletion of an element of the core never depends on a plugin.
- Its `GRANT`s only give to the roles of the binaries it hooks into (`machincast_player` for `Machin_player`…): the installation refuses a plugin that gives to another.
- Each table, view, sequence or type it creates starts with its name followed by `__`: `horloge__sonneries`, `cartwall__buttons`; a hyphen of the name becomes `_` (`mini-horloge`: `mini_horloge__`). The installation refuses a migration that creates a table without this prefix: it never crosses those of the core nor of another plugin.

Its tables are only created by its `install.sh`: a plugin that has migrations without `install.sh` is refused ([#587](https://github.com/dascritch/machincast/issues/587)).
- On validating the « Broadcast service settings… » that enable it, Machin interface runs its `install.sh`, with `--backups` and `--config`, without a terminal.
- `./install.sh`, that of MachinCast, runs again that of each enabled plugin, with `--config` (and `--simulation` in simulation), for its updates.
No need to declare its own tables in `requires.tables`: as long as its migrations are not applied, each binary sets it aside, and says how to install it.

Its `install.sh` runs the common installation, with the Python of the venv of MachinCast, `MACHINCAST_PYTHON` when the interface runs it; it can do other preparations before:

```bash
#!/usr/bin/env bash
# Installe ou met à jour le plugin (sans option), le désinstalle (--remove), ou dit ce qui serait fait (--simulation).
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"
```

- Without an option, it applies the missing migrations, on the production database, after a backup (`pg_dump`, like `Machin maintenance-db`); nothing if there is nothing to do.
- `--remove` rolls back its migrations, after a backup: its tables go, no table of the core nor of another plugin is touched.
- `--simulation` says what would be done, without doing anything.
- Badly named migrations, without rollback, or that give to the wrong role, refuse the installation (code 2), without backup nor change; a failed backup or database, code 1.

`Machin maintenance-db` does not touch the tables of the plugins: only their `install.sh` creates, updates or removes them.

## Testing it

The tests of a plugin are in its `tests/`, apart from those of MachinCast.
`bin/Machin dev-test` runs them after those of the core, one `mypy --strict` and one `pytest` per plugin; `bin/Machin dev-test --scenarios plugins` only runs those, with the scenarios of the foundation.

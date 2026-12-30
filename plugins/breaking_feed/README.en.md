# Breaking event towards a feed (breaking_feed)

Cut the antenna at once towards an outside feed, to start an unplanned show as quickly as possible ([#473](https://github.com/dascritch/machincast/issues/473)).

- User guide: [doc/imprevu.md](doc/imprevu.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and restart the broadcast and the interface, which load it at startup.
It has no table, no column and no setting of its own: its breaking events are events of the core, of the `breaking` priority ([#402](https://github.com/dascritch/machincast/issues/402)), marked as its own in their `properties`, `{"breaking_feed": {"feed": <feed>}}`.
Its migration gives `machincast_player` the sole right to write `deleted_at` of the events, to mark the ended breaking event deleted ([#729](https://github.com/dascritch/machincast/issues/729)); the validation that enables it, or `./install.sh`, applies it, and its uninstallation removes it.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_player` and `Machin_interface`. |
| `migrations/` | The right of `machincast_player` to write `deleted_at` of the events. |
| `src/machincast_breaking_feed/__init__.py` | Its « towards a feed… » entry in the « Cut » submenu, through the « interface.cut_menu » point. |
| `src/machincast_breaking_feed/window.py` | Its window: the public title, the feed, the duration, and the creation of the breaking event, named after its start. |
| `src/machincast_breaking_feed/cleanup.py` | In Machin player, the ended breaking event of the plugin marked deleted. |
| `src/machincast_breaking_feed/probe.py` | The listening of the feed, without playing it: its level and its buffer, or the audio input of an input feed. |
| `src/machincast_breaking_feed/queries.py` | Its queries: the feeds, the stream that follows one of them, created if need be, and the breaking event created. |
| `src/machincast_breaking_feed/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

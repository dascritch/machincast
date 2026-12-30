# Calendar (calendar)

The schedule of the shows and specials of the coming weeks, exported from Machin interface to print it, by week or by day, in PDF, HTML or CSV ([#662](https://github.com/dascritch/machincast/issues/662)).
It shows what the grid plays: the show of an alternating slot, a rerun under the name of the rerun show, and the colours of the shows.

- User guide: [doc/calendrier.md](doc/calendrier.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and restart the interface, which loads it at startup.
It has neither table nor column: it reads the grid, with the role of the interface, and keeps the settings of the last export in the `parameters` table of the core, scope `calendar`, name `export`, without a secret.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["calendar"]
```

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface` only. |
| `src/machincast_calendar/planning.py` | The sessions of the schedule, read in the grid, with the substitutions and the colours of the plugins; the possible dates. |
| `src/machincast_calendar/rendering.py` | The schedule in HTML, by week or by day, in PDF, printed by Qt, and in CSV. |
| `src/machincast_calendar/settings.py` | The settings of the last export, kept for the next ones. |
| `src/machincast_calendar/window.py` | The window of the plugin, « Plugins » menu, through the « interface.plugin_window » point. |
| `src/machincast_calendar/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core; they also load the `alternation` and `rerun` plugins. |

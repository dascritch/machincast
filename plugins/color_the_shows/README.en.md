# Show colours (color_the_shows)

Each event takes the colour of its genre, talk, jazz, metal, reggae…, or that of its priority, in the calendar of Machin interface, that of Machin webserver, the airplay tables ([#628](https://github.com/dascritch/machincast/issues/628)) and the grid that the « push » plugin publishes ([#303](https://github.com/dascritch/machincast/issues/303)), through the « grid.event_colour » point of the core ([#635](https://github.com/dascritch/machincast/issues/635)).

- User guide: [doc/couleurs.md](doc/couleurs.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate: its `install.sh` creates its tables, after a backup of the database.
Then restart the intranet server and the interface, which load it at startup.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["color_the_shows"]
```

then `plugins/color_the_shows/install.sh`.
`plugins/color_the_shows/install.sh --remove` removes its tables, after a backup; the genre of the events stays in their `properties` column, ignored.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface`, `Machin_webserver` and `Machin_cast`. |
| `migrations/color_the_shows.0001.colours.sql` | The `color_the_shows__genres` and `color_the_shows__priorities` tables, and their default values. |
| `migrations/color_the_shows.0003.cast.sql` | The reading of these tables by Machin cast, for the grid of the « push » plugin, instead of Machin player (`color_the_shows.0002.player.sql`). |
| `src/machincast_color_the_shows/palette.py` | Its answer to the « grid.event_colour » point, from memory, read again at most every 30 seconds. |
| `src/machincast_color_the_shows/column.py` | The « Genre » column of the Events tab, through the « interface.list_columns » point ([#711](https://github.com/dascritch/machincast/issues/711)). |
| `src/machincast_color_the_shows/section.py` | The « Genre » section of the card of an event, through the « interface.event_card » point. |
| `src/machincast_color_the_shows/settings.py` | The window of the plugin, « Plugins » menu: the genres and the colours of the priorities. |
| `src/machincast_color_the_shows/queries.py` | Its queries, and the writing of `properties`, under the key of the plugin only. |
| `src/machincast_color_the_shows/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

## Its data

```json
{"color_the_shows": {"genre": 2}}
```

The default colours: specials `#f08c8c`, shows `#8fd19e`, background programming `#b4b4b4`; talk `#f2c14e`, jazz `#5b8def`, metal `#3d3d3d`, reggae `#e07b39`.

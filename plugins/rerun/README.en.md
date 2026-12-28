# Reruns (rerun)

A rerun plays again, a few days later, the previous session of a show or of a special: its same sounds, in the same order, or its list, drawn again ([#664](https://github.com/dascritch/machincast/issues/664)).
It is set in the card of the rerun show; on air, in the calendar, the intranet and the public display, it plays and shows itself under the name of the show.

- User guide: [doc/rediffusion.md](doc/rediffusion.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It has neither table nor column: a rerun is an event, its settings in its `properties` column, under the `rerun` key.
Then restart the broadcast, the intranet server and the interface, which load it at startup.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["rerun"]
```

`plugins/rerun/install.sh --remove` removes nothing: once disabled, the plugin lets the events of the reruns play their own list, empty.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_player`, `Machin_cast`, `Machin_interface` and `Machin_webserver`, the binaries that read the grid. |
| `src/machincast_rerun/replay.py` | The rerun of an event, read in `properties`, and the session it plays again: its answer to the « grid.substitutions » point ([#691](https://github.com/dascritch/machincast/issues/691), [#692](https://github.com/dascritch/machincast/issues/692)). |
| `src/machincast_rerun/section.py` | The « Reruns » section of the card of an event: the reruns of a show, or what a rerun reruns, whose settings it fixes ([#693](https://github.com/dascritch/machincast/issues/693)). |
| `src/machincast_rerun/checking.py` | The refused overlaps, over the next twelve weeks. |
| `src/machincast_rerun/notes.py` | What the Events tab says about a rerun, through the « interface.events_list » point. |
| `src/machincast_rerun/queries.py` | The reading and writing of the events of the reruns. |
| `src/machincast_rerun/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core; those of an alternating slot also load the `alternation` plugin. |

## Its data

```json
{"rerun": {"source": 12, "offset": 1, "sounds": true}}
```

- `source`: the rerun show or special.
- `offset`: from `0`, the same day, to `15`, the days between the replayed session and the rerun.
- `sounds`: `true`, its same sounds, `false`, its list, drawn again.

A recurring rerun has the days of its source, shifted; that of a single session has no day.
An invalid setting plays the event itself.

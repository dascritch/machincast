# Alternating shows (alternation)

Shows that share the same time slot, one per week of the month, or every other week: a « meta » event plays, each week, the one that is chosen, and the On air tab, the calendar, the intranet and the public display play it and show it under its name ([#609](https://github.com/dascritch/machincast/issues/609), child ticket of [#606](https://github.com/dascritch/machincast/issues/606)).

- User guide: [doc/alternance.md](doc/alternance.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It has neither table nor column: its data are in the `properties` column of the events, under the `alternation` key ([#607](https://github.com/dascritch/machincast/issues/607)).
Then restart the broadcast, the intranet server and the interface, which load it at startup.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["alternation"]
```

`plugins/alternation/install.sh --remove` removes nothing: once disabled, the plugin lets the meta events play their own list, and the shows of the alternation get their own dates back.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_player`, `Machin_cast`, `Machin_interface` and `Machin_webserver`, the binaries that read the grid. |
| `src/machincast_alternation/rotation.py` | The alternation of an event, read in `properties`, and the show that plays each occurrence: its answer to the « grid.substitutions » point ([#608](https://github.com/dascritch/machincast/issues/608)). |
| `src/machincast_alternation/section.py` | The « Alternating shows » section of the card of an event, through the « interface.event_card » point ([#611](https://github.com/dascritch/machincast/issues/611)). |
| `src/machincast_alternation/queries.py` | The reading and writing of `properties`, under the key of the plugin only, and the creation of a show on the shared slot. |
| `src/machincast_alternation/labels.py` | The names of the rhythms and of the ranks of the rotation, and the rule that plays a show. |
| `src/machincast_alternation/sharing.py` | What the card of a show of the alternation says about the slot it shares, in place of the box of its grid. |
| `src/machincast_alternation/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

## Its data

```json
{"alternation": {"mode": "monthly", "candidates": [12, 13, 14], "rotation": {"1": 12, "2": 13, "3": 14, "4": 13, "5": null}, "choices": {"2026-12-16": 12}}}
```

- `mode`: `monthly`, by month, `fortnightly`, by fortnight, `three_weekly`, every third week, or `four_weekly`, every fourth week; `monthly` without it.
- `candidates`: the shows that share the slot; outside the grid, they no longer play except through the meta event.
- `rotation`: by month, for the 1st to the 5th occurrence of the day of the event in the month, the show that plays; by fortnight, every third or fourth week, for each week of the cycle, counted from the week of the first occurrence of the event, from one month to the next (`rotation.cycle`); `null`, the meta event plays itself.
- `choices`: for a date, the show that plays, in place of the rotation.

A show that is not among the `candidates` is ignored.

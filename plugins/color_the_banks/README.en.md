# Coloured banks (color_the_banks)

Each bank has its colour in the tables of Machin interface and, if wanted, on the timeline of the On-air tab ([#1312](https://github.com/dascritch/machincast/issues/1312)).

- User guide: [doc/couleurs-des-banques.en.md](doc/couleurs-des-banques.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It has no table nor column of its own: the colour of a bank is in its `properties` column, and its setting in the `parameters` table of the core.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface`. |
| `src/machincast_color_the_banks/palette.py` | Its answer to the point « interface.bank_colour », from memory, reread every 30 seconds at most. |
| `src/machincast_color_the_banks/section.py` | The « Colour » line of the card of a bank, through the point « interface.bank_card ». |
| `src/machincast_color_the_banks/settings.py` | The window of the plugin, « Plugins » menu: colour the timeline too. |
| `src/machincast_color_the_banks/banks_repository.py` | The port through which the plugin reads and sets the colours. |
| `src/machincast_color_the_banks/banks_postgres.py` | Its queries, and the writing of `properties`, under the only key of the plugin. |
| `src/machincast_color_the_banks/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, in memory, and the contract suite of its port. |

## Its data

```json
{"color_the_banks": {"colour": "#5b8def"}}
```

The timeline can also be set by `machincast.toml`:

```toml
[parameters.color_the_banks.timeline]
on = true
```

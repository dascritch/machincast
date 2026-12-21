# Loudness normalisation (loudness_normalization)

Each sound brought to a target loudness, EBU R128, without its peak exceeding a ceiling, with a manual adjustment per sound ([#43](https://github.com/dascritch/machincast/issues/43)).
The plugin relies on the measurement of the full audit of the core ([#642](https://github.com/dascritch/machincast/issues/642)) and on the « player.sound_gain » point ([#643](https://github.com/dascritch/machincast/issues/643)): without it, Machin player plays the sounds as they are, and their card shows nothing of it.

- User guide: [doc/normalisation.md](doc/normalisation.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and set it in its window, « Plugins » menu, « Loudness normalisation ».
It has neither table nor column: the manual adjustment of each sound is in its `properties` column, under the `loudness_normalization` key.
Then restart the broadcast, the indexing and the interface, which load it at startup.

Its section, as the window writes it, or by hand:

```toml
[plugins]
enabled = ["loudness_normalization"]

[plugins.loudness_normalization]
# The target loudness, in LUFS, from -40 to -5; -23 by default (EBU R128).
target = -23.0
# The peak ceiling, in dBFS, from -12 to 0; -1 by default: the peak of a sound, gain included, never goes beyond it.
ceiling = -1.0
```

At « maximum dynamics » ([#677](https://github.com/dascritch/machincast/issues/677)), the peak of each sound is brought to the ceiling, without a target loudness:

```toml
[plugins.loudness_normalization]
mode = "peak"
ceiling = -1.0
```

The comments are those that the window writes, in French.
Refused settings are recorded in the journal of the program, and no gain is applied.
`plugins/loudness_normalization/install.sh --remove` removes nothing: once disabled, the plugin lets Machin player play the sounds as they are.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_player`, `Machin_indexer` and `Machin_interface`. |
| `src/machincast_loudness_normalization/rule.py` | Its settings, and the rule of the gain: automatic plus manual, bounded by the peak ceiling. |
| `src/machincast_loudness_normalization/gain.py` | Its answer to the « player.sound_gain » point, and, at the « indexer.sound_detailed » point, the manual adjustment brought back under the ceiling after an update of the file, with an incident in the log. |
| `src/machincast_loudness_normalization/section.py` | The « Level » box of the card of a sound, under the « File » box, through the « interface.sound_card » point. |
| `src/machincast_loudness_normalization/bank_section.py` | The target and the ceiling of a bank of its own, in its card, through the « interface.bank_card » point. |
| `src/machincast_loudness_normalization/slider.py` | The slider of a loudness or of a peak, to the half decibel. |
| `src/machincast_loudness_normalization/settings.py` | The window of the plugin: the target and the ceiling, written into `machincast.toml`, then the advance of the update of the stored gains, which closes the window at its end. |
| `src/machincast_loudness_normalization/regain.py` | The update of the stored gains, in a worker thread, in batches. |
| `src/machincast_loudness_normalization/queries.py` | The reading and writing of `properties`, under the key of the plugin only, and the incident of the log. |
| `src/machincast_loudness_normalization/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

## Its data

```json
{"loudness": {"integrated": -17.4, "peak": -0.3}, "loudness_normalization": {"gain": -2.5}}
```

`loudness` is the measurement of the core; `loudness_normalization.gain`, the manual adjustment, in dB.
A bank has, in its own, `{"loudness_normalization": {"target": -16.0, "ceiling": -2.0}}`, one or the other, or none.

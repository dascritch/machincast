# Rainbow waveforms (rainbow_waveforms)

Each column of the waveform of a sound takes the colour of its frequencies: bass in red, mids in green, treble in blue ([#807](https://github.com/dascritch/machincast/issues/807)).

- User guide: [doc/arc-en-ciel.md](doc/arc-en-ciel.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It has neither table, column nor setting.
Then restart the interface, which loads it at startup.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["rainbow_waveforms"]
```

`plugins/rainbow_waveforms/install.sh --remove` removes nothing: once disabled, the plugin lets the waveform go back to grey.

It asks GStreamer for the `spectrum` element, from the `gstreamer1.0-plugins-good` package, which MachinCast already requires.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface`. |
| `src/machincast_rainbow_waveforms/__init__.py` | Through the « interface.wave_tint » point ([#807](https://github.com/dascritch/machincast/issues/807)), the frequency bands to measure and the colour of each column. |
| `src/machincast_rainbow_waveforms/colours.py` | The three bands, from 0 to 100 Hz, from 100 Hz to 1 kHz and from 1 to 20 kHz, and the colour of a column from their levels. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

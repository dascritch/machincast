# Live recording (live_recording)

The chosen feeds and audio inputs are recorded while they are on air, from their source, without the processing of the antenna ([#733](https://github.com/dascritch/machincast/issues/733)).

- User guide: [doc/enregistrement-du-direct.en.md](doc/enregistrement-du-direct.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate and restart the broadcast.
It has no table nor column of its own: its settings are in the `parameters` table of the core.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_cast` and `Machin_interface`. |
| `src/machincast_live_recording/recorder.py` | In Machin cast, the recording of each broadcast, in its thread. |
| `src/machincast_live_recording/live_source.py` | The source, opened by GStreamer: a feed, or an audio input. |
| `src/machincast_live_recording/recordings.py` | The settings, the formats and the names of the files. |
| `src/machincast_live_recording/window.py` | The window of the plugin, « Plugins » menu. |
| `src/machincast_live_recording/recordings_repository.py` | The port through which the plugin reads the database and writes in it. |
| `src/machincast_live_recording/recordings_postgres.py` | Its queries. |
| `src/machincast_live_recording/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, and the contract suite of its port. |

## Its data

Its settings can also be written in `machincast.toml`:

```toml
[parameters.live_recording.recorder]
# The numbers of the feeds to record.
feeds = [3]
directory = "/srv/recordings"
# ".flac", ".ogg" or ".mp3"; rate, in kb/s, has no effect in FLAC.
extension = ".flac"
rate = 192
```

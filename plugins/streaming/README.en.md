# Streaming (streaming)

The sound of the antenna sent to Icecast relays, in MP3, Ogg Vorbis or AAC, with the public text of each sound as the title of the stream ([#386](https://github.com/dascritch/machincast/issues/386)).
The listeners listen to the station on the relay, never on the playout machine.

- User guide: [doc/stream.md](doc/stream.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

The encoders come from the packages that `./install.sh` already installs: `lamemp3enc` (MP3) from `gstreamer1.0-plugins-good`, `vorbisenc` and `oggmux` (Ogg Vorbis) from `gstreamer1.0-plugins-base`, `voaacenc` (AAC) from `gstreamer1.0-plugins-bad`, like `proxysink` and `proxysrc`, which link the capture of the antenna to its encoding ([#811](https://github.com/dascritch/machincast/issues/811)).

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and set its destinations in its window, « Plugins » menu, « Streaming ».
It has no table nor column of its own: its destinations are parameters of the `parameters` table of the core, scope `streaming`, their passwords encrypted by the `parameters.key` key of `machincast.toml`.
Then restart the broadcast and the interface, which load it at startup; a destination changed afterwards is read again by Machin player every 30 seconds, without restarting the broadcast.

A destination also has an output URL, a delay and a number of reconnection attempts, and an alert in the banner of the interface ([#822](https://github.com/dascritch/machincast/issues/822)).

The plugin declares `virtual_output` in its manifest: enabled, the « Virtual output (streaming) » entry of the air is allowed in the preferences, even with the broadcast service, for an air that only goes out as a stream, without a sound card ([#822](https://github.com/dascritch/machincast/issues/822)).

The antenna must be on a PipeWire or PulseAudio output: the plugin captures the monitoring port of its card, like the VU-meter, and the ALSA output has none.

## Deploying with Ansible

The destinations can come from `machincast.toml`, imported into the database by `./install.sh`, or at the start of Machin player and Machin interface, which then remove the secrets from the file ([Security, secrets of the plugins](../../doc/en/administration/securite.md#secrets-of-the-plugins)); the password goes into the `secret` subtable:

```toml
[plugins]
enabled = ["streaming"]

[parameters.streaming.principal]
address = "https://relais.example:8443/radio.mp3"
user = "source"
format = "mp3"          # mp3, ogg or aac
mode = "cbr"            # cbr; vbr, bounded variable bitrate, in ogg only
bitrate = 128           # in kb/s: constant, or the highest of a variable bitrate
active = true
stream_name = ""        # the public name of the stream; empty: metadata.public_text
latin1_titles = false   # mp3 and aac: titles transliterated into ISO-8859-1

[parameters.streaming.principal.secret]
password = "hackme"
```

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_player` and `Machin_interface`. |
| `src/machincast_streaming/destinations.py` | The destinations, their settings, their check and their summary. |
| `src/machincast_streaming/encoding.py` | The GStreamer pipeline: the on-air monitoring port, encoded, and the chained Ogg streams. |
| `src/machincast_streaming/icecast.py` | The Icecast source client (HTTP PUT) and the title through the administration of the relay. |
| `src/machincast_streaming/streamer.py` | The threads of the destinations in Machin player, their retries and their incidents. |
| `src/machincast_streaming/window.py` | The window of the plugin, « Plugins » menu: the list of destinations. |
| `src/machincast_streaming/card.py` | The card of a destination, its connection test and the eye of its password ([#797](https://github.com/dascritch/machincast/issues/797)). |
| `src/machincast_streaming/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, towards an imitated Icecast relay (`tests/relay.py`), run by `bin/Machin dev-test`, after those of the core. |

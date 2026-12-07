# Streaming

The « Streaming » plugin sends the on-air sound to one or several Icecast relays, which broadcast it to the listeners ([#386](https://github.com/dascritch/machincast/issues/386)).
Nobody listens to the station directly on the playout machine: the relay takes care of it, and bears the load.

## What goes into the stream

- The sound of the antenna, as the on-air card plays it, captured on its monitoring port, like the VU-meter of the On air tab: sounds, crossfades and streams included.
	The pre-listen never goes into the stream.
- The title of the stream: the public text of each sound, as on the public page, hiding included; a hidden sound gives the public name of its show, of its sequence or of its bank, otherwise the public text of the station.
	In MP3 and in AAC, it goes through the administration of the relay; in Ogg Vorbis, it is in the stream itself: each sound starts a new chained stream, as the other Icecast sources do.

The antenna must be on a PipeWire or PulseAudio output: the ALSA output has no monitoring port, and the stream does not go.

## Setting the destinations

**Plugins** menu, **Streaming**.

1. **➕ Add a destination**, then fill in its row:
	- its **Name**, letters without accents, digits, `-` and `_`: `principal`, `mobile`;
	- **Active**, ticked for it to go;
	- its **Address**: `http://` or `https://`, the relay, its port, 8000 without a port, then the mount point: `https://relais.example:8443/radio.mp3`;
	- the **Account** and the **Password** of the source on the relay, `source` most often;
	- the **Format**: **MP3**, **Ogg Vorbis** or **AAC**;
	- the **Mode**: **CBR**, constant bitrate, or **VBR**, bounded variable bitrate, in Ogg Vorbis only;
	- the **Bitrate**, in kb/s: constant, or the highest of a variable bitrate;
	- the **Public name** of the stream, which the relay shows; empty, it is the public text of the station.
2. **Save**: a badly set destination is refused, and the window says why.

The password in the database is never shown: the empty field, marked « unchanged », keeps it.
It is encrypted in the database by the `parameters.key` key of `machincast.toml`; without a key, it is not saved.

A changed destination is read again by Machin player in less than a minute, without restarting the broadcast: it goes again with its new settings.
**➖ Remove the destination**, then save, stops it.

The active destinations show in the **Broadcast service settings**, **Audio** page, under the on-air card, one **Stream** row each: « relais.example (MP3, CBR 128 kb/s) ».

## When the relay does not answer

An unreachable relay, one that refuses the source (wrong password, mount point already taken), or that cuts the connection, is an incident, « stream failed », in the Incidents tab: « “principal”: the relay refused the source: 401 Unauthorized ».
It is only recorded once as long as the destination fails; Machin player tries again every 5 seconds, and the sending resumes as soon as the relay accepts it.
Meanwhile, the antenna goes on: the stream is never waited for.

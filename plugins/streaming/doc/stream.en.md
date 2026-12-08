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

The window shows the destinations, one per row: name, active or not, address, format, bitrate and public name.
Each destination is set in its card ([#797](https://github.com/dascritch/machincast/issues/797)): **➕ Add a destination** opens a new one, **Edit the destination** or a double click on its row opens its own.

1. Fill in the card:
	- its **Name**, letters without accents, digits, `-` and `_`: `principal`, `mobile`;
	- **Active**, ticked for Machin player to send it;
	- its **Address**: `http://` or `https://`, the relay, its port, 8000 without a port, then the mount point; the empty field shows the expected format, `https://relais.example:8000/radio.mp3`;
	- the **Account** of the source on the relay, `source` most often, already proposed;
	- its **Password** on the relay;
	- the **Format**, among those whose encoder is installed on the computer: **MP3**, **Ogg Vorbis**, **AAC**;
	- the **Bitrate**, from 64 to 224 kb/s, always constant (CBR);
	- the **Public name** of the stream, which the relay shows; empty, it is the public text of the station, which the field shows.
2. **Test the connection**: MachinCast opens a source on the relay, without sending anything, then closes it; the card says whether the relay accepts it, otherwise the error and what it most often means: wrong account or password (401), mount point already taken (403), including by Machin player itself if the destination is active.
3. **Save**: a badly set destination is refused, and the card says why.
	If the connection has not been tested since the last change, the card offers to test it first.

The password in the database is not shown: the empty field, marked « unchanged », keeps it, even if the destination is renamed.
The eye next to the field reveals it.
The broadcast service installed, a window first explains that the password of the session must be typed, the one that opens the computer, not the one of the stream; polkit then asks for it.
Without the service installed, on a development computer, the password is revealed without asking anything.
It is encrypted in the database by the `parameters.key` key of `machincast.toml`; without a key, it is not saved.

A changed destination is read again by Machin player in less than a minute, without restarting the broadcast: it goes again with its new settings.
**➖ Remove the destination**, once confirmed, removes it from the database, and stops it.

A destination set outside the card, by Ansible in `machincast.toml`, may have another bitrate, or a bounded variable bitrate (VBR) in Ogg Vorbis: the card keeps its bitrate, but saves it as a constant bitrate.

The active destinations show in the **Broadcast service settings**, **Audio** page, under the on-air card, one **Stream** row each: « relais.example (MP3, CBR 128 kb/s) ».

## When the relay does not answer

An unreachable relay, one that refuses the source (wrong password, mount point already taken), or that cuts the connection, is an incident, « stream failed », in the Incidents tab: « “principal”: the relay refused the source: 401 Unauthorized ».
It is only recorded once as long as the destination fails; Machin player tries again every 5 seconds, and the sending resumes as soon as the relay accepts it.
Meanwhile, the antenna goes on: the stream is never waited for.

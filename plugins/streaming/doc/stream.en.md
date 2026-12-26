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

The window shows the destinations, one per row: **live**, its indicator, then name, active or not, address, format, bitrate and public name ([#822](https://github.com/dascritch/machincast/issues/822)).
The **live** indicator is that of the title of the window of the interface: 🟥 when the stream goes out, with the playout service installed, 🟩 without it, ⚠ when the connection fails, and nothing when the destination is not active.
A right click on a row offers **Copy the output URL** and **Open the output URL**, which the application of the environment opens; greyed out without an output URL.
As long as no destination exists, the card of a new one opens by itself at the launch of the interface (point `interface.launched`, [#372](https://github.com/dascritch/machincast/issues/372)); closed without saving, it comes back at the next launch.
Each destination is set in its card ([#797](https://github.com/dascritch/machincast/issues/797)): **➕ Add a destination** opens a new one, **Edit the destination** or a double click on its row opens its own.

1. Fill in the card:
	- its **Name**, letters without accents, digits, `-` and `_`: `principal`, `mobile`;
	- **Active**, ticked for Machin player to send it;
	- its **Address**: `http://` or `https://`, the relay, its port, 8000 without a port, then the mount point; the empty field shows the expected format, `https://relais.example:8000/radio.mp3`;
	- the **Account** of the source on the relay, `source` most often, already proposed;
	- its **Password** on the relay;
	- the **Format**, among those whose encoder is installed on the computer: **MP3**, **Ogg Vorbis**, **AAC**;
	- the **Output URL**, optional: where the listeners listen to the stream. It is filled in from the address, as Icecast gives it by default (the same relay, the same port, the same mount point), as long as it is not touched;
	- the **Bitrate**, from 64 to 224 kb/s, always constant (CBR);
	- the **Public name** of the stream, which the relay shows; empty, it is the public text of the station, which the field shows;
	- the **Delay between attempts** at connection, 10 seconds by default, and the number of **Attempts**, 3 by default;
	- **Alerts**: **Alert failures in the interface**, ticked by default, for the banner described below;
	- in MP3 and AAC, **Titles**: **In ISO-8859-1 (Latin-1)**, to tick if the listeners see `&#8211;` instead of a dash (see [The titles in MP3 and AAC](#the-titles-in-mp3-and-aac)).
2. **Test the broadcast**, greyed out without a valid output URL: if the stream is already open for listening, the application of the environment opens it; otherwise, MachinCast connects to the relay, sends it a silence and the title « Test de diffusion », checks that they arrive on the output URL, then closes. The card says the result, or what is missing.
3. **Test the connection**: MachinCast opens a source on the relay, without sending anything, then closes it; the card says whether the relay accepts it, otherwise the error and what it most often means: wrong account or password (401), mount point already taken (403), including by Machin player itself if the destination is active.
4. **Save**: a badly set destination is refused, and the card says why.
	If the connection has not been tested since the last change, the card offers to test it first: **Test the connection**, or **Do not test**, which saves without testing.
	**Abandon the changes** closes the card without saving anything.

The password in the database is not shown: the empty field, marked « unchanged », keeps it, even if the destination is renamed.
The eye next to the field reveals it.
The broadcast service installed, a window first explains that the password of the session must be typed, the one that opens the computer, not the one of the stream; polkit then asks for it.
Without the service installed, on a development computer, the password is revealed without asking anything.
It is encrypted in the database by the `parameters.key` key of `machincast.toml`; without a key, it is not saved.

A changed destination is read again by Machin player in less than a minute, without restarting the broadcast: it goes again with its new settings.
**➖ Remove the destination**, once confirmed, removes it from the database, and stops it.

A destination set outside the card, by Ansible in `machincast.toml`, may have another bitrate, or a bounded variable bitrate (VBR) in Ogg Vorbis: the card keeps its bitrate, but saves it as a constant bitrate.

The active destinations show in the **Broadcast service settings**, **Audio** page, under the on-air card, one **Stream** row each: « relais.example (MP3, CBR 128 kb/s) ».

## The titles in MP3 and AAC

MachinCast sends the title to the relay in UTF-8 ([#813](https://github.com/dascritch/machincast/issues/813)).
Icecast gives it to the listeners of an MP3 or AAC stream in the character set of the mount, ISO-8859-1 by default, and replaces a missing character with an HTML entity: « Daft Punk – Around the World » becomes « Daft Punk &#8211; Around the World ».
Two remedies, at choice:

- **Set the mount in UTF-8**, in the configuration of Icecast, `icecast.xml`, if one has access to it:

	```xml
	<mount>
		<mount-name>/radio.mp3</mount-name>
		<charset>UTF-8</charset>
	</mount>
	```

	The title arrives as it is; a player which does not guess UTF-8 may still display it badly, ICY never saying in which character set a title is.
- **Tick Titles, In ISO-8859-1 (Latin-1)** in the card of the destination: MachinCast transliterates the title before sending it.
	What exists in ISO-8859-1 stays, French accents included; the rest takes its closest equivalent: « – » and « — » become « - », « ’ » becomes « ' », « “ » and « ” » become « " », « … » becomes « ... », « Œ » becomes « OE », « Dvořák » becomes « Dvorák »; a character without equivalent, like an ideogram, becomes « ? ».

In Ogg Vorbis, the title is in the stream, in UTF-8: nothing to set.

## When the relay does not answer

An unreachable relay, one that refuses the source (wrong password, mount point already taken), or that cuts the connection, is an incident, « stream failed », in the Incidents tab: « “principal”: the relay refused the source: 401 Unauthorized ».
It is only recorded once as long as the destination fails.
Machin player tries again, without having to be restarted, after the delay of the destination, 10 seconds by default, at most 3 times in a row by default; the loss of the stream during the broadcast follows the same rule.
The sending resumes as soon as the relay accepts it.
When the attempts are exhausted, it gives up, and says so with a second incident, « Unable to connect to the streaming server for principal: … »: the destination only starts again once changed in its card, or at the next broadcast.
When the relay refuses with a 403, Machin player checks on the output URL whether the mount is already taken by another source, and says so.
If the database is unreachable at that moment, the attempts go on all the same, and the incident is recorded at the first failed attempt after it comes back.
Meanwhile, the antenna goes on: the stream is never waited for.

The orange banner of the interface, above the tabs, shows the failure of each destination that ticks **Alert failures in the interface**: « Connection to the streaming server for principal refused: 401 Unauthorized. Reconnecting in 0:07 », « Trying to connect to the streaming server for principal », then « Unable to connect to the streaming server for principal: … » ([#822](https://github.com/dascritch/machincast/issues/822)).
It disappears when the connection comes back; with no news from Machin player for 90 seconds, it shows nothing.

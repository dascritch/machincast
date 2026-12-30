# Troubleshooting

*[Version française](TROUBLESHOOTING.fr.md)*

The known failures of MachinCast, their causes, what to check, and the scenarios that watch for them. The log messages are read with `Machin logs` (playout), or in the **Incidents** tab of the interface. The messages are quoted as an English session shows them.

## A stream drops, but the station stays on dead air

**Symptom**: a stream drops, for instance when the network is cut. The station stays on dead air, without falling back to the fallback event or to the background programming, and the log records no `dropped stream`. When the network comes back, the stream does not resume: playout has to be restarted.

**Cause** ([#278](https://github.com/dascritch/machincast/issues/278)): the stream is served over **HTTP/2**, often behind an nginx server, like France Inter's. Over HTTP/2, libsoup 3, the library through which GStreamer reads streams, does not report that a connection no longer delivers anything ([libsoup issue 256](https://gitlab.gnome.org/GNOME/libsoup/-/issues/256), [libsoup issue 367](https://gitlab.gnome.org/GNOME/libsoup/-/issues/367), [libsoup issue 296](https://gitlab.gnome.org/GNOME/libsoup/-/issues/296)): the player waits forever, without an error. A stream served over HTTP/1.1, such as a direct Icecast, is not affected. The stream type (MP3, AAC) plays no part. Another player built on GStreamer worked around the same defect in the same way ([sone issue 252](https://github.com/lullabyX/sone/issues/252)).

**What MachinCast does**:

- It reads all its streams over HTTP/1.1: the `SOUP_FORCE_HTTP1` variable is set when each of its programs starts. The 10-second connection timeout then applies, and the player reports the dropped stream.
- It also considers dropped a stream whose playback no longer moves for **10 seconds**, the same watchdog delay as for stalled playback and for the connection of an HTTP/1.1 stream, even if the player reports nothing. The log then records `dropped stream`: « no sound for 10 seconds, without a player error ».
- Reconnection resumes the stream as soon as sound comes back.

**To check**:

- A stream's HTTP version: `curl -I <address>`. The first line says `HTTP/2 200` or `HTTP/1.1 200`.
- The log during the failure: `Machin logs`. A `dropped stream` must appear about ten seconds after the cut, a little later if the player had sound buffered, then `stream resumption` once it is back.
- If the station still stays on dead air without `dropped stream`, open an issue with the log, the stream address and the response of `curl -I`.

## The interface closes suddenly: pre-listen, audio preferences, locked session, screens asleep

**Symptom**: the interface closes without a message, when opening the pre-listen, changing its output, opening the « Audio » page of the preferences, or when coming back from a locked session or sleeping screens. The terminal, if there is one, shows `Fatal Python error: Aborted`, `Segmentation fault` or `double free or corruption`, in `gst_device_monitor_stop`, `g_slist_delete_link`, or a PipeWire thread (`libgstpipewire.so`, `libpipewire-module-metadata.so`); `coredumpctl list` keeps a trace of it.

**Cause**: a defect of GStreamer 1.28.0 to 1.28.2, the one in Ubuntu 26.04 ([#289](https://github.com/dascritch/machincast/issues/289)). Listing the audio devices stopped the device monitor before it had finished starting. Since [#289](https://github.com/dascritch/machincast/issues/289), MachinCast waits for that start, and the list is also complete. GStreamer 1.28.3 fixes the defect on its side. With PipeWire 1.6.2, stopping the monitor while outputs appear or disappear, like an HDMI output when the screen goes to sleep, also killed the interface ([#305](https://github.com/dascritch/machincast/issues/305)): since then, the interface keeps a single monitor, open until it closes.

**To check**:

- The MachinCast version: an installation from before [#305](https://github.com/dascritch/machincast/issues/305) is updated with `git pull`, then `./install.sh`.
- The interface log: « the device monitor did not finish starting within 5 seconds » means that a device provider, PipeWire, PulseAudio or ALSA, takes too long to answer. The list may then be incomplete; the interface does not close. Check that the sound server is running: `systemctl --user status pipewire`.
- `python -m tests.device_measures --switch`, from the repository, measures the defect on the machine, while an output appears and disappears ([Mesurer la liste des périphériques audio](doc/en/developpement/poste.md#measuring-the-list-of-audio-devices)).

**Scenario that watches for it**: « La liste des périphériques du poste, en boucle, ne fait jamais tomber son processus », in `tests/features/device_list.feature`, on every test run.

## Desktop sounds go on air

**Symptom**: a notification, the sound of a video, a video call or the browser can be heard on air, over the playout.

**Cause** ([#250](https://github.com/dascritch/machincast/issues/250)): the on-air device is the desktop's default output, the one used by every program that does not choose one. MachinCast plays no part: `Machin player` plays on `audio.device`, whatever the default output.

**To check**:

- With the [playout service](INSTALL.md#playout-service) installed, the on-air card belongs to the PipeWire of the service, hidden from the sessions of the machine ([#381](https://github.com/dascritch/machincast/issues/381)): no desktop program can play on it any more. What follows applies to playout without the service.
- `pactl get-default-sink` must not give the identifier of `audio.device`. Otherwise, choose another default output, and mute notification sounds: see [Preparing the on-air machine](INSTALL.md#preparing-the-on-air-machine).
- `wpctl status`, under PipeWire, lists in « Streams » the programs that are playing, and on which output.

## The pre-listen stops, or the VU meter reopens, when a screen wakes up

**Symptom**: when coming back from a locked session or a sleeping screen, the pre-listen has stopped (« Playback impossible: … »), or the on-air VU meter says for a while « Unavailable: the monitoring port has given nothing for 3 seconds. ».

**Cause**: when the screen goes to sleep, audio outputs disappear, like the HDMI screen's, and the machine's sound server can interrupt the running streams. The pre-listen then stops, and says so ([#259](https://github.com/dascritch/machincast/issues/259)); the VU meter does not keep its last levels, and reopens its port every 5 seconds, until sound comes back ([#311](https://github.com/dascritch/machincast/issues/311)). Playout is not affected.

**To check**:

- Restart the pre-listen once the sound is back. If the VU meter stays unavailable for more than 10 seconds, check that the sound server is running (`systemctl --user status pipewire` for that of the session; `systemctl status machincast-pipewire.service machincast-wireplumber.service` for that of the playout service, which carries the air), then open an issue with the console output of `Machin interface`.

## The station switches to the pre-listen output when the session locks

**Symptom**: when the session locks or the screen turns off, the station leaves its device and goes to the machine's default output, often the pre-listen.

**Cause** ([#345](https://github.com/dascritch/machincast/issues/345)): on sleep, WirePlumber, which manages PipeWire's outputs, can change a sound card's profile, for instance to prefer an output it considers available. The profile change removes the on-air output for a while. PipeWire then sent the station to the default output.

**What MachinCast does**: under PipeWire, the station is locked to `audio.device` (`node.dont-fallback`, `node.linger`, `node.dont-move`). It never goes to another output, and the machine's sound settings cannot move it there. While its device is missing, the current sound pauses, without an error; it resumes where it was as soon as the device comes back. The VU meter likewise always listens to that device.

**To check**:

- The MachinCast version: an installation from before [#345](https://github.com/dascritch/machincast/issues/345) is updated with `git pull`, then `./install.sh`.
- With the playout service, the air is in the PipeWire of the service: `pw-dump`, `pw-top` and `pw-mon` reach it through its socket, from an account of the `machincast` group, for instance `PIPEWIRE_RUNTIME_DIR=/run/machincast pw-dump`.
- The lock of the on-air stream, during playout: `pw-dump` must show, on the node whose `application.name` is « MachinCast lecteur » and which has a `target.object`, the on-air device and `true` for `node.dont-fallback`, `node.linger` and `node.dont-move`.
- While locked, `pw-top`, from another machine over SSH: the **MachinCast lecteur** line must never appear under another output than the on-air one.
- `pw-mon`, started before locking, shows whether the card's profile changes: in that case, the on-air output disappears then comes back, and the station is silent meanwhile.

**Scenarios that watch for it**: `tests/features/locked_output.feature`, on a separate PipeWire and WirePlumber, on every test run; skipped if `pipewire` and `wireplumber` are not installed.

## On-air audio clicks, or loses its start, when a sound card wakes up

**Symptom**: after a while without sound on a card, a click (« pop ») goes on air, or the start of the next sound is missing, the time for the card to wake up. A USB sound card can also disappear for a moment, then come back.

**Cause** ([#499](https://github.com/dascritch/machincast/issues/499)): Ubuntu puts the sound cards in **power saving** when they play nothing. The `snd_hda_intel` module, that of the cards built into the motherboard, turns their codec off after a few seconds of silence (`power_save`): the kernel documentation warns that a click may be heard at the change of state, and that waking up takes time ([Notes on Power-Saving Mode](https://docs.kernel.org/sound/designs/powersave.html)). The kernel likewise suspends idle USB devices (« autosuspend »): a suspended USB sound card reconnects when it wakes up. On an on-air machine, dead air, an empty event or a stop of the broadcast are enough to put a card to sleep.

**What MachinCast does**: with the playout service, `install.sh --service` installs two settings, and applies them at once:

- `/etc/modprobe.d/machincast.conf`, `options snd_hda_intel power_save=0`: the built-in cards no longer turn off;
- `/etc/udev/rules.d/50-machincast-usb.rules`: the USB devices, USB sound cards included, are no longer suspended. The machine being dedicated to the air, the rule applies to all USB.

`./install.sh --remove-service` removes them; power saving comes back at the next restart. On a test machine, without the service, the **Sound cards always awake** box, **Audio** page of **File → Broadcast service settings…**, sets them from the interface, with the password of an administrator.

**What it costs in electricity**: little. According to the published measurements, the codec of a built-in card draws about 0.2 to 0.3 W, which its power saving recovers ([ThinkWiki, audio codec power saving](https://www.thinkwiki.org/wiki/How_to_enable_audio_codec_power_saving)). A suspended USB device draws almost nothing; awake, a device powered by USB 2 draws 0.5 W per unit load (100 mA at 5 V), 2.5 W at most, but much less when it does nothing: the difference depends on what is plugged in, and a USB sound card that the broadcast plays does not fall asleep anyway. For an on-air machine on day and night, count a few watts at most, that is a few tens of kWh per year: 1 W continuously makes 8.8 kWh per year. It is little next to the consumption of the machine itself, of several tens of watts. On a laptop, the battery life drops a little: an on-air machine stays plugged into the mains.

**To check**:

- `cat /sys/module/snd_hda_intel/parameters/power_save` gives `0`; without the file, the module is not loaded, and the machine has no built-in card in use.
- `cat /sys/bus/usb/devices/*/power/control` gives `on` everywhere; `auto` on a line: the rule is not applied yet, `sudo udevadm trigger --subsystem-match=usb --action=change` does it.
- `ls /etc/modprobe.d/machincast.conf /etc/udev/rules.d/50-machincast-usb.rules`: both settings are in place.
- A power-saving tool, such as TLP or powertop (`powertop --auto-tune`), can bring power saving back after MachinCast: do not install it on an on-air machine, or exclude the sound and USB from it.

**Scenarios that watch it**: `tests/features/power_save.feature`, in a separate system root, at each test run.

## The on-air VU meter slows down after listening to the air

**Symptom**: after listening to the air on the pre-listen, under PipeWire, the VU meter of the On air tab refreshes less often, a little less at each listening; the log notes « port de monitoring ralenti, rouvert ».

**Cause** ([#627](https://github.com/dascritch/machincast/issues/627)): listening to the air links, with `pw-link`, the on-air card to the pre-listen card. When these two cards do not share the same sample rate, or the same clock, PipeWire has to match them each time a link is set or removed: the player and the monitoring port of the air drop out (**ERR** column of `pw-top`), and that port then gives only part of the sound. Playout itself can suffer from it.

**What MachinCast does**: the monitor counts its readings; a port giving less than half of them over 2 seconds is reopened, without greying the VU meter, at most 3 times in a row. Relaying the sound through a pipeline, without a link, avoids the dropouts, but delays and sometimes distorts the pre-listen: the link stayed.

**To do**: set **all the sound cards of the machine to the same sample rate**, preferably 48,000 Hz, PipeWire's default. The fragment `/etc/pipewire/pipewire.conf.d/50-frequence.conf` sets it, for the PipeWire of the session as for that of the playout service:

```
context.properties = {
	default.clock.rate          = 48000
	default.clock.allowed-rates = [ 48000 ]
}
```

then restart PipeWire: `systemctl --user restart pipewire wireplumber`, and, with the service, `sudo systemctl restart machincast-pipewire.service machincast-wireplumber.service`, off air. A card that does not accept 48,000 Hz is set likewise to the rate it shares with the others.

**To check**:

- `pw-top`: the **RATE** column of the sound cards, which drive the graph, gives the same rate, and the **ERR** column no longer rises when the pre-listen of the air opens or closes.
- The machine measurement: `.venv/bin/python -m tests.vu_measures` keeps 20 readings per second, before, during and after each listening ([development machine](doc/en/developpement/poste.md)).

## The « Tabs » menu opens empty, or the « Broadcast » menu loses its entries

**Symptom**: the « Tabs » menu sometimes opens empty; the console of `Machin interface` used to fill with « RuntimeError: Internal C++ object (PySide6.QtGui.QAction) already deleted. » errors, at each state of Machin player.

**Cause**: on one machine, Qt destroys these entries without the interface asking for it; the cause is not known yet ([#658](https://github.com/dascritch/machincast/issues/658)). The entries of the « Broadcast » menu are recreated at the next state of Machin player, and those of the « Tabs » menu at its next opening: the interface stays usable, without a flood of errors.

**To check**:

- The console, or the journal of the interface, records once « entries of the Broadcast menu destroyed, recreated at the next state of Machin player: », or « entries of the Tabs menu destroyed, recreated at its next opening: », followed by the call stack of their destruction. Copy this whole message into the ticket: it says who destroyed the entries.

## Sounds follow each other without a fade, or with another one than their bank's

**Symptom**: a sound starts or ends without a fade, or with a fade that is neither its bank's nor the one of the service settings.

**Cause**: the fade set on the sound itself prevails over those. A fade of 0 second is a setting like any other: it removes the fade.

**To check**: in the card of the sound, **Start crossfade** and **End crossfade**. Checked, they are set on the sound; unchecked, they come from the bank or from the service settings.

**What to do, depending on what you want to change**:

- **One sound**: uncheck **Start crossfade** and **End crossfade** in its card, or, in the **Fine playback settings** of the pre-listen, click **Default values** on the row of the durations.
- **The sounds played by a bank**, without erasing anything: in the card of the bank, choose `Impose on all sounds` for **Start crossfade** and **End crossfade**.
- **Every sound of the database**: erase the fades set on each of them, with their points and their positions. There is no way back, except through the backup made by the first command.

With the account that launches the interface, once the interface is closed:

```bash
Machin backup-db
psql machincast <<'SQL'
SET ROLE machincast_interface;
UPDATE sounds
SET crossfade_start = NULL,
	crossfade_end = NULL,
	edited_fields = array_remove(array_remove(edited_fields, 'crossfade_start'), 'crossfade_end'),
	properties = properties - ARRAY['fade_in_point', 'fade_out_point', 'fade_in_position', 'fade_out_position']
WHERE num_nonnulls(crossfade_start, crossfade_end) > 0
	OR properties ?| ARRAY['fade_in_point', 'fade_out_point', 'fade_in_position', 'fade_out_position'];
SQL
```

`machincast` is the name of the production database, `database.production` in the configuration. The answer, `UPDATE 128`, gives the number of sounds changed. The silences, the peak rules, the banks and the service settings stay as they are. The station follows from the next sound it prepares, without restarting the broadcast.

An indexing, even a full audit, does not erase these fades: the indexer never changes a field set by hand.

## Scenarios to run before a release

Some scenarios run neither with `pytest` nor with `bin/Machin dev-test`: they are slow, or need a separate server. They are marked `@release`, and are run before each release ([#208](https://github.com/dascritch/machincast/issues/208)), and after any update of GStreamer or libsoup:

```bash
.venv/bin/pytest -m release
```

They need the test dependencies (`./install.sh --dev`, or `pip install --editable ".[dev]"`, which installs hypercorn) and `openssl`.

| Feature | What it checks | If it fails |
| --- | --- | --- |
| `tests/features/http2_stream.feature` ([#278](https://github.com/dascritch/machincast/issues/278)) | A local server serves an AAC stream over HTTP/2, encrypted, which freezes after 3 seconds. Read the way MachinCast reads it, it is served over HTTP/1.1, and the player reports it as an error at most 15 seconds after the freeze. Read over HTTP/2, the player reports nothing, but MachinCast's watchdog sees the frozen voice. | On « servi en HTTP/1.1 » (served over HTTP/1.1) or « en erreur » (in error): `SOUP_FORCE_HTTP1` no longer has an effect, the failure above may come back. On « toujours en cours » (still running) over HTTP/2: libsoup now reports the freeze over HTTP/2, and forcing HTTP/1.1 can be reconsidered, in an issue. |

# Recording the live broadcasts

The plugin « Live recording » keeps a trace of what your feeds and your audio inputs give while they are on air.
The sound comes from the source itself: it has neither the fades, nor the gain, nor the effects of the broadcast, and can be edited or broadcast again without going through them twice.

The administrator of the computer enables it in the **Broadcast service settings…**, « Plugins » tab, then restarts the broadcast.

## Choosing what is recorded

![The sources to record, the directory and the format](../illustrations/screen-settings.en.png)

Menu **Plugins**, **Live recording**:

1. **Sources to record**: tick each feed or audio input. At first, nothing is ticked. A feed protected by a password is recorded with the one of its card.
2. **Directory**: where to write the recordings. The broadcast service must have the right to write there; the window checks it. It cannot be the directory of a bank.
3. **Format**: FLAC, lossless, for an editing; Ogg Vorbis or MP3, smaller, with their **Quality**.
4. **Estimated size**: that of one hour, next to the free space.
5. **Save**: the next broadcast takes it into account.

## What is written

Each broadcast makes a new file, with its time and its title: `2026-10-20 20h00m00 Direct studio.flac`.
The recording begins when the source goes on air, and ends when it leaves it.

- During the recording, the name ends with `.partiel`. A file that keeps it was cut, by a power failure for instance: remove `.partiel` from its name to listen to it.
- A source that drops ends its file. MachinCast tries to open it again every 5 seconds, and goes on in another file.
- MachinCast never replaces nor deletes a recording: watch the free space, and sort them yourself.
- To broadcast a recording, copy it into the directory of a bank.

## Limits

- It is a second listening of the source: a feed that accepts only one listener is not recorded.
- With ALSA, an audio input that the broadcast already captures is often busy; with PipeWire or PulseAudio, it is shared.
- A stream added without a feed is not recorded: create a feed for it.

An impossible recording is an incident, « recording failed », in the **Incidents** tab, with its reason.

# Help on the transitions

![The transitions, their elements numbered as below](../../captures/aide/enchainements.png)

This tab shows and plays how one sound follows another on air, without playing anything on air.
A setting changed there is only tried; it applies on air once it is saved.
It is shown with the **Mix adjustments** plugin, whose window opens it too.
The numbers refer to the image; **Help → Contextual help**, or <kbd>F1</kbd>, gives each of these helps as a tooltip, on the element itself.

1. **Outgoing sound**<!-- outgoing -->: the one that ends. Its track shows the seconds of the transition, with its fade, its detected silences and its sliders; a click on it listens from there. The red bracket is the end of the playback, the blue slider the start of the fade. A slider can be dragged: once dropped, it changes the setting, and the transition is placed again. What is not played is veiled, and shows on the right the time before the end.
2. **Incoming sound**<!-- incoming -->: the one that starts, on the same time, at the exact moment when the on-air output would start it. The red bracket is the start of the playback, the blue slider the end of the fade. On the left, the time before its start.
3. **Choose a sound…**<!-- choose -->: takes a file in the list of the sounds, with its search. A stream cannot be tried: it has neither start nor end.
4. **Card of the sound**<!-- card -->: opens it in another tab.
5. **Settings**<!-- settings -->: the fades to try, those of the sound, those of each of the banks that contain it, or the default ones. With the default ones, the track also shows, next to the sound played, two thresholds of the service settings at the height of the waveform: the **silence threshold**, in red, below which the start and the end of a file are a silence, and the **peak limit**, in blue, above which a fade does not cover the sound.
6. **Summary**<!-- message -->: how long the two sounds overlap, or why they are played end to end; and if a fade is shortened, what would give it its duration back.
7. **Listen to the transition**<!-- listen -->: plays it on the pre-listen output, never on air, and stops the pre-listen window. The playhead moves on both tracks. This output is changed in the pre-listen window.
8. **Before, after**<!-- before -->: from 2 to 5 seconds to listen to before the first fade, and after the last one.
9. **Swap the two sounds**<!-- swap -->: the outgoing sound becomes the incoming one, each with its settings.
10. **Mixer**<!-- mixer -->: what will happen on air, with nothing to set. Each fader gives the volume of a sound, the cross-fader which of the two dominates, and the VU meters the level of the outgoing sound, of the mix and of the incoming sound.
11. **Settings of each sound**<!-- fields -->: those of the **Fine playback settings** table of the pre-listen, for the end of the outgoing sound and the start of the incoming one. With **Auto** ticked, the duration of the fade is that of the bank or of the service settings; changing it unticks it. Changing **Playback** ticks **Play without the detected silences**. Only the settings that apply to what is chosen are shown: the playback, the point and the position, each sound's own, with **Settings of the sound**, like the sliders of the tracks, which can only be dragged then; the fade and its duration for a bank; and **Fade moved back**, common to all the sounds, with **Default settings**.
12. **Save for the sound, for the bank, or by default**<!-- save -->: keeps the settings shown, for what is chosen above. It is greyed out when nothing has changed.
13. **Back to the saved settings**<!-- revert -->: forgets the changes.

A bank only keeps the duration of the crossfade, and for all its sounds: a question confirms it first.
If it imposed its crossfade, it still does; otherwise, it applies to the sounds that have none, and the others keep theirs.
**Save by default** keeps the duration of the crossfade and the moving back of the fades. The duration applies to all the sounds that set none themselves, unless their bank gives them one. The question says how many there are.
The broadcast takes them from the next sound on, without restarting, and no password is asked.
A change that is not saved is forgotten as soon as another sound or other settings are chosen, the two sounds are swapped or the tab is closed.

The place of the two sounds is not set here: it comes from their fades, as on air.
A sound played without its silences does its fades in these silences by default: the fade-in ends at the detected start, the fade-out starts at the detected end.
A fade therefore lasts no longer than the silence, and a sound that has none loses its own.
**Fade moved back** keeps it whole for all the sounds: it then moves back into the sound, `always`, or `except for manual editing` of the playback, of the point or of the position of the fade.
For a single sound, choose the position « starts » for a fade-in, « ends » for a fade-out, or drag the red bracket: the fade is then placed inside the playback.

To go further: [Transitions](../antenne.md#transitions).

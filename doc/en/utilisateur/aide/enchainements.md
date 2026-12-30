# Help on the transitions

![The transitions, their elements numbered as below](../../captures/aide/enchainements.png)

This tab shows and plays how one sound follows another on air, without playing anything on air and without changing anything.
It is shown with the **Transitions** plugin.
The numbers refer to the image; **Help → Contextual help**, or <kbd>F1</kbd>, gives each of these helps as a tooltip, on the element itself.

1. **Outgoing sound**<!-- outgoing -->: the one that ends. Its track shows the seconds of the transition, with its fade, its detected silences and its sliders; a click on it listens from there.
2. **Incoming sound**<!-- incoming -->: the one that starts, on the same time, at the exact moment when the on-air output would start it.
3. **Choose a sound…**<!-- choose -->: takes a file in the list of the sounds, with its search. A stream cannot be tried: it has neither start nor end.
4. **400 Hz, 1 kHz**<!-- tone -->: a reference tone, instead of the sound, to hear only the other one and its fades.
5. **Settings**<!-- settings -->: the fades to try, those of the sound, those of each of the banks that contain it, or the default ones.
6. **Summary**<!-- message -->: how long the two sounds overlap, or why they are played end to end.
7. **Listen to the transition**<!-- listen -->: plays it on the pre-listen output, never on air, and stops the pre-listen window. The playhead moves on both tracks.
8. **Before, after**<!-- before -->: from 2 to 5 seconds to listen to before the first fade, and after the last one.
9. **Swap the two sounds**<!-- swap -->: the outgoing sound becomes the incoming one, each with its settings.
10. **Mixer**<!-- mixer -->: what will happen on air, with nothing to set. Each fader gives the volume of a sound, the cross-fader which of the two dominates, and the VU meters the level of the outgoing sound, of the mix and of the incoming sound.

The place of the two sounds is not set here: it comes from their fades, as on air.
A fade that falls outside its file is not heard: a sound played without its silences, but that has none at its start, thus loses its start crossfade, because it ends at the detected start.

To go further: [Transitions](../antenne.md#transitions).

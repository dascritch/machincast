# Rainbow waveforms

The « Rainbow waveforms » plugin colours the waveform of a sound from the frequencies it contains: a dull track, a shrill passage or a change of timbre can be seen without listening ([#807](https://github.com/dascritch/machincast/issues/807)).

## What you see

Each vertical line of the waveform takes the colour of its content:

| Colour | Frequencies |
| --- | --- |
| Red | The bass, up to 250 Hz: bass lines, kick drum. |
| Green | The mids, from 250 Hz to 4 kHz: voices, guitars, most instruments. |
| Blue | The treble, from 4 to 20 kHz: cymbals, sibilants, hiss. |

The colours mix: bass and mids in equal parts give yellow, mids and treble cyan, bass and treble magenta.
A line where the three are equal, or a silence, stays grey, as the waveform without the plugin.

The height and the lightness do not change: the peaks stay pale, and the mean level, over them, darker.
The waveform reads as before; only its colour tells more.

## Where to see it

Wherever the interface shows the waveform of a file: the preview, the card of a sound, and the On air tab.
The VU meter and the live waveform of the preview do not change.

## Enabling it

Tick « Rainbow waveforms » in the « Plugins » tab of the « Broadcast service settings… », validate, then restart the interface.
It has no setting.
Once disabled, the waveform goes back to grey.

## Good to know

- The waveform is computed in the background, as the file is decoded: the colours appear with it.
	Computing the frequencies asks the computer a little more work, on long files.
- The colours come from the level of each band over the whole line: a very low sound in a mix heavy with mids can look green.
- The plugin only reads files: no sound is modified.

# The loudness normalisation

The sounds do not all have the same level: a track mastered loud sits next to a discreet jingle or a faint archive.
The « Loudness normalisation » plugin brings each sound to the same loudness, measured according to EBU R128, without its peak ever exceeding a ceiling ([#43](https://github.com/dascritch/machincast/issues/43)): the air stays even, without depending only on the hardware compressor.

## The measurement

The full audit of Machin indexer (`Machin indexer --full-audit`, or the analysis of a sound at the last moment) measures each file: its integrated **loudness**, in LUFS, and its **peak**, the loudest sample, in dBFS.
A sound never audited is not measured: it plays with its manual adjustment only.

## Setting it

**Plugins** menu, **Loudness normalisation**:

- **Preset** ([#677](https://github.com/dascritch/machincast/issues/677)) fills the settings in one choice:
	- **EBU R128: loudness −23 LUFS, ceiling −1 dBFS**, the European recommendation for radio and television;
	- **Maximum dynamics: peak at the ceiling of −1 dBFS, no target loudness**: each sound plays as loud as possible without its dynamics being compressed, its peak brought to the ceiling;
	- **Custom**, which the list shows as soon as the settings move away from a preset;
- **Target loudness**, a box and a slider in LUFS: −23 by default, the value of EBU R128; a louder station often aims at −16; unticked, it is the maximum dynamics;
- **Peak ceiling**, a slider in dBFS: −1 by default; the peak of a sound, gain included, never exceeds it;
- **Save** writes them into `machincast.toml`; restart the broadcast and the indexing for them to take them.

## The settings of a bank

In the card of a bank, the **Level** box gives it its own **Target loudness** and its own **Peak ceiling**: tick the box, then set the slider.
They replace those of the plugin for the sounds that the bank provides, for example a louder bank of adverts, or a softer one of night music.
Unticked, the bank follows the setting of the plugin, which its greyed-out slider shows.
The box is unfolded when the card opens; folded with a click on its title, it stays so for the next bank cards.

## The gain of a sound

Machin player plays each file with a gain: the target loudness minus its measured loudness, plus its manual adjustment, brought down if its peak would exceed the ceiling.
At maximum dynamics, the gain is the ceiling minus its measured peak: the manual adjustment can only lower it.
A bank that has its own target loudness keeps it for its sounds, even at maximum dynamics.
A stream has none.

The applied gain is also stored in the properties of the sound (`applied_gain`, in dB): the core counts after it the dynamics peak threshold that the crossfades do not cover ([#823](https://github.com/dascritch/machincast/issues/823)).
The plugin works it out with its own settings, without the target loudness or the ceiling of a bank, after the full audit of a sound, when its manual adjustment is saved, and for every measured sound when the settings of the plugin are saved, in a worker thread, in batches, writing only the sounds whose gain changes; edited by hand in `machincast.toml`, it only changes at the next of these moments.

In the card of a sound, the **Level** box, under the **File** box, unfolds with a click on its title; it shows its measurement, its **Manual adjustment**, a box and a slider in dB, greyed out when the box is unticked, and the gain applied, then that of each bank that has its own settings.
The adjustment cannot exceed the value that keeps the peak under the ceiling, the lowest of that of the plugin and of those of the banks that contain the sound.
If an update of the file, measured by the next full audit, made it exceed, it is brought down to the highest allowed value, and the log says so, as a « level adjusted » incident.

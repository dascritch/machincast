# The regular station ID

The station must say its name regularly, about every quarter of an hour; but the tracks last from 2 to 13 minutes, and a station ID placed in the list of the background programming plays sometimes after 12 minutes, sometimes after 22 ([#460](https://github.com/dascritch/machincast/issues/460)).
The « Regular station ID » plugin plays a station ID at the right time, between two tracks, on air as in the coming sounds of the On air tab and in the « Simulation » tab.

## Setting it

**Plugins** menu, **Regular station ID**:

- **Bank of the station IDs**: the one from which a sound plays;
- **Other identifiers of the station**: the banks that also say the name of the station, for example a seasonal jingle; one of their plays counts as a station ID;
- **Minimum** and **Maximum between two station IDs**, in minutes;
- **Placement**: before the track that would exceed the maximum, or after the maximum;
- **Save** writes them into `machincast.toml`, `[plugins.timely_station_id]` section, which the [README of the plugin](../README.en.md) details.

A minimum above the maximum, or without a chosen bank, is refused, and nothing is written.
The next simulation takes the saved settings at once; restart the broadcast for Machin player to take them.

- A play of another identifier of the station, for example a seasonal jingle that says the name of the station, counts as a station ID.
- `before` placement: the station ID plays before the track that would exceed the maximum, as soon as the minimum has passed.
- `after` placement: it plays at the first change of track after the maximum; no track is moved forward, but the gap exceeds the maximum.

A track longer than the maximum plays just after a station ID: nothing cuts it.
The first station ID plays from the first track, if none is known.

## Choosing the events

In the card of an event, tick **Regular station ID**, under **Fallback of a dropped stream**, then save.
The tooltip of the box recalls the bank and the gap set.
Only the list of the ticked event receives station IDs; neither the rest of a sequence, nor a sound inserted by hand, nor the stream of a feed receive one before them.

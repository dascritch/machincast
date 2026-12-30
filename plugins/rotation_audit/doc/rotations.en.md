# The rotation audit

The « Rotation audit » plugin helps the music programmer keep their rotations: a title in « heavy rotation » must play more often than a title in « medium rotation » ([#433](https://github.com/dascritch/machincast/issues/433)).
It is only an indicator: it forces nothing, and a card it points out is saved all the same.

## What it estimates

The plugin reads the list of an event, the background programming by default, as if it played in a loop, 24 hours a day and 7 days a week.
A round of the list, its sequences unfolded, lasts the sum of its elements: the duration of a sound, or the average duration of the playable sounds of a bank.
A title of a bank of 12 titles, called 2 times per round, plays again every 6 rounds.

For each bank of the list, the window shows:

- **Titles**: its playable sounds, active and within their broadcast period;
- **Per cycle**: how many times the list calls it, at each round;
- **Interval**: the average time between two plays of a same title;
- **Per week**: the plays of a same title in a week.

It is an order of magnitude, not a forecast: the banks not to repeat, the maximum plays, the shows that interrupt the background programming and the ends of the list are not counted.
An unknown duration, that of a stream or of a sound not yet indexed, makes the interval **unknown**.

## Setting the targeted rotations

**Plugins** menu, **Rotation audit**.

1. Choose the **Event** to estimate: the first background programming is chosen by default.
2. Tick **Watched** for each rotation bank, then write the **Target** interval between two plays of a same title, and its **Margin**, in hours: 4 h give or take 1 h for a heavy rotation, 8 h give or take 2 h for a medium rotation.
	The **State** follows the values typed in: **Too short**, a title plays again too early; **Too long**, too late; **Within the margin**.
3. **Save**: the chosen event and the targeted rotations are written into the database.

Unticking **Watched**, then saving, removes the targeted rotation of the bank.

## In the card of a bank

When the card of a watched bank opens, the plugin estimates its rotation in the chosen event.
Outside the margin, the card warns at the top, on the orange border: « Rotation too short: a title of “Rotation lourde” plays about every 2 h 00 in “Fil musical”, for 4 h 00 ± 1 h 00 targeted. »
The card is saved all the same.
A bank that is not watched, absent from the list of the event, or whose interval is unknown, has no warning.

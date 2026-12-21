# The reruns

A Monday morning show airs again on Tuesday evening; a Saturday special is rerun on Sunday.
The « Reruns » plugin plays again the previous session of a show or of a special, a few days later, without copying its list or its settings ([#664](https://github.com/dascritch/machincast/issues/664)).
On air, in the calendar of the interface and of the intranet, and in the public display, the rerun plays and shows itself under the name of the show.

## Adding a rerun

1. Open the card of the show or of the special to rerun.
	The **Reruns** section only shows for a show or a special that has an **End**: a background programming, a fallback, or an event without an end, has none ([#721](https://github.com/dascritch/machincast/issues/721)).
2. In the **Reruns** section, **Add a rerun**.
3. Set the row:
	- the day, from **The same day** to **D+15**, named after that of the show: **D+1 (Tuesday)** for a Monday show;
	- the start time; the rerun lasts as long as a session of the show;
	- what it plays again: **Its same sounds**, those that played at the session, in the same order, or **Its list, drawn again**;
	- when: **After each session**, or **Once, after the session of …**, one of the next eight sessions.
4. Save the card of the show: each row becomes an event, « Matinale ® D+1 », always marked « ® » ([#701](https://github.com/dascritch/machincast/issues/701)), of the priority of the show.

A show has as many reruns as rows.
Removing a row, then saving, deletes its rerun; changing the dates or the days of the show moves its reruns when saving.
A show that has reruns keeps the section, even without an end, to be able to remove them; saving it without an end is refused: « Give the event an end, to rerun its sessions. »

Saving is refused if a rerun overlaps, over the next twelve weeks, an event of the same priority or higher, the show itself or another rerun included: « The rerun of 08/12/2026 at 21:00 overlaps “Journal”, of the same priority or higher. »
It can cover the background programming.

## What a rerun plays

- **Its same sounds**: the files that played at the rerun session, in the same order, its jingles and its station IDs included; a live broadcast, a stream, is not played again.
	A sound that is no longer playable is skipped.
	Everything played, or nothing to play again, for a show made live outside MachinCast, the rerun gives the air back to what is under it, most often the background programming.
- **Its list, drawn again**: the list of the show, from its start; a random bank can play other sounds.

In both cases, the rerun takes the settings of the show: its public name, artist and title, its end of the list and its fallbacks.

A rerun does not play after a cancelled session, nor, for a show that only plays every other week, after a week when it does not play: its slot goes back to what is under it.

## The alternating slots

The rerun of an alternating slot (« Alternating shows » plugin) plays again the show that the rotation played there: on the Thursday that follows the Wednesday of « Sonia », it is « Sonia » that airs again, under its name, with its sounds.

## The card of a rerun

The card of a rerun only shows its internal name and its grid: its public name, its priority, artist and title, its end of the list, its fallbacks, its list and the sections of the other plugins are those of the replayed session.
It tells what it reruns, « Rerun of “Matinale”, D+1 (Tuesday): its same sounds. »; a click on the name of the show opens its card, where its reruns are set.

In the Events tab, its recurrence is « Rerun of “Matinale”, D+1 », and its empty list is not an anomaly.

## The published calendar

The calendar that the « Push » plugin publishes ([#303](https://github.com/dascritch/machincast/issues/303)) shows a rerun under the public name of the rerun show, the one that an alternating slot played.
Ticked in the publication, **Mark the reruns** adds « (rerun of 02/12/2026) » (« (rediffusion du 02/12/2026) » in French) to it; unticked, by default, nothing tells it apart from another session.

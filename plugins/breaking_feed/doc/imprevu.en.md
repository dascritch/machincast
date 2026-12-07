# The breaking event towards a feed

An unplanned show arrives through a feed, a mobile studio, a relay: the « Breaking event towards a feed » plugin puts it on air at once, without a card to fill in ([#473](https://github.com/dascritch/machincast/issues/473)).

## Cutting towards a feed

1. **Broadcast** menu, **Cut**, **towards a feed…**; or right-click on the current sound, or the next one, of the On air tab, **Cut**, **towards a feed…**.
2. In the window:
	- the **Public title** of the show, what the public page and the metadata of the antenna show;
	- the **Feed**, among all those in the database;
	- **On air**: **Until the next show**, which names it with its time, a show or a special of the next seven days; **For** a few hours; or **Until the feed stops**.
3. **Cut towards the feed**.

The breaking event takes the air at once, before any other event: the status bar says « The breaking event “Édition spéciale” takes the air, on the feed “Studio mobile”. ».
Its internal name is not asked for: « Breaking feed » followed by the ISO date and time of its start, « Breaking feed 2026-12-02T11:00:00 » ([#725](https://github.com/dascritch/machincast/issues/725)).
A feed that no active stream follows gets one, titled with its name, as when a feed is added to a list.
Until the feed stops, it has no end: when the stream stops, the air goes back to what is under it, the current show or the background programming.

The breaking event is an event, of the « breaking » priority.
Once ended, it becomes erasable: when it leaves the air for another event, end reached, next show, feed stopped or cut by hand, Machin player marks it deleted ([#729](https://github.com/dascritch/machincast/issues/729)).
It then goes from the Events tab to « Deleted elements », where its card restores it, until Machin purge erases it, after the retention period.
A stop of the broadcast does not mark it: when the broadcast resumes, it takes the air back if it is not over.
A breaking event created from a card, in the Events tab, is never marked.

## Checking the feed before cutting

The window listens to the chosen feed, without playing it: its **VU-meter** shows the sound that arrives, and the **buffer** fills up, up to 100 % of that of the feed, set in its card.
A stream that does not answer says so, in place of the buffer.
A feed of an audio input is listened to through the input itself, without a buffer.
**Pre-listen** opens the stream of the feed in the pre-listen window, on the headphones.

## Without a feed

Without a feed in the database, the window says « No feed in the database. », and cuts nothing: first create the feed, in the Feeds tab.

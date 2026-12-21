# Alternating shows

Some shows share the same time slot according to the week of the month: for example, on Wednesday from 8 pm to 9 pm, « Sonia » on the first Wednesday, « Les ahuris » on the second and the fourth, « Zôtre » on the third ([#609](https://github.com/dascritch/machincast/issues/609)).
Others simply alternate every other week, fortnightly, every third week or every fourth week.
The « Alternating shows » plugin plays the right show each week, and shows it under its name everywhere: on air, in the calendar of the interface and of the intranet, and in the public display.

## Preparing the shows

Each show has its event card, a show or a special, with its play list, its public name, its end of the list and its fallbacks, like any show.
Their dates no longer count as soon as they are chosen for an alternation: they then only play on the slot of the meta event.
Deleting the meta event gives them back their own dates, from its deletion on, on air as in the calendar ([#705](https://github.com/dascritch/machincast/issues/705)).

## The meta event

1. Create the event of the slot, for example « Wednesday evening », a show on Wednesday from 8 pm to 9 pm, and save it.
2. In its card, choose **Alternating slot** in the list of the rhythm, under the days of the recurrence: the play list disappears, replaced by the section of the plugin ([#661](https://github.com/dascritch/machincast/issues/661)).
	The rhythm can only be chosen once a day of the week is ticked: the shows alternate on the days of the recurrence; without a day, it goes back to **Weekly**, and an alternation is not saved.
	The empty play list of the slot is not an anomaly: neither the card nor the Events tab points it out.
3. Tick, in **Shows that share the slot**, those that alternate.
	Alternating slots are not offered there: they already play other shows.
	A show that does not exist yet is created from there, with **Create a show on this shared slot**, next to it: once its name is asked for, it is added to the list, « Clara (to create) », ticked.
	It takes the first empty choice of the **Rotation**.
	It is only created when the meta event is saved, on its slot, without a day of recurrence: its play list remains to be filled in its own card.
	Its name is also its public name; it takes from the card of the meta event, as saved, **Artist and title**, the **End of the list** and its fallback, and the **Fallback of a dropped stream**.
	A name already taken by another event is refused.
4. Choose the **Rhythm**:
	- **Monthly, by the week of the month**: the **Rotation** has five rows, « 1st Wednesday of the month », « 2nd Wednesday of the month », up to the « 5th Wednesday of the month », which only comes back in some months;
	- **Fortnightly, every other week**: the **Rotation** has two rows, « 1st week of the fortnight » and « 2nd week of the fortnight », each with its next broadcast, « including 16/12/2026 »; the fortnight starts from the week of the first occurrence of the event, and goes on from one month to the next, without starting again on the 1st;
	- **Every third week** and **Every fourth week**: likewise, the **Rotation** has three or four rows, « 1st week of 3, including 23/12/2026 »…
5. Choose, in the **Rotation**, the show of each row. « — the event itself » lets the meta event play its own list that day.
6. Change, if need be, one of the **Coming broadcasts**: each follows the rotation, « According to the rotation: Sonia », or a show chosen for that day only, for example for a swap between two teams.
7. Save.

An event that comes back several days a week speaks of the « 1st week of the month » rather than of the « 1st Wednesday ».
Going back to **Weekly**, then saving, removes the alternation: the event gets its list back, and the shows their own dates.

A broadcast chosen by hand for a day that is no longer a session of the slot, or for a show that is no longer in the alternation, no longer plays.
**Check the grid…**, in the **Maintenance** menu, points them out, and removes them after confirmation ([#703](https://github.com/dascritch/machincast/issues/703)).

## The card of a show of the alternation

In the card of a show that an alternation plays, the « Grid: first occurrence, and days when it comes back » box gives way to the **Shared slot** box, since its own dates no longer count.
It tells the slot: « This show shares the slot “Wednesday evening”, on Wednesday from 8 pm to 9 pm. »; a click on its name opens the card of the slot.
Below, a table gives the shows of the slot, by next broadcast, that of the card in bold: the **Rotation** that plays them (« 1st and 5th Wednesday of the month », « Chosen by hand », « Outside the rotation »), their **Next broadcast**, and their name.
A double click on the row of another show opens its card.
Once removed from the alternation, it gets the box of its grid back.

In the **Events** tab, the **Recurrence** column of a show of the alternation tells its slot and its rule: « “Wednesday evening”: 2nd and 4th Wednesday of the month ».

## A show that does not come back every week

A show alone on its slot, but which only comes back every other week, every third, every fourth week, or once a month, does not need a meta event ([#661](https://github.com/dascritch/machincast/issues/661)).

1. In its card, tick its days of the recurrence, then choose the rhythm: **Fortnightly**, **Every 3 weeks**, **Every 4 weeks** or **Monthly**.
2. Choose, in the second list, the week when it plays:
	- fortnightly, **Even week** or **Odd week**, according to the number of the week in the year;
	- every 3 or 4 weeks, **Week 1** to **Week 3** or **4**, counted likewise;
	- monthly, the day of the month, « 1st Thursday of the month » to « 5th Thursday of the month ».
	The week offered is that of the start of the event, or, without a start, that of today.
3. Save.

The other weeks, the show does not play: its slot goes back to the background programming, or to what is scheduled below.
Two shows can thus share a slot without a meta event, even of different durations: one in **Even week**, the other in **Odd week**; they do not overlap ([#712](https://github.com/dascritch/machincast/issues/712)).
A show of every week on the same slot, however, overlaps the one that is spaced out, and its card refuses it.
Some years, such as 2026, have 53 weeks: week 53 and the week 1 that follows it are then both odd, and the show plays, or does not play, two weeks in a row.

Under the lists, the table of the **Coming weeks** shows the next 12 weeks: « Plays », « Does not play », « Cancelled », or « No session » outside the dates of the event.
A right-click on a week offers:
- **Cancel this session**, on a week when it plays: that time only, the show does not play;
- **Reinstate this session**, on a cancelled session;
- **Schedule a session**, on a week when it does not play: a one-off copy of the event, at its time that day, « Matinale (session scheduled on 23/12) », which is then modified in its own card.

The change applies at once, without saving the card, and the status bar announces it.
In the **Events** tab, the **Recurrence** column tells the rhythm: « Tuesday, 1st Tuesday of the month ».

In the typical week exported by the calendar plugin ([#856](https://github.com/dascritch/machincast/issues/856)), a show that only plays once every 4 weeks, alone in its slot, takes only half of it, to show the alternation: an event of a « One week in four » rhythm, or a show with a single rank of a 4-week rotation.

## Rerunning an alternating slot

With the « Reruns » plugin ([#664](https://github.com/dascritch/machincast/issues/664)), the reruns are set in the card of the meta event: each plays again the show that the rotation played there, under its name, « Sonia » on Thursday after the Wednesday of « Sonia », « Les ahuris » after that of « Les ahuris ».
A spaced-out slot, every other week, is only rerun after the weeks when it plays; guide: [plugins/rerun/doc/rediffusion.md](../../rerun/doc/rediffusion.en.md).

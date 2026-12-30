# The calendar

The schedule of the programmes of the coming weeks, to display it in the studio, hand it out to the team or publish it ([#662](https://github.com/dascritch/machincast/issues/662)).
**Plugins** menu, **Calendar**.

## Exporting the schedule

1. **Layout**: **By week**, the hour grid of the agenda of the intranet ([#715](https://github.com/dascritch/machincast/issues/715)), one column per day, from the first day of the week to the last, the hours on the left, each show at its hours and in its colour, each week on its own page in PDF; **By day**, one table per day, with the start time, the end time and the show; or **Typical week**, the view of the same name of the calendar of the interface ([#757](https://github.com/dascritch/machincast/issues/757), [#817](https://github.com/dascritch/machincast/issues/817)): the whole grid on a single week, without dates, each recurring show and special on its days, with their recurrence when it is not every week, « even week » for instance.
	The typical week is exported in HTML and PDF, not in CSV; it has no dates to choose, **From** and **To** are then greyed out, and it shows neither dated sessions, such as a special, nor cancelled sessions.
	A block alone in its slot only takes the part that a plugin gives it, like the alternation plugin for a show that only plays once every 4 weeks, half ([#856](https://github.com/dascritch/machincast/issues/856)); in PDF, the font of the blocks is smaller.
	By week as in typical week, a day starts at the hour set by the station, midnight or 2 am, 4 am or 6 am: at 4 am, a show on Monday at 2 am is in the Sunday column ([#817](https://github.com/dascritch/machincast/issues/817)).
	By day and in CSV, it is likewise in the Sunday day, and its « Day » column says Sunday, its hours staying those of the clock.
	By week, each block only tells the name of the show; **Hours and priority in the blocks, by week**, unticked by default, adds its hours and its priority ([#717](https://github.com/dascritch/machincast/issues/717)).
	By week, the HTML file is self-contained: it opens in a browser, or can be put on a website, with nothing else; a cancelled session is hatched there.
2. **Names**: **Public names**, those announced on air, otherwise the internal name; or **Internal names**, those of the team.
3. **Include the cancelled sessions, marked “(cancelled)”**: unticked by default, a cancelled session does not appear.
4. **Mark the reruns**: ticked by default, a rerun (« Reruns » plugin, [#664](https://github.com/dascritch/machincast/issues/664)) says « (rerun of 02/12/2026) » after the name of the rerun show; unticked, it appears like any other session.
5. **Colours of the shows, when a plugin gives them**: with the « Show colours » plugin ([#628](https://github.com/dascritch/machincast/issues/628)), each session has the colour of its genre, or of its priority, its text in black or in white, the more readable.
6. **Metadata to show**: with the « Metadata » plugin ([#649](https://github.com/dascritch/machincast/issues/649)), one box per field; in HTML and in PDF, the value of each ticked field is written under the name, a clickable link, an e-mail address, an image or a text; in CSV, one column per ticked field.
7. **From** and **To**: the four coming weeks, from the first day of this week, Monday or Sunday according to the setting of the station ([#762](https://github.com/dascritch/machincast/issues/762)), are offered.
	The dates go from the oldest day that the database keeps, the day after what the purge erases (`database.retention`), to as many days after today.
8. **Format**: **PDF, to print**, in A4, **HTML, for a web page**, or **CSV, for a spreadsheet**, one session per row, separated by semicolons, without a layout to choose.
9. **Keep these settings for the next exports**, ticked by default: at each export, the settings are kept in the database, for every computer of the station, and the window takes them back when it opens; the period keeps its duration, and starts again from the first day of the current week.
	Unticked, the window offers the default settings again, with this box unticked.
10. **Export…**, then choose where to write the file: the window tells how many sessions it holds.

The schedule counts the shows and the specials, neither the background programming nor the fallbacks.
An alternating slot (« Alternating shows » plugin) shows there the show that the rotation plays that day.

The written file is added to the list of the files of MachinCast; a file of the same name that is not from MachinCast is not replaced, and the window says so.

## The CSV

Its columns: **Day** (`2026-12-01`), **Start**, **End**, **Show**, **Priority**, **Rerun of**, the day of the rerun session, **Cancelled**, **Colour**, `#rrggbb`, then one column per ticked metadata, under the internal name of its field.

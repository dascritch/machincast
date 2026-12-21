<!--
What's new in each published version of MachinCast, for the on-air team
(https://github.com/dascritch/machincast/issues/208), in English: the interface shows it on the first launch that
discovers the version, and in Help → Version, in any session language that has no news file of its own; a French
session reads news.fr.md, its French source (https://github.com/dascritch/machincast/issues/369). One section per
version, most recent first, titled "## <version> — <YYYY-MM-DD>", the same as in RELEASE.md and news.fr.md. Whatever
precedes the first section is not shown. Procedure: doc/fr/developpement/release.md (French).
-->

## 0.9.4 — 2026-12-21

- **The fades** are fixed: a sound too loud at its edge no longer fades, the position of the fade is set in its card, and during a crossfade the Antenna tab shows the outgoing sound on the left and the incoming one on the right.
- **Waveforms** no longer freeze the interface, even for a sound longer than an hour: they are drawn in the background and kept from one opening to the next.
- **The Antenna tab** shows the played bounds, the fades and the applied gain of the current and next sounds, its countdowns refresh every tenth of a second, and « Regenerate the next titles » is in the Broadcast menu.
- **The card of a sound** moves the playback and fade cursors on its timeline.
- **The grid** starts its day at 0:00, 2:00, 4:00 or 6:00, its week on Sunday or Monday, and a « Typical week » view shows all the recurrences; the calendar of the intranet reads on a phone.
- **Level normalization** has its presets, and saves its settings without freezing the interface.
- **The window of a plugin** no longer has a « Close » button: « Save » only lights up after a change.
- **The first steps** start at the end of a new installation, and no longer create again what already exists.
- **Ctrl+Q** closes the interface, and Ctrl+W the current tab or window.

## 0.9.3 — 2026-12-14

- **The On air tab** gathers in a single table what has just played, what is playing and what is coming; the broadcast status is coloured, and the on-air monitor shows the waveform of the live output.
- **The live menus** are grouped, with icons; the search inserts a sound right after the current one, and each tab has its help.
- **The audio inputs of the studio** play on air like a feed, with their VU-meter and their pre-listen.
- **Plugins** add features, enabled one by one: alternating shows, reruns, breaking event towards a feed, stream to a relay, calendar to print, colours of the shows, cartwall, loudness normalisation, station ID…
- **The intranet** shows the live air and the calendar, from a browser on the station's network, after a connection approved at the studio desk.
- **The Events tab** gives the next broadcast of each show, and the calendar moves a session; the airplay can be exported between two moments of the past.
- **Maintenance** shows the disk space, the deleted elements to restore, and checks the schedule.

## 0.9.1 — 2026-11-23

- **MachinCast speaks your language**: French or English, according to the session.
- **The On air tab** shows whether the broadcast is running, and the Broadcast menu lets you go back to the start of the sound, restart the event, or cut the air by the fallback or a feed.
- **A « breaking » event** goes before everything else in the schedule, and each event chooses what it does at the end of its list.
- **A bank can follow the order of the file names**, from A to Z or from Z to A: the rotation is prepared by naming the files.
- **Tabs** come back at launch, move, and answer Ctrl+W (close), Ctrl+S (save), Ctrl+Enter (save and close) and Ctrl+Shift+T (reopen).
- **Lists** can be filtered, exported as CSV and have alternating colours; the pre-listen has its own window.
- **The card of a sound** sets its start and its end on the timeline, and offers its full check.
- **Help → Your installation** opens your team's document, to fill in, and **Maintenance → Export the database…** makes a backup of it.

## 0.9.0 — 2026-10-28

Welcome to the first published version of MachinCast!

- **On air runs by itself**: music rotation, shows, specials and streams follow one another according to the schedule, with their crossfades. A stream that drops out gives way to its fallback, then takes the air back.
- **Home follows the air**: current and next sound, with their timeline, upcoming sounds, airplay, and the output VU meter. A right-click skips a sound or brings the next event forward.
- **The schedule is programmed here**: events, sequences, banks, sounds and feeds, each with its card, and the week's calendar, where a session can be skipped for the holidays.
- **Pre-listen** to a sound, or to the air, on headphones, without changing anything in the broadcast.
- **Incidents** of the broadcast are read in their tab; a sound that no longer gives any sound can be replaced at once (Preferences, Audio page).
- **Help → Documentation** opens the on-air guide of this version, and **Help → Version** shows this news again.

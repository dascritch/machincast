# 4. Scheduling rules

## 4.1 Choice of the active event

1. At any moment, the active event is the one of highest priority whose slot covers the moment, unless it ended earlier for this occurrence (exhausted list of an event without end, or « do not repeat » bank without another playable element, see [§ 4.4](#44-choice-of-a-sound-in-a-bank)).
2. Two events of the same priority must not overlap: the interface forbids it at input (`machincast.shared.grid.overlap`, [#32](https://github.com/dascritch/machincast/issues/32)).
	Two occurrences overlap if they have a moment in common; an occurrence without end only counts by its start; a permanent background programming, a fallback event and a skipped session overlap nothing.
	Only what overlaps from the time of the input counts: the grid already broadcast blocks nothing, and an ongoing overlap counts from this time ([#271](https://github.com/dascritch/machincast/issues/271)).
	An event that a plugin spaces out only overlaps on the days it plays: two shows of the same slot, one on even weeks, the other on odd ones, do not overlap ([#712](https://github.com/dascritch/machincast/issues/712)); their occurrences are compared over a year (`grid.SPACED_OVERLAP_DAYS`), those of the others over a week.
	At equal priority, an occurrence without end, or a permanent background programming, gives way to any occurrence that started after it, and resumes afterwards: a permanent thread serves as a background.
	If two bounded occurrences overlap anyway, the binary plays the **last modified in the database**.
3. Several background programmings can coexist according to the time (night, day), governed by their recurrence.
	- A plugin can have the occurrence of an event played by another ([#608](https://github.com/dascritch/machincast/issues/608), `machincast.shared.grid.Substitution`): each read of the grid (`read_grid`) requests the « grid.substitutions » point.
	The answer says the events that an event plays, outside the grid, whose own dates no longer play, and, for each day, the one that plays its occurrence: on its slot, with its priority, its skipped sessions and its deletion, but under its own name, with its list, its end of list and its fallbacks, and its own key.
	A deleted event no longer plays its own after its deletion ([#705](https://github.com/dascritch/machincast/issues/705), `Event.released`): in the calendar, which reads the deleted events again, they take back their own dates from it, without a duplicate before; an event in service that plays them wins.
	Without a choice, the event plays itself.
	The answer can also say, for each day, the past session of another event that its occurrence replays, a rerun ([#691](https://github.com/dascritch/machincast/issues/691), `Substitution.replaying`, `Replay`): the event, and the day this session started.
	It replays its list, or, with `sounds`, the same sounds ([§ 4.3](#43-playlist-of-an-event), [#692](https://github.com/dascritch/machincast/issues/692)); the grid adds to it the start and the end of the session, according to the slot of the replayed event.
	It is played by what played it: the show that an alternating slot played there, or, for the session of another rerun, the one that the latter replayed, up to 8 from one to the next (`REPLAYS_DEPTH`); on the slot of the occurrence, like a choice, and the occurrence knows which session it replays (`Event.replaying`).
	A recurring occurrence only plays if the session it replays took place: a skipped session, a day that the replayed event does not play (spaced, [#661](https://github.com/dascritch/machincast/issues/661)), or after its deletion, or an event that is no longer in the database, leaves its slot to what is below (`Event.occurs`, `_holds_session`).
	A non-recurring occurrence, whose replayed event is no longer in the database, or too far, plays itself.
	The player, the calendar, the intranet, the public display and the state of the broadcasting read the grid this way; an answer of another type is logged, and left.
4. The change of time is subject to no particular rule: the broadcasting is always on background programming at that hour of the night.
	An event keeps its wall-clock time ([#566](https://github.com/dascritch/machincast/issues/566)).
	During the repeated hour of the switch to winter time, it covers each of the two occurrences of its hours: a show from 02:30 to 03:30 plays from 02:30 to 03:00 in summer time, leaves the background programming from 02:00 to 02:30 in winter time, then resumes until 03:30; the turning back of the clock is not announced as a cut.
	During the skipped hour of the switch to summer time, a start that does not exist takes effect at 03:00, when the wall-clock time goes past it.
	The next change of the grid (`next_change`) is never a past moment: at 02:10 of the second occurrence of the hour, a start at 02:30 is that of this second occurrence.
5. Occurrences ([#12](https://github.com/dascritch/machincast/issues/12), `machincast.shared.grid`): `starts_at` and `ends_at` are those of the first occurrence.
	Without recurrence, the event covers `[start, end[`, or `[start, ∞[` without end.
	With recurrence, it comes back each checked day from the day of `starts_at`, at the wall-clock time of `starts_at`, until the wall-clock time of `ends_at` as many days later as the first occurrence: an event can go past midnight, and it is the day of its start that counts.
	The computer works in local time, that of Paris: the computation is done in wall-clock time, and an event keeps its time when the clocks change.
	An occurrence without end covers the moment until its list is exhausted; the binary then declares it ended, and the next one starts again normally.
6. Skipped sessions ([#273](https://github.com/dascritch/machincast/issues/273)): a session whose start day is in `event_skips` does not exist for the grid.
	It does not play, cuts nothing, does not count in the changes of the grid (`next_change`); the air goes back to what plays without it, the background programming or another event, for example a replacement show placed on its slot.

## 4.2 Transitions

- **Start of an event**: it cuts the current sound **short**, whatever the sound.
	An event with nothing playable at its start (empty list, or nothing playable in it) cuts nothing: it ends at once, and the event of lower priority keeps the air, under its name if it lends it ([#399](https://github.com/dascritch/machincast/issues/399), [§ 4.3](#43-playlist-of-an-event)); if it is that of the current sound, this sound continues, and neither the state socket nor the interface announce a cut ([#253](https://github.com/dascritch/machincast/issues/253)).
- **End of an event**: if no other event follows, the last sound is played to the end, then the next one is chosen according to the rules of the active background programming.
	If another event follows immediately, its start cuts the last sound short.
- **Back to the background programming**: it resumes at the element that follows the last one played, according to the `airplay` table (`event_item_id`), from one occurrence to the next.
- **Sequence** ([#99](https://github.com/dascritch/machincast/issues/99)): for the transitions, a sequence is treated as a single sound.
	At the end of an event without an immediate successor, it is played to the end, in the name of its event.
	An event that begins cuts short the current sound of the sequence, and the sequence with it: its remaining elements are not played.
	After a sequence, played in full or cut, the list resumes at the element that follows the sequence.
	A sequence only resumes if the last play of the whole airplay comes from it, which also holds after a restart.
	During the suspension of a fallen stream of the sequence, its fallback plays as elsewhere ([§ 4.7](#47-streams)).
- **Nothing to broadcast**: dead air, and a `dead air` alert in the log, only once per dead air.
	The dead air stops as soon as a sound becomes playable again or another event begins.
- The scheduler (`machincast.player.rundown`, [#14](https://github.com/dascritch/machincast/issues/14)) decides at each moment: continue, cut short, play a sound or fall silent.
	An event cuts the current sound if it started after the start of this sound; otherwise the sound goes to the end.

## 4.3 Playlist of an event

- The elements are played in the order of `position`.
- A bank element plays **a single** sound of this bank.
- A sequence element ([#99](https://github.com/dascritch/machincast/issues/99)) plays the elements of the sequence in the order of their `position`, each bank playing a single sound.
	A non-playable element of the sequence is ignored; a sequence of which nothing is playable is skipped, like an empty bank.
	Its position is read in `airplay.sequence_item_id`.
- If the list is finished before the end of the event, it starts again from the beginning (loop), unless the event chooses something else ([#350](https://github.com/dascritch/machincast/issues/350), `events.end_of_list`, `rundown.loop`): **Switch to the background programming**, the occurrence ends, like a show without end, and the event below takes the air back until its planned end; **Switch to a fallback**, the occurrence ends, and its end-of-list fallback holds the air above the grid, its list looping, resumed at the element that follows its last one played, until the planned end of the occurrence (`Scheduler._on_grid`).
	A fallback with nothing playable, or erased, leaves the air to the event below.
	**Lend its name to the background programming** ([#399](https://github.com/dascritch/machincast/issues/399), `rundown.END_LEND_NAME`): the occurrence also ends, but stays above the grid until its planned end; the event below, the background programming or a show of lower priority, plays its list there, resumed where it had left it, under its name (`Choice.lender`, `Decision.lender`, `Scheduler._lender`).
	An empty list, or with nothing playable, lends its name from the start of the occurrence, without cutting the current sound ([§ 4.2](#42-transitions)); an incomplete list, a theme tune alone for example, lends it after its last element.
	The lending is deduced from the grid and the ended occurrences: it is found again after a restart.
	A higher-priority event that begins plays its own list, then the lending resumes.
	The fallback of a fallen stream stays that of the event that plays its list, or of the stream.
	A cut by the background programming, by the fallback or by a feed ends the lending (`cut_list`).
	An occurrence ended by hand (cut by the background programming, by the fallback or by a feed, [§ 4.9](#49-manual-interruption)) does not go to its end-of-list fallback (`Scheduler.cut_list`).
	A background programming and a fallback always replay their list.
- A `show` or `special` event without an end date does not loop: it ends at the end of its list.
	A stream that is its last element plays until it stops, like the last file until its end, instead of switching off as soon as the list is exhausted ([#725](https://github.com/dascritch/machincast/issues/725)); an event that begins always cuts it, and a cut by hand switches it off.
- An element that gives nothing (bank without a playable sound, non-playable sound) is skipped.
	A show or a special of which nothing is playable any more ends for this occurrence; for a background programming, dead air and an alert.
- A show or a special starts its list again from the beginning at each occurrence: only the plays of the current occurrence count.
- An occurrence that replays the same sounds of a past session ([#692](https://github.com/dascritch/machincast/issues/692), `Replay.sounds`, `rundown.REPLAYED`) has no list: it plays, in order, the files that the airplay noted for the event that played this session, between its start and its end, without the streams, a live not being replayed.
	It resumes after the last of these sounds already played in the occurrence, planned and simulated plays included (`replayed_position`): a sound that is no longer playable is skipped, a sound that comes back counts in its place, and a restart finds it again.
	Its plays have no list element, nor bank; the « player.before_choice » point is not requested, the session already having its inserted sounds.
	All played, or with nothing to replay, like a show made live outside MachinCast, it ends like an exhausted list.

## 4.4 Choice of a sound in a bank

- **Sequential**, the descending order of the table of sounds: the sound that follows, in the order of `position`, the last one played through this bank.
- **Ascending order of the table of sounds** ([#535](https://github.com/dascritch/machincast/issues/535), `sequential_ascending`): like the sequential mode, going up the positions, from the last sound to the first, then again from the last.
- **A→Z** and **Z→A of the file name** ([#454](https://github.com/dascritch/machincast/issues/454), `filename_ascending`, `filename_descending`): like the sequential mode, in the ascending or descending order of the file name of the sounds, without its directory (the stream, by its address), instead of the order of `position`; with an equal name, the order of `position`.
	The names are compared as they are, character by character, without taking into account the accents nor a number: a numeric prefix of the same length (« 01- », « 02- »…) gives the rotation order.
	The order is recomputed at each choice (`banks.by_file_name`): a file added or renamed takes its place at once.
- **Controlled random**: a sound played through this bank can no longer be replayed as long as all the other sounds of the bank have not been played.
	Each bank has its own cycle.
	At the start of a new cycle, the last sound played is set aside, so as not to play twice in a row (unless it is the only playable one).
	A sound added to the bank enters the ongoing cycle.
- The choice keeps no state in memory: sequential order and cycles are deduced from the plays of the `airplay` provided by the bank (`bank_id`), the only ones to count ([#13](https://github.com/dascritch/machincast/issues/13), `machincast.player.banks`).
	A restart of the binary therefore disturbs nothing.
- Only the **playable** sounds are candidates (see below).
	If none is, one moves on to the next element of the event, as if the bank were empty.
- **Do not repeat** ([#63](https://github.com/dascritch/machincast/issues/63)): if the last play of the `airplay` was played through a bank marked `no_repeat`, the element that calls this bank again is skipped, and one moves on to the next element, as if the bank were empty.
	From one event to the next, the rule applies the same way: the bank at the end of an event then at the start of the next one does not play twice.
	The same goes in a sequence, and from the event to the sequence ([#99](https://github.com/dascritch/machincast/issues/99)): a call to the bank that has just played is skipped, and one moves on to the next sound of the sequence.
	Only the plays played through the bank count, as for the random cycle: a sound of the bank placed directly as an element of an event does not count.
	- If, once the bank is skipped, nothing is playable any more in the list of the event, this event ends for this occurrence: the event of lower priority whose slot covers the moment takes over.
		For a background programming, dead air and an alert, as when nothing is playable.
	- Log: `info` `skipped element` for each skipped element, once per element and per play; `warning` `event ended earlier` for an event ended because of the skip.
		The decision is taken when the next sound is reserved, from the start of the current sound ([§ 5.4](5-binaire-lecture.md#54-state-socket)).
	- The simulation mode applies the same rule, from the airplay then from the simulated plays ([§ 5.5](5-binaire-lecture.md#55-simulation-mode)).
	- Schema: `banks.no_repeat` column, in the `0001.initial-schema` migration.

## 4.5 Playable sound

A sound is playable if it is in the `active` state (never in `preview`, as long as its file has not been decoded), if the moment is within its broadcasting period (when it is filled in), and if its maximum of plays is not reached.

Automatic switches to the `expired` state by the playing binary, each logged (`expired sound`, info, with the cause) ([#18](https://github.com/dascritch/machincast/issues/18), `machincast.player.expiry`):

- maximum of plays reached (counted over the whole `airplay` history, one play per row): checked at each play that begins;
- end date of broadcasting reached (the period is understood end excluded): all the sounds are checked at the start of the binary, then every minute.

Only an `active` sound expires, and only its `state` column changes.
A single state covers both causes: the interface finds the cause by comparing `max_plays` with the number of plays, or `broadcast_end` with the current time.

## 4.6 « Sound » sound

Indicator shown for the next sound: file present, active, readable, last playing without incident.
A stream is not tested automatically; the interface allows testing it on demand.

## 4.7 Streams

Decided with ticket [#16](https://github.com/dascritch/machincast/issues/16) (`machincast.player.broadcast`, `machincast.player.rundown`):

- Address: `stream_url`, or the `url` of the feed, which is, for an audio input feed, `input:` followed by its device.
	The airplay copies this address into `location`.
- **Buffer** ([#351](https://github.com/dascritch/machincast/issues/351)): the stream of a feed plays with the buffer of the feed (`feeds.buffer_duration`, `Parameters.buffer`, `Track`): playbin3 holds it (`buffer-duration`, `BUFFERING` flag) and publishes its filling (`BUFFERING` messages, in percent).
- **Authentication** ([#804](https://github.com/dascritch/machincast/issues/804), `machincast.stream_access.authenticate`): the stream of an authenticated feed gives its HTTP source, `souphttpsrc`, the account and the password of the feed (`user-id`, `user-pw`), or its header (`extra-headers`), its secret decrypted by the `parameters.key` key (`Broadcast.secrets_key`, `read_parameters`); the reconnection probe and the preload likewise.
- **Fallback addresses** ([#805](https://github.com/dascritch/machincast/issues/805), `Track._try_next`): an address of the feed that gives no sound, in error or silent at the end of the grace delay, gives way to the next of its fallback addresses, in order.
The track stays on the first one that gives sound.
Each address left is noted in the log, as a warning « stream address without sound », with its reason, such as « HTTP 503 », and the address tried next; the reconnection probe tries them all again from the first one, without repeating it.
When none gives sound, the stream has dropped, as without fallback addresses.
	A key that does not decrypt it leaves it empty, with a warning in the journal: the server refuses the stream, which falls.
	The channel starts paused, and only plays once the buffer is full, or, a stream slower than real time never filling it, after its duration times 1.5 (`PREFILL_MARGIN`); the guard delay of a stuck or frozen channel gets longer by its duration until the first sound.
	A resumption (probe) waits likewise.
	Short, it starts and restarts quickly, but holds an irregular network badly; long, the reverse.
	**Preloading**: 30 seconds before its estimated start (`broadcast.PRELOAD`), the next stream of a feed, next sound or one of the upcoming sounds, opens silent (`Broadcast._preload`, `Preload`): its buffer is full when it takes the air, without dead air; it takes it on this channel (`Track.take_air`, its position starts again from zero, then the fade of its start crossfade), without a new connection.
	A short cut of the air spares it.
	A preloaded channel that falls, or whose stream is no longer planned, is abandoned: the stream will start like another, after its buffer.
- **Audio input** ([#623](https://github.com/dascritch/machincast/issues/623), child ticket of [#513](https://github.com/dascritch/machincast/issues/513)): the stream of an audio input feed is played by capturing the input (`Track.capture`), through `pipewiresrc`, `pulsesrc` or `alsasrc` according to `audio.output`, set on its device (`audio.CAPTURES`, `audio.create_capture`); the dummy output captures a test sound (`audiotestsrc`).
	The channel is a pipeline, source, `audioconvert` and `audioresample`, then the level, the volume and the on-air output, instead of playbin3; without buffer, without preloading, it plays until the end of its event, or until a cut, like a stream without a known end.
	Under PipeWire, the capture is locked on its input (`node.dont-fallback`, `node.linger`, `node.dont-move`): a missing input is never replaced by the default microphone; it presents itself as the « Audio input » stream of « MachinCast player ».
	An input that the computer does not see (`engine.present_input`, according to `audio.input_devices`) puts the channel in error from its start, « audio input … not found »: it is a fallen stream, which goes to the fallback, then is retried like a stream.
	A stream with a direct address plays from its first sound, without a set buffer, as before.
- Start of an event of equal or higher priority: cut short, as for a file.
- End of the event of the stream: the stream fades out during its `crossfade_end`, and stops at the end of the fade (at once if `crossfade_end` is 0).
	The next sound starts at the same time if it has a `crossfade_start` (overlap, [§ 5.1](5-binaire-lecture.md#51-audio-playing)), otherwise at the end of the fade.
- Fallen stream: any interruption before the end of its event, network error, response in error, clean end of the stream, or **frozen** stream: the connection stays open, but nothing arrives any more, and the position of the stream no longer moves during the guard delay, 10 seconds (`engine.GUARD_DELAY`, the same as for a stuck playing and for the connection of a stream in HTTP/1.1, `Track.frozen`, `Broadcast._discard_frozen_stream`, [#278](https://github.com/dascritch/machincast/issues/278)), even without an error of the player.
	The play ends as an incident, and the log notes the `dropped stream` incident, with the address and the error.
	The occurrence of the stream is suspended: as long as it stays active, the list of the fallback event replaces it, the one chosen by the event of the stream (`events.properties` → `stream_fallback_event`, [#350](https://github.com/dascritch/machincast/issues/350)), otherwise that of the stream, looping, resumed at the element that follows the last one played; without a fallback event, or with nothing playable in its list, the event of lower priority.
- Reading of the streams in **HTTP/1.1** ([#278](https://github.com/dascritch/machincast/issues/278), `SOUP_FORCE_HTTP1`, set by `machincast/__init__.py`): in HTTP/2, libsoup 3, through which GStreamer reads the streams, does not report the expiry of the timeout of a connection that gives nothing any more ([libsoup ticket 256](https://gitlab.gnome.org/GNOME/libsoup/-/issues/256), [libsoup ticket 367](https://gitlab.gnome.org/GNOME/libsoup/-/issues/367)); a stream served in HTTP/2, like that of France Inter, left dead air on air when it fell.
	Holds for all the programs: broadcasting, pre-listen, test of a stream.
	Checked before each version by the `release` scenarios (`TROUBLESHOOTING.md`).
- Background reconnection: a silent channel retries the connection every 5 seconds; an attempt without any sound at the end of the guard delay is abandoned, then taken up again.
	As soon as the sound arrives, immediate crossfade: the stream rises during its `crossfade_start`, and the replacement sounds fade out during this same time (cut short at 0).
	New play in the airplay, and the `stream resumption` incident in the log, with the address and the duration of the outage: each outage has its two incident lines, start and end.
- The occurrence of the stream is no longer active (end of the event, or another begins): the reconnection is abandoned, `reconnection abandoned` (info) in the log.
- Another stream falls during the suspension, like a fallback that is itself a stream when the network falls: its suspension replaces the first, whose probe closes, with the same `reconnection abandoned` line ([#565](https://github.com/dascritch/machincast/issues/565)).
- Dead air in a stream ([#122](https://github.com/dascritch/machincast/issues/122), [§ 5.1](5-binaire-lecture.md#51-audio-playing)): with `dead_air.fallback`, a stream that gives nothing but emptiness, its connection open, leaves the air like a fallen stream, to the fallback or to the lower event, with the `dead air in a sound` incident instead of `dropped stream`.
	Its channel stays open and silent: it serves as a probe, without a new connection, and the stream takes the air back, likewise, as soon as its level goes above the threshold again (`Track.heard`), with the `stream resumption` incident.
	A probe that falls or freezes in the meantime is taken up again like the others, and only takes the air back with sound.
	Without `dead_air.fallback`, the dead air is only noted, and the stream keeps the air.
- The ICY metadata of the stream are not relayed: the artist and the title come from the database.
- Extending a stream whose live overruns: [#47](https://github.com/dascritch/machincast/issues/47).

## 4.8 Public metadata and hiding

Artist and title are **masked**, never replaced.
Each level carries its hiding indicator.
The value kept is that of the first level filled in, in this order of priority:

**Event > Sequence > Bank > Sound > default value of the configuration file**

The private outputs always show everything.
The public outputs respect the hiding.

The event level is that of the event that lends its name to the play, if there is one ([#399](https://github.com/dascritch/machincast/issues/399), [§ 4.3](#43-playlist-of-an-event)); for the current sound, from the time the lending starts or stops.

When the artist and the title are masked, the public output shows instead of them:

1. the first public name filled in, in the same order as the hiding: that of the event, then of the sequence, then of the bank ([#99](https://github.com/dascritch/machincast/issues/99));
2. otherwise, the default public text of the configuration (`metadata.public_text`).

Implementation ([#19](https://github.com/dascritch/machincast/issues/19), `machincast.player.outputs`): each empty `hide_metadata` indicator inherits from the next level.
The indicators are read in the database when the public page is written, at each play.
A play without artist nor title also shows the first public name filled in, or the public text.
An empty public name counts as not filled in.

## 4.9 Manual interruption

The on-air manager can go back to the start of the sound or of the event on air ([#366](https://github.com/dascritch/machincast/issues/366)), skip to the next sound, skip after the current sequence, cut the event by the background programming ([#104](https://github.com/dascritch/machincast/issues/104), [#228](https://github.com/dascritch/machincast/issues/228)), or advance the next event ([#257](https://github.com/dascritch/machincast/issues/257)).
The interface sends the request on the state socket ([§ 5.4](5-binaire-lecture.md#54-state-socket)), from the « Broadcast » menu ([§ 8.11](8-interface-graphique/8.11-menu.md)), or the right click on the next sound of the On air tab ([§ 8.1](8-interface-graphique/8.1-ecran-par-defaut.md)); `Machin_player` handles it at the start of its next step (`Broadcast.interruptions.interrupt`).

- **Stop of the sound**: the current sound is cut at once, with a fade of the duration of the default end crossfade of the configuration (`crossfades.end`), or short without it, whatever its own crossfades.
	The next one rises during the default start crossfade (`crossfades.start`), or starts at full volume without it; it starts at once, unless it has no rise under a fade: it then waits for the end of the fade.
	The cut play ends without incident: it is a normal operation.
- **Go back to the start of this sound** (`restart_sound`, [#366](https://github.com/dascritch/machincast/issues/366)): for a missed start of a show, the same sound, from the same list or sequence element, starts again from its beginning in a new play, with the fades of the stop of the sound; the sequence continues after it, and the upcoming sounds are kept.
	On a stream, which has no beginning, the request is ignored.
- **Restart this event** (`restart_event`, [#366](https://github.com/dascritch/machincast/issues/366), `Scheduler.restart`): the occurrence on air, the one that lends its name to the background programming if there is one ([#399](https://github.com/dascritch/machincast/issues/399)), starts again from the first element of its list: its list is counted from the moment of the request (`Occurrence.restarted`, kept in memory only), even for a background programming, which then continues from there.
	An ongoing sequence is abandoned; an occurrence that lent its name stops lending it, replays its list, then lends it again at its end.
	The upcoming sounds are recomputed.
- **Restart this sequence** (`restart_sequence`, [#530](https://github.com/dascritch/machincast/issues/530), `Scheduler.restart_sequence`): the sequence on air, of an event or inserted, starts again from its first playable sound, at once, then continues to the end; outside a sequence, the request is ignored.
- **Insert after this sound** (`insert` request, [#530](https://github.com/dascritch/machincast/issues/530), `Interruptions.insert`, `Scheduler.insert`): a sequence, to the end, a sound of a bank, according to its mode, or a chosen sound, from the search ([#675](https://github.com/dascritch/machincast/issues/675)), go after the current sound, which is not cut, in the name of the occurrence on air; then the list of the event resumes at the element that follows its last play.
	The next sound and the upcoming ones are chosen again at once.
	An inserted play has no event element in the airplay (empty `event_item_id`, `rundown.INSERTED`), and does not count for the rest of the list (`History.last_item`); an inserted sequence continues as long as its occurrence stays active, and a sequence of the event interrupted by the insertion does not resume.
	The log notes `manual insertion`, « of the sequence “Annonce” after the sound “…” »; during dead air, or for an absent or deleted sequence or bank, the request is ignored (`insertion ignored`).
	The request can add a blank of 5 seconds before what is inserted, after, or both (`"blank": "before"`, `"after"` or `"both"`, [#594](https://github.com/dascritch/machincast/issues/594), `broadcast.BLANK`): the sound that precedes the blank plays to the end, without fade, and the one that follows it starts at full volume; the sounds of an inserted sequence chain without blank.
	The airplay does not record the blank; the log notes it with the insertion, « …, with a blank of 5 seconds before »; the state socket announces it (`blank_before` of an announced sound, `blank` while it lasts, [§ 5.4](5-binaire-lecture.md#54-state-socket)).
	An event that begins during the blank waits for its end, 5 seconds at most.
- **Skip to the next sound** (`sonore`): the next one is the next sound announced ([§ 4.10](#410-immediate-playlist)), if it is still playable: the upcoming sounds move forward by one.
	Otherwise, or if the next sound is only announced for after a cut, it is the one the scheduler chooses, and the upcoming sounds are recomputed.
- **Skip after the sequence** (`sequence`): the rest of the sequence is not played (`Scheduler.abandon_sequence`).
	The next one is the first sound announced, next or upcoming, that does not continue the sequence; the upcoming sounds that follow it are kept.
	If none is announced, or it is no longer playable, the scheduler chooses the element that follows the sequence, and the upcoming sounds are recomputed.
	Outside a sequence, the request is ignored.
- **Cut the event by the background programming** (`event`): each active occurrence above the background programming ends, like an exhausted list, until its planned end (`Scheduler.return_to_background_programming`): a special and the show it covers; a fallen stream is no longer reconnected.
	An occurrence that lends its name to the background programming stops lending it ([#399](https://github.com/dascritch/machincast/issues/399)): it is also cut when the sound on air comes from the background programming, and the menu entry names it.
	An ongoing sequence is abandoned, and the background programming takes the air at once, at the element that follows its last one played; the upcoming sounds are recomputed.
	In the background programming, the request is ignored.
	An occurrence ended this way is only kept in memory: a restart of `Machin_player` gives it back to the air, like an occurrence ended earlier.
- **Advance the next event** ([#257](https://github.com/dascritch/machincast/issues/257), `Broadcast.advance`, `Scheduler.advance`): the next event is the first occurrence that will begin after the moment and take the air, within seven days (`grid.following_event`, in wall-clock time); a background programming that resumes, or an occurrence already begun that gets the air back, is not one.
	`Machin_player` publishes it (`next_event`, [§ 5.4](5-binaire-lecture.md#54-state-socket)); the request names its identifier, and it is ignored if another has become the next event (`advance ignored: the next event is “Journal”, not “Concert”`), or if there is none (`advance ignored: no next event`).
	Advanced, the occurrence is active at once, above any other, even a special (`grid.active_event`, `advanced`), until its planned start, where the grid finds it again, with the same key: nothing changes there, neither cut, nor restart of its list.
	Its list is counted from the advance (`Occurrence.started`), and a show that has an end loops until it.
	The current sound fades out as for an interruption, an ongoing sequence does not continue (the advanced occurrence began after its last play, `Scheduler._remainder`), and the upcoming sounds are recomputed; during dead air, the advanced occurrence plays at the next step.
	Like a cut occurrence, the advance is only kept in memory: a restart of `Machin_player` gives back the grid as planned.
	The `advanced event` info is noted: `of the event “Journal”, planned on 2026-10-14 20:30`.
- **Cut by the fallback, or by a feed** ([#323](https://github.com/dascritch/machincast/issues/323), `Broadcast.cut_by_fallback`, `Broadcast.cut_by_feed`, `Scheduler.cut_by`): like the cut by the background programming, each active occurrence above the background programming ends; then a replacement (`Replacement`) holds the air, above the grid, until the planned end of the cut occurrences (the latest), or, if one has no end, or under the background programming, until the start of the next event (without it, until another cut).
	The fallback, an event of `fallback` priority not deleted, plays its list there from the start, under its name; when it has nothing playable any more, the grid resumes.
	A feed puts on air there the active stream that follows it, the oldest, in the name of the cut occurrence, without a list element (`event_item_id` NULL, `rundown.OUTSIDE_LIST`); if it is no longer playable, or it falls, the grid resumes, without fallback nor reconnection (`reconnection abandoned`).
	An unknown fallback, a feed that no active stream follows, or nothing on air, and the request is ignored and reported in the journal of the binary.
	A cut by the background programming, or an advance, ends the replacement.
	Like a cut occurrence, the replacement is only kept in memory.
- **Log**: the `manual interruption` info, with what is interrupted, and for a cut, by what (`of the event “Matinale” by the fallback “Attente”`, `of the background programming “Continue” by the feed “Studio mobile”`): `of the sound “Café à minuit”`, `of the sequence “Pub”, in “Matinale”`, `of the event “Matinale”`, and the current sound and event.
	With nothing on air, outside a sequence for a sequence, or in the background programming for an event, the request is ignored, without a log line, and reported in the journal of the binary (`manual interruption ignored: …`).

## 4.10 Immediate playlist

After the next sound, `Machin_player` forecasts the 5 sounds that will normally be broadcast afterwards ([#228](https://github.com/dascritch/machincast/issues/228), `Broadcast.upcoming`, `UPCOMING`).
The state socket publishes them ([§ 5.4](5-binaire-lecture.md#54-state-socket)), and the On air tab of the interface shows them above the airplay ([§ 8.1](8-interface-graphique/8.1-ecran-par-defaut.md)).

- **Forecast**: each upcoming sound is chosen as the next one would be, at the time the previous one will call its successor: at the start of its end crossfade, at the cut by an event that begins ([§ 4.2](#42-transitions)), or, for a stream, at the end of its event.
	The planned sounds count as played for the following ones: position in the lists and the sequences, cycles of the banks, play counters.
	The forecast leaves no trace (`Scheduler.forecast`, `PlannedHistory`): nothing is recorded, neither in the database nor in the log, and the state of the scheduler is restored, except the randomness.
	The list stops on dead air, or after a sound whose end is unknown (a stream without an event end).
- **Commitment**: the upcoming sounds are those that will play, in this order, random draws included.
	At each change of sound, in the expected situation (it is the next sound that started, the grid has not changed, and the cut of the current sound is the one that was planned), the first upcoming sound becomes the next one, and a fifth is planned at the end of the list; the occurrences that its decision had ended are ended for good (`Scheduler.engage`), and what it would have logged, like a skipped element, is then logged (`Planned.recorded_list`).
- **Unexpected**: on a manual interruption ([§ 4.9](#49-manual-interruption)), except the skip to the announced sound, a cut that was not planned, a grid modified in what sets the air (dates, days, priority and deletion of the events, their end of list and their fallbacks ([#564](https://github.com/dascritch/machincast/issues/564)), their lists, their skipped sessions, the lists of the sequences: `GRID_FINGERPRINT`; a name, a public name, a hiding or the mere modification date are not, [#266](https://github.com/dascritch/machincast/issues/266)), a fallen stream, or an announced sound that is no longer playable at its turn, the next sound and the 5 upcoming sounds are recomputed as soon as the next sound starts.
	After a skipped or restored session ([#273](https://github.com/dascritch/machincast/issues/273)), and after a card saved, deleted or restored ([#266](https://github.com/dascritch/machincast/issues/266)), the interface also asks to read the grid again ([§ 5.4](5-binaire-lecture.md#54-state-socket)): if the fingerprint has changed, the playing duration of the current sound (its cut by an event), the next sound and the upcoming sounds are recomputed without waiting (`Broadcast.reread_grid`), except when the next sound is already launched, at the end crossfade; otherwise, nothing changes, and the sounds already drawn remain those that will play.
	An announced sound that is no longer playable (disabled, expired, missing file) is replaced by the decision taken at its turn.
- **Rereading** ([#858](https://github.com/dascritch/machincast/issues/858)): when the grid has not changed, the same rereading request removes no upcoming sound, but makes it read again what is needed to play it: artist, title, played duration, playback points, crossfades and public text (`Broadcast._refresh_announced`).
	A card of a sound, bank or event that is saved thus applies to the sounds already drawn, in the player as in the interface, which follows what the player publishes.
- **Cut**: at the cut by an event, or when the cut sound ends earlier, the sound announced for this event is played, even drawn at random, if it is still valid.

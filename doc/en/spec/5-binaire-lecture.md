# 5. Playing binary

`Machin_player` only reads the events and plays them.
It reads the configuration file at its launch and runs as a systemd service.
Without an on-air device (`audio.device`), it refuses to broadcast, except on the `factice` output ([#116](https://github.com/dascritch/machincast/issues/116)).

Broadcasting loop ([#88](https://github.com/dascritch/machincast/issues/88), `machincast.player.broadcast`): connected to the production database with the `machincast_player` role, the binary logs its start, then moves forward in steps of about 50 ms, at the time of its clock.
At each step: the finished channels end their play in the airplay; during a sound, the scheduler says whether to cut short; at the start of the end crossfade of the current sound, it gives the next one, launched at once if they overlap and its fade-in is not shorter than the fade-out of the outgoing one, otherwise at the end of the outgoing one minus this fade-in ([#823](https://github.com/dascritch/machincast/issues/823), `engine.sequencing`); if they do not overlap, at the end of the current sound; with nothing on the output, the next one starts, or it is dead air.
SIGTERM and SIGINT request the stop, taken into account at the end of the step: the ongoing plays end without incident, and the stop is logged.
Database unreachable, lost, or audio output impossible to create: exit code 1.

## 5.1 Audio playing

- Library: GStreamer through PyGObject (playing, crossfade, streams).
- Output chosen in the configuration: ALSA, PulseAudio or PipeWire, each provided by its GStreamer plugin (`gstreamer1.0-alsa`, `gstreamer1.0-pulseaudio`, `gstreamer1.0-pipewire`).
	The `factice` output plays no sound, for the tests and the trials (`machincast.audio`).
- The current time is read through an injectable clock (`machincast.clock`) and the random draws through a seeded generator (`machincast.randomness`).
- Crossfade according to `crossfade_start` and `crossfade_end` of each sound ([#15](https://github.com/dascritch/machincast/issues/15), `machincast.player.engine`): the sound rises from 0 to full volume during `crossfade_start`; it fades out during its last `crossfade_end` seconds, and the next sound starts at that moment.
	Two sounds only overlap if the outgoing one has a `crossfade_end` and the incoming one a `crossfade_start`: if one of the two is 0, the outgoing one plays to the end at full volume, then the incoming one starts at full volume (decided in review of [PR #86](https://github.com/dascritch/machincast/pull/86)).
	If the fade-in of the incoming one is shorter than the fade-out of the outgoing one, the incoming one starts at the end of the outgoing one minus its fade-in, and the fade-out of the outgoing one keeps its duration ([#823](https://github.com/dascritch/machincast/issues/823)): with a 2 second fade-out and a 0.5 second fade-in, the incoming one starts 0.5 second before the end of the outgoing one; with a longer fade-in, it starts at the start of the fade-out.
	Each sound plays in its own channel (GStreamer pipeline): two channels overlap during a crossfade, and the output mixes them (in ALSA, a device that mixes, like `default`).
	The short cut stops all the channels at once.
- The crossfade kept, side by side ([#143](https://github.com/dascritch/machincast/issues/143), [#145](https://github.com/dascritch/machincast/issues/145), `machincast.shared.fades.crossfade`): the one that the bank that provided the sound forces; otherwise that of the sound, if it is set (0 seconds is one); otherwise the one that the bank applies by default; otherwise that of the configuration (`crossfades.start`, `crossfades.end`); otherwise none.
- The own peak limit of a sound and the fade rules of a bank ([#823](https://github.com/dascritch/machincast/issues/823)):
	the card of a sound sets its limit with a box and a field in dB, from -100 to 0 (`properties` → `crossfade_peak_limit`), and the position of its fade-in and of its fade-out (`properties` → `fade_in_position` and `fade_out_position`), by default those of the service settings, and the own point of its fades by a box and a field in seconds (`properties` → `fade_in_point` and `fade_out_point`, [#937](https://github.com/dascritch/machincast/issues/937)): on its timeline, the four cursors of the pre-listen can be dragged (`Plan.sliders`, `machincast.shared.fades.fade_point`), and at equal distance `Timeline.slider_in` takes a fade one rather than the played bound.
	The card of a bank only sets its fade-in and its fade-out, each by « Force » (the crossfade stays, without regard to the peaks), « Forbid » (it is 0) or « Follow the sound's and global settings » by default (`properties` → `fade_in_rule` and `fade_out_rule`, values `force` and `forbid`, key absent by default).
	No new column: unchecking or going back to the default removes the key, and the other properties are kept.
	It is not a field typed by hand: the indexer never fills it.
	A sound placed directly in an event or a sequence has no bank: it keeps its own, or takes those of the configuration, even if it appears in a bank that forces them.
	Sequences and events have no crossfade setting.
	The chaining, the estimated time of the next sound on the state socket and the simulation follow the same crossfades.
- Silence detection ([#146](https://github.com/dascritch/machincast/issues/146), `machincast.shared.fades`, `machincast.player.engine`): a file whose sound enables the detection (`sounds.silence_detection`), or provided by a bank that enables it (`banks.silence_detection`), is played without its detected silences.
	Its fades are placed relative to its detected bounds ([#234](https://github.com/dascritch/machincast/issues/234), `fades.put`): the fade-in « starts », « is ongoing » or « ends » at the detected start (it starts from it, starts half its duration before, or its whole duration before; by default, it ends at the detected start); the fade-out « starts », « is ongoing » or « ends » at the detected end (by default, it starts at the detected end).
	The positions come from the service settings (`crossfades.fade_in_position`, `crossfades.fade_out_position`), except those that a sound sets itself in its card (`properties` → `fade_in_position` and `fade_out_position`, [#823](https://github.com/dascritch/machincast/issues/823)); an unknown value is ignored.
	A bank has no position: it only sets the presence and the duration of the crossfades, and, near a peak, its fade-in and its fade-out.
	The point of a fade, around which its position places it, is that of the detected silence, or that of the sound (`properties` → `fade_in_point`, from the start of the file, and `fade_out_point`, from its end, in seconds, [#823](https://github.com/dascritch/machincast/issues/823)); it applies even to a sound played without silence removal.
	The playing goes from the start of the fade-in to the end of the fade-out: it extends into the silences as much as the fades overflow into them.
	A fade that would go out of the file is not played outside the file: the playing starts, or stops, at the edge of the file, at the volume the fade would have at that moment (`Parameters.departure_volume`, `arrival_volume`, `engine.envelope`), and the fade keeps its slope.
	The channel prerolls the file, then bounds its playing with a seek; its position, its envelope and its fades are counted from the start of its playing.
	The played duration is that of the played part: the chaining, the estimated time of the next sound on the state socket and the simulation follow it.
	A side without a detected silence (`NULL`) has a zero silence; silences that leave nothing of the sound are ignored, and the sound is played in full, its fades at the ends of the file, like a sound played with its silences.
	A stream is never trimmed.
	The file is never modified.
- Before playing a file, the binary compares its modification date and its size with the database.
	In case of a discrepancy, it logs it (`warning`, `modified file`) and plays the file; it is the indexer that will update the database.
	A missing file is not played (`incident`, `file not found`): the scheduler sets it aside for an hour, like a non-playable sound, and moves on to the next one.
	A file that the account of Machin player cannot read, or one of whose directories it cannot cross, is not played either (`warning`, `unreadable file`, with the account and `Machin grant-read`, [#381](https://github.com/dascritch/machincast/issues/381)): the broadcast service runs under its own account.
- Stuck player ([#281](https://github.com/dascritch/machincast/issues/281), `Track.blocked`, `Broadcast._discard_blocked_playback`): `playbin` hung at the start of an AIFF, without error nor sound, with GStreamer 1.24 as with 1.28 (36 times out of 300 in real time); `playbin3`, the player of the channels since [#284](https://github.com/dascritch/machincast/issues/284), never hung, and the guard stays against any player that does not start.
	A file whose channel has not reached the PLAYING state 10 seconds after its start (`engine.GUARD_DELAY`, the guard delay, [#278](https://github.com/dascritch/machincast/issues/278), on the monotonic clock of the computer) is cut: its play ends as an incident (`blocked playback`), and the next sound plays, as after a finished sound.
	The sound is not set aside: the hang is accidental, and it plays again at its next turn.
	A stream is not concerned: its connection has its own timeout, and its fall its fallback ([§ 4.7](4-ordonnancement.md#47-streams)).
- Dead air in a sound ([#122](https://github.com/dascritch/machincast/issues/122), `Track.dead_air`, `Broadcast._handle_dead_air`): in each channel, a `level` element, placed before the `volume` element, measures the level of the sound itself every 100 ms (`engine.LEVEL_MEASURE`): the fades and a silent channel make no dead air.
	The current sound that stays `dead_air.duration` (10 s by default) below `dead_air.threshold` (-90 dB peak by default), on all its channels, presents dead air, reported once even if it lasts; the next one comes after some sound.
	The log notes the `dead air in a sound` incident, with the location, the duration, the position of the start of the dead air in the file (from the start of the playing for a stream) and its average level, in energy: `…/jingle.flac: dead air of 10 s at 1:23.4 of the sound, average level -95.2 dB`, or `digital silence` below -200 dB.
	With `dead_air.fallback`, a file is cut, its play ends as an incident, and the next sound plays at once (`, the next sound is played`); a stream goes to the fallback ([§ 4.7](4-ordonnancement.md#47-streams)).
	Without it, the sound continues, and its play stays without incident.
	Only the current sound counts: neither a sound that fades out, nor the simulation, which has no sound.
	Not to be confused with a silence, at the start or at the end of a file, nor with the `dead air` alert, nothing to broadcast.
- If it has no element to read in the background programming, it leaves dead air and raises an alert in the log.
- Last-moment analysis ([#181](https://github.com/dascritch/machincast/issues/181), `machincast.player.analysis`): at the start of each sound, when it reserves the next one and forecasts the upcoming sounds, the binary looks whether the next sound, then each of the upcoming sounds, and the sound that starts without having been reserved (the first, or after a cut), is a file without a full audit since the last modification of its file ([#401](https://github.com/dascritch/machincast/issues/401), [#646](https://github.com/dascritch/machincast/issues/646), `machincast.fingerprint.audited_since_modification`): no audit date (empty `audited_at`, even checked by a quick indexing), an audit date older than the modification date of the file, a file changed since (modification date or size), or a sound file without a measurement of its level (`properties` → `loudness`, [#642](https://github.com/dascritch/machincast/issues/642)).
	If so, it launches `Machin_indexer --full-audit --sound N`, with its own Python and its configuration, in a process detached from its session, without a window, and never waits for it: an indexer that crashes, or has not finished yet, neither delays nor blocks the playing.
	It logs it (`info`, `analysis of the next sound`); a command that cannot be launched gives the `analysis impossible` alert.
	This audit takes no lock: it happens even during a quick indexing or a full audit of the whole database ([§ 6](6-binaire-indexation.md)).
	The sounds are analysed in the order they will play: the next one, the upcoming ones, then, further and further ahead, the files placed in the list of the events one of whose occurrences touches the next six hours, or in their sequences (`analysis.files_ahead`), for example a one-hour show behind sounds of less than three minutes; a bank does not say in advance what it will play.
	The same sound is not requested again before an hour; two analyses run at a time, at most: the next one starts as soon as one ends, at the next step of the broadcasting, which examines at most ten sounds per step.
	A stream is never analysed.
	The simulation launches no analysis.

- Presentation to the audio server ([#296](https://github.com/dascritch/machincast/issues/296), `machincast.audio.present`): each PipeWire or PulseAudio output says the name of its program (`client-name`, `application.name`), that of its stream (`media.name`) and the `machincast` icon (`application.icon-name`, `application.icon_name`), for PipeWire also in the properties of the client (`client-properties`): « MachinCast player », « On air » for Machin player; « MachinCast interface », « Pre-listen » for the pre-listen; « MachinCast interface », « On-air monitoring » for the source of the VU meter of the interface (`pipewiresrc`, `pulsesrc`, [#343](https://github.com/dascritch/machincast/issues/343)), whose presentation keeps the other properties of the stream (`stream.capture.sink`); « MachinCast installation », « Test sound » for the trial of the output.
	Without them, the output presented itself under the name of the interpreter, « Python 3.14 ».
	The sound settings of Plasma only show a theme icon: `install.sh` installs that of MachinCast as `icons/hicolor/512x512/apps/machincast.png` of the account.
	An ALSA or dummy output has nothing to present.
	From the start of their `run`, `Machin_player` and `Machin_interface` also name themselves to GLib (`machincast.audio.identify`: `GLib.set_application_name`, and the binary as `GLib.set_prgname`), for the clients of the audio server that MachinCast does not present itself, like that of the `Gst.DeviceMonitor` under PulseAudio.
	GLib only accepts one application name per process: the first stays, and a new attempt, in a process that launches several binaries like the scenarios, does not give it again, without warning ([#619](https://github.com/dascritch/machincast/issues/619)).
- Identity of a PipeWire node ([#855](https://github.com/dascritch/machincast/issues/855), `machincast.audio.node_name`): without a given name, PipeWire names the node after the process, « python ».
  `pipewiresink` and `pipewiresrc` receive `node.name`, the name of the program and that of the stream without accents or spaces, `MachinCast_player.On_air`, and `node.description`, « MachinCast player: On air ».
  ALSA and PulseAudio outputs have none.
- Lock on the device ([#345](https://github.com/dascritch/machincast/issues/345), `machincast.audio.lock`): a PipeWire output that targets a device (`target-object`) keeps it, through three properties of its stream (`stream-properties`, `audio.LOCK`): `node.dont-fallback`, never a fallback to the default output; `node.linger`, which waits for the absent device instead of ending in error; `node.dont-move`, which refuses a move by the sound settings of the computer.
	The VU meter ([§ 8.1](8-interface-graphique/8.1-ecran-par-defaut.md)) locks its source likewise.
	Without a lock, when the on-air device disappeared, WirePlumber linked the air to the default output, often the pre-listen.
	With the lock, as long as the device is missing, the channel stays playing (PLAYING), linked to nothing, without error, and its position no longer moves: the sound resumes where it was as soon as the device comes back.
	The guard of the stuck player therefore does not trigger.
	An output without a device (empty `audio.device`), PulseAudio, ALSA or dummy has no lock.

## 5.2 Writes

- `airplay`: one row per play, inserted at its start, then its end filled in (`ended_at`, `played_duration`, `without_incident`), through `machincast.player.saving` ([#17](https://github.com/dascritch/machincast/issues/17), [#674](https://github.com/dascritch/machincast/issues/674)).
	The artist and the title stay those of the moment of the play, even modified in the meantime.
	At start, before any action (`Broadcast.start`, `saving.close_unfinished`), Machin player closes the plays that a sudden stop left without an end: each ends at the latest at the end of its sound, if it has a duration, otherwise at its start, never after this start, without a false incident (`without_incident` false), with a `player interrupted` incident in the log: « “Café à minuit”, started on 2026-10-15 20:00:00, had no end: closed at the start of Machin player ».
	A short cut is not an incident (`without_incident` true); a playing interrupted by an error is.
- `log`: all the operations, normal ones as incidents, with the time of the clock of the binary.
	Kinds already logged: `start` (info), `stop` (info), `event start`, `event end`, `sequence start` and `sequence end` (info, [#153](https://github.com/dascritch/machincast/issues/153)), `clean cut` (info), `manual interruption` (info, [§ 4.9](4-ordonnancement.md#49-manual-interruption)), `advanced event` (info, [#257](https://github.com/dascritch/machincast/issues/257)), `expired sound` (info), `skipped element` (info), `reconnection abandoned` (info), `dead air` (alert; `silence` before [#291](https://github.com/dascritch/machincast/issues/291)), `event ended earlier` (alert), `inaccessible output` (alert), `state socket unavailable` (alert), `modified file` (alert), `file not found` (incident), `interrupted playback` (incident), `blocked playback` (incident, [#281](https://github.com/dascritch/machincast/issues/281)), `dead air in a sound` (incident, [#122](https://github.com/dascritch/machincast/issues/122)), `dropped stream` (incident), `stream resumption` (incident), `analysis of the next sound` (info) and `analysis impossible` (alert), [#181](https://github.com/dascritch/machincast/issues/181).
- Starts and ends on air ([#153](https://github.com/dascritch/machincast/issues/153), `Broadcast._note_on_air`): before each play that begins, and at the stop, the binary notes, at the info level and with the event, the end of the sequence then of the event that the play does not continue, then the start of its own.
	An event begins with its first play (`“Journal”, show, from 20:00 to 20:30`, `“Élections”, special, since 20:00`, `“Continue”, background programming, permanent`) and ends when a play of another event begins, cut included, or at the stop (`“Journal”`).
	A sequence (`“Pub”, in “Continue”`) begins with a play that does not follow the previous one an element further in the same sequence: a sequence that comes back at once starts again.
	The times are those of the air; dead air ends nothing.
	The simulation notes them likewise in its log.
- Starts and ends of the programs ([#341](https://github.com/dascritch/machincast/issues/341), [#342](https://github.com/dascritch/machincast/issues/342), `machincast.runs`): `Machin_indexer`, `Machin_maintenance-db`, `Machin_purge` and `Machin_player`, outside simulation, note in the journal and in the log, at each launch (`machincast.cli.launch`, `recording`), their start, kind `start` (info): `Machin_indexer 0.9.0, pid 4812: --full-audit`, then their end, kind `end`: `Machin_indexer, pid 4812: exit code 0`, at the info level for code 0, incident otherwise; an exception that interrupts the program gives code 1, Ctrl-C code 130. At start, if the previous one of the same program has no end and its process no longer runs (its pid no longer exists, or the start is from before that of the computer, `/proc/stat`), a `probable crash` incident notes it: `Machin_purge, pid 3920, started on 2026-11-03 12:00, did not log its end`, followed, if it left a crash report ([§ 2, Crash reports](2-composants.md#crash-reports)), by `; crash report <path>`.
	The purge and the maintenance write with the account that owns the database, the indexing and the player with their role; the player keeps its `stop` line (`stop requested`) at the stop by Ctrl-C or SIGTERM, and no longer notes a `start` line of its own ([#342](https://github.com/dascritch/machincast/issues/342)).
	A `systemctl stop` sends SIGTERM: the end is noted; a `kill -9`, the lack of memory or a power cut leave none, and the restart of the service notes the probable crash.
	Note nothing: `Machin indexer --sound N`, which `Machin player` requests before each sound; a launch with an invalid configuration, which does not know which database to reach; an unreachable database, which the journal says.
	`Machin maintenance-db --keep-open` notes its end before keeping its terminal open (`then`).
- `sounds.state`: switch to `expired` ([§ 4.5](4-ordonnancement.md#45-playable-sound)).

## 5.3 Output modules

| Module | Visibility | Content |
| --- | --- | --- |
| stdout | private | Sounds launched: an information line `on air: artist – title (event)` per play that begins, preceded like any line by its ISO 8601 time (`machincast.log`, [#253](https://github.com/dascritch/machincast/issues/253)). Starts and ends of events and sequences, as in the log: `event start: “Journal”, show, from 20:00 to 20:30` ([#153](https://github.com/dascritch/machincast/issues/153)). |
| stderr | private | Alerts and incidents of the log (`warning: kind: message`), errors of the binary. |
| CSV | private | Airplay, one file per day, named with the date of the day in the ISO 8601 format. One row per finished play: `start;end;duration;artist;title;location;event;sequence;bank;without_incident` (the `sequence` column, internal name of the sequence that played the sound, since [#99](https://github.com/dascritch/machincast/issues/99)), times `YYYY-MM-DD HH:MM:SS`, duration `HH:MM:SS`, `yes` or `no`. Header and values in English, a data format that does not depend on the language of the session ([#367](https://github.com/dascritch/machincast/issues/367)); a CSV written before keeps its French header (`debut;fin;…;sans_incident`); that of the day of the update receives under this header its new rows, as `yes` or `no`, and the next day starts a file with the new header. Separator `;`, UTF-8 with BOM, header at creation; never rewritten. |
| .pls | private | The last 100 files played, streams included by their address, from the oldest to the most recent, with artist and title; rewritten at each play. |
| HTML | public | The sound on air and the 20 previous ones, from the most recent to the oldest, with hiding applied and without the location of the file; static page without JavaScript, refreshed every 30 s, rewritten at each play. |

The .pls and HTML files are replaced at once: a reader never sees a half-written page.
An output that cannot be written is logged once (`inaccessible output`, alert) and does not stop the broadcasting; it is logged again if it becomes inaccessible again after a successful write.
Choices decided with the ticket ([comment](https://github.com/dascritch/machincast/issues/19#issuecomment-6198038989)).

A private module shows all the sounds.
A public module applies the hiding ([§ 4.8](4-ordonnancement.md#48-public-metadata-and-hiding)).

## 5.4 State socket

The binary exposes a Unix socket giving the interface: running state, current sound (start, duration, estimated end, progress), next sound (estimated start and end, duration, « sound » indicator), and the 5 upcoming sounds after it ([§ 4.10](4-ordonnancement.md#410-immediate-playlist)).

Implementation ([#20](https://github.com/dascritch/machincast/issues/20), `machincast.player.state`):

- **Path**: `player.state_socket` in the configuration; by default, with the broadcast service, `/run/machincast/lecture.sock`, in its runtime directory, when the account writes there (`machincast.service.shared_runtime`, [#381](https://github.com/dascritch/machincast/issues/381)): the socket is there as `0660`, in the `machincast` group, where the MachinCast account is, and the directory stays that of tmpfiles.d (`2770`); otherwise `$XDG_RUNTIME_DIR/machincast/lecture.sock`, or `/run/user/<uid>/machincast/lecture.sock` without this variable, whose directory is `0700` and the socket `0600`: only the account that broadcasts reads them.
	A socket already opened by another `Machin player` refuses the second broadcasting (exit code 1, « another Machin player is already broadcasting »); a socket left by a binary stopped abruptly is replaced.
	A socket impossible to create for another reason is logged (`state socket unavailable`, alert), and the broadcasting continues without it.
- **Protocol**: at connection, the binary sends the last state, then each new state, one JSON line in UTF-8 per state.
	It publishes at each change, and at least every second during a sound for the progress.
	A slow client or one that disconnects never hinders the broadcasting.
- **Requests** ([#104](https://github.com/dascritch/machincast/issues/104)): a client can send manual interruption requests ([§ 4.9](4-ordonnancement.md#49-manual-interruption)), one JSON line in UTF-8 per request: `{"command": "interrupt", "item": "sound"}`, or `"sequence"`, or `"event"`, or, to go back to the start of the sound or of the event on air, `"restart_sound"` or `"restart_event"` ([#366](https://github.com/dascritch/machincast/issues/366), without changing the version); and, after a skipped or restored session, or a card saved, deleted or restored ([#266](https://github.com/dascritch/machincast/issues/266)), `{"command": "reread_grid"}`, without another field ([#273](https://github.com/dascritch/machincast/issues/273), [§ 4.10](4-ordonnancement.md#410-immediate-playlist)); and `{"command": "advance", "event": 12}`, so that the published next event, of identifier 12, begins at once ([#257](https://github.com/dascritch/machincast/issues/257), [§ 4.9](4-ordonnancement.md#49-manual-interruption)), without another field, the identifier being an integer; `{"command": "regenerate"}`, without any other field, to draw again the next sound and the upcoming sounds even without a change of the grid ([#858](https://github.com/dascritch/machincast/issues/858)); `{"command": "cut_by_fallback", "event": 5}` and `{"command": "cut_by_feed", "feed": 2}`, to cut the air by the fallback event 5, or by the stream of feed 2 ([#323](https://github.com/dascritch/machincast/issues/323), [§ 4.9](4-ordonnancement.md#49-manual-interruption)), likewise.
	`{"command": "interrupt", "item": "restart_sequence"}` restarts the sequence on air, and `{"command": "insert", "sequence": N}` or `{"command": "insert", "bank": N}` inserts after the current sound the sequence N or a sound of the bank N ([#530](https://github.com/dascritch/machincast/issues/530)), and `{"command": "insert", "sound": N}` the sound N ([#675](https://github.com/dascritch/machincast/issues/675)), with, if needed, `"blank": "before"`, `"after"` or `"both"`, a blank of 5 seconds before what is inserted, after, or both ([#594](https://github.com/dascritch/machincast/issues/594), [§ 4.9](4-ordonnancement.md#49-manual-interruption)); another blank refuses the request.
	One thread per client reads them; the broadcasting handles them at the start of its next step, in the order of arrival.
	An unreadable or unknown request, or one of more than 4096 bytes, is ignored and reported in the journal of the binary (`request ignored on the state socket`).
	Only the account that broadcasts can open the socket: there is no other control.
- **Socket of the intranet** ([#549](https://github.com/dascritch/machincast/issues/549)): the binary opens a second socket, with the same protocol and the same states, which only the intranet server reaches: `player.intranet_socket` in the configuration; by default, next to `player.state_socket` when the configuration gives it, otherwise, with the service, `/run/machincast-webserver/intranet.sock`, in the directory that tmpfiles.d recreates for the account of the service and the `machincast-webserver` group (`2750`), the socket as `0660`; otherwise next to the default state socket, private to the account.
	Each request there names the API account that makes it, `"user": "regie"`, required: the intranet server holds it from the session, and the binary only believes it there, where nothing else connects; on the state socket, a request that names an account is ignored.
	The log says, for each on-air action requested, where it comes from, and the API account that made it (`log.origin`, `log.api_user`).
	A request of the intranet can also give an identifier, `"id": "a1"`, of 1 to 64 letters, digits, `_` or `-` ([#593](https://github.com/dascritch/machincast/issues/593)): the binary answers it, on the same connection, between two states, with a line that takes it up, `{"version": 3, "reply": "a1", "done": true}`, or `{"reply": "a1", "done": false, "reason": "no sequence on air"}`, the reason in English, which the intranet server translates (`live.ask`, which waits for the answer 5 seconds at most).
	An unreadable or unknown request that gives a valid identifier also receives its refusal; on the state socket, a request that gives an identifier is ignored.
	A refusal of a request of the intranet is logged, at the `warning` level, with its origin and its account, like a request made (`Interruptions._refuse`).
	At the stop, a last `"state": "stopped"` message goes out, then the socket is closed and erased.
- **Version**: the `version` field is 3. It changes when a field changes meaning or disappears; the addition of a field does not change it.
	Version 2 ([#291](https://github.com/dascritch/machincast/issues/291)): the `silence` state of version 1 is called `blanc`.
	Version 3 ([#359](https://github.com/dascritch/machincast/issues/359)): the keys, the state values and the requests are in English (`etat` → `state`, `diffusion`, `blanc`, `arret` → `playing`, `dead_air`, `stopped`, `commande` → `command`…).
- **Next sound**: it is reserved from the start of the current sound (decided in review of [#20](https://github.com/dascritch/machincast/issues/20)): it is the one played next, random draw included.
	The reservation falls if an event cuts the broadcasting, if its event is no longer active, or if it is no longer playable (disabled, expired): the next one is then chosen at that moment.
	A reservation with nothing playable does not trigger the dead air alert, which comes at the end of the current sound.
	During a stream that will switch off at the end of its event, the next sound is chosen for this end ([#242](https://github.com/dascritch/machincast/issues/242)): it is that of the event that will take the air back, and not the stream itself, which its show, which loops, would give again at its start.

Fields of a message:

| Field | Type | Meaning |
| --- | --- | --- |
| `version` | integer | Version of the format: 3. |
| `timestamp` | ISO 8601 date | Time of the state, on the clock of the binary. |
| `state` | text | `playing` (a sound is on the output), `dead_air` (nothing to broadcast) or `stopped` (last message, the broadcasting stops). |
| `current` | object or `null` | Sound on air; `null` during dead air and at the stop. |
| `blank` | object or `null` | The blank that an insertion requested, while it lasts: `end`, its end, ISO 8601 date; `state` stays `playing` ([#594](https://github.com/dascritch/machincast/issues/594), without changing the version). `null` otherwise. |
| `next` | object or `null` | Sound reserved for what follows; `null` if there is none. |
| `next_event` | object or `null` | The next event, the one that the `advance` request would advance ([#257](https://github.com/dascritch/machincast/issues/257), without changing the version): `id`, `name` (internal name), `priority`, `start` and `end` of its occurrence, in wall-clock time of the computer, without a time zone (`end` at `null` for an occurrence without end). `null` without a next event within seven days, and at the stop. Looked up at the start of each sound, after a request, at its start, and at least every minute. |
| `outgoing` | object or `null` | During a crossfade, the outgoing sound that is still audible, with the same fields as `current` ([#955](https://github.com/dascritch/machincast/issues/955), without changing the version); `current` then remains the incoming sound, which is already playing. `null` outside an overlap. As long as the incoming sound has not started (its fade-in shorter than the fade-out of the outgoing one, [#823](https://github.com/dascritch/machincast/issues/823)), it stays announced in `next`. |
| `upcoming` | list of objects | Sounds planned after the next one, in order, 5 at most ([§ 4.10](4-ordonnancement.md#410-immediate-playlist), [#228](https://github.com/dascritch/machincast/issues/228), without changing the version); empty without a next sound, during dead air and at the stop. Each has the fields of `next`. |

Fields common to `current`, `next` and each sound of `upcoming`:

| Field | Type | Meaning |
| --- | --- | --- |
| `sound_id` | integer | Identifier of the sound. |
| `type` | text | `file` or `stream`. |
| `artist`, `title` | text or `null` | Metadata of the database, never masked: the interface is private. |
| `event` | text | Internal name of the event that plays it (or of the fallback event). |
| `lender`, `lender_id` | text, integer or `null` | The event in whose name the sound plays, when it lends its name to the event that plays it ([#399](https://github.com/dascritch/machincast/issues/399), without changing the version): internal name and identifier; `null` otherwise. For the current sound, from the time the lending starts or stops. |
| `location` | text or `null` | Path of the file, or address of the stream (direct or of its feed), as in the `airplay`. Added in review of [PR #106](https://github.com/dascritch/machincast/pull/106), without changing the version. |
| `duration` | number or `null` | Duration in seconds; `null` for a stream, whose duration is unknown. |
| `estimated_end` | ISO 8601 date or `null` | Planned end, `null` when the duration or the start are unknown. For the current sound that an event will cut, the moment of the cut, even for a stream ([#169](https://github.com/dascritch/machincast/issues/169)). For a stream that nothing cuts, the end of its event, where it switches off, `null` without it ([#242](https://github.com/dascritch/machincast/issues/242)). |
| `event_id` | integer | Identifier of the event ([#144](https://github.com/dascritch/machincast/issues/144), without changing the version). |
| `event_priority` | text | Priority of the event, value of the database: `breaking` ([#402](https://github.com/dascritch/machincast/issues/402)), `special`, `show`, `background_programming` or `fallback` ([#228](https://github.com/dascritch/machincast/issues/228), without changing the version). |
| `event_start`, `event_end` | ISO 8601 date or `null` | Start and end of the occurrence of the event, in wall-clock time of the computer, without a time zone; `null` for a permanent background programming, and for the end of an occurrence without end. |
| `sequence`, `sequence_id` | text, integer or `null` | Sequence that plays the sound, internal name and identifier; `null` outside a sequence. |
| `bank`, `bank_id` | text, integer or `null` | Bank that provided the sound; `null` for a sound placed directly in the list. |

Fields specific to `current`: `start` (ISO 8601 date of the start of the play), `position` (seconds played), `progress` (from 0 to 1, `null` for a stream) and `public_text` ([#144](https://github.com/dascritch/machincast/issues/144)): what the public page shows of the play, hiding applied ([§ 4.8](4-ordonnancement.md#48-public-metadata-and-hiding)); `null` if the play is not yet in the airplay.
`next` and each sound of `upcoming` also have `public_text` ([#858](https://github.com/dascritch/machincast/issues/858)): what the public page will show of the sound, hiding applied, under the name of the event that will lend its own; absent in simulation, without a database.
`buffer` ([#351](https://github.com/dascritch/machincast/issues/351)): for the stream of a feed, its buffer, `{"level": 1.2, "target": 2.0}`, what it contains and its duration, in seconds; `null` otherwise.
Like `position`, it is not enough to republish the state.
`cut_by` and `cut_by_id` ([#169](https://github.com/dascritch/machincast/issues/169)): the internal name and the identifier of the event that will begin during the sound and cut it short ([§ 4.2](4-ordonnancement.md#42-transitions)), `null` if it will go to its end.
The cut is looked for at the start of the sound, until the start of its end crossfade; for a stream, until the end of its occurrence, and 12 hours at most.
The context of a sound (event, sequence, bank, public text) is read once per sound, not at each message.

Fields specific to `next` and to the sounds of `upcoming`: `blank_before`, 5.0, when an insertion requests a blank of 5 seconds before this sound, absent otherwise ([#594](https://github.com/dascritch/machincast/issues/594)); `estimated_start` (after the blank, if there is one; ISO 8601 date: at the start of the end crossfade of the previous sound if they overlap, at its end otherwise; at the moment of the cut if an event cuts the previous sound; after a stream, at the end of its event, or after its end crossfade without overlap; `null` after a sound whose end is unknown).
Their `estimated_end` is the moment of the cut if an event will cut the sound, otherwise its estimated start plus its duration.
Then `healthy` (indicator of [§ 4.6](4-ordonnancement.md#46--sound--sound): `true` or `false`, `null` for a stream, which is not tested automatically).
After an announced cut, the next sound is **anticipated** ([#169](https://github.com/dascritch/machincast/issues/169)): it is the one that the decision taken at the cut will choose, if nothing changes until then, random draw included.
The anticipation leaves no trace: nothing is logged, no occurrence is ended and the randomness does not move forward; it is the decision taken at the cut that chooses the sound and logs what is needed, like a skipped element.

Example, shown here on several lines; the binary sends each message on a single one:

```json
{"version": 3, "timestamp": "2026-10-14T20:00:30+02:00", "state": "playing",
 "current": {"sound_id": 12, "type": "file", "artist": "Les Gaufres", "title": "Café à minuit",
  "location": "/srv/musique/Les Gaufres/Café à minuit.flac", "event": "Fil de jour",
  "start": "2026-10-14T20:00:00+02:00", "duration": 214.5, "estimated_end": "2026-10-14T20:03:34.500000+02:00", "cut_by": null, "cut_by_id": null, "position": 30.0, "progress": 0.14},
 "next": {"sound_id": 31, "type": "file", "artist": null, "title": "Jingle", "location": "/srv/habillage/jingle.flac",
  "event": "Fil de jour",
  "estimated_start": "2026-10-14T20:03:30.500000+02:00", "duration": 8.0, "estimated_end": "2026-10-14T20:03:38.500000+02:00", "healthy": true},
 "upcoming": [{"sound_id": 18, "type": "file", "artist": "Les Gaufres", "title": "Le matin",
  "location": "/srv/musique/Les Gaufres/Le matin.flac", "event": "Fil de jour",
  "estimated_start": "2026-10-14T20:03:38.500000+02:00", "duration": 180.0, "estimated_end": "2026-10-14T20:06:38.500000+02:00", "healthy": true}]}
```

## 5.5 Simulation mode

On a launch option, the binary simulates the broadcasting between two dates and times:

- no write in the database, no sound output;
- the grid is read once for the whole simulation (`FrozenSchedule`): read-only, nothing changes it, and reading it again at each step cost several thousand queries per day ([#879](https://github.com/dascritch/machincast/issues/879));
- the starting state (sequential positions, random cycles, play counters, current sequence) is read from `airplay`, then held in memory during the whole simulation; the rules are those of the broadcasting, sequences included;
- a seed makes the randomness reproducible, notably for the tests;
- only .csv, .pls and .html outputs are produced, named by default with a `simulation` prefix followed by the start and end dates, a naming that can be changed by parameter;
- the .pls and the .html show what the public page would show, hiding applied; the CSV, internal, keeps the real artist and title, even hidden, and adds the `public_text` column, the text that the public would read ([#878](https://github.com/dascritch/machincast/issues/878)).

Implementation ([#21](https://github.com/dascritch/machincast/issues/21), `machincast.player.simulation`, choices noted on the [ticket](https://github.com/dascritch/machincast/issues/21#issuecomment-6199262518)):

- **Command**: `Machin_player --simulation START END [--seed N] [--name NAME] [--directory DIRECTORY] [--temporary]`.
	The dates are in ISO 8601, in the time of the computer, and the end follows the start.
	Exit code 2 otherwise, and for `--seed`, `--name`, `--directory` or `--temporary` without `--simulation`.
	`--temporary`, which the Simulation tab of the interface passes, leaves its outputs out of the list of the created files ([§ 10](10-installation.md), [#652](https://github.com/dascritch/machincast/issues/652)): run-time files, in the temporary directory of the tab.
- **No write in the database**, in the sense of the specifications (« not a single entry »): the simulation opens a single `REPEATABLE READ, READ ONLY` transaction (`read_only`), rolled back at the end.
	PostgreSQL refuses any write there, and the starting state is that of its opening.
- **State in memory**: the playing logic reads and writes the history through a `History` (`machincast.player.history`), the database in broadcasting (`IN_DATABASE`) or the memory in simulation (`SimulatedHistory`).
	In memory, the simulated plays, log and expiries are added to what the database contains: play counters, cycles of the banks, last element of each event.
- **No sound output**: `SimulatedEngine` creates no GStreamer pipeline.
	The broadcasting (`Diffusion`, the same as on air) moves from deadline to deadline: planned end of a channel, start of the end crossfade of the current sound, next start or end of an occurrence (`grid.next_change`), end of the period; during dead air, every minute.
- **Durations**: those of the database.
	A stream is not contacted and holds until the end of its event or until a cut; an audio input, not captured, likewise ([#623](https://github.com/dascritch/machincast/issues/623)).
- **Outputs**: `<name>.csv`, `<name>.pls` and `<name>.html` in the directory of `outputs.csv`, or in that of `--directory` ([#37](https://github.com/dascritch/machincast/issues/37)).
	The default name is `simulation-YYYY-MM-DDTHHMM-YYYY-MM-DDTHHMM`.
	They are three files for the whole period.
	The artist and the title are masked there as on the public page ([§ 4.8](4-ordonnancement.md#48-public-metadata-and-hiding)), and the location of each file, given in all three, allows checking what is played (decided in review of [PR #95](https://github.com/dascritch/machincast/pull/95)).
	The HTML page lists the simulated alerts and incidents, then the plays, with their location.
	The alerts and incidents also go to the error output, prefixed with `simulation:`.

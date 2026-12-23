# Rules — Playing binary

To read before touching `Machin_player`.
Full behaviour: [spec § 4](../spec/4-ordonnancement.md) and [§ 5](../spec/5-binaire-lecture.md).

## Role

Read the events and play them, nothing else.
The binary runs as a systemd service.

## Rules never to break

- The playing binary only reads the sound files ([#96](https://github.com/dascritch/machincast/issues/96)): its outputs and its state socket go through `check_writing`, the files of the simulation always have the extension `.csv`, `.pls` or `.html`, and an expired or missing sound only changes the database.
	See [developpement.md](developpement.md#sound-files).
- The start of an event cuts the current sound **short**.
- A played bank plays **a single** sound.
- The ascending order of the table follows the sequential mode going up the positions ([#535](https://github.com/dascritch/machincast/issues/535), `banks.TABLE_ASCENDING`).
- The A→Z and Z→A modes of the file name follow the sequential mode, in the order of the file name, recomputed at each choice ([#454](https://github.com/dascritch/machincast/issues/454)).
- The random mode is controlled: no repetition in a bank before having played all its sounds.
	The cycle is specific to each bank.
- A bank marked « do not repeat » never plays twice in a row, even from one event to the next: the element is skipped, and the event ends if nothing else playable remains ([#63](https://github.com/dascritch/machincast/issues/63)).
- Only the playable sounds are candidates: in the `active` state, within their broadcasting period, under their maximum of plays.
- Artist and title are masked according to the priority Event > Sequence > Bank > Sound > configuration; masked, they give way to the first public name filled in, Event > Sequence > Bank (`outputs.first_public_name`), otherwise to the public text.
	The private outputs show everything, the public outputs apply the hiding.
- Never broadcast on an implicit device: without `audio.device`, `Machin_player` refuses to broadcast (code 2), except on the dummy output, `dummy` ([#116](https://github.com/dascritch/machincast/issues/116)).
- Never unreported dead air: if nothing is playable, leave dead air and raise an alert in the log.

## Grid and active event

- `machincast.shared.grid.active_event(events, instant, finished_list)` gives the active occurrence; it is a pure function, tested with a `FixedClock` ([#12](https://github.com/dascritch/machincast/issues/12)).
	The grid is read from the database by `read_grid`, with the role of the player, skipped sessions included (`Event.skipped_list`, [#273](https://github.com/dascritch/machincast/issues/273)): a skipped session is set aside by each function of the grid that produces occurrences (`occurrence`, `_occurrences`, `next_change`); only `sessions` and `plan`, for the calendar, still give it.
- The computer works in local time, that of Paris (review of [PR #82](https://github.com/dascritch/machincast/pull/82)): no time zone to handle.
	The grid converts each time into the wall-clock time of the computer (`wall_hour`) and computes the recurrence on these wall-clock times.
	The tests set the process to the time of Paris (`TZ`), whatever the computer that runs them.
- An occurrence ended earlier (exhausted list of an event without end) is identified by its key `Occurrence.key`, the identifier of the event and the start of the occurrence.

## Choosing a sound in a bank

- `machincast.player.banks.choose_sound(connection, bank, instant, randomness)` ([#13](https://github.com/dascritch/machincast/issues/13)): no state in memory, everything is deduced from the airplay.
	Each play must therefore note in `airplay.bank_id` the bank that provided it, and nothing else: a sound placed directly in an event has no bank.
- The draw goes through the `Randomness` received, created by `machincast.randomness.create_randomness`: never `import random` outside `machincast.randomness`.
- The playability rules (§ 4.5) are in `banks.playable`; the maximum of plays is counted over the whole airplay.

## Rundown and transitions

- `machincast.player.rundown.Scheduler.decide(instant, ongoing)` ([#14](https://github.com/dascritch/machincast/issues/14)) tells the audio output to continue, cut short, play a sound or fall silent.
	It only keeps in memory the occurrences ended earlier, the advanced occurrence (`Scheduler.advanced`, [#257](https://github.com/dascritch/machincast/issues/257)) and the dead air state: the position in each list is read in the airplay.
	The active occurrence is always asked of `Scheduler._active`, never of `grid.active_event` directly: it adds the advanced occurrence to it, with the time it started (`Occurrence.started`), from which its list is counted.
- Each play must therefore note in the airplay its event (`event_id`) and its element (`event_item_id`), in addition to its bank.
- Sequences ([#99](https://github.com/dascritch/machincast/issues/99)): `rundown.next_` plays a sequence element through `in_sequence`, from its first playable element; each play notes `airplay.sequence_id` and `sequence_item_id` (`Choice.line`).
	At each decision, `Scheduler._remainder` first continues the sequence of the last play of the whole history, even with its event finished (in the name of this event), unless an event has started since this play or during the suspension of a stream.
	A sequence never contains another sequence.
	Its rows are read through `machincast.player.sequences`.
- « Do not repeat » bank ([#63](https://github.com/dascritch/machincast/issues/63)): at each decision, the scheduler reads the last play of the whole history (`History.last_play`); if its bank is marked (`banks.has_no_repeat`), `next_` skips the elements that call it again.
	Each skipped element is noted only once per play (`élément sauté`, info), even if the decision is taken again; a show or a special ended because of the skip gives the alert `événement terminé plus tôt`, not an event ended for another reason.
	`rundown.ignored_calls` gives the interface the rows of a list that will always be skipped.
- A single `blanc` alert per dead air, not one per second.
- Manual interruption ([#104](https://github.com/dascritch/machincast/issues/104)): the inputs from the interface to `Machin_player` are the interruption request, the request to read the grid again ([#273](https://github.com/dascritch/machincast/issues/273), `Broadcast.reread_grid`) and the one to regenerate the next titles ([#858](https://github.com/dascritch/machincast/issues/858), `Broadcast.regenerate`), on the state socket (`state.read_request`, `StateSocket.requests`); no other command goes through it without a ticket.
	`Broadcast.interruptions.interrupt` switches the sound off with the default crossfades of the configuration (`_switch_off`, `fade` and `rise`); the scheduler keeps in memory the abandoned sequence (`abandoned_sequence`) and the ended occurrences (`finished_list`, `return_to_background_programming`), which `anticipate` and `forecast` restore.
- Start, end and crash ([#342](https://github.com/dascritch/machincast/issues/342)): `Machin_player` notes its start and its end through `machincast.runs` (`player.__main__.RECORDING`, `machincast_player` role, except in simulation); `Broadcast.start` no longer notes a start, `Broadcast.halt` keeps the requested stop.
	For the crash report (`machincast.crash`), `run_broadcast` notes the on-air sound card and provides `wpctl status`, and `Broadcast._note_for_crash`, at each reservation of a sound, notes the previous, current and the `CRASH_UPCOMING` next sounds, in memory (`crash.note`): the report of an exception gives them; after a fatal signal, it is the last lines of the log that say what was playing ([#413](https://github.com/dascritch/machincast/issues/413)).
- Name lending ([#399](https://github.com/dascritch/machincast/issues/399)): the scheduler keeps nothing more in memory, the lending is deduced from the grid and from the ended occurrences (`Scheduler._lender`), so that a forecast or a restart finds it again.
	`Decision.lender` gives it at each decision; the broadcasting keeps it (`Broadcast.lender`), reads it again at the start of each play (`Scheduler.lender`), and announces it as soon as it changes during a sound (`Broadcast._follow_lender`): log, journal, public page (`Outputs.lend`) and state socket.
	The airplay keeps the event whose list plays (`event_id`, from which the list resumes) and the one that lends its name (`lender_event_id`); wherever the airplay shows the event, it is the one that lends its name.
- Immediate playlist ([#228](https://github.com/dascritch/machincast/issues/228)): the upcoming sounds (`Broadcast.upcoming`, `Planned` objects) are forecast in `Scheduler.forecast`, with a `PlannedHistory` that counts the planned plays as played and writes nothing.
	An upcoming sound is always decided in `forecast`: outside it, the decision would log and change the state of the scheduler.
	Randomness is not restored there: the draws are committed, and a planned sound is never withdrawn at random as long as nothing unexpected happens.
	A new state of the scheduler that must follow the planned sounds is copied into `Planned` and applied in `Scheduler.engage`.
	The scenarios run it on `SimulatedEngine`, which follows the clock of the binary.
	An unchanged grid does not remove the sounds already drawn, but the request to read it again makes them read again what is needed to play them: artist, title, played duration, playback points, crossfades, public text ([#858](https://github.com/dascritch/machincast/issues/858), `Broadcast._refresh_announced`); the request to regenerate removes them, and draws them again.
	`GRID_FINGERPRINT` only takes what sets the air ([#266](https://github.com/dascritch/machincast/issues/266)): a column that changes neither the occurrences, nor the lists, does not enter it, otherwise each saving of a card would withdraw the sounds already drawn; `Broadcast.reread_grid` only recomputes if it changed.

## Audio engine

- `machincast.player.engine.AudioEngine` ([#15](https://github.com/dascritch/machincast/issues/15)): one channel (`playbin3` pipeline, `machincast.audio.PLAYER`, [#284](https://github.com/dascritch/machincast/issues/284)) per sound, on the element of the configured output (`machincast.audio.create_output`).
	The volume follows an envelope set in advance (GstController) from the duration in the database.
	The next sound starts at `sequencing(duration, end_crossfade, following_start_crossfade)`, with the `entry_fade(…)` rise; without overlap (one of the two crossfades at 0), the outgoing channel loses its fade (`delete_output_fade`) and plays to the end.
- The engine decides nothing: the scheduler tells it what to play and when to cut.
- `machincast.player.files.check_before_playback` before each file: discrepancy logged, missing file not played.
- A channel that does not reach the PLAYING state within `GUARD_DELAY` is stuck (`Track.blocked`, [#281](https://github.com/dascritch/machincast/issues/281)): the broadcasting cuts it, ends its play as a `lecture bloquée` incident and plays the next one.
	The clock of the channels is `time.monotonic`, injected (`AudioEngine(clock=…)`): the scenarios replace it; every channel (`PlaybackTrack`) answers `blocked`, the simulated channel never.
- A single guard delay, `GUARD_DELAY` (10 s, that of the connection of an HTTP/1.1 stream, `CONNECTION_DELAY_SECONDS`), in all cases ([#278](https://github.com/dascritch/machincast/issues/278)): playing stuck at start, frozen stream (`Track.frozen`, a position that no longer moves, asked at each step), probe without sound.
	A frozen stream is a fallen stream (`Broadcast._discard_frozen_stream`), even without a GStreamer error.
	Streams are read in HTTP/1.1 (`SOUP_FORCE_HTTP1`, `machincast/__init__.py`); a new program that reads streams imports the `machincast` package before GStreamer, which any module of the project does.
- Dead air in a sound ([#122](https://github.com/dascritch/machincast/issues/122)): the level is measured in the channel, by a `level` element before `volume` (`Track.dead_air`, `Track.heard`, read at `handle_messages`); every channel (`PlaybackTrack`) answers it, the simulated channel never in dead air.
	The broadcasting only looks at the current sound (`Broadcast._handle_dead_air`).
	With `DeadAirSettings.fallback`, a stream in dead air keeps its channel as a probe (`Probe.dead_air`), which only resumes with sound.
	The engine receives the duration and the threshold (`AudioEngine(dead_air=…)`), the broadcasting the switch to fallback (`Broadcast(dead_air=…)`), both from `configuration.dead_air`.
	A dead air is neither a silence ([#291](https://github.com/dascritch/machincast/issues/291)) nor the `blanc` alert.
- Last-moment analysis ([#181](https://github.com/dascritch/machincast/issues/181)): `Broadcast._analyse`, at each reservation, launches the full audit of the next sound through `machincast.player.analysis.Analyser`, if `SoundRepository.needs_audit` asks for it: no full audit since the last modification of the file ([#401](https://github.com/dascritch/machincast/issues/401), `machincast.fingerprint.audited_since_modification`, shared with the indexer, whose `already_audited` adds the silence threshold to it).
	Never any waiting: `subprocess.Popen` in its own session, collected later so as not to leave a zombie.
	The playing binary writes nothing of the check: it is the indexer, with its role, that updates the database.
	Without `Analyser` (simulation, default scenarios), nothing is launched; the scenarios imitate Machin indexer with a script.
- The tests use the dummy output: in real time (`sync`) when time matters, as fast as possible otherwise.
- Dummy on-air output ([#400](https://github.com/dascritch/machincast/issues/400)): on the « dummy output » entry of a PipeWire or PulseAudio output, `run_broadcast` plays the air on the virtual card of `machincast.player.virtual_card.on_air`, which returns the audio configuration to play on, for the time of the broadcasting.
	The card lives as long as its `pw-cli` runs (`object.linger=false`); `pw-cli` receives SIGTERM at the death of Machin player (`PR_SET_PDEATHSIG`), even killed.
	No scenario reaches the PipeWire of the computer: those of the virtual card launch their own, and play in separate processes (`tests/pipewire_player.py factice`, `tests/pipewire_levels.py`).

## Broadcasting loop

- `machincast.player.broadcast.Broadcast` ([#88](https://github.com/dascritch/machincast/issues/88)) assembles the scheduler, the engine, the check of the files and the recording.
	It moves forward by `step()`, at the time of the `Clock` received: the tests run it step by step with a `FixedClock`, on the dummy output, as fast as possible or in real time.
- Broadcasting receives its dependencies through ports: `ScheduleRepository`, `SoundRepository`, `AirplayRepository`, `AudioPort` and `AirplayPublisherPort`.
	In production, `postgres_repositories(connection)` provides the default adapters.
	In-memory integration tests (`tests/integration_ci/`) inject fakes (`InMemoryRepository` and `InMemoryPublisherStub` from `tests/doubles/`, `InMemoryAudioStub` from `src/machincast/player/audio.py`) and run without a database nor GStreamer ([#772](https://github.com/dascritch/machincast/issues/772)).
- The moment to chain comes from the position of the channel (`duration - end_crossfade`); the times of the airplay and of the log come from the clock.
- Silence detection ([#146](https://github.com/dascritch/machincast/issues/146), [#234](https://github.com/dascritch/machincast/issues/234)): `read_parameters` alone decides the played part and its fades (`machincast.shared.fades.put`, with the positions of the fades of the preferences), and gives the engine its duration, its start in the file (`Parameters.offset`) and the volumes at the edges of a fade that goes beyond the file (`departure_volume`, `arrival_volume`); the rest of the broadcasting only sees this duration.
	A channel whose playing does not start at the beginning of the file, or does not end at its end (`offset` not `None`), prerolls its file then bounds it with a seek, and counts its position, its envelope and its fades from the start of its playing; a channel without offset plays the whole file, without seeking.
	The rules of the placement are written only once, in `fades`: the interface uses it too.
	The file is never modified.
- A missing file is set aside by `Scheduler.exclude` during `NOT_FOUND_FILE_RETRY`; `rundown.next_` and `choose_sound` receive these set-aside sounds and treat them as not playable.
- Signals only set a `threading.Event` (`install_stop`): the stop happens between two steps, never in the middle of a write.

## Streams

- Spec [§ 4.7](../spec/4-ordonnancement.md#47-streams), [#16](https://github.com/dascritch/machincast/issues/16).
	A stream has no end: a stream channel finished or in error before being switched off (`Playback.off`) is a fallen stream, never a normal end.
- `Scheduler.suspend` replaces the occurrence of the fallen stream by its fallback event, or by the event below; any other active occurrence lifts the suspension.
	`Decision.switch_off` asks to switch a stream off at the end of its event.
- Reconnection goes through a silent channel (`AudioEngine.play(..., silent=True)`), retried every `Broadcast.reconnection_delay`; the HTTP source retries nothing by itself (`retries` at 0).
	The stream is back as soon as the position of the channel moves forward.
- The fallback events are never in the grid: `read_grid` sets them aside, `read_event` reads them.
- The scenarios of the streams use a local HTTP server ([`tests/stream.py`](../../../tests/stream.py)), which sends the stream at the pace of real time; no access to the network.

## Expiry

- `machincast.player.expiry.expire(connection, instant, sound=None)` ([#18](https://github.com/dascritch/machincast/issues/18)): a single `UPDATE … RETURNING` query sets to `expired` the `active` sounds that have reached their end, then logs each.
	`RETURNING` is allowed on `sounds`, which the player can read, never on `log`.
- The broadcasting checks the sound of each play that begins, and all the sounds at start then every `EXPIRY_CHECK`.

## Outputs

- `machincast.player.outputs.Outputs` ([#19](https://github.com/dascritch/machincast/issues/19)): the broadcasting calls it at each play that begins (`started_play`) and that ends (`finished_play`).
	The HTML page and the playlist are recomputed from the airplay, and so survive a restart; the CSV of the day receives one row per finished play.
- Hiding only applies to the public output: `hides(hidings, default)` takes the first level filled in, event, sequence, bank, sound, otherwise the configuration.
- An output must never stop the broadcasting: any `OSError` when writing becomes a `sortie inaccessible` alert, once per path.
- The tests write their outputs into their temporary directory, never to the paths of the test configuration.
- `saving.record` copies the alerts and incidents into the journal of the binary (error output).

## Allowed writes

Connection through `machincast.database.open_connection(…, Role.PLAYBACK)`.
These writes are guaranteed by the PostgreSQL privileges ([spec § 3.2](../spec/3-base-de-donnees.md#32-roles-and-privileges)).
The airplay and the log are only written through `machincast.player.saving` (`begin_play`, `finish_play`, `close_unfinished`, `record`), which calls `machincast.player.queries`: a scenario of `saving.feature` refuses any other `INSERT INTO log` in the playing binary ([#17](https://github.com/dascritch/machincast/issues/17)), and any other call of `queries.insert_log` ([#583](https://github.com/dascritch/machincast/issues/583)).

- `airplay`: one row per play, inserted at its start; only its end (`ended_at`, `played_duration`, `without_incident`) is modified afterwards, and once ([#674](https://github.com/dascritch/machincast/issues/674)).
- `log`: all the operations, normal ones and incidents.
	The role cannot read this table: no `RETURNING` on an insert into `log`.
- `sounds.state`: set to `expired` at the maximum of plays or at the end of the broadcasting period, always logged; never another state ([#66](https://github.com/dascritch/machincast/issues/66)).

## Simulation mode

No write in the database, no sound output, state held in memory, reproducible seed, .csv, .pls and .html outputs named apart ([#21](https://github.com/dascritch/machincast/issues/21), [spec § 5.5](../spec/5-binaire-lecture.md#55-simulation-mode)).

- The simulation replays the real `Broadcast`: every playing rule therefore holds for both.
	A new access to the airplay or to the log goes through the history, `History` (`machincast.player.history`), never through a direct query in another module: otherwise the simulation would not see its own plays.
- The whole simulation holds in `read_only`: a `READ ONLY` transaction that PostgreSQL itself protects.
	A scenario checks that a write is refused there.
- `Broadcast` expects an `Engine` and `PlaybackTrack`s (`machincast.player.engine`): `AudioEngine` on air, `SimulatedEngine` in simulation.

## Exposed interfaces

- Unix state socket for the graphical interface ([#20](https://github.com/dascritch/machincast/issues/20), `machincast.player.state.StateSocket`): format described in [spec § 5.4](../spec/5-binaire-lecture.md#54-state-socket).
	Every field added to the message is added there: a scenario of `state.feature` checks that each field appears there.
	Changing the meaning of a field or removing one increases `VERSION`.
- The socket must never block the broadcasting: one thread per client, and `publish` only drops off the last message.
- The next sound is reserved at the start of each play (`Scheduler.reserve`, without dead air alert), and validated again before being played (`Scheduler.validate`).
- GStreamer audio output chosen in the configuration (ALSA, PulseAudio, PipeWire).

- **Split of `Broadcast`** ([#440](https://github.com/dascritch/machincast/issues/440)): `player/broadcast.py` keeps the state machine; the types (`Parameters`, `Playback`, `Planned`…, `crossfade`) are in `broadcast_types.py`, the announced texts in `broadcast_text.py`, the computation of the plan and of the horizons in `broadcast_plan.py`, and the interruptions (advance, interrupt, cut by fallback or by feed) in `interruptions.py` (`Broadcast.interruptions`).
	A new behaviour goes into the module of its responsibility.
- An insertion by hand ([#530](https://github.com/dascritch/machincast/issues/530)) does not cut the current sound: `Scheduler.insertion` names the play after which it plays, and its plays have no event element (`rundown.INSERTED`, empty `event_item_id`).
	The rest of the list is read through `History.last_item`, which ignores these plays; an inserted sequence continues through `Scheduler._inserted`, from its last sequence element.

# Rules — Indexing binary

To read before touching `Machin_indexer`.
Full behaviour: [spec § 6](../spec/6-binaire-indexation.md).

- Two modes ([#69](https://github.com/dascritch/machincast/issues/69)): quick indexing by default, which only decodes the `preview` sounds and those whose file has changed (modification date or size different from those recorded, [#10](https://github.com/dascritch/machincast/issues/10)), and only checks the presence of the other files; full audit (`--full-audit`), which decodes everything except the sounds already audited at the same silence threshold and unchanged since (`already_audited`, `audited_at`, `audit_threshold`, [#206](https://github.com/dascritch/machincast/issues/206)); `--force`, with `--full-audit` only, decodes everything.
	The rule holds for any full audit: general, requested (`audit_requested`, whose mark is dropped anyway) or of a single sound; a vanished file is always spotted.
	`audited_at` and `audit_threshold` are only set by a full audit of a file found, never by the quick indexing.
	A new file is always recorded in the `preview` state, without being decoded.
- `Machin indexer` launched as a command goes to the background (`machincast.priority.to_background`, [#514](https://github.com/dascritch/machincast/issues/514)): niceness at least 10, input-output in the `idle` class, before any thread.
	Called from Python with its arguments, as in the scenarios, it does not touch the priority of its process.
- A tag text is read as UTF-8 if it is valid, otherwise as ISO-8859-15 ([#826](https://github.com/dascritch/machincast/issues/826)): `machincast.indexer.tags.prefer_fallback_charset` sets `GST_TAG_ENCODING` before the decoding, without overwriting that of the operator.
	Vorbis comments are never guessed; the scenarios of `tests/features/tags.feature` write these tags byte by byte (`tests/tag_files.py`).
- Check each file by **full decoding** (GStreamer), not only by its extension or its header: `machincast.indexer.decoding.check_file`.
	Do not trust the absence of a GStreamer error: also examine the breaks in continuity and the announced duration ([spec § 6.1](../spec/6-binaire-indexation.md#61-check-of-the-existing-sounds-except-streams)).
- The type of a file is read by libmagic (`machincast.indexer.file_type`), never by its extension alone ([#121](https://github.com/dascritch/machincast/issues/121)): a non-sound type gives `unsupported` without decoding; an undetermined type lets the decoding decide, so that a real sound badly recognised is never set aside.
- A missing GStreamer decoder is never the fault of the file: raise `UnavailableDecoder` and stop, without changing the state of any sound.
- Each decoding releases its pipeline (`_Decoding.release`): NULL state, then disconnection of its signal handlers.
	A handler that holds the Python object owning the pipeline forms a cycle that the garbage collector does not see, and each lost pipeline keeps the descriptors of its bus.
	Past the limit of the system, GStreamer can no longer wait for its messages (`GStreamer-CRITICAL … bus->priv->poll != NULL`) and sound files are declared unreadable ([#149](https://github.com/dascritch/machincast/issues/149)).
	A scenario checks that no descriptor stays open after a series of decodings.
- The indexing only records the extensions of `protection.INDEXED_EXTENSIONS`.
	AIFF is not supported ([#284](https://github.com/dascritch/machincast/issues/284)): it is ignored, like an unknown extension, but stays in `protection.SOUND_EXTENSIONS`, those of the files that MachinCast never writes ([#96](https://github.com/dascritch/machincast/issues/96)).
	The test suite decodes no AIFF.
- A decoding stuck before any sound is retried (up to six attempts of 2.5 seconds), for a network disk asleep and for an AIFF already in the database: `decodebin` hangs at the start of an AIFF, once in five to ten with GStreamer 1.24 ([#280](https://github.com/dascritch/machincast/issues/280)), still 44 times out of 1,000 with GStreamer 1.28.2 ([#284](https://github.com/dascritch/machincast/issues/284)), and a sound file must never be declared erroneous for this reason.
	Neither `queue` in front of `decodebin` (files hang while decoding), nor `decodebin3` (a file that can no longer be read never returns) replace it, in 1.28 as in 1.24.
	These frequencies are measured with `python -m tests.gstreamer_measures`, to redo at each update of GStreamer.
- A defective file is reported by its path, never by the identifier of the sound, as an anomaly (`logging`, `warning` level).
- Each indexed sound has its line, designated by its path, as information (`logging`, `info` level, hence on STDOUT): new sound or attachment during the scan, status and state after the decoding of a sound file ([#120](https://github.com/dascritch/machincast/issues/120)).
	The indexing log of the interface takes these lines as they are.
- The indexer only reads the sound files ([#96](https://github.com/dascritch/machincast/issues/96)): a missing, damaged or moved file changes the state of its sound, never the file.
	See [developpement.md](developpement.md#sound-files).
- States ([#66](https://github.com/dascritch/machincast/issues/66), [#121](https://github.com/dascritch/machincast/issues/121)): unreadable or damaged file → `corrupt`; non-sound type → `unsupported`; missing file → `missing`; sound file of a `preview`, `corrupt` or `unsupported` sound → `active`.
	Only a `preview`, `active`, `corrupt` or `unsupported` sound changes state: `disabled`, `expired` and `missing` are kept, the defective file is reported on STDERR anyway.
- Requested audit ([#114](https://github.com/dascritch/machincast/issues/114)): a sound marked `audit_requested` is audited in full, silences included, even in quick indexing (`check_sounds`); the mark is dropped in the same write as `checked_at`, only if the file was found.
- Each file checked in full (type, then decoding) receives the date of its check, `sounds.checked_at` ([#125](https://github.com/dascritch/machincast/issues/125)); a missing file keeps its own.
- File whose modification date or size has changed: check again, update duration and tags, in quick indexing as in full audit ([#10](https://github.com/dascritch/machincast/issues/10)).
	A sound without a recorded date is never said to be modified.
- **Never modify a field listed in `sounds.edited_fields`**: manual editing prevails.
	A key of the music metadata appears there in the form `music_metadata.<key>`.
- Silences ([#146](https://github.com/dascritch/machincast/issues/146)): measured during the decoding of the **full audit** only, never in quick indexing, at the threshold received by `check_sounds(…, silence_threshold=…)` (`silences.threshold` of the configuration, `machincast.configuration.SILENCE_THRESHOLD` without it).
	`check_file(…, silence_threshold=…)` then adds a `level` element to the pipeline, and its messages are read in the same wait as the others: no second read of the file.
	A sound file records `detected_start` and `detected_end` (`NULL` without sound above the threshold), except those listed in `edited_fields`; a defective file keeps its own.
	Every path that launches a full audit (terminal, `--sound`, log window) passes the threshold of its configuration.
- Tags ([#8](https://github.com/dascritch/machincast/issues/8)): read during the decoding of the check (`machincast.indexer.tags`), never by a second read of the file.
	The indexer only maintains the keys `machincast.indexer.tags.KEYS` of `music_metadata`; the other keys are never touched.
- Each text tag is conformed (`machincast.conformation.conform`, [#108](https://github.com/dascritch/machincast/issues/108)) before being kept: a tag empty once conformed gives way to the next one.
- The year never comes from a timestamp with a time: it is a creation date, not a release date.
- The indexer only restores the sounds it itself declared `corrupt`.
- Connection through `machincast.database.open_connection(…, Role.INDEXING)`; one transaction per sound, so that an interruption keeps the work done.
- Recursive scan of all the directories of each bank (`bank_directories` table), in `machincast.indexer.directories`, before the check: `machincast.indexer.indexer.index` chains the two.
	Formats: `directories.EXTENSIONS`, case ignored; hidden files and directories ignored; links to subdirectories not followed ([#9](https://github.com/dascritch/machincast/issues/9)).
- A new sound is recorded in the `preview` state, then attached to its bank at the end of the list.
	A location is never recorded twice; a known sound found in the directory of a bank is attached to it if it is not.
- Volume ([#390](https://github.com/dascritch/machincast/issues/390), [base-de-donnees.md](base-de-donnees.md#principles)): the scan reads once, per bank, the locations of its sounds (`_attached_files`); an already attached file asks nothing of the database, only the new files and the missing attachments go through `_save`.
	The check reads the sounds in batches of `check.BATCH` (500), by increasing identifier; the removals outside the durations are done in one query.
	The batch only says what decides the examination: the verdict is written on the row read again `FOR UPDATE` in its transaction (`check._write_check`), after the examination, which can take time; a title typed or a state changed by the interface meanwhile stays, and a deleted or moved sound is not rewritten ([#561](https://github.com/dascritch/machincast/issues/561)).
	A quick indexing of 50,000 unchanged sounds scans their directories in about one second on a development computer (27 seconds before), and the memory no longer depends on their number.
- An ordered scan (sorting of the names): positions and summary are reproducible.
- Streams are never checked by the indexer.
- Durations of a bank ([#195](https://github.com/dascritch/machincast/issues/195)): the scan does not attach a sound of known duration outside the durations of the bank (`directories.OUTSIDE_DURATIONS`, bounds included in the durations).
	A sound of unknown duration, found in the directory of a bank that has durations, waits in the `Scan` returned by `index_directories`: `index` calls `attach_in_waiting` after the check, even after a stop, which attaches it if it is within the durations or if its duration remains unknown, without a line nor a count otherwise, and announces alone (« nouveau sonore ») a new sound that no bank has kept ([#210](https://github.com/dascritch/machincast/issues/210)); after the check, `index` calls `remove_outside_durations`, unless the stop is requested, and `index_sound` (`--sound N`) for this single sound.
	The removal only deletes the row of `bank_sounds` (`DELETE` privilege of the schema, `0001.initial-schema`), never the sound, and has its line as information, designated by the path.
	The check of the files added from the interface does not call `remove_outside_durations`.
- `check_sounds` is limited to the sounds given by `identifiers`: the interface uses it to check at once the files it adds, with the role of the indexing, in a separate thread ([#30](https://github.com/dascritch/machincast/issues/30)).
	Without them, it checks all the sounds.
- `Machin_indexer --sound N` ([#181](https://github.com/dascritch/machincast/issues/181)) only checks this sound (`check_sounds(…, identifiers=[N])`), without scan, without any lock, even during a quick indexing or a full audit ([#401](https://github.com/dascritch/machincast/issues/401)), and without audit document, like the check of the interface: Machin player uses it for the next sound.
	An unknown sound or a stream is refused.
- A single quick indexing and a single full audit at a time on a database ([#401](https://github.com/dascritch/machincast/issues/401)): `indexer.index` takes the advisory lock of its mode, `indexer.LOCKS[full_audit]` (`QUICK_LOCK` or `FULL_LOCK`, `pg_try_advisory_lock`), and raises `OngoingIndexing` if it is taken; it gives it back at the end, even in case of error ([#120](https://github.com/dascritch/machincast/issues/120)).
	The two modes therefore run together: each recording and each attachment of the scan takes, in its transaction, `directories.DIRECTORIES_LOCK` (`pg_advisory_xact_lock`), so that two scans neither record the same file twice nor attach two sounds at the same position.
	Every new write of the scan into `sounds` or `bank_sounds` takes it too.
- Each sound is checked separately (`check._check_sound`, [#401](https://github.com/dascritch/machincast/issues/401)): an unexpected exception is an incident (`logging`, `error` level, designated by the path, verdict `incident` in the audit document, `Report.incidents`), which leaves the sound intact; only `UnavailableDecoder` and `psycopg.OperationalError` go up.
	The examination of the file (`check._examine`: type, then decoding) goes through `check.watched`, in a separate thread awaited at most `check.AUDIT_LIMIT` (10 minutes); beyond, `Expired`, and the incident.
	Never the `signal` module, which does not interrupt a call blocked outside the Python interpreter (GStreamer, libmagic, file system).
	The examination writes nothing in the database: only the writes, in the calling thread, touch the sounds, and an abandoned thread can change nothing there.
	A requested stop (`stop`, a `threading.Event`) is read between two files, never in the middle of a file.
- `Machin_indexer --window` shows its log in a window (machincast.interface.indexing_log), and only imports PySide6 with this option: without it, the indexing requires no graphical display.
	The interface launches it from its « Maintenance » menu ([#38](https://github.com/dascritch/machincast/issues/38)), in a separate process; the window runs `indexer.index` in a thread, and shows its lines by collecting them in the `machincast.indexer` log: a line is always logged there (`info` or `warning`), never through `print`, and starts with the path of the file.
- Outputs: STDOUT, STDERR, and the CSV and HTML audit document of each run, written by `machincast.indexer.audit.produce` into `audit.DIRECTORY` (`/tmp`) at the time of `audit.CLOCK`, which the scenarios both replace (`audit_directory` fixture, [#11](https://github.com/dascritch/machincast/issues/11)).
	The document only lists the anomalies of the files (`Report.anomalies`), designated by their path.
	**In `log`, the indexer only writes its starts, its ends and its probable crashes** ([#341](https://github.com/dascritch/machincast/issues/341)): never an anomaly of a file.

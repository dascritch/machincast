# 6. Indexing binary

`Machin_indexer` is triggered from the interface, through its menu ([§ 8.11](8-interface-graphique/8.11-menu.md), [#38](https://github.com/dascritch/machincast/issues/38)), in a separate process with the window of its log (`--window`, [#120](https://github.com/dascritch/machincast/issues/120)), or from a terminal.
A single quick indexing and a single full audit at a time on a database ([#401](https://github.com/dascritch/machincast/issues/401)): each holds the PostgreSQL advisory lock of its mode (`pg_try_advisory_lock`, `indexer.LOCKS`) during its whole run, and a second one of the same mode stops at once, without touching anything (exit code 3, `indexer.ONGOING_CODE`, [#455](https://github.com/dascritch/machincast/issues/455), `indexing refused: another quick indexing is running on this database`, or `another full audit`).
A quick indexing and a full audit therefore run together, and the audit of a named sound (`--sound`, the check of the interface) takes no lock.
Two scans that find the same new file only record it once: each recording and each attachment of the scan holds, for the time of its transaction, a third lock (`pg_advisory_xact_lock`, `directories.DIRECTORIES_LOCK`), which the other scan waits for.
An indexing can be stopped between two files; the work done is kept.
A cron or a systemd timer may be added later according to feedback from the field.

## 6.0 Indexing modes

Two modes ([#69](https://github.com/dascritch/machincast/issues/69)).

- **Quick indexing**, by default: a new file is recorded in the `preview` state, without being decoded ([§ 6.2](#62-indexing-of-the-directories-of-banks)).
	Only the sounds in preview, and those whose file has changed since its last check (modification date or size, [#10](https://github.com/dascritch/machincast/issues/10)), are then decoded and their tags read.
	For the others, only the presence of the file is checked: a vanished file still sets its sound to `missing`.
	A `missing` sound whose file has come back is decoded, even if its date and its size have not changed.
	A file never checked, without a recorded date nor size, is not compared.
- **Full audit**, `--full-audit` option: the file sounds are decoded, as described below; it alone measures the silences ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](#61-check-of-the-existing-sounds-except-streams)).
	It skips a sound already audited at the same silence threshold (`audited_at`, `audit_threshold`) whose file has not changed since: modification date at most equal to that of the audit, date and size equal to those recorded ([#206](https://github.com/dascritch/machincast/issues/206), `check.already_audited`).
	It therefore only decodes the sounds never audited, those whose file has changed, and all of them after a change of `silences.threshold`.
	An information line counts the skipped sounds (« 120 sounds already audited at the threshold of -40 dB, with unchanged files: not decoded; --force decodes all the sounds »); the summary does not count them among the checked ones.
	A vanished file is always spotted.
	The rule holds for any full audit: general, requested or of a single sound.
	**`--force`**, with `--full-audit` only (otherwise code 2), decodes all the sounds, as before: it is what spots a damaged file without its date nor its size having changed.
- **Requested audit** ([#114](https://github.com/dascritch/machincast/issues/114)): a sound marked from the interface (`audit_requested`) is audited in full by the next indexing, even quick: decoded, its silences measured at the threshold of the configuration.
	Its mark is erased when its file is found and checked; the full audit and `--sound` erase it too.
	A sound already audited at the same threshold, with an unchanged file, is not decoded again: its mark is erased anyway ([#206](https://github.com/dascritch/machincast/issues/206)).
- **A single sound**, `--sound N` option ([#181](https://github.com/dascritch/machincast/issues/181)): only the sound N is checked, quickly or as a full audit, without scanning the directories, without any lock, even during a quick indexing or a full audit ([#401](https://github.com/dascritch/machincast/issues/401)), and without an audit document; its anomalies go to the error output.
	An unknown sound or a stream is refused (code 1), `--window` too (code 2).
	This is how `Machin_player` has the next sound analysed ([§ 5.1](5-binaire-lecture.md#51-audio-playing)).

## 6.1 Check of the existing sounds (except streams)

- Type of the file, before any decoding ([#121](https://github.com/dascritch/machincast/issues/121), `machincast.indexer.file_type`): libmagic reads its first bytes, and the type is recorded in `mime_type`.
	An `audio/…` type, or a sound container (`video/mp4`, `application/ogg`), is decoded.
	An undetermined type (`application/octet-stream`, `inode/x-empty`) too: the decoding decides.
	Any other type gives the **unsupported** verdict, without decoding: a `preview`, `active`, `corrupt` or `unsupported` sound set to `unsupported`, the other states kept.
	An unsupported file that becomes sound goes back to `active`, counted among the restored.
- Full decoding of the file (GStreamer), to make sure it is not damaged ([#7](https://github.com/dascritch/machincast/issues/7)).
	The file is decoded without being played, much faster than real time (about ten minutes of sound in less than a second).
- GStreamer is tolerant: most truncated or corrupted files decode without error, into a shorter or noisy sound.
	The verdict therefore rests on three signs:
	- **missing**: no file at its location;
	- **unreadable**: GStreamer error (file that is not sound, empty, broken container), no sound decoded, or decoding that no longer progresses for 30 seconds (disk or network share stuck).
		A decoding that produces no sound in 2.5 seconds is started again from the beginning, up to six attempts: `decodebin` hangs at the start of an AIFF, once in five to ten with GStreamer 1.24 ([#280](https://github.com/dascritch/machincast/issues/280)), about once in twenty-five with GStreamer 1.28 ([#284](https://github.com/dascritch/machincast/issues/284)), and a network disk asleep thus has 15 seconds to answer;
	- **damaged**: break of continuity in the decoded sound, a sign that the decoder skipped data (seen in MP3, Ogg, M4A and raw AAC);
	- **damaged**: decoded duration shorter than the duration announced by the header, beyond 75 ms or 0.1 % (truncated file or lost frames, seen in FLAC and M4A).
- Limits specific to the formats: altered bytes in a WAV go unnoticed (neither checksum nor frames); a WAV, an Ogg, an MP3 without a duration header or a raw AAC (`.aac`, without announced duration) that is truncated decodes like a shorter and sound file.
- Sound file: the decoded duration, the modification date and the size of the file are recorded; a `preview` or `corrupt` sound becomes `active`.
- The verdict is written on the row of the sound as it is at the end of the examination, not as it was read before ([#561](https://github.com/dascritch/machincast/issues/561)): a title typed or a sound disabled in the interface during the examination stays so, and a sound deleted or moved in the meantime is not rewritten.
- Silences, in full audit only ([#146](https://github.com/dascritch/machincast/issues/146), `machincast.indexer.decoding`): a GStreamer `level` element, between `audioconvert` and `fakesink`, collects the peak level of each 10 ms slice, per channel.
	The detected start goes from the start of the decoded sound to the first slice whose loudest channel reaches the threshold (`silences.threshold`, -40 dB by default); the detected end, from the end of the last slice that reaches it to the end of the decoded sound.
	A sound file records its silences in `detected_start` and `detected_end`, `NULL` both if it never reaches the threshold, except those listed in `edited_fields`.
	The silences of a defective file, or of a file decoded by the quick indexing, do not change.
	A new threshold therefore holds for the following full audits, including the last-moment analysis ([§ 5.1](5-binaire-lecture.md#51-audio-playing)).
- Level, in full audit only ([#642](https://github.com/dascritch/machincast/issues/642), `machincast.indexer.loudness`): the decoded sound goes, at 48 kHz in floats (`audioresample`, `capsfilter`), through `level`, then through the K-weighting of ITU-R BS.1770 (two `audioiirfilter`, with the coefficients of the recommendation).
	The absolute peak is the largest sample before the weighting, in dBFS, the reference of saturation; the EBU R128 integrated loudness, in LUFS, is computed with numpy, on blocks of 400 ms that overlap by 75 %, under the absolute gate of −70 LUFS then under the relative gate, 10 LU below the loudness of the blocks kept; the channels count 1, beyond the third 1.41, the LFE of a 5.1 nothing.
	A 1 kHz sine wave at −23 dBFS on both channels of a stereo, or at −20 dBFS in mono, makes −23 LUFS (EBU Tech 3341).
	An audited sound file stores them in `properties` → `loudness`, to the tenth, without touching the other keys; `integrated` is `null` for a sound shorter than a block or that never reaches the absolute gate, `peak` for a digital silence.
	The peak of each of the ten seconds that follow the start silence, and that precede the end one, goes with them, `start_peaks` and `end_peaks`, with `start_from` and `end_from` ([#823](https://github.com/dascritch/machincast/issues/823)): a sound whose measurement dates from before them counts as never audited, and the next full audit measures them.
	A defective file, or one decoded by the quick indexing, keeps its measurement.
	A sound file audited without measurement, by a version from before it, counts as never audited: the next full audit decodes and measures it, its file unchanged ([#646](https://github.com/dascritch/machincast/issues/646)).
- Unreadable or damaged file: reported on STDERR, `preview` or `active` sound set to `corrupt`.
- Missing file (deleted or moved): reported on STDERR, `preview`, `active` or `corrupt` sound set to `missing`.
	A moved file will be reindexed as a new sound; a file that comes back sound makes its `missing` sound active, damaged, `corrupt`.
- A `disabled` or `expired` sound keeps its state; its defective file is reported anyway ([§ 3.1](3-base-de-donnees.md#sounds), [#66](https://github.com/dascritch/machincast/issues/66)).
- Each decoding releases everything it opened: an indexing of thousands of files keeps no file descriptor open ([#149](https://github.com/dascritch/machincast/issues/149)).
- GStreamer decoder missing for a format: the check stops and says the packages to install, without changing the state of the sound, since the file has nothing to do with it.
- Modification date or size changed: new full check, update of the duration and of the tags, **without touching the fields edited by hand**.

## 6.2 Indexing of the directories of banks

- Recursive scan of each of the directories of each bank ([#9](https://github.com/dascritch/machincast/issues/9)), before the check of the sounds, in the same run: a new file, recorded in the `preview` state, is decoded right after, in quick indexing as in full audit.
- Formats: mp3, AAC in an MP4 container (`.m4a`) or raw in ADTS frames (`.aac`), ogg, flac, wav, recognised by the extension `.mp3`, `.m4a`, `.aac`, `.ogg`, `.flac` or `.wav`, whatever its case.
	AIFF (`.aiff`, `.aif`) is not supported ([#284](https://github.com/dascritch/machincast/issues/284)): GStreamer sometimes hangs at its start, without error nor sound, with 1.24 as with 1.28 (`decodebin`, 44 out of 1,000; `playbin`, 36 out of 300 in real time; [measurements](../developpement/poste.md#measuring-the-hangs-of-gstreamer)).
	The indexing ignores it, like an unknown extension (`protection.INDEXED_EXTENSIONS`); an AIFF already in the database stays there, plays and is checked, without guarantee.
	It remains a protected sound file (`protection.SOUND_EXTENSIONS`, [#96](https://github.com/dascritch/machincast/issues/96)).
	The `.mp4` extension, often a video, is not taken.
	The other files are ignored, as are the hidden files and directories (name starting with a dot, like the `._*` of macOS).
- Subdirectories scanned in the order of their name; the symbolic links to directories are not followed (loops), except the directory of the bank itself.
	A relative, missing or unreadable directory is reported on STDERR with the name of the bank; the others are indexed.
- Each file not yet indexed is added to `sounds` (`preview`, `indexed_at` filled in), then attached to the bank at the end of the list; the files of the same run in the order of their path.
	Its duration and its tags are recorded by the check that follows.
- The location is unique: a file found by several banks gives a single sound, attached to each.
	A sound found in the directory of a bank of which it is not a member, for example removed by hand, is attached to it at the end of the list; the interface announces it at the moment of the removal.
- Durations of a bank ([#195](https://github.com/dascritch/machincast/issues/195), `machincast.indexer.directories`): an already known sound, of known duration, that goes out of the minimum or maximum durations of a bank (bounds included in the durations), is not attached to it.
	A sound of still unknown duration, a new file for example, found in the directory of a bank that has durations, is only attached to it after the check, even stopped, if it is within its durations or if its duration remains unknown (`attach_in_waiting`, [#210](https://github.com/dascritch/machincast/issues/210)): otherwise, it never goes in, without a line in the log nor an attachment or removal in the summary.
	After the check, each indexing, quick or full audit, removes from each bank the sounds whose duration in the database is known and goes out of its durations, whether they come from its directories or were added by hand (`remove_outside_durations`).
	`--sound N` does it for this single sound; a stopped indexing and the check of the files added from the interface remove nothing.
	The compared duration is the full duration in the database, even typed by hand; a sound of unknown duration, a stream for example, is never removed.
	Only the row of `bank_sounds` disappears: the sound stays in the database, in its other banks, sequences and events, and its file is never touched.
	A removal frees its position, without renumbering the others.
- One transaction per file: an interruption keeps the work done.

### Tags ([#8](https://github.com/dascritch/machincast/issues/8))

- The tags are read by GStreamer during the full decoding of the check, without another read of the file: ID3 (MP3), Vorbis comments (Ogg, FLAC), MP4 atoms (M4A), INFO chunk (WAV: artist, title, album, genre, year only).
- Mapping: artist ← artist; title ← title; `year` ← release date; `album`, `album_artist`, `genre`, `composer` ← tags of the same name; `label` ← organisation (Vorbis `ORGANIZATION`) or publisher (ID3 `TPUB`); `track` ← track number.
- The year comes from a date, or from a timestamp **without a time**: a timestamp with a time is a creation date, like the one that an M4A without a release date announces for its container, and never becomes the year of the track.
- Character set ([#826](https://github.com/dascritch/machincast/issues/826)): a text valid in UTF-8 is read as UTF-8, even in an ID3v2 tag that declares itself Latin-1; otherwise GStreamer reads it in the set of `GST_TAG_ENCODING`, which the indexer sets to ISO-8859-15 (`machincast.indexer.tags.prefer_fallback_charset`) without overwriting that of the operator.
	This holds for ID3v1, ID3v2 and the INFO chunk of a WAV; Vorbis comments, UTF-8 by standard, are not guessed, and an invalid text is ignored there with its tag.
- Texts conformed like those of the interface ([#108](https://github.com/dascritch/machincast/issues/108), [§ 8](8-interface-graphique/README.md)), then ignored if they are empty, in favour of the next tag; artist and title truncated to 255 characters, the limit of the columns.
- For a sound file, the indexer keeps the artist, the title and the keys above in the image of the tags: a missing tag empties the field, unless it was edited by hand.
	The tags of a defective file are not read: the values in the database stay as they are.

## 6.3 Outputs

STDOUT and STDERR only, plus a text output in the CSV and HTML format.
The indexer does not write in the log.

- STDERR: one line per defective file, indented, with the problem and the consequence; its path is in the line that opens its analysis, on STDOUT, just before ([#413](https://github.com/dascritch/machincast/issues/413)) (« sound set to corrupt », « state disabled kept »).
	The messages go through `logging`: anomalies (`warning`) and errors (`error`) on STDERR, information on STDOUT.
- Incidents ([#401](https://github.com/dascritch/machincast/issues/401), `machincast.indexer.check`): each sound is checked separately.
	An unexpected error during its check is an incident, on STDERR (`ERROR` level) and in the audit document, with the verdict `incident`: `  incident, unexpected error during the check: <error>; sound left as is`, after the line that opens the analysis of the file.
	The sound is not modified (neither state, nor check date, nor audit request), and the check moves on to the next one; only a missing decoder and an unreachable database stop everything.
	The examination of each file (type, then decoding) runs in a separate thread, which the check waits for at most 10 minutes (`check.AUDIT_LIMIT`): beyond, it is abandoned as an incident, `check abandoned after 10 minutes`.
	The `signal` module does not fit: it does not interrupt a call blocked in GStreamer, libmagic or the file system.
	The abandoned thread writes nothing in the database, and ends by itself if it can.
	The summary then ends with `; N incident(s)`.
- Audit document ([#11](https://github.com/dascritch/machincast/issues/11), `machincast.indexer.audit`): at each run that goes to the end, a `.csv` (separated by semicolons, UTF-8 with BOM) and an `.html`, in `/tmp`, named with the ISO 8601 timestamp of the launch in local time, without a time zone: `/tmp/machincast-audit-2026-10-15T08:15:00.csv`.
	The time comes from `machincast.clock`.
	One row per anomaly of a file: date of the run, path (never the identifier of the sound), verdict, problem, consequence; the last row of the CSV, with the `bilan` verdict, carries the summary.
	No normal operation.
	Without an anomaly, the document only carries the summary.
	Its paths are announced on STDOUT, after the summary; a document impossible to write is reported on STDERR, without changing the exit code.
- STDOUT, as the indexing goes ([#120](https://github.com/dascritch/machincast/issues/120)): one line per file found in the directories of the banks (« new sound, added to bank … », « attached to bank … »; for a sound of still unknown duration, after the check, in the only banks whose durations it respects, or « new sound » alone, [#210](https://github.com/dascritch/machincast/issues/210)), per analysed file, at the start of its analysis (« <path>: analysis… », [#413](https://github.com/dascritch/machincast/issues/413): the last of these lines names the file of a crash in the decoder), followed by its result indented, without the path: sound (« healthy, Artist – Title; sound set to active », « …; state active kept ») on STDOUT, defective or incident on STDERR; and per removal from a bank ([#195](https://github.com/dascritch/machincast/issues/195): « removed from bank Jingles, duration 2:01 longer than its maximum, 2:00 »), designated by its path.
- STDOUT, at the end: the mode and the summary, for example « quick indexing: 3 new sounds, 1 attachment, 0 removal; 3 sounds checked; 1 corrupt, 0 unsupported, 1 deleted, 0 restored, 3 out of preview ».
	The new sounds and the attachments (already known sound added to a bank) come from the scan of the directories; the removals, from the durations of the banks ([#195](https://github.com/dascritch/machincast/issues/195)); the checked sounds are those that were decoded; the other numbers count the changes of state.
- Exit code: 0 when the check went to the end, even if sounds changed state: they are non-blocking anomalies; 1 if the database is unreachable or if a decoder is missing; 2 for an invalid configuration.

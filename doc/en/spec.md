# MachinCast — Functional specification

Revised version of 14 October 2026, resulting from the review of the initial specification.

MachinCast is an automated sound broadcasting system for radio.
It provides an on-air thread that can be broadcast outside the live shows, from banks of sounds and timed events.
It runs under Linux (Ubuntu LTS).

## Contents

1. [Vocabulary](#1-vocabulary)
2. [Components](#2-components)
3. [Database](#3-database)
4. [Scheduling rules](#4-scheduling-rules)
5. [Playing binary](#5-playing-binary)
6. [Indexing binary](#6-indexing-binary)
7. [Machin wrapper](#7-machin-wrapper)
8. [Graphical interface](#8-graphical-interface)
9. [Configuration](#9-configuration)
10. [Installation and deployment](#10-installation-and-deployment)
11. [Future developments](#11-future-developments)
12. [Points to confirm](#12-points-to-confirm)
13. [Intranet and API](#13-intranet-and-api)
14. [Plugins](#14-plugins)

---

## 1. Vocabulary

| Term | Meaning |
| --- | --- |
| **Sound** | An audio file or a stream. Basic unit of broadcasting. |
| **Bank** | An ordered set of sounds, fed by one or several indexed directories and/or by hand. When a bank is played, a single one of its sounds is drawn. |
| **Event** | A time slot, possibly recurring, with a priority and a playlist of banks, sounds and/or sequences. |
| **Sequence** | An ordered series of sounds and/or banks, reusable in one or several events, for example an advertising break ([#99](https://github.com/dascritch/machincast/issues/99)). It plays in full, in order, like a single sound. |
| **Background programming** | Lowest priority. The background programming runs when no event of higher priority is active. |
| **Airplay** | The history of what was actually broadcast. |
| **Playlist** | Only the list generated on the fly by the playing binary and exported as .pls, .csv or .html. **The playlist does not exist in the database.** In the screens and the menus, one speaks of « bank », never of « playlist ». |
| **Feed** | A stream URL recorded to be reused by several sounds. Called « marque-page de stream » until [#252](https://github.com/dascritch/machincast/issues/252) (`marques_pages_streams` table). |
| **Silence** | A passage of a file below the silence threshold, at its start or at its end: the full audit measures it, the broadcasting can remove it, and the fades are placed around it ([#146](https://github.com/dascritch/machincast/issues/146)). Called « blanc » until [#291](https://github.com/dascritch/machincast/issues/291) (`[blancs]` section, `detection_blancs` column). |
| **Dead air** | The absence of any sound on air: nothing to broadcast (`dead air` alert, `dead_air` state of the socket), a sound that no longer gives sound while it plays (`dead air in a sound` incident, `[dead_air]` section, [#122](https://github.com/dascritch/machincast/issues/122)), or the « Dead air » light lit by a sound too low for too long. Called « silence » until [#291](https://github.com/dascritch/machincast/issues/291). |

## 2. Components

| Component | Executable | Role |
| --- | --- | --- |
| Wrapper | `Machin` | Single command-line entry point for all the binaries, and following of the logs of the service. |
| Playing binary | `Machin_player` | Plays the events, writes the airplay and the log. Runs as a systemd service. |
| Indexing binary | `Machin_indexer` | Checks the sounds and indexes the directories of the banks. |
| Graphical interface | `Machin_interface` | Supervision, editing, simulation, control of the service. |
| Database maintenance | `Machin_maintenance-db` | Backs up, checks the schema and the roles, and optimises the production database ([#127](https://github.com/dascritch/machincast/issues/127)). |
| Export and reimport of the database | `Machin_backup-db`, `Machin_restore-db` | Backs up the production database; reimports a backup into a new, empty database ([#347](https://github.com/dascritch/machincast/issues/347)). |
| Purge of the database | `Machin_purge` | Erases from the production database what goes beyond the expiry duration ([#268](https://github.com/dascritch/machincast/issues/268)); every day at the time of `schedule.daily` with the service ([#455](https://github.com/dascritch/machincast/issues/455)). |
| Intranet server | `Machin_webserver` | Serves the intranet and its API, in HTTPS only, once switched on ([#524](https://github.com/dascritch/machincast/issues/524), [§ 13](#13-intranet-and-api)). |
| State of the station | `Machin_status` | Says in one line, for a script, the state of the server, the name of the radio, the current event and the next one ([#518](https://github.com/dascritch/machincast/issues/518)). |

All the executables start with `Machin_`.
The binaries without a graphical interface are launched by convention through `Machin` (see [§ 7](#7-machin-wrapper)): it is not a technical constraint, but a way to have only one command to remember.

### Communication between components

- **Database**: PostgreSQL, accessed through a local Unix socket.
- **State of the playing binary** (running, current sound, progress, next sound): Unix socket exposed by `Machin_player`, read by the interface.
	The interface also sends its manual interruption requests there ([#104](https://github.com/dascritch/machincast/issues/104), [§ 4.9](#49-manual-interruption)).
- **Levels of the VU meter**: monitoring port of the audio output (PulseAudio or PipeWire).
	With the ALSA output, which exposes none, the VU meter does not work.
	It is accepted.
- **Control of the service**: systemd, through a polkit rule (see [§ 10](#10-installation-and-deployment)).

### Crash reports

The log first: the messages of each binary go to its error output, which systemd collects for the service, and also, when `/var/log/machincast` exists and is writable, into `/var/log/machincast/<binary>.log`, preceded by their level ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.log`, `MACHINCAST_LOG_DIRECTORY` for the scenarios), created as 0660: the `machincast` group reads them.
Every binary launched by `machincast.cli.launch` is watched ([#342](https://github.com/dascritch/machincast/issues/342), `machincast.crash.watch`).
A crash leaves a timestamped file in `/var/log/machincast/crash-dump/` ([#381](https://github.com/dascritch/machincast/issues/381), `crash.DIRECTORY`), otherwise in `crash-dump/`, at the root of the code repository (`crash.REPOSITORY`), `<binary>-<start>-<pid>.txt` (`Machin_player-2026-11-09T14-03-12-4242.txt`, start in the time of the computer); if none is writable, in `/tmp/machincast/crash-dump/` (`crash.FALLBACK`), emptied when the computer restarts, and the `MACHINCAST_CRASH_DUMP` environment variable designates another one, that of the scenarios.
`crash-dump/` is not versioned.

- **Content**: the binary, its version, its pid, its options, its start and the time of the crash; the Python stack, chained causes included; the errors coming from elsewhere (`crash.external`): PostgreSQL (class, SQLSTATE, severity, message, detail, hint, context, schema, table, column, constraint, position), GLib and GStreamer (domain, code, message), the system (errno, file), a launched program (command, code, error output); the versions of Python, of MachinCast, of the system, of psycopg and libpq, of PyGObject and GStreamer, of PySide6 and Qt, for those that are loaded.
- **What each binary adds to it** (`crash.note`, `crash.provide`): `Machin_indexer`, the file being analysed, during the scan of the directories and the check of each sound; `Machin_interface`, its sound cards (on air and pre-listen, read again in the configuration file), the output of `wpctl status`, the displayed tab and the sound being pre-listened; `Machin_player`, its on-air sound card, the output of `wpctl status`, and the previous sound, the one on air and the 5 next ones announced, each with its event (and the one that lends it its name), its sequence, its bank, its artist and its title, its file (`Broadcast._note_for_crash`, at each start of a sound).
	All this stays in memory, for the report of an exception: nothing is written on the disk before the crash ([#413](https://github.com/dascritch/machincast/issues/413)).
- **Three kinds of crash**: an exception that goes up to `cli.launch`: the report is written at once, and the log reports it (`crash report written: <path>`); an exception that does not stop the binary, that of a thread or the one that a function called by Qt lets through, is not a crash: the log shows it, without a report; a fatal signal (SIGSEGV, SIGABRT, SIGBUS, SIGFPE, SIGILL), often in GStreamer or Qt: `faulthandler` writes the stack of each thread into the ongoing report, `.<binary>-<start>-<pid>.en-cours`, opened at start with only its header, never rewritten; a stop without a word (`kill -9`, out of memory, power cut): the ongoing report stays alone.
	A launch that ends erases its ongoing report.
	Those of the processes that no longer run are completed (`crash.finish_leftovers`): by `bin/Machin`, which no longer calls the binary through `exec`, as soon as it dies of a signal (code 129 to 159: `python -m machincast.crash <binary> [--config …]`, with the Python of the binary), otherwise at the next launch of the same binary ([#413](https://github.com/dascritch/machincast/issues/413)).
	The completion (`crash.completion`) adds the time of last write, the versions, and, for `Machin_player` and `Machin_interface`, their sound cards according to the configuration file and the output of `wpctl status`; then, for all, the last 40 lines of the systemd journal of this pid (`journalctl _PID=…`), which stand in for what was only in memory: the broadcasting notes there each sound on air, the indexing each file whose analysis it begins (`<path>: analysis…`), the interface the displayed tab (`tab shown: …`) and each pre-listen (`pre-listen: …`).
	A launch in a terminal does not write into the journal: these lines are then missing.
	The `signal` module is not used: it only runs between two Python instructions.
- **Link with the log**: the pid and the start time are those of the `start` line; the probable crash of the previous launch gives the path of its report (`runs.CRASH_WITH_REPORT`, `crash.report_of`, within 5 minutes).

### Language of the messages

Each component speaks the language of the session that launches it ([#360](https://github.com/dascritch/machincast/issues/360)): that of `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` then `LANG`, the first one filled in, like gettext.
MachinCast speaks English and French; another language, or `C`, gives English.
The language applies to the messages of the log, the help of the binaries and of the wrapper, `install.sh`, the screens of the interface and the texts of Qt, the documents they produce (audit document, exports, public page, simulation).
The broadcast service takes that of the system, which `localectl status` shows.

Do not depend on the language: the database, whose log ([§ 3.1](#log)) keeps its texts in English, translated at display; the configuration; the state socket; the CSVs of the airplay and of the simulation, with fixed headers; the systemd units and the polkit rule, in English.

## 3. Database

Two databases with a strictly identical structure: the production database and the test database, used notably for TDD.
The schema is managed by **yoyo-migrations** migrations, applied to both databases.

### 3.1 Tables

#### `sounds`

| Field | Description |
| --- | --- |
| `id` | Identifier. |
| `type` | `file` or `stream`. |
| `location` | Path of the file. Unique key for the files that are not deleted. Empty for a stream. |
| `deleted_at` | Deletion request from the interface; empty for a sound in service ([#267](https://github.com/dascritch/machincast/issues/267), [§ 8.9](#89-deletion)). Same column for `banks`, `sequences` and `events`, whose internal name is only unique among those that are not deleted. |
| `missing_at` | Disappearance of the file, noted by the indexing (`missing` state); empty when it has not disappeared ([#267](https://github.com/dascritch/machincast/issues/267)). |
| `stream_url` | Direct URL of a single-use stream (for example with a SESSIONID in the URL). |
| `feed_id` | Reference to a stream feed. |
| `fallback_event_id` | Stream only: event of `fallback` priority that plays instead of the stream when its flow falls. Empty = the event of lower priority (background programming). See [§ 4.7](#47-streams). |
| `artist`, `title` | Public metadata, prefilled from the tags at indexing. They are columns, since they serve the hiding, the search and the airplay. |
| `music_metadata` | JSON object of the non-critical metadata, prefilled from the tags ([#8](https://github.com/dascritch/machincast/issues/8)): `year`, `album`, `album_artist`, `genre`, `composer`, `label`, `track`. Extensible without migration: the other keys are never touched by the indexer. |
| `crossfade_start`, `crossfade_end` | Crossfade times at the start and at the end of the sound. Optional ([#145](https://github.com/dascritch/machincast/issues/145)): `NULL` is not set, and 0 seconds is a set crossfade. |
| `max_plays` | Maximum number of plays over the whole history. Empty = unlimited. |
| `detected_start`, `detected_end` | Silences at the start and at the end of the file, measured by the full audit at the `silences.threshold` threshold ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](#61-check-of-the-existing-sounds-except-streams)); the detected end is counted from the end of the file. Positive or zero; `NULL` = no silence detected on this side. The file is never modified. |
| `silence_detection` | The sound is played without its detected silences, even placed directly in an event or a sequence, or provided by a bank that does not remove them ([§ 5.1](#51-audio-playing)). False by default. |
| `state` | State of the sound ([#66](https://github.com/dascritch/machincast/issues/66), [#69](https://github.com/dascritch/machincast/issues/69)): `preview`, `active`, `disabled`, `expired`, `corrupt`, `unsupported` ([#121](https://github.com/dascritch/machincast/issues/121)) or `missing` (see below). Only an `active` sound can be played. |
| `mime_type` | MIME type of the file, read by libmagic at the last examination of the indexer ([#121](https://github.com/dascritch/machincast/issues/121)); NULL before, and for a stream. |
| `hide_metadata` | Hiding of the artist and of the title at the level of the sound. Empty = inherits from the lower level. |
| `properties` → `loudness` | The measurement of the level of the file by the full audit ([#642](https://github.com/dascritch/machincast/issues/642), [§ 6.1](#61-check-of-the-existing-sounds-except-streams)): `integrated`, the EBU R128 integrated loudness in LUFS, and `peak`, the absolute peak in dBFS, to the tenth; `null` without a possible measurement. They are joined, for the peak threshold of the crossfades ([#823](https://github.com/dascritch/machincast/issues/823)), by `start_peaks`, the peak of each of the ten seconds that follow the start silence, in order, with `start_from`, the seconds of this silence, and `end_peaks`, that of the ten seconds that precede the end silence, from the last to the first, with `end_from`; fewer than ten for a shorter sound. No peak is searched further: no fade is so long on the radio. |
| `properties` → `applied_gain` | The gain applied to the sound, in dB, stored by the loudness normalisation plugin ([#823](https://github.com/dascritch/machincast/issues/823), `machincast.shared.crossfade_peak`): the played peak is the measured peak plus this gain, compared to the peak threshold of the crossfades. Absent without the plugin, or without gain. |
| `duration` | Computed by the indexer. Empty for a stream. |
| `broadcast_start`, `broadcast_end` | Optional broadcasting period (announcements limited in time). |
| `file_modified_at`, `file_size` | Modification date and size of the file at the last run of the indexer, to detect a change of content. |
| `checked_at` | Date of the last full check of the file by the indexer, type read then decoding, in quick indexing as in full audit ([#125](https://github.com/dascritch/machincast/issues/125)); NULL before. A missing file keeps it. |
| `audited_at`, `audit_threshold` | Date of the last full audit of the file, and silence threshold, in dB, at which it took place ([#206](https://github.com/dascritch/machincast/issues/206)): both `NULL` as long as it has never been audited, never one without the other; the threshold from -100 included to 0 excluded. Set by any full audit of a file found, whatever its verdict; never by the quick indexing. |
| `audit_requested` | The next indexing, even quick, does the full audit of the sound, silences included, then erases the mark; set from the interface ([#114](https://github.com/dascritch/machincast/issues/114)). False by default. A missing file keeps its own. |
| `edited_fields` | List of the fields typed by hand in the interface: column name (`artist`, `title`, `duration`…), or `music_metadata.<key>` for a key of the music metadata (`music_metadata.year`). The indexer never modifies them again. |
| `indexed_at` | Date of the first indexing. |
| `modified_at` | Timestamp of the last modification in the database. |

States of a sound ([#66](https://github.com/dascritch/machincast/issues/66)):

| State | Shown | Set by | Meaning | Back to `active` |
| --- | --- | --- | --- | --- |
| `preview` | preview | indexer, interface | new file, recorded without being decoded ([#69](https://github.com/dascritch/machincast/issues/69)); not playable | by the indexer, at the first decoding of a sound file |
| `active` | active | interface, indexer | playable, subject to its broadcasting period and its maximum of plays | — |
| `disabled` | disabled | interface | human choice | by the interface only |
| `expired` | expired | playing binary | maximum of plays reached or end of the broadcasting period ([§ 4.5](#45-playable-sound)) | by the interface only |
| `corrupt` | corrupt | indexer | unreadable or damaged file | automatic, by the indexer, when the file becomes sound again |
| `missing` | missing | indexer | missing file (deleted or moved) | automatic, by the indexer, when the file comes back sound ([#563](https://github.com/dascritch/machincast/issues/563)); a moved file is reindexed as a new sound |

**The file of a sound is never deleted, renamed, moved, replaced or written by MachinCast** ([#96](https://github.com/dascritch/machincast/issues/96)), whatever the changes to its entry: state, location, tags, or deletion of the row.
The `missing` state notes that a file has disappeared, it does not make it disappear.
No output (CSV, .pls, HTML, state socket, simulation files) can be placed on a path with the extension of a sound file.

The indexer only changes the state of a `preview`, `active`, `corrupt`, `unsupported` or `missing` sound.
A file added by hand from the interface also starts in the `preview` state; a stream, never checked, starts in the `active` state.
A `disabled` or `expired` sound keeps its state, even if its file is defective; the anomaly is reported anyway.
The sounds of an absent bank directory, like a disk or a share not yet mounted, are not checked: they keep their state, and the log says so once per directory ([#563](https://github.com/dascritch/machincast/issues/563)).

Constraints:

- `type = file` ⇒ `location` filled in, `stream_url` and `feed_id` empty.
- `type = stream` ⇒ exactly one of `stream_url` or `feed_id` filled in.
- `fallback_event_id` ⇒ `type = stream`, and the designated event has the `fallback` priority (trigger in the database, which also prevents changing the priority of a designated fallback event).
	Deleting the event empties the field.

No format nor sample rate field: the sampling can vary in a lossy file and is of no use in lossless.

#### `feeds`

| Field | Description |
| --- | --- |
| `id`, `name`, `url` | A reusable stream URL, often working intermittently. An audio input feed ([#623](https://github.com/dascritch/machincast/issues/623)) has as address `input:` followed by the device of an input of `audio.inputs` (`audio.INPUT_ADDRESS`), without an extra column nor migration; only the Broadcast service settings give such an address, which the card of a feed refuses, and its buffer is not used. |
| `buffer_duration` | Buffer of its streams, from 2 to 10 seconds, 2 by default ([#351](https://github.com/dascritch/machincast/issues/351), `feeds_buffer_duration`): the stream waits for it to be full to play ([§ 4.7](#47-streams)). |
| `properties` → `authentication` | The authentication of its stream ([#804](https://github.com/dascritch/machincast/issues/804), `machincast.shared.feed_access`): `kind` (`basic`, an account and its password, HTTP Basic or Digest; `header`, an HTTP header with a token), `user` or `header`, and `secret`, the password or the value of the header, encrypted by pgcrypto (`pgp_sym_encrypt`, AES-256) with the `parameters.key` key of `machincast.toml`, then put in ASCII text (`armor`); the key is never in the database. Without it, no authentication. |
| `properties` → `fallback_urls` | The fallback addresses of its stream, in order ([#805](https://github.com/dascritch/machincast/issues/805), `machincast.shared.feed_access`): a list of texts, without the empty ones. |

#### `banks`

| Field | Description |
| --- | --- |
| `id`, `internal_name` | Identification. |
| `public_name` | Shown instead of the masked artist and title, after those of the event and of the sequence ([§ 4.8](#48-public-metadata-and-hiding), [#99](https://github.com/dascritch/machincast/issues/99)). Empty = none. |
| `mode` | `sequential`, `sequential_ascending`, `random`, `filename_ascending` or `filename_descending` ([#454](https://github.com/dascritch/machincast/issues/454), migration `0003.bank-filename-modes`; [#535](https://github.com/dascritch/machincast/issues/535), migration `0004.bank-table-ascending`). |
| `hide_metadata` | Hiding at the level of the bank. Empty = inherits. |
| `no_repeat` | The bank cannot play twice in a row, even from one event to the next (see [§ 4.4](#44-choice-of-a-sound-in-a-bank), [#63](https://github.com/dascritch/machincast/issues/63)). False by default. |
| `crossfade_start_rule`, `crossfade_start`, `crossfade_end_rule`, `crossfade_end` | Crossfades of the sounds played through the bank, each side with its rule (`crossfade_rule` type): `sonore` keeps that of the sound (by default), `default` gives that of the bank to the sound that has none (0 seconds), `forced` gives it to every sound ([#143](https://github.com/dascritch/machincast/issues/143)). |
| `properties` → `automatically_created_for` | The canonical name, in English, of the bank that Machin prepare created (`Station identifier`, `Music heavy rotation`…), so that it no longer offers it, even renamed or created in another language ([#825](https://github.com/dascritch/machincast/issues/825), `machincast.prepare`). Absent from a bank made by hand. |
| `min_duration`, `max_duration` | Minimum and maximum durations, optional (`NULL`), of the sounds of the bank: strictly positive, the minimum at most equal to the maximum. A sound that goes out of them is reported by the interface, in the card of this bank and among the relations of the sound, never elsewhere ([#210](https://github.com/dascritch/machincast/issues/210)), and removed from the bank by the indexing ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](#62-indexing-of-the-directories-of-banks)); the broadcasting does not take them into account ([#147](https://github.com/dascritch/machincast/issues/147)). They are compared with the full duration of the file, never with the one without its silences. |
| `silence_detection` | The sounds played through the bank are played without their detected silences ([#146](https://github.com/dascritch/machincast/issues/146), [§ 5.1](#51-audio-playing)). False by default. |
| `modified_at` | Timestamp of the last modification. |

#### `bank_directories`

| Field | Description |
| --- | --- |
| `bank_id`, `directory` | Indexed directories of a bank. A bank can have several (for example « Habillages Noël » = off-season, winter and Christmas directories), and the same directory can feed several banks. |
| `scanned_at` | End of the last full scan of the directory by the indexer ([#392](https://github.com/dascritch/machincast/issues/392), migration `0002.bank-directories-scanned-at`); empty if it has never been scanned. The status of the indexings counts the directories scanned since the last start of `Machin_indexer`. |

#### `bank_sounds` (many-to-many)

| Field | Description |
| --- | --- |
| `bank_id`, `sound_id` | Link. A sound can belong to several banks. |
| `position` | Order in the bank, reorderable by drag and drop. A sound added by the indexer goes at the end of the list. |

A sound present in several banks is allowed.
It will later be reported as a non-blocking anomaly.

A sound located outside the directories of a bank can be added to it by hand.

#### `events`

| Field | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. The internal name is unique ([#32](https://github.com/dascritch/machincast/issues/32)). |
| `priority` | `fallback` < `background_programming` < `show` < `special` < `breaking`; `breaking`, the breaking event ([#402](https://github.com/dascritch/machincast/issues/402)), signals a situation that is not scheduled, like a civil-protection alert: it comes before any other event, has a start, and a single occurrence (`events_breaking_once`: never recurrence days); it chooses its end of list like a special. It cannot be chosen in the card of an event. `fallback` is outside the grid ([#16](https://github.com/dascritch/machincast/issues/16)): a fallback event never goes on air through the grid, only instead of a fallen stream ([§ 4.7](#47-streams)). |
| `starts_at`, `ends_at` | Date and time of start and end of the first occurrence. See the rules below. |
| `recurrence_days` | Days of the week when the event repeats, named from `monday` to `sunday` (several days possible). Empty = no recurrence. All days checked = daily. |
| `hide_metadata` | Hiding at the level of the event. Empty = inherits. |
| `end_of_list` | What follows the end of its list, before the end of its occurrence ([#350](https://github.com/dascritch/machincast/issues/350)): `replay` (by default), play it again; `background_programming`, leave the air to the event below, the background programming; `fallback`, go to its end-of-list fallback. `lend_name` ([#399](https://github.com/dascritch/machincast/issues/399)), lend its name to the event below, most often the background programming: it plays its list under the name, the public name and the hiding of the show until its end, from its start if its list is empty. Other than `replay` only for a show, a special or a breaking event ([#402](https://github.com/dascritch/machincast/issues/402)) that has an end (`events_end_of_list`). |
| `properties` → `end_fallback_event` | The end-of-list fallback, for `fallback`; an event of `fallback` priority. Erased, the end of list leaves the air to the background programming. A `end_fallback_event_id` column until the `0012.properties` migration ([#607](https://github.com/dascritch/machincast/issues/607)). |
| `properties` → `stream_fallback_event` | The fallback of a stream of its list that falls; an event of `fallback` priority, which wins over that of the stream ([§ 4.7](#47-streams)). Empty: that of each stream. A `stream_fallback_event_id` column until the `0012.properties` migration. |
| `properties` → `automatically_created_for` | The canonical name, in English, of the background programming that the interface created (`Background programming`), guaranteed or suggested ([#825](https://github.com/dascritch/machincast/issues/825), `machincast.interface.background_programming`). Absent from an event made by hand. |
| `modified_at` | Timestamp of the last modification, used to decide between two conflicting events. |

Rules on the dates:

- Only the events of `background_programming` priority can have an empty `starts_at`.
	A background programming without `starts_at` nor `ends_at` is permanent.
- An event of `fallback` priority has neither `starts_at`, nor `ends_at`, nor `recurrence_days`.
	Its list loops, like that of a background programming.
- The `show` and `special` priorities can have an empty `ends_at`.
	Their playlist then does not loop: the event ends when its list is exhausted.
- An event can go past midnight.
- No end date of recurrence.
	A session is skipped one by one, or until a chosen day, from the calendar: holidays, public holiday ([#273](https://github.com/dascritch/machincast/issues/273), `event_skips` table).

#### `event_items`

| Field | Description |
| --- | --- |
| `event_id`, `position` | Ordered list, reorderable by drag and drop. |
| `bank_id`, `sound_id`, `sequence_id` | Exactly one of the three is filled in. |

The same element can appear several times in the list (for example a jingle between each track).

#### `event_skips`

Skipped sessions of a recurring event ([#273](https://github.com/dascritch/machincast/issues/273)).

| Field | Description |
| --- | --- |
| `event_id` | The event; its skips go with it. |
| `day` | The day the skipped session starts: a recurring event only starts one per day, and the skip holds even if the time of the event changes. A session is only skipped once (primary key). |

#### `sequences`

Series of sounds and banks reusable in the events ([#99](https://github.com/dascritch/machincast/issues/99)).

| Field | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. The public name is shown instead of the masked artist and title, after that of the event ([§ 4.8](#48-public-metadata-and-hiding)). |
| `hide_metadata` | Hiding at the level of the sequence. Empty = inherits. |
| `modified_at` | Timestamp of the last modification. |

#### `sequence_items`

| Field | Description |
| --- | --- |
| `sequence_id`, `position` | Ordered list, reorderable by drag and drop, possibly empty: an empty sequence is saved, to be completed later, and the broadcasting skips it ([#138](https://github.com/dascritch/machincast/issues/138)). |
| `bank_id`, `sound_id` | Exactly one of the two is filled in. A sequence never contains another sequence, to rule out any cyclic call; nesting is a [future development](#11-future-developments). |

As in an event, the same element can appear several times (for example two calls to the advertising bank).

#### `airplay`

The broadcast history.
Its rows remain, even when the sound, the bank or the event is deleted; only the purge ([#268](https://github.com/dascritch/machincast/issues/268), [§ 7](#7-machin-wrapper)) erases the plays finished for longer than the expiry duration (`database.retention`).

| Field | Description |
| --- | --- |
| `id`, `play_id` | One row per play ([#674](https://github.com/dascritch/machincast/issues/674)), `play_id` unique. |
| `started_at` | Start time. |
| `ended_at` | End time; empty as long as the play is playing. At the earliest its start. |
| `sound_id`, `bank_id`, `event_id` | Optional references. `bank_id` is indispensable to the random cycle specific to each bank. |
| `event_item_id` | Element of the list of the event that played the play ([#14](https://github.com/dascritch/machincast/issues/14)): the same element can appear several times in a list, only it says where to resume it. Empty if the element is deleted. |
| `lender_event_id` | The event that lends its name to the play ([#399](https://github.com/dascritch/machincast/issues/399)): `event_id` stays the event whose list played it, which resumes it where it left it. Empty without lending. The outputs and the interface show the event that lends its name instead of its own. |
| `sequence_id`, `sequence_item_id` | For a sound played by a sequence: the sequence and its element, which says where to resume it ([#99](https://github.com/dascritch/machincast/issues/99)). Empty if the sequence or the element is deleted. |
| `location`, `artist`, `title` | Copied at the moment of the play, to keep the history after deletion. |
| `played_duration` | At the end of the play: duration actually broadcast; empty as long as it plays. |
| `without_incident` | At the end of the play: did the playing go without incident; empty as long as it plays. |

One row and a whole end, or no end yet: `ended_at`, `played_duration` and `without_incident` are filled together (`airplay_end_fields` constraint).
Before the `0013.airplay-started-ended` migration, two rows per play, of start and end, told apart by `line_type`: the migration joins each end to its start, and makes of an end without a start, its start purged, a play started at its end minus its played duration; its rollback gives each finished play back its end row.

#### `log`

Log of all the operations of the playing binary, normal ones as incidents.

| Field | Description |
| --- | --- |
| `id`, `logged_at` | |
| `level` | `info`, `warning` or `incident`. |
| `kind` | Nature of the operation or of the incident, in English: `dropped stream`, `dead air`… |
| `message` | Detail, in English; its dates in ISO 8601, its decimal numbers with a point, shown the way of the language of the interface. |
| `sound_id`, `bank_id`, `event_id` | Optional references, filled in when they are available. |
| `origin`, `api_user` | For an on-air action requested by a client: the socket the request comes from, `interface` or `intranet` (`request_origin` type), and, from the intranet, the API account that made it, whose name remains when the account is deleted ([#549](https://github.com/dascritch/machincast/issues/549), migration `0009.log-request-origin`). |

`kind` and `message` are written in English, whatever the language of the playing binary, and are translated at display, in the language of the interface ([#360](https://github.com/dascritch/machincast/issues/360)): a log written by an English service is read in French.
The indexer does not write in the log: its incidents therefore do not appear in the incidents screen.
The purge erases the rows older than the expiry duration, and writes its summary there (`kind` `purge`, `info` level).

#### `api_users`

The accounts of the intranet and of the API ([#537](https://github.com/dascritch/machincast/issues/537)), which the « API » tab of the interface manages ([§ 8.15](#815-api-tab)).

| Field | Description |
| --- | --- |
| `id`, `created_at`, `modified_at` | |
| `name` | Unique; letters without accent, digits, dot, hyphen and underscore, to be typed in an address, `https://name@address` (`CHECK`). |
| `password_hash` | Salted scrypt hash of the password, `scrypt$n$r$p$salt$hash` (`machincast.shared.passwords`); never the password itself. |
| `role` | `consult` (the intranet and the API read only) or `actions` (likewise, and the actions of the plugins, [§ 13](#13-intranet-and-api)), `api_role` type. |
| `disabled_at` | Filled in, the account is disabled: it can no longer log in. |
| `totp_secret` | The key of its authenticator application, in base32, 32 characters (`CHECK`), set by the « API » tab, read by the intranet; empty without an application ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`). |

#### `api_browsers`

The known browsers of each account ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`): a browser one of whose sessions has become valid no longer goes through the first login of the account again.

| Field | Description |
| --- | --- |
| `id`, `user_id` | The account; its browsers disappear with it. |
| `token_hash` | SHA-256 hash of the `machincast_browser` cookie, unique; never the cookie itself. |
| `user_agent` | The browser of the session that made it known. |
| `created_at`, `used_at` | Its first validated login, its last login. |

The intranet adds some and notes their last login; only the interface forgets some, from the « API » tab, and when the password of an account changes or it is disabled.

#### `api_sessions`

The sessions of the intranet and of the API ([#539](https://github.com/dascritch/machincast/issues/539), [§ 13.2](#132-login-validated-at-the-desk)).

| Field | Description |
| --- | --- |
| `id`, `user_id` | The account; its sessions disappear with it. |
| `token_hash` | SHA-256 hash of the token of the cookie, unique; never the token itself. |
| `origin` | `intranet` (the login page) or `interface` (generated at the desk, for the API), `api_session_origin` type. |
| `state` | `pending` (to validate), `valid` or `invalid`, `api_session_state` type. |
| `code`, `attempts` | The 6-digit code to give to the remote computer, as long as the session is to be validated, none when the acceptance at the desk is enough ([#600](https://github.com/dascritch/machincast/issues/600), migration `0010.api-sessions-without-code`); the wrong codes typed. |
| `accepted_at` | The acceptance of the login at the desk, before which its code is neither shown nor tried ([#547](https://github.com/dascritch/machincast/issues/547), migration `0008.api-sessions-acceptance`). |
| `desk`, `totp` | What the session to validate waits for: the acceptance at the desk, with or without code, then the code of the authenticator application ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`). |
| `user_agent`, `source_ip` | The browser and the address of the remote computer. |
| `created_at`, `validate_before`, `validated_at`, `expires_at`, `ended_at` | The opening, the validation deadline, the validation, the deadline of the valid session, its end. |

A session to validate has its validation deadline, a valid session its deadline and no more code (`CHECK`).

#### `parameters`

The parameters of the plugins ([#123](https://github.com/dascritch/machincast/issues/123), migration `0014.parameters`, `machincast.shared.parameters`): one row per scope, the plugin, and per name, what it sets, like the « rds » destination of the « push » plugin, scope `push_destination`.

| Field | Description |
| --- | --- |
| `scope`, `name` | The scope and the name, the key of the table, of letters, digits, `_` and `-` (`CHECK`). |
| `public` | The plain settings, a JSON object (`CHECK`). |
| `secret` | The secrets, a JSON object encrypted by pgcrypto (`pgp_sym_encrypt`, AES-256), whose key is `parameters.key` of `machincast.toml`, never in the database; empty without a secret. |
| `updated_at` | The last saving. |

The migration creates the `pgcrypto` extension, a trusted one: the owner of the database creates it without any particular privilege on the server; its rollback leaves it.
A saving replaces the plain settings, and only changes the secrets it gives, an empty secret being removed.
At their start, Machin player and Machin interface read again the parameters of `machincast.toml` more recent than their row in the database, like the installation ([§ 9](#9-configuration), `machincast.parameters_file.reread`).
Without a key, the plain settings are read and written, and a secret to write is refused (`MissingSecretKey`); a key that does not decrypt the secrets in the database is refused (`WrongSecretKey`), without reading nor writing anything.

#### Modelling choices

The schema, the roles and the privileges are created by a single migration, `src/machincast/migrations/0001.initial-schema.sql`, merge of all the migrations written before the project was really in use ([PR #70](https://github.com/dascritch/machincast/pull/70), [PR #90](https://github.com/dascritch/machincast/pull/90), [PR #100](https://github.com/dascritch/machincast/pull/100), then [#314](https://github.com/dascritch/machincast/issues/314) for the next fourteen), rewritten with English names ([#358](https://github.com/dascritch/machincast/issues/358)).
A database of the old schema, with French names, is no longer recognised ([#384](https://github.com/dascritch/machincast/issues/384)): it is recreated.
The migrations `0002` to `0007` joined it, MachinCast being still in alpha ([#381](https://github.com/dascritch/machincast/issues/381)): the starts and ends of the programs in the log ([#341](https://github.com/dascritch/machincast/issues/341)), the end of list and its fallbacks ([#350](https://github.com/dascritch/machincast/issues/350)), the buffer of the feeds ([#351](https://github.com/dascritch/machincast/issues/351)), the name lending ([#399](https://github.com/dascritch/machincast/issues/399)), the previous start of the player ([#342](https://github.com/dascritch/machincast/issues/342)) and the breaking event ([#402](https://github.com/dascritch/machincast/issues/402)).

- Durations (`duration`, crossfades, `played_duration`): `interval` type.
	Dates: `timestamptz`.
- Texts typed by hand (internal and public names, artist, title, nature of a log entry): `varchar(255)`, the same limit as the interface.
	Paths, URLs and detailed messages: `text`, without a limit set in advance.
- Enumerated values: PostgreSQL `ENUM` types (`sound_type`, `bank_mode`, `event_priority`, `weekday`, `log_level`, `sound_state`, `crossfade_rule`).
	Adding a value is done by `ALTER TYPE … ADD VALUE` in a new migration; removing one requires recreating the type.
	Their order of declaration allows the comparisons: `fallback < background_programming < show < special < breaking`, `monday < … < sunday`.
- `recurrence_days`: array of `weekday`.
	The recurrence is computed in local time by the playing binary.
- `properties` ([#607](https://github.com/dascritch/machincast/issues/607), migration `0012.properties`): a `jsonb` column of `events`, `banks`, `sounds`, `sequences`, `feeds`, `api_users` and `api_sessions`, always an object, empty by default, for the properties specific to an element, without extending the schema.
	A plugin stores its own under the key of its name, never elsewhere.
	The fallbacks of an event are there, `end_fallback_event` and `stream_fallback_event`, event identifiers: a trigger checks that they designate an event of `fallback` priority, another erases them when this event is deleted, as their foreign key did, and an index on each allows finding the events that designate it.
	The card of an event in the API keeps `end_fallback_event_id` and `stream_fallback_event_id`, and adds `properties`.
- `music_metadata`: JSON object (`jsonb`), never an array nor a null value.
- An event cannot have an end without a start.
- Positions in `bank_sounds`, `event_items` and `sequence_items`: unique per bank, per event or per sequence, checked at the end of the transaction to allow reordering.
- Deletions: a bank link, an event element or a sequence element disappears with the bank, the sound, the sequence or the event it references, and when the interface marks it deleted ([§ 8.9](#89-deletion)); `airplay` and `log` keep their rows, with the reference set to empty.
	A feed used by a sound cannot be deleted.
	The prior validation of the deletions is done by the interface ([§ 8.9](#89-deletion)).
- For a stream, the `location` column of `airplay` copies the broadcast URL.
- `modified_at` is updated by a trigger at each modification of `sounds`, `banks`, `events` and `sequences`.

### 3.2 Roles and privileges

One PostgreSQL role per binary: `machincast_player`, `machincast_indexer`, `machincast_interface`, and `machincast_webserver` for the intranet server ([#537](https://github.com/dascritch/machincast/issues/537)), which reads the programming, the airplay and the log for its API ([#540](https://github.com/dascritch/machincast/issues/540), migration `0007.intranet-reading`).
Of the sessions, it only modifies the columns of the validation, never `accepted_at`: only the interface accepts a login, at the desk ([#547](https://github.com/dascritch/machincast/issues/547), migration `0008.api-sessions-acceptance`).
They are created by the `0001.initial-schema` migration ([#4](https://github.com/dascritch/machincast/issues/4)), `machincast_webserver` by `0005.api-users`, and shared by the production database and the test database.

- They are **group roles**, without login.
	A system user connects with its own role, through **peer** authentication on the Unix socket.
- The user is a member of the roles it can take on, **without inheriting their privileges**: connected, it has access to nothing.
	Each binary takes on its role through `SET ROLE` as soon as it connects (`machincast.database.open_connection`).
	The indexing launched from the interface, under the desktop user, therefore acts with the privileges of the indexing only.
- An administrator authorises an account as the `postgres` user: `GRANT machincast_player, machincast_indexer, machincast_interface, machincast_webserver TO <account> WITH INHERIT FALSE, SET TRUE`; `install.sh` does it for the account that installs ([#40](https://github.com/dascritch/machincast/issues/40)).
- The respect of the privileges is also checked in the source code.
- PostgreSQL 16 or more recent is required (`INHERIT` and `SET` options of the memberships).

| Table | Player (`Machin_player`) | Indexing (`Machin_indexer`) | Interface (`Machin_interface`) | Intranet |
| --- | --- | --- | --- | --- |
| `sounds` | read; modify the `state` column only | read, insert, modify | read, insert, modify, delete | read |
| `feeds` | read | — | read, insert, modify, delete | read |
| `banks` | read | read | read, insert, modify, delete | read |
| `bank_directories` | — | read; modify `scanned_at` | read, insert, modify, delete | read |
| `bank_sounds` | read | read, insert, delete ([#195](https://github.com/dascritch/machincast/issues/195)) | read, insert, modify, delete | read |
| `events` | read | — | read, insert, modify, delete | read |
| `event_items` | read | — | read, insert, modify, delete | read |
| `event_skips` | read | — | read, insert, delete | read |
| `sequences` | read | — | read, insert, modify, delete | read |
| `sequence_items` | read | — | read, insert, modify, delete | read |
| `airplay` | read, insert; modify the end columns only, `ended_at`, `played_duration` and `without_incident` ([#674](https://github.com/dascritch/machincast/issues/674)) | — | read | read |
| `log` | insert (without `RETURNING`); find its previous start through `machincast_previous_start`, without reading ([#342](https://github.com/dascritch/machincast/issues/342)) | insert (without `RETURNING`, [#341](https://github.com/dascritch/machincast/issues/341)) | read | read |
| `api_users` | — | — | read, insert, modify, delete | read |
| `api_sessions` | — | — | read, insert, modify | read, insert, modify |
| `api_browsers` | — | — | read, delete | read, insert, modify `used_at` |
| `parameters` | read; insert, modify, at its start ([#123](https://github.com/dascritch/machincast/issues/123), migration `0015.parameters-player-import`) | — | read, insert, modify, delete | — |
| `_yoyo_migration`, the applied migrations | read, to check that a plugin is installed ([#759](https://github.com/dascritch/machincast/issues/759), migration `0016.migrations-read`) | read | read | read |

The indexing deletes no sound: a vanished file sets its sound to the `missing` state.
It only deletes rows of `bank_sounds`, to remove from a bank the sounds outside its durations ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](#62-indexing-of-the-directories-of-banks)).
The indexing notes its starts and its ends in the log without reading it: the `machincast_previous_start(program)` function, `SECURITY DEFINER`, executable by it alone among the roles, only returns to it the time, the pid and the end of the last noted start of a program ([#341](https://github.com/dascritch/machincast/issues/341), [§ 5.2](#52-writes)).
When the interface deletes an element, the references in `airplay` and `log` are set to empty with the privileges of the owner of the tables; the interface does not need a write privilege on these two tables.

## 4. Scheduling rules

### 4.1 Choice of the active event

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

### 4.2 Transitions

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

### 4.3 Playlist of an event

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

### 4.4 Choice of a sound in a bank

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
		The decision is taken when the next sound is reserved, from the start of the current sound ([§ 5.4](#54-state-socket)).
	- The simulation mode applies the same rule, from the airplay then from the simulated plays ([§ 5.5](#55-simulation-mode)).
	- Schema: `banks.no_repeat` column, in the `0001.initial-schema` migration.

### 4.5 Playable sound

A sound is playable if it is in the `active` state (never in `preview`, as long as its file has not been decoded), if the moment is within its broadcasting period (when it is filled in), and if its maximum of plays is not reached.

Automatic switches to the `expired` state by the playing binary, each logged (`expired sound`, info, with the cause) ([#18](https://github.com/dascritch/machincast/issues/18), `machincast.player.expiry`):

- maximum of plays reached (counted over the whole `airplay` history, one play per row): checked at each play that begins;
- end date of broadcasting reached (the period is understood end excluded): all the sounds are checked at the start of the binary, then every minute.

Only an `active` sound expires, and only its `state` column changes.
A single state covers both causes: the interface finds the cause by comparing `max_plays` with the number of plays, or `broadcast_end` with the current time.

### 4.6 « Sound » sound

Indicator shown for the next sound: file present, active, readable, last playing without incident.
A stream is not tested automatically; the interface allows testing it on demand.

### 4.7 Streams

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
	The next sound starts at the same time if it has a `crossfade_start` (overlap, [§ 5.1](#51-audio-playing)), otherwise at the end of the fade.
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
- Dead air in a stream ([#122](https://github.com/dascritch/machincast/issues/122), [§ 5.1](#51-audio-playing)): with `dead_air.fallback`, a stream that gives nothing but emptiness, its connection open, leaves the air like a fallen stream, to the fallback or to the lower event, with the `dead air in a sound` incident instead of `dropped stream`.
	Its channel stays open and silent: it serves as a probe, without a new connection, and the stream takes the air back, likewise, as soon as its level goes above the threshold again (`Track.heard`), with the `stream resumption` incident.
	A probe that falls or freezes in the meantime is taken up again like the others, and only takes the air back with sound.
	Without `dead_air.fallback`, the dead air is only noted, and the stream keeps the air.
- The ICY metadata of the stream are not relayed: the artist and the title come from the database.
- Extending a stream whose live overruns: [#47](https://github.com/dascritch/machincast/issues/47).

### 4.8 Public metadata and hiding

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

### 4.9 Manual interruption

The on-air manager can go back to the start of the sound or of the event on air ([#366](https://github.com/dascritch/machincast/issues/366)), skip to the next sound, skip after the current sequence, cut the event by the background programming ([#104](https://github.com/dascritch/machincast/issues/104), [#228](https://github.com/dascritch/machincast/issues/228)), or advance the next event ([#257](https://github.com/dascritch/machincast/issues/257)).
The interface sends the request on the state socket ([§ 5.4](#54-state-socket)), from the « Broadcast » menu ([§ 8.11](#811-menu)), or the right click on the next sound of the On air tab ([§ 8.1](#81-default-screen)); `Machin_player` handles it at the start of its next step (`Broadcast.interruptions.interrupt`).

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
	The airplay does not record the blank; the log notes it with the insertion, « …, with a blank of 5 seconds before »; the state socket announces it (`blank_before` of an announced sound, `blank` while it lasts, [§ 5.4](#54-state-socket)).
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
	`Machin_player` publishes it (`next_event`, [§ 5.4](#54-state-socket)); the request names its identifier, and it is ignored if another has become the next event (`advance ignored: the next event is “Journal”, not “Concert”`), or if there is none (`advance ignored: no next event`).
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

### 4.10 Immediate playlist

After the next sound, `Machin_player` forecasts the 5 sounds that will normally be broadcast afterwards ([#228](https://github.com/dascritch/machincast/issues/228), `Broadcast.upcoming`, `UPCOMING`).
The state socket publishes them ([§ 5.4](#54-state-socket)), and the On air tab of the interface shows them above the airplay ([§ 8.1](#81-default-screen)).

- **Forecast**: each upcoming sound is chosen as the next one would be, at the time the previous one will call its successor: at the start of its end crossfade, at the cut by an event that begins ([§ 4.2](#42-transitions)), or, for a stream, at the end of its event.
	The planned sounds count as played for the following ones: position in the lists and the sequences, cycles of the banks, play counters.
	The forecast leaves no trace (`Scheduler.forecast`, `PlannedHistory`): nothing is recorded, neither in the database nor in the log, and the state of the scheduler is restored, except the randomness.
	The list stops on dead air, or after a sound whose end is unknown (a stream without an event end).
- **Commitment**: the upcoming sounds are those that will play, in this order, random draws included.
	At each change of sound, in the expected situation (it is the next sound that started, the grid has not changed, and the cut of the current sound is the one that was planned), the first upcoming sound becomes the next one, and a fifth is planned at the end of the list; the occurrences that its decision had ended are ended for good (`Scheduler.engage`), and what it would have logged, like a skipped element, is then logged (`Planned.recorded_list`).
- **Unexpected**: on a manual interruption ([§ 4.9](#49-manual-interruption)), except the skip to the announced sound, a cut that was not planned, a grid modified in what sets the air (dates, days, priority and deletion of the events, their end of list and their fallbacks ([#564](https://github.com/dascritch/machincast/issues/564)), their lists, their skipped sessions, the lists of the sequences: `GRID_FINGERPRINT`; a name, a public name, a hiding or the mere modification date are not, [#266](https://github.com/dascritch/machincast/issues/266)), a fallen stream, or an announced sound that is no longer playable at its turn, the next sound and the 5 upcoming sounds are recomputed as soon as the next sound starts.
	After a skipped or restored session ([#273](https://github.com/dascritch/machincast/issues/273)), and after a card saved, deleted or restored ([#266](https://github.com/dascritch/machincast/issues/266)), the interface also asks to read the grid again ([§ 5.4](#54-state-socket)): if the fingerprint has changed, the playing duration of the current sound (its cut by an event), the next sound and the upcoming sounds are recomputed without waiting (`Broadcast.reread_grid`), except when the next sound is already launched, at the end crossfade; otherwise, nothing changes, and the sounds already drawn remain those that will play.
	An announced sound that is no longer playable (disabled, expired, missing file) is replaced by the decision taken at its turn.
- **Rereading** ([#858](https://github.com/dascritch/machincast/issues/858)): when the grid has not changed, the same rereading request removes no upcoming sound, but makes it read again what is needed to play it: artist, title, played duration, playback points, crossfades and public text (`Broadcast._refresh_announced`).
	A card of a sound, bank or event that is saved thus applies to the sounds already drawn, in the player as in the interface, which follows what the player publishes.
- **Cut**: at the cut by an event, or when the cut sound ends earlier, the sound announced for this event is played, even drawn at random, if it is still valid.

## 5. Playing binary

`Machin_player` only reads the events and plays them.
It reads the configuration file at its launch and runs as a systemd service.
Without an on-air device (`audio.device`), it refuses to broadcast, except on the `factice` output ([#116](https://github.com/dascritch/machincast/issues/116)).

Broadcasting loop ([#88](https://github.com/dascritch/machincast/issues/88), `machincast.player.broadcast`): connected to the production database with the `machincast_player` role, the binary logs its start, then moves forward in steps of about 50 ms, at the time of its clock.
At each step: the finished channels end their play in the airplay; during a sound, the scheduler says whether to cut short; at the start of the end crossfade of the current sound, it gives the next one, launched at once if they overlap and its fade-in is not shorter than the fade-out of the outgoing one, otherwise at the end of the outgoing one minus this fade-in ([#823](https://github.com/dascritch/machincast/issues/823), `engine.sequencing`); if they do not overlap, at the end of the current sound; with nothing on the output, the next one starts, or it is dead air.
SIGTERM and SIGINT request the stop, taken into account at the end of the step: the ongoing plays end without incident, and the stop is logged.
Database unreachable, lost, or audio output impossible to create: exit code 1.

### 5.1 Audio playing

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
	A stream is not concerned: its connection has its own timeout, and its fall its fallback ([§ 4.7](#47-streams)).
- Dead air in a sound ([#122](https://github.com/dascritch/machincast/issues/122), `Track.dead_air`, `Broadcast._handle_dead_air`): in each channel, a `level` element, placed before the `volume` element, measures the level of the sound itself every 100 ms (`engine.LEVEL_MEASURE`): the fades and a silent channel make no dead air.
	The current sound that stays `dead_air.duration` (10 s by default) below `dead_air.threshold` (-90 dB peak by default), on all its channels, presents dead air, reported once even if it lasts; the next one comes after some sound.
	The log notes the `dead air in a sound` incident, with the location, the duration, the position of the start of the dead air in the file (from the start of the playing for a stream) and its average level, in energy: `…/jingle.flac: dead air of 10 s at 1:23.4 of the sound, average level -95.2 dB`, or `digital silence` below -200 dB.
	With `dead_air.fallback`, a file is cut, its play ends as an incident, and the next sound plays at once (`, the next sound is played`); a stream goes to the fallback ([§ 4.7](#47-streams)).
	Without it, the sound continues, and its play stays without incident.
	Only the current sound counts: neither a sound that fades out, nor the simulation, which has no sound.
	Not to be confused with a silence, at the start or at the end of a file, nor with the `dead air` alert, nothing to broadcast.
- If it has no element to read in the background programming, it leaves dead air and raises an alert in the log.
- Last-moment analysis ([#181](https://github.com/dascritch/machincast/issues/181), `machincast.player.analysis`): at the start of each sound, when it reserves the next one and forecasts the upcoming sounds, the binary looks whether the next sound, then each of the upcoming sounds, and the sound that starts without having been reserved (the first, or after a cut), is a file without a full audit since the last modification of its file ([#401](https://github.com/dascritch/machincast/issues/401), [#646](https://github.com/dascritch/machincast/issues/646), `machincast.fingerprint.audited_since_modification`): no audit date (empty `audited_at`, even checked by a quick indexing), an audit date older than the modification date of the file, a file changed since (modification date or size), or a sound file without a measurement of its level (`properties` → `loudness`, [#642](https://github.com/dascritch/machincast/issues/642)).
	If so, it launches `Machin_indexer --full-audit --sound N`, with its own Python and its configuration, in a process detached from its session, without a window, and never waits for it: an indexer that crashes, or has not finished yet, neither delays nor blocks the playing.
	It logs it (`info`, `analysis of the next sound`); a command that cannot be launched gives the `analysis impossible` alert.
	This audit takes no lock: it happens even during a quick indexing or a full audit of the whole database ([§ 6](#6-indexing-binary)).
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
	The VU meter ([§ 8.1](#81-default-screen)) locks its source likewise.
	Without a lock, when the on-air device disappeared, WirePlumber linked the air to the default output, often the pre-listen.
	With the lock, as long as the device is missing, the channel stays playing (PLAYING), linked to nothing, without error, and its position no longer moves: the sound resumes where it was as soon as the device comes back.
	The guard of the stuck player therefore does not trigger.
	An output without a device (empty `audio.device`), PulseAudio, ALSA or dummy has no lock.

### 5.2 Writes

- `airplay`: one row per play, inserted at its start, then its end filled in (`ended_at`, `played_duration`, `without_incident`), through `machincast.player.saving` ([#17](https://github.com/dascritch/machincast/issues/17), [#674](https://github.com/dascritch/machincast/issues/674)).
	The artist and the title stay those of the moment of the play, even modified in the meantime.
	At start, before any action (`Broadcast.start`, `saving.close_unfinished`), Machin player closes the plays that a sudden stop left without an end: each ends at the latest at the end of its sound, if it has a duration, otherwise at its start, never after this start, without a false incident (`without_incident` false), with a `player interrupted` incident in the log: « “Café à minuit”, started on 2026-10-15 20:00:00, had no end: closed at the start of Machin player ».
	A short cut is not an incident (`without_incident` true); a playing interrupted by an error is.
- `log`: all the operations, normal ones as incidents, with the time of the clock of the binary.
	Kinds already logged: `start` (info), `stop` (info), `event start`, `event end`, `sequence start` and `sequence end` (info, [#153](https://github.com/dascritch/machincast/issues/153)), `clean cut` (info), `manual interruption` (info, [§ 4.9](#49-manual-interruption)), `advanced event` (info, [#257](https://github.com/dascritch/machincast/issues/257)), `expired sound` (info), `skipped element` (info), `reconnection abandoned` (info), `dead air` (alert; `silence` before [#291](https://github.com/dascritch/machincast/issues/291)), `event ended earlier` (alert), `inaccessible output` (alert), `state socket unavailable` (alert), `modified file` (alert), `file not found` (incident), `interrupted playback` (incident), `blocked playback` (incident, [#281](https://github.com/dascritch/machincast/issues/281)), `dead air in a sound` (incident, [#122](https://github.com/dascritch/machincast/issues/122)), `dropped stream` (incident), `stream resumption` (incident), `analysis of the next sound` (info) and `analysis impossible` (alert), [#181](https://github.com/dascritch/machincast/issues/181).
- Starts and ends on air ([#153](https://github.com/dascritch/machincast/issues/153), `Broadcast._note_on_air`): before each play that begins, and at the stop, the binary notes, at the info level and with the event, the end of the sequence then of the event that the play does not continue, then the start of its own.
	An event begins with its first play (`“Journal”, show, from 20:00 to 20:30`, `“Élections”, special, since 20:00`, `“Continue”, background programming, permanent`) and ends when a play of another event begins, cut included, or at the stop (`“Journal”`).
	A sequence (`“Pub”, in “Continue”`) begins with a play that does not follow the previous one an element further in the same sequence: a sequence that comes back at once starts again.
	The times are those of the air; dead air ends nothing.
	The simulation notes them likewise in its log.
- Starts and ends of the programs ([#341](https://github.com/dascritch/machincast/issues/341), [#342](https://github.com/dascritch/machincast/issues/342), `machincast.runs`): `Machin_indexer`, `Machin_maintenance-db`, `Machin_purge` and `Machin_player`, outside simulation, note in the journal and in the log, at each launch (`machincast.cli.launch`, `recording`), their start, kind `start` (info): `Machin_indexer 0.9.0, pid 4812: --full-audit`, then their end, kind `end`: `Machin_indexer, pid 4812: exit code 0`, at the info level for code 0, incident otherwise; an exception that interrupts the program gives code 1, Ctrl-C code 130. At start, if the previous one of the same program has no end and its process no longer runs (its pid no longer exists, or the start is from before that of the computer, `/proc/stat`), a `probable crash` incident notes it: `Machin_purge, pid 3920, started on 2026-11-03 12:00, did not log its end`, followed, if it left a crash report ([§ 2, Crash reports](#crash-reports)), by `; crash report <path>`.
	The purge and the maintenance write with the account that owns the database, the indexing and the player with their role; the player keeps its `stop` line (`stop requested`) at the stop by Ctrl-C or SIGTERM, and no longer notes a `start` line of its own ([#342](https://github.com/dascritch/machincast/issues/342)).
	A `systemctl stop` sends SIGTERM: the end is noted; a `kill -9`, the lack of memory or a power cut leave none, and the restart of the service notes the probable crash.
	Note nothing: `Machin indexer --sound N`, which `Machin player` requests before each sound; a launch with an invalid configuration, which does not know which database to reach; an unreachable database, which the journal says.
	`Machin maintenance-db --keep-open` notes its end before keeping its terminal open (`then`).
- `sounds.state`: switch to `expired` ([§ 4.5](#45-playable-sound)).

### 5.3 Output modules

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
A public module applies the hiding ([§ 4.8](#48-public-metadata-and-hiding)).

### 5.4 State socket

The binary exposes a Unix socket giving the interface: running state, current sound (start, duration, estimated end, progress), next sound (estimated start and end, duration, « sound » indicator), and the 5 upcoming sounds after it ([§ 4.10](#410-immediate-playlist)).

Implementation ([#20](https://github.com/dascritch/machincast/issues/20), `machincast.player.state`):

- **Path**: `player.state_socket` in the configuration; by default, with the broadcast service, `/run/machincast/lecture.sock`, in its runtime directory, when the account writes there (`machincast.service.shared_runtime`, [#381](https://github.com/dascritch/machincast/issues/381)): the socket is there as `0660`, in the `machincast` group, where the MachinCast account is, and the directory stays that of tmpfiles.d (`2770`); otherwise `$XDG_RUNTIME_DIR/machincast/lecture.sock`, or `/run/user/<uid>/machincast/lecture.sock` without this variable, whose directory is `0700` and the socket `0600`: only the account that broadcasts reads them.
	A socket already opened by another `Machin player` refuses the second broadcasting (exit code 1, « another Machin player is already broadcasting »); a socket left by a binary stopped abruptly is replaced.
	A socket impossible to create for another reason is logged (`state socket unavailable`, alert), and the broadcasting continues without it.
- **Protocol**: at connection, the binary sends the last state, then each new state, one JSON line in UTF-8 per state.
	It publishes at each change, and at least every second during a sound for the progress.
	A slow client or one that disconnects never hinders the broadcasting.
- **Requests** ([#104](https://github.com/dascritch/machincast/issues/104)): a client can send manual interruption requests ([§ 4.9](#49-manual-interruption)), one JSON line in UTF-8 per request: `{"command": "interrupt", "item": "sound"}`, or `"sequence"`, or `"event"`, or, to go back to the start of the sound or of the event on air, `"restart_sound"` or `"restart_event"` ([#366](https://github.com/dascritch/machincast/issues/366), without changing the version); and, after a skipped or restored session, or a card saved, deleted or restored ([#266](https://github.com/dascritch/machincast/issues/266)), `{"command": "reread_grid"}`, without another field ([#273](https://github.com/dascritch/machincast/issues/273), [§ 4.10](#410-immediate-playlist)); and `{"command": "advance", "event": 12}`, so that the published next event, of identifier 12, begins at once ([#257](https://github.com/dascritch/machincast/issues/257), [§ 4.9](#49-manual-interruption)), without another field, the identifier being an integer; `{"command": "regenerate"}`, without any other field, to draw again the next sound and the upcoming sounds even without a change of the grid ([#858](https://github.com/dascritch/machincast/issues/858)); `{"command": "cut_by_fallback", "event": 5}` and `{"command": "cut_by_feed", "feed": 2}`, to cut the air by the fallback event 5, or by the stream of feed 2 ([#323](https://github.com/dascritch/machincast/issues/323), [§ 4.9](#49-manual-interruption)), likewise.
	`{"command": "interrupt", "item": "restart_sequence"}` restarts the sequence on air, and `{"command": "insert", "sequence": N}` or `{"command": "insert", "bank": N}` inserts after the current sound the sequence N or a sound of the bank N ([#530](https://github.com/dascritch/machincast/issues/530)), and `{"command": "insert", "sound": N}` the sound N ([#675](https://github.com/dascritch/machincast/issues/675)), with, if needed, `"blank": "before"`, `"after"` or `"both"`, a blank of 5 seconds before what is inserted, after, or both ([#594](https://github.com/dascritch/machincast/issues/594), [§ 4.9](#49-manual-interruption)); another blank refuses the request.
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
| `upcoming` | list of objects | Sounds planned after the next one, in order, 5 at most ([§ 4.10](#410-immediate-playlist), [#228](https://github.com/dascritch/machincast/issues/228), without changing the version); empty without a next sound, during dead air and at the stop. Each has the fields of `next`. |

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

Fields specific to `current`: `start` (ISO 8601 date of the start of the play), `position` (seconds played), `progress` (from 0 to 1, `null` for a stream) and `public_text` ([#144](https://github.com/dascritch/machincast/issues/144)): what the public page shows of the play, hiding applied ([§ 4.8](#48-public-metadata-and-hiding)); `null` if the play is not yet in the airplay.
`next` and each sound of `upcoming` also have `public_text` ([#858](https://github.com/dascritch/machincast/issues/858)): what the public page will show of the sound, hiding applied, under the name of the event that will lend its own; absent in simulation, without a database.
`buffer` ([#351](https://github.com/dascritch/machincast/issues/351)): for the stream of a feed, its buffer, `{"level": 1.2, "target": 2.0}`, what it contains and its duration, in seconds; `null` otherwise.
Like `position`, it is not enough to republish the state.
`cut_by` and `cut_by_id` ([#169](https://github.com/dascritch/machincast/issues/169)): the internal name and the identifier of the event that will begin during the sound and cut it short ([§ 4.2](#42-transitions)), `null` if it will go to its end.
The cut is looked for at the start of the sound, until the start of its end crossfade; for a stream, until the end of its occurrence, and 12 hours at most.
The context of a sound (event, sequence, bank, public text) is read once per sound, not at each message.

Fields specific to `next` and to the sounds of `upcoming`: `blank_before`, 5.0, when an insertion requests a blank of 5 seconds before this sound, absent otherwise ([#594](https://github.com/dascritch/machincast/issues/594)); `estimated_start` (after the blank, if there is one; ISO 8601 date: at the start of the end crossfade of the previous sound if they overlap, at its end otherwise; at the moment of the cut if an event cuts the previous sound; after a stream, at the end of its event, or after its end crossfade without overlap; `null` after a sound whose end is unknown).
Their `estimated_end` is the moment of the cut if an event will cut the sound, otherwise its estimated start plus its duration.
Then `healthy` (indicator of [§ 4.6](#46--sound--sound): `true` or `false`, `null` for a stream, which is not tested automatically).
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

### 5.5 Simulation mode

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
	`--temporary`, which the Simulation tab of the interface passes, leaves its outputs out of the list of the created files ([§ 10](#10-installation-and-deployment), [#652](https://github.com/dascritch/machincast/issues/652)): run-time files, in the temporary directory of the tab.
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
	The artist and the title are masked there as on the public page ([§ 4.8](#48-public-metadata-and-hiding)), and the location of each file, given in all three, allows checking what is played (decided in review of [PR #95](https://github.com/dascritch/machincast/pull/95)).
	The HTML page lists the simulated alerts and incidents, then the plays, with their location.
	The alerts and incidents also go to the error output, prefixed with `simulation:`.

## 6. Indexing binary

`Machin_indexer` is triggered from the interface, through its menu ([§ 8.11](#811-menu), [#38](https://github.com/dascritch/machincast/issues/38)), in a separate process with the window of its log (`--window`, [#120](https://github.com/dascritch/machincast/issues/120)), or from a terminal.
A single quick indexing and a single full audit at a time on a database ([#401](https://github.com/dascritch/machincast/issues/401)): each holds the PostgreSQL advisory lock of its mode (`pg_try_advisory_lock`, `indexer.LOCKS`) during its whole run, and a second one of the same mode stops at once, without touching anything (exit code 3, `indexer.ONGOING_CODE`, [#455](https://github.com/dascritch/machincast/issues/455), `indexing refused: another quick indexing is running on this database`, or `another full audit`).
A quick indexing and a full audit therefore run together, and the audit of a named sound (`--sound`, the check of the interface) takes no lock.
Two scans that find the same new file only record it once: each recording and each attachment of the scan holds, for the time of its transaction, a third lock (`pg_advisory_xact_lock`, `directories.DIRECTORIES_LOCK`), which the other scan waits for.
An indexing can be stopped between two files; the work done is kept.
A cron or a systemd timer may be added later according to feedback from the field.

### 6.0 Indexing modes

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
	This is how `Machin_player` has the next sound analysed ([§ 5.1](#51-audio-playing)).

### 6.1 Check of the existing sounds (except streams)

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
	A new threshold therefore holds for the following full audits, including the last-moment analysis ([§ 5.1](#51-audio-playing)).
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
- A `disabled` or `expired` sound keeps its state; its defective file is reported anyway ([§ 3.1](#sounds), [#66](https://github.com/dascritch/machincast/issues/66)).
- Each decoding releases everything it opened: an indexing of thousands of files keeps no file descriptor open ([#149](https://github.com/dascritch/machincast/issues/149)).
- GStreamer decoder missing for a format: the check stops and says the packages to install, without changing the state of the sound, since the file has nothing to do with it.
- Modification date or size changed: new full check, update of the duration and of the tags, **without touching the fields edited by hand**.

### 6.2 Indexing of the directories of banks

- Recursive scan of each of the directories of each bank ([#9](https://github.com/dascritch/machincast/issues/9)), before the check of the sounds, in the same run: a new file, recorded in the `preview` state, is decoded right after, in quick indexing as in full audit.
- Formats: mp3, AAC in an MP4 container (`.m4a`) or raw in ADTS frames (`.aac`), ogg, flac, wav, recognised by the extension `.mp3`, `.m4a`, `.aac`, `.ogg`, `.flac` or `.wav`, whatever its case.
	AIFF (`.aiff`, `.aif`) is not supported ([#284](https://github.com/dascritch/machincast/issues/284)): GStreamer sometimes hangs at its start, without error nor sound, with 1.24 as with 1.28 (`decodebin`, 44 out of 1,000; `playbin`, 36 out of 300 in real time; [measurements](developpement/poste.md#measuring-the-hangs-of-gstreamer)).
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

#### Tags ([#8](https://github.com/dascritch/machincast/issues/8))

- The tags are read by GStreamer during the full decoding of the check, without another read of the file: ID3 (MP3), Vorbis comments (Ogg, FLAC), MP4 atoms (M4A), INFO chunk (WAV: artist, title, album, genre, year only).
- Mapping: artist ← artist; title ← title; `year` ← release date; `album`, `album_artist`, `genre`, `composer` ← tags of the same name; `label` ← organisation (Vorbis `ORGANIZATION`) or publisher (ID3 `TPUB`); `track` ← track number.
- The year comes from a date, or from a timestamp **without a time**: a timestamp with a time is a creation date, like the one that an M4A without a release date announces for its container, and never becomes the year of the track.
- Character set ([#826](https://github.com/dascritch/machincast/issues/826)): a text valid in UTF-8 is read as UTF-8, even in an ID3v2 tag that declares itself Latin-1; otherwise GStreamer reads it in the set of `GST_TAG_ENCODING`, which the indexer sets to ISO-8859-15 (`machincast.indexer.tags.prefer_fallback_charset`) without overwriting that of the operator.
	This holds for ID3v1, ID3v2 and the INFO chunk of a WAV; Vorbis comments, UTF-8 by standard, are not guessed, and an invalid text is ignored there with its tag.
- Texts conformed like those of the interface ([#108](https://github.com/dascritch/machincast/issues/108), [§ 8](#8-graphical-interface)), then ignored if they are empty, in favour of the next tag; artist and title truncated to 255 characters, the limit of the columns.
- For a sound file, the indexer keeps the artist, the title and the keys above in the image of the tags: a missing tag empties the field, unless it was edited by hand.
	The tags of a defective file are not read: the values in the database stay as they are.

### 6.3 Outputs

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

## 7. Machin wrapper

Bash script `Machin` ([#6](https://github.com/dascritch/machincast/issues/6)):

```
Machin [--config FILE] BINARY [OPTIONS…]
Machin logs [journalctl OPTIONS…]
Machin [--config FILE] tasks
Machin dev | dev-test [--scenarios NAME…] | dev-screenshots [DIRECTORY]
Machin -h | --help | --binaries
```

- `Machin BINARY` calls `Machin_BINARY` (`player`, `indexer`, `interface`, `maintenance-db`, `backup-db`, `restore-db`, `purge`, `grant-read`, `status`, `webserver` or `prepare`; English names since [#356](https://github.com/dascritch/machincast/issues/356), without compatibility with `lecture` nor `indexation`, nor with `intranet`, which became `webserver` since [#654](https://github.com/dascritch/machincast/issues/654)) passing it all the options that follow, intact, and ends with its exit code.
	The binary is looked for first in the venv of the project (`.venv`, next to the `bin/` directory of the wrapper, even called through a symbolic link), then in the `PATH`: the wrapper thus prepares the environment, without any need to activate the venv.
- `--config FILE` (or `--config=FILE`), placed before the binary, is passed to it, notably for the tests.
	Placed after the binary, it is passed as is.
- `-h` shows a minimal two-line help, `--help` the full help.
	The help of a binary is obtained with `Machin BINARY --help`.
- `Machin logs` follows live the journal of the playing service, `machincast.service` (`journalctl --unit=machincast.service --follow`).
	The options that follow are passed to `journalctl`, for example `--since "1 hour ago"`.
	The journal of a system service is only readable by the `adm` (to which the first account created at the installation of Ubuntu belongs) and `systemd-journal` groups: the account that uses MachinCast must be able to read it, so `install.sh` adds it to the `systemd-journal` group, which gives the reading of the journal without the administration privileges of `adm` (see [§ 10](#10-installation-and-deployment)).
- `Machin tasks` ([#455](https://github.com/dascritch/machincast/issues/455)) runs the due regular tasks, one after the other; the `machincast-tasks.timer` timer of the service runs it every quarter of an hour (see [§ 10](#10-installation-and-deployment)).
	Today, the daily task: `python -m machincast.schedule claim`, with the configuration; code 0, `Machin purge` then `Machin indexer --full-audit`, the purge in failure stopping the task; code 1, nothing.
	Other tasks can be added to it, and the periodicity of the timer can change, without touching the systemd units.
	It takes no argument; `--config FILE`, placed before, is passed to each task.
- `--binaries` lists the binaries, one per line; the completion uses it.
- Development computer ([#77](https://github.com/dascritch/machincast/issues/77)): `Machin dev` opens an interactive subshell in the MachinCast directory, which reads the `.bashrc` of the account, activates the venv, sets `MACHINCAST_DEV=1` and prefixes the prompt with `(MachinCast dev)`; `exit` leaves it, with its code.
	`Machin dev-test` runs, in the MachinCast directory, with the venv at the head of the `PATH` and `VIRTUAL_ENV` set, `ruff check --no-cache .`, `ruff format --no-cache --check .`, `mypy --strict src/`, `shellcheck -x` on the bash scripts, `pytest` then `bats tests/wrapper`.
	It runs them all, even after a failure, then shows a summary per tool.
	Without cache, ruff does not keep the verdict of a file whose import order depends on another.
	A missing tool counts as a failure, with a message that suggests `./install.sh --dev`.
	`Machin dev` takes no argument.
	`Machin dev-test --scenarios NAME…` ([#408](https://github.com/dascritch/machincast/issues/408)) keeps ruff, mypy and shellcheck, but only gives pytest the modules of the named features, preceded by those of `base`, `language`, `documentation` and `guide`, always run, each only once; a name is that of a file of `tests/features`, with or without `.feature` and its directory, and its module is the `tests/test_*.py` that calls `scenarios("<name>.feature")`. bats is only run if one of the names is `wrapper`; otherwise the summary says it is not run.
	`Machin dev-screenshots [DIRECTORY]` ([#128](https://github.com/dascritch/machincast/issues/128)) redoes the screenshots of the on-air guide in each of its languages ([#766](https://github.com/dascritch/machincast/issues/766)), in `doc/fr/captures` and `doc/en/captures`, or in the `fr` and `en` subdirectories of the given directory: `tests/screenshots.py`, run by the Python of the venv from the MachinCast directory, fills the test database with a demonstration in the language of the screenshots, opens the interface off screen at a fixed time, and saves each screen as PNG; it refuses `--config`, and never opens the production database.
- Exit codes: that of the binary, of `journalctl` or of the subshell of `dev`; for `tasks`, 0 if nothing was due or if everything succeeded, the code 3 of the indexer (an audit already running) included, otherwise that of the first failed task, or of `machincast.schedule` (2 without a state directory); 1 for `dev-test` if a tool failed or is missing; 2 for an incorrect call of the wrapper (unknown binary or option, `--config` without a file, argument given to `dev` or to `tasks`, to `dev-test` other than `--scenarios`, `--scenarios` without a name or with an unknown feature, more than one to `dev-screenshots`, `--config` with `dev-screenshots`); 127 if the binary, `journalctl` or the venv is not found.

- `Machin prepare` ([#372](https://github.com/dascritch/machincast/issues/372), `machincast.prepare`) is the first-steps preparation of a new installation: a graphical application independent of the interface, which writes into `machincast.toml` (`created_files`) and, for the scenarios that have banks, into the production database.
	Its assistant has three pages: the language of the services (`service.language`), the name of the radio (`metadata.public_text`, required), then the usage scenario.
	A scenario that has banks adds a fourth page, the directories of its banks, one per bank, which must all exist.
	It then creates, in the production database and with the role of the interface, its random banks, each on its directory, then the events of the scenario, their elements in the order and with the repetitions of the scenario: a permanent background programming that chains the banks, or, for syndication, events of feeds and fallbacks.
	The directories are only noted: no file is read or touched there.
	A directory chosen in a home directory (`machincast.access.personal_home`), which the broadcast service never reads, is flagged under the list, with the banks concerned: the assistant offers to place it elsewhere, for example in the home directory of the sounds, or to let `install.sh --service` move it there with the agreement of the administrator (`machincast.personal`).
	This flag does not block: `Machin prepare` never moves a sound ([#96](https://github.com/dascritch/machincast/issues/96)).
	After the scenario page, the assistant shows, in this order, those that the scenario needs: its options, the addresses of its feeds, the directories of its banks, then, for every scenario except « Skip the installation », the plugins that the scenario does not preselect and that are not already enabled (one box each, unticked), and the sound outputs.
	The sound outputs are the sound cards block of the preferences (`machincast.interface.sound_cards`): the output type, the on-air and pre-listen cards, each with its « Test » button; they are written in `audio.output`, `audio.device` and `audio.preview`.
	The air can be on the virtual output when a chosen plugin allows it (`virtual_output`), like the streaming of the « Webradio ».
	The « Minimal configuration » creates the « Music » bank and the « Background programming » event that plays it.
	The « Radio with a music thread » and the « Webradio » offer the same banks, random, normalised to −5 LUFS with a peak at −1 dBFS (setting of the bank of the `loudness_normalization` plugin), silences removed, from 1 to 15 minutes: « Station identifier » (without repetition, from 2 seconds to 1 minute), « Music heavy rotation », « Music normal rotation » and « Music rare rotation ».
	Only the station identifier and the heavy rotation ask for a directory; the other two banks fill up later.
	The « Background programming » event chains the typical rotation of [#119](https://github.com/dascritch/machincast/issues/119): station identifier, heavy, normal, heavy, rare.
	An options page precedes the directories: the night thread, from 22:30 to 6:30 every day, with its own « Music night rotation » bank (unticked by default), and the regular station ID (ticked by default): without it, the `timely_station_id` plugin is not enabled; with it, `machincast.toml` has `[plugins.timely_station_id] bank` on the bank of the identifiers, and the background programming, like the night thread, has the regular station ID.
	The « Radio syndication or transmitter modulation » enables `feed`, `loudness_normalization`, `public_title` and `timely_station_id`.
	A feeds page asks for the address of each, with its protocol (`http://`…).
	It creates three events: the background programming « Antenna feed », whose only element is the stream of the first feed; the fallback event « Fallback feed when the first feed is lost », with the stream of the second feed; the fallback event « Fallback music when the second feed is lost », with the « Music » bank and the regular station ID.
	Each event designates the next one as a fallback when a stream of its list is lost (`stream_fallback_event`).
	Its banks « Music » and « Station identifier » (without repetition, from 2 seconds to 1 minute) are normalised to −23 LUFS, peak at −1 dBFS, silences removed, and ask for their directory.
	The « Sound system for a venue » creates the banks « Musical mood », « Music to try » and « Announcements » (without repetition), and the « Ambiance » background programming: one announcement, two musical moods, one music to try, then two musical moods.
	The database is reached before `machincast.toml` is written: if it cannot be reached, nothing is written, the exit code is 1, and the installer runs `Machin prepare` again.
	A scenario (`machincast.prepare.scenarios.Scenario`) has a key, a name, a description, the plugins it preselects, its banks and its background programming; they are described in a Python file, which the installer edits by hand, and which the assistant reads.
	The six scenarios are « Skip the installation » (which writes nothing), « Minimal configuration », « Radio with a music thread », « Webradio », « Sound system for a venue » and « Radio syndication or transmitter modulation ».
	`plugins.enabled` keeps the plugins already enabled, then receives those of the scenario, without duplicates.
	On a new installation (no bank, event, sequence or sound), a resume page follows the language: the `machincast.toml` file and the backup of the database (`machincast.prepare.recovery`).
	The resuming resets the schema, restores the backup (`machincast.backup.restore`) and installs the file keeping the `[database]` of the computer.
	A page lists the bank directories whose active sounds are missing on the disk, without moving anything: no sound file is touched ([#96](https://github.com/dascritch/machincast/issues/96)).
	`Machin prepare --reset` empties the database and `machincast.toml` (except `[database]`), after the password of the installer if the service is installed.
	`Machin prepare --test` runs through the questions without writing anything, neither the database nor `machincast.toml`: it only says what would be created, and the resuming is played dry (the file is read, the backup is not restored).
	`--test` does not go with `--reset`.
	Without a graphical display, the exit code is 1.
- `Machin maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127), `machincast.maintenance`) maintains the production database, with the account that owns the database, without taking on a role: backup through `pg_dump --format=plain --no-owner`, in text SQL ([#922](https://github.com/dascritch/machincast/issues/922)), into a dated file of the backups directory, as `0600`, since it keeps the hashes of the passwords of the intranet ([#553](https://github.com/dascritch/machincast/issues/553)) (`backup.directory`, the home directory of the account by default, [#347](https://github.com/dascritch/machincast/issues/347); or `--backups`), which stops everything if it fails; missing migrations, then check that each role can be taken on (`pg_has_role(…, 'SET')`), a missing role being reported with the commands that authorise it; `VACUUM (ANALYZE)`.
	`--keep-open` keeps the terminal open once the maintenance is finished: the program reads the standard input until its end (closing of the terminal, `Ctrl-D`) or `Ctrl-C`, without reacting to Enter.
	Code 0 if everything is done, 1 otherwise.
	No backup is erased.
	The maintenance erases nothing from the database: that is the role of `Machin purge`.
- `Machin backup-db` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) does only the backup of the maintenance, `maintenance.back_up`, in the backups directory or that of `--backups`; code 0 if it is done, 1 otherwise.
- `Machin restore-db FILE` ([#347](https://github.com/dascritch/machincast/issues/347), `machincast.backup`) reimports a backup into the production database, with the account that owns the database, after three checks, which refuse it with code 1, without modifying anything:
	a present file, in text SQL, whose script creates the tables `_yoyo_migration`, `sounds` and `events` (`backup.recorded_migrations`), whether it was edited or not;
	no migration unknown to this version among those of the register of the backup, read in the `COPY` of this table: otherwise, a more recent version of MachinCast;
	an empty production database, without a relation in its `public` schema: a database is never overwritten.
	Then the script is replayed, translated line by line, by `psql --single-transaction --set=ON_ERROR_STOP=1`: a failure leaves the database empty; the objects go back to the account, with the privileges given to the MachinCast roles, which must exist on the server.
	A backup from before the renaming of Machin intranet as Machin webserver ([#654](https://github.com/dascritch/machincast/issues/654)) gives its privileges to `machincast_intranet`: only its privilege lines (`GRANT`, `REVOKE`, `ALTER DEFAULT PRIVILEGES`) go to `machincast_webserver` (`backup.Translation`, `admin_queries.FORMER_ROLES`), never the data of its `COPY`s.
	The migrations missing from an older backup are then applied (`maintenance.update_schema`).
	Code 0 if everything is done, 1 otherwise.
- `Machin purge` ([#268](https://github.com/dascritch/machincast/issues/268), `machincast.purge`) erases from the production database, with the account that owns the database, without taking on a role, what precedes the limit: the time of the launch minus `database.retention` days.
	The plays of the airplay whose last row precedes it, a play straddling it staying whole; the rows of the log; the sounds, banks, sequences and events whose `deleted_at` precedes it; the sounds in the `missing` state whose `missing_at` precedes it; the skipped sessions of a day that precedes it ([#273](https://github.com/dascritch/machincast/issues/273)), without counting them in the summary.
	A single transaction, which also writes its summary in the log (`purge`), announced on the standard output: « purge of database machincast, beyond 60 days (before 2026-10-21 12:00): 412 plays of the airplay, 37 lines of the log, 2 sounds, 1 bank, 0 sequence, 1 event erased ».
	No file nor directory is touched.
	Code 0 if the purge is done, 1 if the database is unreachable or refuses, nothing being then erased.
- `Machin grant-read` ([#381](https://github.com/dascritch/machincast/issues/381), `machincast.access`) gives the account of the broadcast service (`machincast.service.ACCOUNT`, `machincast`) the reading of the given paths, or, without a path, of the directories of the active banks and of the files added outside these directories, of the production database (`machincast_interface` role): through `setfacl`, `u:machincast:x` on the parent directories it does not cross, `u:machincast:rX` on the path, recursive with the default ACL `d:u:machincast:rX` for a directory.
	The permissions are computed like the kernel (`machincast.access.blocking`): owner, group and others of the mode, POSIX ACL (`system.posix_acl_access`), named entry of the account, groups of the account, mask.
	It refuses any change in a sensitive tree (`machincast.access.sensitive_tree`): a home directory (`personal_home`: `/home`, except `/home/machincast`, `/root`, that of any human account, links resolved) or a system tree (`SYSTEM_TREES`: `/etc`, `/bin`, `/sbin`, `/usr`, `/media`, `/mnt`, `/boot`…, and `/` itself); nothing is then changed.
	The home directory of the sounds, `/opt`, `/srv` and `/var` can receive a record library (`LIBRARY_TREES`): their root never changes and must already be crossable, and the system directories of `/var` (`VAR_SYSTEM`: `lib`, `log`, `cache`, `spool`…) stay sensitive; below, the reading is given.
	A directory of another account, elsewhere, is reported with the `sudo setfacl` command of an administrator.
	Code 0 when the service reads everything, 1 otherwise or without an account of the service.
	`--keep-open`, for the terminal that the interface opens.
	Nothing else changes: neither owner, nor permissions of the group and of the others, nor content ([#96](https://github.com/dascritch/machincast/issues/96)).
- `Machin banner` ([#517](https://github.com/dascritch/machincast/issues/517)) shows the banner of MachinCast: the logo in ASCII, its diamond in orange.
	On its right, on the first line, the version number; then, with the answers of `Machin status summary` ([#518](https://github.com/dascritch/machincast/issues/518)): the radio and the server (« Radio FMR · service »), « Machin player: running » or « stopped » and, when it broadcasts, « Now: … » and « Next: … », the current event and the next one.
	Without the `Machin_status` binary, only the version number is on the right, and the state of the service, read from its unit, is written under the logo.
	The colours only come on a terminal, never with `NO_COLOR`; `install.sh --service` installs `/etc/profile.d/machincast.sh` (`machincast.installation profile`), which runs it at each new interactive shell on a terminal, and `--remove-service` removes it.
	The same script puts, in bash, the state of Machin player at the head of the prompt ([#707](https://github.com/dascritch/machincast/issues/707)): « [ON AIR] » if it plays, « [stopped] » otherwise, brackets included in bright bold white on a red background, without colour with `NO_COLOR`.
	It is read again before each prompt (`PROMPT_COMMAND`, a single call to `systemctl show`) and does not change the rest of the prompt, which the `~/.bashrc` of the account sets after it; without the installed unit, the prompt stays that of the account.
- `Machin status` ([#518](https://github.com/dascritch/machincast/issues/518), `machincast.status`) answers with a line on the standard output, for a script, a status bar or a supervision.
	`Machin status`, alone, or `Machin status player`, says the state of Machin player: « running » when a broadcasting runs, under any account, « stopped » otherwise; a simulation is not a broadcasting.
	The exit code is 0 if it runs, 1 otherwise.
	`Machin status summary` ([#517](https://github.com/dascritch/machincast/issues/517)) gives, for the banner, a « key, tab, value » line per answer: `server`, `radio`, `player` and, when Machin player broadcasts, `now` and `next`; the unreachable database only removes these last two.
	`Machin status server` says « service » when the broadcast service is installed, « test » otherwise.
	`Machin status radio` gives the name of the radio, `metadata.public_text`.
	`Machin status event --now`, or `Machin status event` alone, and `Machin status event --next` give the current event and the next one, « {start} → {end}: {private name} », at the times of the computer in the `HH:MM` format.
	A permanent background programming has neither start nor end: the start time is the one at which it took the air, when the event before ended, and the end time the one at which it will be interrupted, by the start of the next one ([#518](https://github.com/dascritch/machincast/issues/518)).
	They are looked for in the week before and the week after; « `--:--` » says the one that is not there.
	The events come from the grid of the production database, read with the `machincast_interface` role: a skipped session is skipped, but an event advanced or ended by hand, which only the playing service knows, is not.
	Without an event, nothing is written and the exit code is 1; 3 if the database is unreachable; 2 for an incorrect call.

Bash completion (`bash-completion/Machin`): binaries, `logs`, `dev` and `dev-test`, `--scenarios` after `dev-test` then the features of `tests/features` and `wrapper`, options of the wrapper, files after `--config`, options of a binary read in its help, common options of `journalctl` after `logs`.

The wrapper is not copied into the venv: in development, it is called through `bin/Machin`.
`install.sh` installs the wrapper and the completion for the whole system (see [§ 10](#10-installation-and-deployment)).

## 8. Graphical interface

Python, PySide6 (Qt 6.10.2, version of Kubuntu 26.04 LTS).

**Style of the desktop** ([#728](https://github.com/dascritch/machincast/issues/728), `machincast.interface.desktop_style`): under KDE (`XDG_CURRENT_DESKTOP`), the interface is drawn by the Qt plugins of the system, the style (Breeze, or the one that the account chooses) and the theme of Plasma, `plasma-integration`: menus, hovering, spacing, font, icons and file selector are those of the KDE applications.
The Qt of PySide6, installed by pip, does not look for them in the system: `desktop_style.install` adds their directory to its own (`/usr/lib/<architecture>-linux-gnu/qt6/plugins`), last, before the application is created.
They are linked to the internal ABI of Qt, which changes with each patch release: they are only used with the exact version of the Qt of PySide6, which `pyproject.toml` sets to that of Kubuntu: the system must have `libQt6Core.so.6.10.2`.
With another version, they would prevent the interface from opening: it then keeps Fusion, the style of Qt, and the journal says so (« KDE style not loaded: the system does not have Qt 6.10.2 »).
The other desktops keep Fusion; `QT_STYLE_OVERRIDE=Fusion` forces it under KDE.
**Hovering** (`machincast.interface.row_hover`): in a table chosen by rows, hovering tints the whole row, and not only the cell under the mouse; Fusion draws none.
**Titled blocks** (`machincast.interface.sections`, which `forms.align` calls), expandable or not, under any style: without a frame; their title, on the left, in the font of the other texts, then a line up to the edge, like the sections of the KDE applications; Breeze would centre this title, and enlarge it.
The one that has the focus is underlined, in the highlight colour of the theme.
An expandable block has the arrow of the style before its title, downwards expanded, to the right collapsed; a summary longer than the block is cut with « … », without widening the screen.
On the On air tab, vertical lines separate « Current sound », « On air » and « Next sound », and their titles have no line (`untraced` property of the .ui screen).
The other boxes keep the title of their style.
**Forms** (`machincast.interface.forms`): a heading is level with the text of its field, even one that is higher or followed by a button; checkboxes as headings are aligned on the left, one below the other.
The headings of the current sound and of the next sound are also aligned on the left; elsewhere, the style places them, on the right under KDE.
**Tabs** (`machincast.interface.tab_widget`): the title of the open tab is only underlined if the tab bar received the focus from the keyboard.

**Conformation of the texts** ([#108](https://github.com/dascritch/machincast/issues/108), `machincast.conformation.conform`): the names (internal and public) of the events, sequences, banks and feeds, the artist, the title and the music metadata of the sounds typed in a card are conformed at saving: every Unicode space (tab, line break, non-breaking space, thin space…) becomes a simple space, the leading and trailing spaces are removed and two never follow each other; the control characters, the variation selectors, the special characters (U+FFF0 to U+FFFF), the private-use characters, the unassigned characters and the zero-width spaces (U+200B, U+FEFF) are deleted.
Nothing else is changed: accents, non-Latin scripts and emoji stay as they are.
Paths and addresses never are.
A card compares conformed texts: a text read again as it is in the database, not conformed, is not a modification.

**Intent of the actions** ([#294](https://github.com/dascritch/machincast/issues/294), `machincast.interface.intents`): a button, a menu entry, general or contextual, or the answer of a question starts with ➕ when it adds rows to a table (« ➕ Add sounds… », « ➕ Add to banks… », « ➕ Add » of the choice), with ➖ when it removes some (« ➖ Remove the element », « ➖ Remove from banks… », « ➖ Remove anyway »), with ❌ when it deletes a card, or confirms it (« ❌ Delete… », « ❌ Delete »).
The emoji is in the text, followed by a space: its colour is that of the emoji font of the computer, without a tint of its own, Qt not colouring part of the text of a button.
The titles of the windows and of the questions have none (`Action.title`, `without_intent`).

### 8.1 Default screen

- Current time.
- State of the playing binary (running or not).
- A single table of the sounds, in the order of time ([#617](https://github.com/dascritch/machincast/issues/617)): the next 5 ([§ 4.10](#410-immediate-playlist)), those on air, in playing colours, then the last 10 past plays of the airplay ([#244](https://github.com/dascritch/machincast/issues/244)); the airplay over several hours is in its own tab.
- Current sound highlighted: address of a stream, start time, total duration, estimated end time, time left, in a cartouche; for a file, its timeline, the cartouche in its middle.
- Right next to it, the next sound: address of a stream, estimated start and end times, duration, « healthy » indicator.
	The current sound and the next sound share the width of the screen equally, on either side of the on-air column ([#24](https://github.com/dascritch/machincast/issues/24)); a title or an event name that is too long wraps (asked in review of [PR #106](https://github.com/dascritch/machincast/pull/106)).
- For a stream, duration and end time shown as unknown.
- VU meter and bargraph of the sound output (unavailable with the ALSA output).

Implementation ([#23](https://github.com/dascritch/machincast/issues/23), `machincast.interface.default_screen`):

- **State, current sound and next sound**: from the state socket ([§ 5.4](#54-state-socket)), through `machincast.interface.state.StateClient`, a `QLocalSocket` in the event loop of Qt.
	Without a socket, or when it closes, the playing binary is « Stopped » and the client retries the connection every second.
	An unreadable message is reported on the error output and ignored.
- **Coloured status** ([#495](https://github.com/dascritch/machincast/issues/495), `machincast.interface.broadcast_status`): the state of the broadcasting permanently has a 2 px border, red (`#c62828`) when the broadcast service is installed, green (`#2e7d32`) without it, for a trial broadcast.
	« Broadcasting » also takes this background, and the white or black text whose WCAG 2 contrast ratio with it is the greatest.
	The title of the window is « MachinCast », followed by the indicator of the On air tab (🟩 or 🟥) when broadcasting and during dead air on air, by « ⛶ » when stopped, then by the name of the radio, `metadata.public_text`; both follow the state of the service and that of the broadcasting (`MainWindow.show_status`).
- **Indicators of the areas** ([#793](https://github.com/dascritch/machincast/issues/793), `DefaultScreen._show_marks`): the title of the on-air column starts with the indicator of the window title (`DefaultScreen.mark_on_air`, [#322](https://github.com/dascritch/machincast/issues/322)): « ⛶ » without broadcasting, « 🟩 » broadcasting without the service installed, « 🟥 » with it.
	« Current sound » starts with « 🟥 » when the broadcast plays a sound, « ⛶ » otherwise; « Next sound », with « 🟥 » when it has already started, fading in under the current sound (its estimated start has passed), « ⛶ » otherwise.
- **Airplay**: the ongoing play or plays, then the last 10 past ones, even old (`airplay.LAST_LIST`, [#244](https://github.com/dascritch/machincast/issues/244)), in the table of the sounds.
	Read in the database with the role of the interface (`machincast.interface.airplay.read_airplay`), at opening, then only when the socket announces another current sound (or none) than the one the table knows.
	Never in a loop.
	Each reread says so (`DefaultScreen.reread_airplay`), and the open Airplay tab is read again too.
	Artist and title always shown: the interface is private.
- **Collapsible frame** ([#244](https://github.com/dascritch/machincast/issues/244), `machincast.interface.expandable`): « Sounds: the next 5, on air, and the last 10 » collapses with a click on its title, like the frames of the cards; expanded by default, collapsed it stays so for the account, in the settings of the views (`accueil/encarts-replies`, `expandable.retain_in`).
- **Airplay tab** ([#244](https://github.com/dascritch/machincast/issues/244), `machincast.interface.airplay_tab.AirplayScreen`): closed at launch, unique, it opens through « View → Open the Airplay tab » and closes with its cross; its icon is that of the airplay.
	At the top, « Last hours », from 1 to 744 (a month), 12 by default: the number of hours shown, remembered for the account (`onglet-airplay/heures`).
	**Archives** ([#629](https://github.com/dascritch/machincast/issues/629)): on the left, « Today », checked at first; unchecked, it replaces « Last hours » by two moments, « From » and « To » (`since`, `until`, `AirplayScreen.period`), shown in ISO 8601 (`yyyy-MM-ddTHH:mm`), first the last hours until now.
	The start goes from now minus the expiry duration (`database.retention`, beyond which Machin purge erases the airplay) to now; the end, from the start to now, and follows the start if it goes beyond it.
	The table shows the plays started between them, the end included until the last second of its minute (`read_airplay(..., until=)`), the start and the end of each play as date and time, separated by a space as everywhere in the interface (`display.dated_hour`, `2026-10-16 18:00:00`); the export does likewise (`read_plays(..., until=)`), under the proposed name `airplay-YYYY-MM-DD-HHMM-YYYY-MM-DD-HHMM.csv`, the title of the HTML page « Airplay from 2026-10-15 19:00 to 2026-10-16 19:00 ».
	Checking « Today » again goes back to the last hours; the two moments are not remembered.
	The table has the columns of the airplay of the On air tab, in the same order (`onglet-airplay` view), from the most recent to the oldest; double-click towards the cards and « Pre-listen… » on right click, as in the On air tab.
	It is read again at opening, at each setting, when the On air tab reads its airplay again, and with F5.
	**Filter and sort** ([#393](https://github.com/dascritch/machincast/issues/393)): like the Incidents tab, a « Filter… » field at the top only keeps the plays one of whose columns contains the text, without capitals nor accents (`FilterWithoutAccents`, on top of the model), and a count, « n plays », or « n plays out of N » with a filter.
	A click on the title of a column sorts it, by a sort key (`SORT` role, `_sort_keys`): the start and the end by their moment, an ongoing play last for the end; the duration in seconds, an ongoing play before the others; the other columns by their text without accents.
	At opening, no column is sorted: the order is that of the database, from the most recent to the oldest.
	The right click and the double-click follow the row, sorted or filtered.
	« Export… » reads again in the database the plays shown (`outputs.read_plays`, with `depuis`), and saves them in the format of the chosen filter (`dialogs.choose_export`, `machincast.interface.export_airplay`), under the proposed name `airplay-YYYY-MM-DD-HHMM-12h.csv`, which receives the extension of the format if it does not have it: an export never replaces a sound file ([#96](https://github.com/dascritch/machincast/issues/96)).
	Each format gives the private and public information of the play: the artist, the title and the location, and the public text as the public page shows it, hiding of the configuration applied ([§ 4.8](#48-public-metadata-and-hiding)):
	- **CSV** (« CSV spreadsheet »): UTF-8 with BOM, separator `;`, header `start;end;duration;artist;title;public_text;location;event;sequence;bank;without_incident`, `yes` or `no` for `without_incident` ([#367](https://github.com/dascritch/machincast/issues/367)), times and durations like the CSV of the broadcasting ([§ 5.3](#53-output-modules)), from the most recent to the oldest;
	- **HTML** (« HTML page »): a standalone page, without JavaScript, with a table of the same columns, « Incident » at `yes` for a play that had one;
	- **M3U** (« M3U playlist »): `#EXTM3U`, then from the oldest to the most recent, like the .pls, for each play that has a location: `#EXTINF:` its broadcast duration (`-1` unknown) and its artist and title, its public text as a comment (`# public text: …`), and its location.

	The status bar says where the export is saved (« Airplay exported to … »), or why it was not.
- **Unknowns**: a stream has its duration and its progress « unknown », and its « healthy » indicator « not tested ».
	A stream that ends with its event has as schedule « 19:00:00 → 20:00:00 (end of the event) », and the time left until this end ([#242](https://github.com/dascritch/machincast/issues/242)); without an event end, « 19:00:00, unknown duration », and the estimated start of the next sound is « unknown ».
- **Layout** ([#144](https://github.com/dascritch/machincast/issues/144)): at the top, the time alone, to the second, in the font of the clocks, DSEG7 Classic in bold italics ([#732](https://github.com/dascritch/machincast/issues/732), `display.counter`), the date of the day as a tooltip (asked with [#191](https://github.com/dascritch/machincast/issues/191)), the public text of the current sound in quotes (`public_text` field of the socket, `—` without text) and the state; then the event on air and its hours (« from 20:00 to 22:00 », « since 19:00 » without end, « permanent » for a background programming).
	The banner only shows these values, without a label: the tooltip of the state says « State of Machin player », that of the event « Event on air » ([#191](https://github.com/dascritch/machincast/issues/191)).
	Played in the name of another event ([#399](https://github.com/dascritch/machincast/issues/399), `lender` fields of the socket, `DisplayedSound.shown_event`), the event of a sound reads « Continue, in the name of “Matinale” », in the banner, for the current sound, the next one and the upcoming sounds.
	For an upcoming sound, the loan is the one that the scheduler reads at the time it will begin (`Scheduler.lender_at`, [#858](https://github.com/dascritch/machincast/issues/858)): it carries the name of the show before the loan begins, not only once on air.
	Each sound has, one line per information, its event, its sequence, its bank (`—` without), its schedule on one line (« 20:00:00 → 20:03:34 (3:34) », « 20:00:00, unknown duration » for a stream) and, for a stream only, its location ([#344](https://github.com/dascritch/machincast/issues/344)), which matters when the stream falls, and, under it, for the stream of an ongoing feed, its **buffer** ([#351](https://github.com/dascritch/machincast/issues/351)): a bar filled with what it contains, « 1.2 s out of 2 s » (`buffer` field of the socket), hidden for any other sound; for the stream of an audio input, ongoing or next, in its place, « Input » and the VU meter of the input ([#625](https://github.com/dascritch/machincast/issues/625), `InputLevel`, `DefaultScreen.input_levels`), which listens to it like that of the settings of the service, its device as a tooltip, or says that it is not found; « Test the stream » is not offered there; that of a file, technical information, is copied with a right click.
	The right click on the current sound (`DefaultScreen.ongoing_menu`) and on the next one (`next_menu`, after its entries), on a row of the upcoming sounds, of the airplay of the On air tab or of the Airplay tab (`default_screen.line_menu`, after « Pre-listen… ») ends with the location (`display.offer_location`): « Copy the location » (clipboard of the desktop) and « Open the folder » (`dialogs.open_folder`, the file browser, without modifying anything) for a file, « Copy the URL of the feed » for a stream.
	The location of a row of the airplay is the one copied at the play (`airplay.location`): a row of a sound deleted since only has it; an absolute path is a file, the rest the address of a stream (`display.is_stream_location`).
	Nothing without a known location.
	The time left for the current sound, without a label, to the started second: « 3:05 left », in a cartouche, its digits in the font of the clocks, in bold ([#732](https://github.com/dascritch/machincast/issues/732), [#793](https://github.com/dascritch/machincast/issues/793), `machincast.interface.cartouche`), on a background that keeps it readable: in the middle of the timeline of a file (`Timeline.legend`), alone for a stream, which has neither timeline nor progress bar (`DefaultScreen.ongoing_cartouche`).
	**Refresh** ([#801](https://github.com/dascritch/machincast/issues/801)): the hour, the time left and the countdown of the next sound are refreshed every tenth of a second, on a precise timer (`REFRESH`); while broadcasting, the time left starts from the position of the last state of Machin player, moved on by the time passed since on the clock of the interface (`DefaultScreen._show_rest`): its states, published about every second, only set it right again, and no second is skipped.
	**Countdown of the next sound** ([#793](https://github.com/dascritch/machincast/issues/793), `DefaultScreen.countdown`): while broadcasting, « starts in 0:08 », in a cartouche, in the middle of the timeline of a file, alone for a stream (`DefaultScreen.next_cartouche`), when at most `interface.next_countdown` seconds are left before its estimated start (10 by default, from 0 to 60), or always (`"always"`); it moves on with the clock, and disappears at the start of the sound.
	The preferences of the interface set it, « Interface » page: « Countdown of the next sound », an « always » box or a slider from 0 to 60 seconds, by the second.
- **Timelines** ([#230](https://github.com/dascritch/machincast/issues/230), `DefaultScreen._show_timeline`): a file, ongoing or next, has the timeline of the pre-listen ([§ 8.3](#83-details-screen-of-a-sound), `machincast.interface.timeline`), not interactive (`Timeline(interactive=False)`): no click, drag nor key asks for a position there, and it does not take the focus.
	It shows the cursors of the pre-listen, which cannot be taken ([#934](https://github.com/dascritch/machincast/issues/934), `Plan.sliders`, `Timeline.show_sliders`, `Timeline(locked=True)`): the played start and end, large red brackets, the end of the fade-in and the start of the fade-out.
	On the right of the timing of the sound, `DefaultScreen._show_gain` shows, for a file, the applied gain (`properties` → `applied_gain`, read with the plan, `Plan.gain`) in signed dB, « Gain +2.3 dB », if it is not zero, in a separate field (`ongoing_gain`, `next_gain`) aligned to the right of the timing line, under the icon buttons ([#941](https://github.com/dascritch/machincast/issues/941)).
	A stream has no timeline: its cartouche is in its place.
	Timeline and cartouche are at the head of each sound, above its title: the two timelines are at the same level, and the content of the two sounds packs upwards.
	The on-air VU meter takes the whole height of its column that its lights leave it, the one the timelines give to the row of the sounds.
	Its plan is the one the broadcasting plays (`read_plan`): silences removed if the sound or the bank that provided it (`bank_id` of the socket) enables the detection, crossfades according to the rules of this bank, then the default crossfades of the preferences, and positions of the fades of the preferences ([#234](https://github.com/dascritch/machincast/issues/234)), like `machincast.shared.fades.crossfade`; the tooltip of a crossfade that does not come from the sound says where it comes from (« imposed by the bank », « of the bank », « default »).
	It is read once per sound and per bank, not at each published state; an unreachable database leaves the timeline without a plan, with its waveform.
	The playhead of the current sound follows `position`, counted from the start of its playing, which the silences and the position of the fade-in place ([§ 5.1](#51-audio-playing), [#234](https://github.com/dascritch/machincast/issues/234)); that of the next one has none, except during a crossfade: the outgoing sound then stays on the left and the incoming one, which is already playing, is on the right with its playhead, and the sound after it at the head of the upcoming ones ([#955](https://github.com/dascritch/machincast/issues/955)).
	This playhead, which the fade only lets be read for a few seconds close to the start, is emphasized: thicker than that of the current sound.
	Any playhead stays inside the frame of the timeline, even at 0 seconds.
	The waveform is computed in the background, once per sound and per file: that of the next sound still serves when it goes on air; a 100 ms timer polls it as long as a computation is ongoing, and only those of the two sounds shown remain.
	The two computations of the On air tab run one after the other, that of the ongoing sound first, so that the interface does not freeze when it opens ([#943](https://github.com/dascritch/machincast/issues/943)).
	The file is that of the `location` of the socket: a file not found from the computer of the interface says so on the timeline.
- **Table of the sounds** ([#228](https://github.com/dascritch/machincast/issues/228), [#617](https://github.com/dascritch/machincast/issues/617), `DefaultScreen._fill_sounds`): a single table, in the frame « Sounds: the next 5, on air, and the last 10 », in the order of time, the oldest at the bottom:
	- the next 5 sounds (`UPCOMING`), the furthest at the top: the next sound announced, then those that the socket publishes after it (`upcoming` field); they follow each published state, and disappear during dead air and when stopped;
	- the sound or sounds on air, the plays of the airplay without end, in playing colours ([#793](https://github.com/dascritch/machincast/issues/793), `_on_air_colours`, instead of the red border of [#617](https://github.com/dascritch/machincast/issues/617)): « Start », « End », « Duration » and « Incident » in white on red (`ON_AIR_RED`, « Start » since [#858](https://github.com/dascritch/machincast/issues/858)), « Artist », « Title », « Event », « Sequence » and « Bank » in inverted colours, the text of the table as background and its background as text; without a « LIVE » label ([#674](https://github.com/dascritch/machincast/issues/674), removed by [#678](https://github.com/dascritch/machincast/pull/678));
	- the last 10 finished plays of the airplay, from the most recent to the oldest.
	The table never goes back before the last launch of Machin player, its `start` line of the log (`airplay.last_launch`, [#674](https://github.com/dascritch/machincast/issues/674)): with the service stopped or just launched, nothing from before appears there.
	It is read again at each change of state of Machin player (stop, start, dead air) and of current sound, at the start and at the end of the playing of a sound, never in a loop.
	Machin player writes the end of a play after announcing the next sound, or at the end of a fade: as long as a play on air is not the current sound (`DefaultScreen.stale_plays`), the table is read again every 2 seconds (`AIRPLAY_RECHECK`), 15 times at most after each change (`AIRPLAY_RECHECKS`, [#793](https://github.com/dascritch/machincast/issues/793)).
	Each row carries its sort (`KIND` role: `coming`, `on_air`, `played`).
	The table is not sorted: the order of time is the only one.
	Its columns are those of the airplay: start and end, estimated for an upcoming sound (`ongoing` for a sound on air), duration, artist, title, event, sequence, bank, « Public name broadcast » ([#858](https://github.com/dascritch/machincast/issues/858), what the listeners read or will read of the play, hiding applied: for a past play, `DisplayedPlay.public_text`, computed by `outputs.shown_text` with the `[metadata]` configuration; for an upcoming sound, the `public_text` field of the state socket), and « Incident », `yes` for a play that had one, `not healthy` for an upcoming sound whose file caused a problem ([§ 4.6](#46--sound--sound)); they are set and remembered like those of any table (`Colonnes`, `accueil-sonores` view).
	A double-click on the artist or the title, the event, the sequence or the bank opens its card; the right click on a row offers « Pre-listen… » of its sound, then its location (`DefaultScreen.sounds_menu`).
	The table takes the height that the current and next sounds leave it, and packs down to 2 rows on a small screen, with a scroll bar.
- **Listen to the next sound** ([#223](https://github.com/dascritch/machincast/issues/223)): on the « Healthy » row of the next sound, « Pre-listen », on headphones, emits `DefaultScreen.requested_preview` with the sound, like a double-click on its timeline (`Timeline.double_clicked`, emitted by a non-interactive timeline; a single click no longer opens it, [#732](https://github.com/dascritch/machincast/issues/732)); inactive without a next sound.
	For a stream, « Test the stream connection » precedes it: the test of the card of a sound ([§ 8.3](#83-details-screen-of-a-sound), `StreamTrial`) on the `location` of the socket, whose result is written below, and stays as long as this stream is the next sound.
- **Right click on the current sound** ([#366](https://github.com/dascritch/machincast/issues/366), `DefaultScreen.ongoing_menu`): the « Restart », « Skip », « Insert after this sound » and « Cut » submenus of the « Broadcast » menu ([§ 8.11](#811-menu), [#530](https://github.com/dascritch/machincast/issues/530), `interruption.OnAirMenu`), then, after a separator, its location ([#344](https://github.com/dascritch/machincast/issues/344)).
- **Right click on the next sound** ([#257](https://github.com/dascritch/machincast/issues/257), `DefaultScreen.next_menu`, `interruption.offer_to_next`): on the « Next sound » frame, « Pre-listen… » of the next sound, if there is one; « Skip to this sound », the `sonore` interruption ([§ 4.9](#49-manual-interruption)), active with a sound on air and a next sound, its tooltip naming them (« “Spot”, at once: “Café à minuit” stops »); « Advance “Journal”, planned on Wednesday 21 October at 12:00 », according to the `next_event` field of the state socket, active except when stopped, its tooltip giving its end (« It begins at once, above the grid, until its end, at 12:30 »).
	Without a next event, the entry is called « Advance the next event », inactive: « No next event within seven days »; when stopped, both entries are: « Machin player is not broadcasting ».
	Chosen, an entry sends its request at once, without a question (`DefaultScreen.requested_skip`, `DefaultScreen.requested_advance`, `advance_request`); the status bar announces it: « Skip to the next sound requested. », « Advance of the event “Journal” requested. », or « Advance impossible: Machin player does not answer on its state socket. » Between the skip and the advance, the cuts of the « Broadcast » menu ([#323](https://github.com/dascritch/machincast/issues/323)): the submenus of the « Broadcast » menu ([#530](https://github.com/dascritch/machincast/issues/530)), active and named as in the menu (`interruption.offer`, `DefaultScreen.requested_interruption`, `DefaultScreen.requested_fallback`).
- **Cut** ([#169](https://github.com/dascritch/machincast/issues/169)): a sound that an event will cut (`cut_by` field of the socket) has as schedule « 20:00:00 → 20:02:00 (cut by “Journal”, out of 3:34) », or « … (cut by “Flash”, unknown duration) » for a stream; its bar fills from its start to the cut and says « 1:30 left before “Journal” ».
	The next sound announced is that of the event, at the moment of the cut.
- **Cards** ([#144](https://github.com/dascritch/machincast/issues/144)): a button on the right of the title of each sound, and one on the right of its event, of its sequence and of its bank, emit `DefaultScreen.opened(kind, identifier, name)`, which the window handles like an opened list row; they are inactive without a sound, and those of the event, of the sequence and of the bank without their identifier in the published state (`event_id`, `sequence_id`, `bank_id`).
	In the airplay, a double-click on the artist or the title opens the card of the sound, on the event, the sequence or the bank that of the element; elsewhere, or on an element deleted since, it does nothing.
	The « Incident » column only says `yes` for a play that had one.
- **On-air VU meter** ([#24](https://github.com/dascritch/machincast/issues/24), `machincast.interface.monitor`, `machincast.interface.vu_meter`): a vertical « On air » column, between the current sound and the next sound.
	Per channel, the VU, average level (RMS), as a full bar, from -60 to 0 dBFS, green, orange beyond -12 dB, red beyond -3 dB; on top, the peak bargraph, lighter, and a marker that keeps the highest peak for 2 seconds.
	The left and right channels, named « L » and « R » below, are separated by the scale in dB, graduated from 0 at the top to -60 at the bottom (0, -6, -12, -20, -30, -40, -50, -60); a number that would overlap a more important number is not written (0 and -60 first, then -20, -6, -12, -40, -30, -50).
	A sound that is not stereo has its scale on the right.
	Two lights, written small: above the VU meter, « Clipping », lit as soon as a peak reaches -1 dBFS, and for 3 seconds; below, « Dead air », lit after 5 seconds at -50 dBFS or less on all the channels.
	Lit, a light is filled with its tint, its text in black or white; off, its text has the colour of the others, without background ([#978](https://github.com/dascritch/machincast/issues/978), `default_screen.light_style`).
	The « Clipping » light is hidden through the preferences (`interface.clipping`, [#191](https://github.com/dascritch/machincast/issues/191)); the VU meter always shows the peaks, and « Dead air » stays shown.
	- Monitoring port: the levels are read on the on-air device (`audio.device`), without asking anything of Machin player.
		With PipeWire, `pipewiresrc` on its node, which captures its output (`stream.screenshot.sink`), locked on it ([#345](https://github.com/dascritch/machincast/issues/345)): never listening to another device; with the broadcast service, on the PipeWire of the service, which the interface reaches through its socket, `/run/machincast/pipewire-0` (`fd` property, `machincast.service.connect_pipewire`, [#381](https://github.com/dascritch/machincast/issues/381)): that of the session does not see the on-air card; an account that does not reach it, outside the `machincast` group or from a session opened before joining it, says so under the lights (« Unavailable: the PipeWire of the broadcast service does not answer… »); with PulseAudio, `pulsesrc` on its « .monitor »; on the « dummy output » entry of a PipeWire or PulseAudio output, the virtual card « MachinCast dummy on air » where Machin player plays the air ([#400](https://github.com/dascritch/machincast/issues/400), `Audio.monitored_on_air`); on the dummy output of the tests, and on the « dummy output » entry of an ALSA output, a GStreamer test signal.
		The port is captured in stereo (`audio/x-raw,channels=2` filter): without a constraint, `pipewiresrc` and `pulsesrc` settle for one channel.
		The pipeline (port, `audioconvert`, `level`, `fakesink`) plays nothing; its bus is polled every 50 ms by a Qt timer.
	- Unavailable ([#497](https://github.com/dascritch/machincast/issues/497), `DefaultScreen._grey_out`): the whole on-air column, VU meter, scale and lights, greys out, without a text that jostles the window; the reason is the tooltip of the column and of the VU meter, which takes that of its port again when the listening comes back.
		A reason that calls for an action (`Unavailable.action`: ALSA output, on-air device to fill in, PipeWire of the service unreachable) is also announced, once, in the status bar (`DefaultScreen.unavailable_action`).
		With the ALSA output, which has no monitoring port, or without an on-air device, the VU meter is unavailable, without error nor new attempt.
		A port that does not open, or that closes, is reported with the GStreamer error, then reopened every 5 seconds.
		A port that gives no more reading for 3 seconds (`monitor.FREEZE_DELAY`), since its opening or its last reading, without error nor end, is frozen ([#311](https://github.com/dascritch/machincast/issues/311)): this is what a PipeWire stream does on returning from a locked session and a screen switched off.
		It is stopped, its levels erased, the VU meter greys out, with the tooltip `Unavailable: the monitoring port has given nothing for 3 seconds.`, and the port is reopened likewise.
		A slowed port ([#627](https://github.com/dascritch/machincast/issues/627)) gives less than half the expected readings over 2 seconds (`SLOW_WINDOW`, `SLOW_RATIO`), its last less than half a second ago (`SLOW_SILENCE`): under PipeWire, the listening to the air that opens and closes on its card makes dropouts on the port of the monitor (ERR column of `pw-top`), which then only gives part of the sound, smaller and smaller.
		It is reopened 0.6 seconds later (`REOPENING`), without being said unavailable, and the log notes it; at most 3 times in a row (`SLOW_REOPENINGS`), a window at the right rate resetting the count.
		A single port waits at a time ([#346](https://github.com/dascritch/machincast/issues/346)): a stopped port has half a second to release its device (`monitor.RELEASE`, `Pilot.released`); otherwise, no other opens, the VU meter greys out, with the tooltip `Unavailable: the previous monitoring port has not closed yet.`, and retries every 5 seconds.
		An audio server that no longer answered otherwise left, at each attempt, a thread, a pipeline and their descriptors: after a few hours of locked session, the interface had no descriptors left, and its process stayed loaded after the unlocking.
	- Paused ([#346](https://github.com/dascritch/machincast/issues/346), `machincast.interface.screen_saver`): when the session is locked or the screen saver active, `ActiveChanged` signal of `org.freedesktop.ScreenSaver` on the session bus, which KDE and GNOME emit, the monitoring port is closed, the lights switched off, and the VU meter greys out, with the tooltip `Paused: session locked or screen saver active.`, without a new attempt, even if the preferences change the air; at the end of the sleep, it is reopened.
		Without a session bus nor screen saver, the VU meter is never paused.
	- The tooltip names the listened port; the preferences that change the air change it at once.
		A click on the VU meter, available, listens to the air in the pre-listen window ([§ 8.3](#83-details-screen-of-a-sound)).
		The closing of the interface stops the capture.
- **Launch**: `Machin_interface` connects to the database before opening its screen.
	Without a database, or without a privilege on it, it shows an error window (`machincast.interface.error.UnreachableDatabaseWindow`, asked in review of [PR #106](https://github.com/dascritch/machincast/pull/106)): the interface is not usable and why, an invitation to read the installation document of the MachinCast directory, in the language of the session (`INSTALL.md`, section « When something goes wrong », in English), with a button that opens this document, and the PostgreSQL error in detail.
	Then it stops with code 1. The window is only shown if a graphical display can show it (`DISPLAY`, `WAYLAND_DISPLAY` or `QT_QPA_PLATFORM`, except the invisible platforms `offscreen` and `minimal`); otherwise, only the message of the error output remains.
	The texts specific to Qt, like « Show Details… », are in French (`machincast.interface.application`).

### 8.2 Search and navigation

- List screens with search for the sounds, the banks, the sequences and the events, leading to the detail screens.

Implementation of the lists ([#26](https://github.com/dascritch/machincast/issues/26), `machincast.interface.lists`, `machincast.interface.window`):

- **Tabs**: the window has one tab per screen, decided with the ticket: On air (the default screen, « Accueil » until [#322](https://github.com/dascritch/machincast/issues/322); its title carries 🟩 as long as the broadcast service is not installed, 🟥 as soon as it is, [§ 8.1](#81-default-screen)), open at launch, then the Calendar of the grid, fixed tab ([§ 8.2](#82-search-and-navigation), [#307](https://github.com/dascritch/machincast/issues/307)), then one list per type, in the order of the search: Events, Sequences, Banks, Sounds; then the Feeds ([§ 8.13](#813-stream-feeds)); finally the Incidents ([§ 8.6](#86-incidents-screen)).
	The lists of the Sounds and of the Feeds do not open at launch ([#180](https://github.com/dascritch/machincast/issues/180), `TabManager.open_list`): the « View » menu opens them, or brings them back to the foreground; they close, and a closed list is kept, with its filter and its sort.
	The other fixed tabs do not close.
	**Opening and moving** ([#405](https://github.com/dascritch/machincast/issues/405)): a tab opens on the right of the open tab, the one from which it is opened (`TabManager.add_tab`): a card on the right of its list, a list on demand, the search, the simulation or the airplay on the right of the tab one was on.
	As in Firefox, the tabs opened from the same tab are arranged in the order of their opening: each after the last one opened from it, if it is still open and on its right, otherwise directly on its right (`_place_from`, `last_opened`).
	An already open tab comes back to the foreground without changing place.
	Closing the open tab, with its cross, Ctrl+W, « Cancel the changes » or a card that closes after « Save », goes back to the tab shown just before it, if it is still open, otherwise to the one before ([#632](https://github.com/dascritch/machincast/issues/632), `TabManager.visited`): a saved card gives control back to the list or the calendar from which it was opened; closing another tab does not change the open tab.
	A middle click on the label of a tab closes it like its cross, a fixed tab staying open ([#854](https://github.com/dascritch/machincast/issues/854), `tab_manager.MiddleClose`).
	During the construction of the window and the reopening of the remembered tabs, they are added at the end (`appending`), then take the remembered order again (`_order_tabs`): the remembered tabs swap their places among themselves, and a tab absent from the remembered order keeps its own.
	The tabs are moved with the mouse (`QTabWidget.setMovable`), except the On air tab, which comes back to the head (`TabManager.moved_tab`); the shortcuts, the tooltips and the « Tabs » menu follow the new order, remembered with the tabs.
	The first 12 tabs have the shortcuts Shift+F1 to Shift+F12, according to their rank ([#192](https://github.com/dascritch/machincast/issues/192), `TabManager.create_shortcuts`): Shift+F1 is always the On air tab; opening or closing a tab shifts the following ones, and the tooltip of each tab gives its shortcut.
	The shown title of a tab has at most 40 characters ([#398](https://github.com/dascritch/machincast/issues/398), `TAB_TITLE`, `short_title`): beyond, it is cut and ends with « … », and its tooltip gives the whole title above the shortcut; the whole title stays in the tab (`QTabBar.tabData`, `TabManager.full_title`).
	The **Tabs** menu, between View and Broadcast, lists the open tabs in their order, with their icon, their whole title and their shortcut shown after a tab character (without being that of the entry); the open tab is checked there, and choosing an entry opens it.
	It is read again at each opening (`TabManager.list_tabs`).
	It ends with a separator, then **Close all closable tabs** ([#405](https://github.com/dascritch/machincast/issues/405), `TabManager.close_closable`): from left to right, the cards, the lists on demand, the search, the simulation and the airplay (`_closable`), never the fixed tabs; a modified card asks the question of its closing, and « Keep editing » stops there, it and the following ones staying open.
	The entry is inactive without a tab to close.
	Ctrl+PageUp and Ctrl+PageDown go to the tab on the left and on the right, without looping, Ctrl+Home to the first, the On air tab, and Ctrl+End to the last ([#318](https://github.com/dascritch/machincast/issues/318)): shortcuts of the window, they win over the widget that has the focus, single-line field and table included (`TabKey`, an application filter that does not let the widget claim these keys); the tab bar of Qt, which looped, no longer receives them.
	Ctrl+W closes the open tab, if it is one of those that close (`_closable`), like its cross, closing question included; Ctrl+S saves the open card, if it is modified, and leaves it open; Ctrl+Enter (Ctrl+Return and Ctrl+Enter, of the numeric keypad) saves it then closes it, a card without modification simply closing, a refused card staying open; Ctrl+Shift+T reopens the last closed tab ([#428](https://github.com/dascritch/machincast/issues/428), `TabManager.close_current`, `save_current`, `save_and_close_current`, `reopen_last`).
	Ctrl+Escape (`key_hints.CANCEL_AND_CLOSE`, `TabManager.cancel_and_close_current`, [#529](https://github.com/dascritch/machincast/issues/529)) closes the open card without saving it nor asking anything; on another tab, nothing.
	Holding Ctrl or Alt alone for a second (`key_hints.HOLD_DELAY`) shows as an overlay the shortcuts that start with this key (`machincast.interface.key_hints.KeyHints`): on each visible button that has some, its Qt shortcut or those attached to it (`key_hints.attach`: Ctrl+S and Ctrl+Enter on « Save », Ctrl+Escape on « Cancel the changes » of a card), and, in a box at the bottom right, those of the active entries of the menus.
	Releasing the key, pressing another, even taken by a shortcut, or leaving the window, hides them.
	A closed tab that can be reopened is remembered, for the time of the session, among the last 5 (`RECENTLY_CLOSED`, `TabManager.closed`), by its key, its whole title and its kind; it leaves them when it is reopened, by any path; the card of a deleted element does not enter it, nor that of an element not yet saved, without a key.
	Every tab is added and removed through `TabManager.add_tab` and `TabManager.remove_tab`, which renumber them.
	The open tabs are remembered from one launch to the next ([#321](https://github.com/dascritch/machincast/issues/321)): at the accepted closing of the window (`TabManager.retain_tabs`), the settings of the views of the account (`vues.ini`) keep the key of each tab, in order (`onglets/ouverts`: `on_air`, `calendar`, `list:feed`, `incidents`, `search`, `simulation`, `airplay`, `card:<kind>:<id>`, the kind in English, `sound`, `bank`, `sequence`, `event` or `feed`; the French keys from before [#368](https://github.com/dascritch/machincast/issues/368), `antenne`, `liste:Feeds`, `fiche:banque:12`…, are still read), and that of the active tab (`onglets/actif`); a card not yet saved, or that of a deleted element, has no key.
	At launch (`reopen_tabs`), each remembered tab reopens as through its menu, or through the opening of its card; a card whose element is no longer in the database, or has `deleted_at`, is forgotten, noted in the log, without a question.
	Then the active tab comes back to the foreground; without it, the On air tab.
- **Zebra tables** ([#412](https://github.com/dascritch/machincast/issues/412), `machincast.interface.zebra`): each table, tree or list of the interface alternates its rows (`alternatingRowColors`, set in the `.ui` files and for the tables created in the code: search, simulation, airplay), separate windows included; the drop-down lists and the completions, not.
	The alternate background (`QPalette.AlternateBase`) does not come from the theme, often too close to the background to be seen (#f7f7f7 on white for Fusion): it is the background (`Base`), mixed by steps of 0.5 % with the text colour (`Text`), up to a contrast of 1.12:1 with the background (`VISIBLE`, WCAG contrast).
	The mixing stops before the text goes below 4.5:1 on it (`READABLE`, RGAA criterion 3.2, WCAG 1.4.3); a theme whose text already does not reach this contrast keeps a single background.
	`install`, at the creation of the application (`application.application`), sets it for each group of the palette (active, inactive, disabled), without freezing the other colours, which follow the theme; it is recomputed at each change of the palette (`paletteChanged`), switch from light to dark included.
	The past part of each day of the grid, painted with the alternate background, becomes more visible.
- **Icons of the kinds** ([#215](https://github.com/dascritch/machincast/issues/215), `machincast.interface.icons`): each kind has its monochrome icon, drawn for MachinCast (SVG in `src/machincast/interface/icons/`): a quaver for a sound, a sheet and its bullet list for a sequence, a folder for a bank, a watch for an event, a calendar for the grid, a crystal ball for the simulation.
	It takes the text colour of the theme (`QPalette.WindowText`), light or dark, at the creation of the element that carries it.
	It designates the kind everywhere: tabs of the lists, of the cards (a new card included), of the grid (« Calendar ») and of the simulation; entries of the « View » menu that open them; « Type » column of the search; kind column of the relations of the card of a sound; « Card… » buttons of the On air tab, for the current sound as for the next one (sound, event, sequence, bank).
	The tabs of the On air tab, of the incidents, of the search and of the feeds have none.
	A `.ui` screen never takes an icon of the theme of the computer for a kind; only « Folder… » (`folder-open`) and « Pre-listen… » (`audio-headphones`) of the card of a sound keep one, since they do not designate a kind.
- **Columns and order**: after the `⚠️` column of the anomalies, except for the feeds: events (name, public name, priority, start, end, the time alone for a recurring event, [#668](https://github.com/dascritch/machincast/issues/668), recurrence, next broadcast, anomaly: « empty event », [#140](https://github.com/dascritch/machincast/issues/140), or « fallback not local », a fallback that calls a stream, [#403](https://github.com/dascritch/machincast/issues/403), `queries.lists.EVENT_CALLS_STREAM`), from the highest priority to the lowest; sequences (name, public name, anomaly: « empty sequence », [#138](https://github.com/dascritch/machincast/issues/138)); banks (name, public name, mode, do not repeat, first directory in alphabetical order); sounds (artist, title, type, state, duration, location; the durations of a bank are not reported there, [#210](https://github.com/dascritch/machincast/issues/210)), by artist then title; feeds (name, address, number of streams that follow it), by name.
	A click on a column title sorts, by the `lists.SORT` role of each cell: its text, or the key the row gives (`Line.sorts`).
	The priority of the events is sorted by importance, breaking ([#402](https://github.com/dascritch/machincast/issues/402)), special, show, background programming, fallback, never by alphabetical order (`lists.IMPORTANCE`, [#272](https://github.com/dascritch/machincast/issues/272)).
	The time columns are sorted in the order of time ([#302](https://github.com/dascritch/machincast/issues/302)): the duration of the sounds by its seconds, a file not yet measured after the known durations (`WITHOUT_DURATION`), a stream last (`AFTER_ALL`); the start and the end of the events by their moment, without a date last; their recurrence by the rank of its days, from the first day of the week to the last, without recurrence last (`WITHOUT_DAY`); its days are read there in this order ([#762](https://github.com/dascritch/machincast/issues/762)).
	The next broadcast of an event ([#670](https://github.com/dascritch/machincast/issues/670), `interface.next_broadcast`) is the first moment it is on air according to the schedule of the calendar (`grid.plan`), over eight weeks (`HORIZON`): a skipped session does not count, nor a session that a higher-priority event covers; an event that a plugin has played by another, like a show of the alternation plugin, takes the occurrences that the latter gives it (`grid.substitutions` point).
	It reads « 2026-10-23 07:00 », « on air » for an event that already is, and nothing for a fallback or without a broadcast before eight weeks; it is sorted in the order of time, « on air » first.
	On right click on its cell, only, « Reschedule the next broadcast… » (`MainWindow._next_broadcast_menu`, `List.item_menu_column`) moves this single session, like « Move this session… » of the calendar (`calendar.move_session`): the choice of the moment shows at the top a calendar reduced to the week of the session (`Calendar.show_week_of`).
	The entry is inactive, with its tooltip, for a permanent background programming, without a session (« A permanent background programming has no session to move »), for an event already on air (« Already on air ») or without a broadcast before eight weeks (« No broadcast within eight weeks »).
- **Anomalies** ([#138](https://github.com/dascritch/machincast/issues/138), [#327](https://github.com/dascritch/machincast/issues/327)): a row in anomaly (`Line.anomaly`) has its explanation as a tooltip on all its cells.
	The lists of the events, the sequences, the banks and the sounds (`Source.anomalies`) have, on the far left, the `⚠️` column (`lists.ANOMALY_COLUMN`, tooltip « Anomaly: the line has a problem, which its tooltip tells »): ⚠️ on a row in anomaly, nothing otherwise, sortable; the column of the names no longer carries an icon.
	Are in anomaly: an empty sequence or event; a bank without a non-deleted `active` sound (`BANK_WITHOUT_ACTIVE_SOUND`), or otherwise that contains a `corrupt` or `unsupported` sound (`bank_to_sounds_in_anomaly`, which counts them); a `corrupt` or `unsupported` sound (`SOUND_IN_ANOMALY`).
	The list of the feeds does not have this column; the count adds « of which n in anomaly », among the rows that the filter keeps.
- **Filter**: the rows one of whose columns contains the text, without taking into account capitals nor accents (`FilterWithoutAccents`); a count « n sounds out of N ».
- **Sounds by pages** ([#383](https://github.com/dascritch/machincast/issues/383), `Source.paged`, `PagedSounds`): the list of the sounds only keeps in memory the rows read, by pages of `interface.table_rows`; the table asks for the next one when reaching its bottom (`canFetchMore`, `fetchMore`, through a `QIdentityProxyModel`).
	The next page starts after the last sound shown, in the order and the filter of the moment (`queries.lists.sound_page_after`, `row_number()`), not at its rank through `OFFSET`: a sound that the indexer adds or removes during the reading neither repeats nor skips a row ([#567](https://github.com/dascritch/machincast/issues/567)); a sound already shown is not taken again.
	The sort and the filter are therefore done in the database, on all the sounds, and read the first page again: each column is sorted like the sort of the table on its shown texts (`lower(…) COLLATE "C"`, the state and the type by their translated text, the duration by seconds, then the files not yet measured, then the streams, the anomaly last), then in the order of the database; the filter searches in the artist, the title, the location and the shown duration, without capitals nor Latin accents (`translate` through the table that `without_accents`, `ACCENTED`, `PLAIN` gives), and in the translated texts of the type, the state and the anomaly.
	With a filter, the page is of `lists.SEARCH_ROWS` (500) rows, whatever `interface.table_rows`: the search does not fill the table with thousands of rows at once ([#857](https://github.com/dascritch/machincast/issues/857)).
	The count, « n sounds out of N, of which A in anomaly », comes from the database.
	« Export this table… » first reads all the rows that pass the filter, as for the cards (`Columns.before_export`).
	The other lists, small, stay whole in memory.
- **Multiple selection** ([#114](https://github.com/dascritch/machincast/issues/114), `machincast.interface.groups`): the lists of the sounds and of the banks select several rows (Ctrl, Shift); the others, only one.
	The right click offers the actions on the selection, or on the only clicked row if it is not part of it.
	Each action asks for confirmation (`dialogs.confirm_action`), runs in one transaction, reads the list again and announces in the status bar what really changed; an abandoned choice or a refused confirmation changes nothing.
	- Sounds: **Enable**, **Disable** (a sound in preview stays in preview), **➕ Add to banks…** (choice among all, each sound at the end of each bank, without duplicate), **➖ Remove from banks…** (choice among those where one of the sounds appears; the positions close up; a file of a directory of the bank will come back to it at the next indexing), **Request a full audit** (files only, [§ 6.0](#60-indexing-modes)).
		The State column of a marked sound says « active, audit requested ».
	- Banks: **Request the full audit of their sounds**, and the hiding of the artist and of the title of their sounds: **Hide**, **Show**, or **inherited from the sound** (`banks.hide_metadata`).
		« Duplicate » only applies to a single bank.
- **Reading**: in the database, with the role of the interface, each time the tab opens; never in a loop.
	The filter is kept.
- **Columns** ([#207](https://github.com/dascritch/machincast/issues/207), `machincast.interface.columns.Columns`): every table of the interface, list, search, incidents, airplay of the On air tab and of its tab, simulation and tables of the cards, is a named view (`liste-sonores`, `recherche`, `fiche-banque-sonores`…).
	Its columns have a free width, the last one stretching to the edge when the table provides for it, and adjust to their content at each read (model reset, rows added or reordered) and when the table shows or changes size: never through the `ResizeToContents` mode of Qt, which ignores the content when the vertical header is hidden.
	A column widened with the mouse stops the adjustment for the view.
	The titles are moved by dragging them; the right click on the titles opens the menu of the columns: one box per column, in the shown order, the last shown inactive, then « Reset the columns », which goes back to the original order and columns and readjusts.
	The layout (`QHeaderView.saveState`) is kept per view, for the account, in `$XDG_CONFIG_HOME/machincast/vues.ini` (`~/.config` by default), never in `machincast.toml`; a layout kept for other columns is forgotten, and the sort of the view is not taken from it.
	The right click in the table ([#329](https://github.com/dascritch/machincast/issues/329), `Columns.table_menu`) offers the entries of the row, which the table gives (`Columns.line_menu`), then, after a separator, « Export this table… »: the chosen file (`columns.choose_file`, `<view>.csv` proposed, `.csv` added if it is missing, never a sound file, `protection.check_writing`) receives the table as it is shown (`Columns.in_csv`): the titles and the cells of the shown columns, in the shown order, and the shown rows, in the order of the sort, only the top-level rows of a tree; separator « ; », UTF-8 with BOM.
	The status bar of the window says « Table exported to … » or « Export impossible: … ».
- **Detail**: a double-click or Enter on a row emits `MainWindow.requested_detail(kind, identifier)`, and opens the card of the element ([§ 8.5](#85-details-screen-of-an-event), [§ 8.12](#812-details-screen-of-a-sequence), [§ 8.4](#84-details-screen-of-a-bank), [§ 8.3](#83-details-screen-of-a-sound)).
- **Creation**: a list can have a creation button (`Source.new`, `List.requested_creation` signal); the lists of the events, the sequences, the banks and the sounds have it: « New event », « New sequence », « New bank » and « New stream ».
	The list of the sounds also has « ➕ Add files… » and accepts drops of files (`Source.files`, `List.requested_addition` and `List.dropped_files` signals); a list in a choice of elements has neither.
- Global search field, results as one types in the order: events, sequences, banks, sounds.
	A dedicated results screen.

Implementation of the global search ([#27](https://github.com/dascritch/machincast/issues/27), [#105](https://github.com/dascritch/machincast/issues/105), `machincast.interface.search`):

- **Tabs** ([#502](https://github.com/dascritch/machincast/issues/502)): « Search », which closes; several open at a time.
	**View → Search…** or Ctrl+F always opens a new tab, the cursor in its field, except on a still empty search, where the cursor only goes (`MainWindow._open_search`).
	Each tab is titled with its text, « Search: jingle », as one types (`SearchScreen.title`).
	Its key, `search:` followed by its text (`SearchScreen.key`), reopens it as is: closed, through Ctrl+Shift+T or the menu of the closed tabs; open, at the next launch, with its results.
	A search remembered by an earlier version, `search` or `recherche`, reopens empty.
- **Searched fields**: the internal name and the public name of the events, the sequences and the banks; the artist and the title of the sounds, never their location.
	The text is searched from 2 characters (`MINIMUM`), anywhere in the field, without taking into account capitals nor accents (`translate()` and `lower()` in the database, `lists.without_accents` for the typed text); `%`, `_` and `\` are searched as they are.
	Below, the count says « Type at least 2 characters. ».
- **Order**: events, sequences, banks, sounds; in each type, by name, without taking into account capitals.
	A sound is named « artist – title ».
- **Without suggestions**: the field does not offer suggestions under it, judged impractical in use; the table follows the typing.
- **Results table**: Type, Internal name, Public name, Status columns (the state of a sound); `PAGE` (500, `lists.SEARCH_ROWS`) rows at a time, the next page being read on reaching the bottom of the table (`SearchScreen._scrolled`, `queries.search.found` with `OFFSET`) ([#857](https://github.com/dascritch/machincast/issues/857)).
	The count says « no result », « 1 result », « N results », or « first N results out of T » when the limit cuts the table.
	A double-click or Enter on a row opens the card of the element, without touching the typed text.
- **Copy** ([#129](https://github.com/dascritch/machincast/issues/129), `SearchScreen.copy`, `machincast.interface.clipboard`): several results can be chosen (Ctrl, Shift); Ctrl+C, or « Copy » on right click, copies them, whatever their kind, into the clipboard of the lists of elements.
- **Insert after the current sound** ([#675](https://github.com/dascritch/machincast/issues/675), `SearchScreen.line_menu`, `BroadcastControl.insert`): on right click on a sequence, a bank or a sound, like the « Insert after this sound » submenu of the « Broadcast » menu; the `insert` request goes to Machin player and the status bar announces it, « Insertion of the sound “Jingle” after this sound requested. ».
	Inactive without a sound on air, with the tooltip « Nothing on air »; an event is not inserted.
	The table does not offer « Paste ».
	A bank only pastes the sounds of it, an event or a sequence its sounds, banks and sequences (no sequence in a sequence); a copied event is set aside everywhere (« Set aside, an event is not an item of a playlist: … »), and the card says what it sets aside.
- **Reading**: in the database, with the role of the interface, at each keystroke, at the opening of the tab and with F5; never in a loop.
	A database error is shown instead of the count.
- Calendar view (day, week) showing at the same time the airplay (what was actually broadcast) and the planned events.

Implementation of the calendar ([#36](https://github.com/dascritch/machincast/issues/36), [#118](https://github.com/dascritch/machincast/issues/118), `machincast.interface.calendar`):

- **Tab**: « Calendar », fixed tab, right after the On air tab, open at launch and without a close button ([#307](https://github.com/dascritch/machincast/issues/307), `MainWindow.calendar`); It only exists if a non-deleted event has a start or an end, or once called by « Open the Time grid tab » of the « View » menu, which opens it or brings it back to the foreground ([#882](https://github.com/dascritch/machincast/issues/882), `TabManager.show_calendar`, `MainWindow._check_empty_screens`).
	It is read again when its tab comes to the foreground, at each change of period and with F5; never in a loop.
- **Views**: week, from the first day of the week to the last, Monday or Sunday according to `grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762), `Calendar.realign` when it changes), or day, at the choice of a drop-down list, « Day » or « Week » ([#326](https://github.com/dascritch/machincast/issues/326), `Calendar.view`); at the top left, « Today », then « ◀ Before » and « After ▶ », whose tooltip says « Previous week », « Next week » (or « Day … »), up to 28 days after today, and not before the first day of the expiry duration of the preferences, today minus `database.retention` days ([#269](https://github.com/dascritch/machincast/issues/269)): a period is shown as long as it touches this range.
- **Title of the period** (`calendar.Title`): next to « After ▶ », too long for the bar, it ends with « … » rather than widening the window, and its tooltip gives it whole.
	The bar has two rows ([#978](https://github.com/dascritch/machincast/issues/978)): the moment shown (navigation, title, view, zoom), then what is shown of it (boxes of the priorities, names of the blocks); the title is thus whole in a window of 1024 pixels.
	When there is little room, that of a week does without the names of the days, « Week from 19 to 25 October 2026 », before being cut (`calendar.Title`, [#728](https://github.com/dascritch/machincast/issues/728)).
- **Typical week** ([#757](https://github.com/dascritch/machincast/issues/757), `machincast.interface.typical_week`, `calendar.typical_blocks`): a third view, « Typical week », shows the whole grid over an undated week, each recurring event on its days and hours, even fortnightly or monthly, with its recurrence under its name (« Every week » otherwise); a slot in alternation gives way to its shows, side by side, each with its rule; no airplay, no skipped sessions, no one-off events, nor the permanent background programming; « Today », « ◀ Before » and « After ▶ » are inactive there, as are the context menu and the click on a free hour; a double click opens the card.
- **Names of the blocks** ([#666](https://github.com/dascritch/machincast/issues/666), `Calendar.titles`, `block_name`): a drop-down list, at the end of the second row, « Private view » (by default), the name of the event, or « Displayed titles », its public name, or its name without a public name; the choice is remembered for the account, with the settings of the views (`calendrier/titres-affiches`).
	A name stays within its block, never sliced ([#978](https://github.com/dascritch/machincast/issues/978), `machincast.interface.block_label`): too long, it ends with « … »; in a block lower than a line, it shrinks down to 8 pixels, and disappears below; the tooltip gives it whole.
	It is black or white, the most readable on what lies under it, on air or faded, in a light or a dark theme (`calendar.name_colour`).
	In week view, the days before the first are veiled in grey, their name greyed out, without block nor band (`Calendar.outdated_days`); the airplay is not read before the first day.
	A period entirely from before, after a duration shortened in the preferences, goes back to that of the first day at its rereading.
	Switching to day view shows today if it is in the shown week, otherwise its first day.
- **Start of the day** ([#756](https://github.com/dascritch/machincast/issues/756), [#787](https://github.com/dascritch/machincast/issues/787), `machincast.shared.week`, `week.opening`, `grid_day`): a day runs from 0 h to 24 h, or from `grid.day_start`, 2 h, 4 h or 6 h, to the same hour the next day; a night of programming thus reads in one piece, with the evening before it: a show from 23 h to 1 h stays one block in its day, when it starts at 4 h.
	The hours of the left column start from this hour (« 04:00 » to « 03:00 », `Grid.hour_labels`); the grid still opens on 07:00, and keeps the hour of its top edge when the start changes.
	Today, in bold, and the line of the current time (`Grid.now_line`) are those of the day of the calendar: at 2:30, the day before, when the day starts at 4 h; « Today » and the day view too.
	A click on a free hour of the night offers the event on the day after that of its column; the skipped sessions follow their blocks.
	A display setting only: a show set on Monday at 2 h, when a day starts at 4 h, is drawn in Sunday's column, and its tooltip, its card and the grid still say Monday at 2 h.
	The start chosen in the broadcast service settings, « Grid » page, applies at once (`Calendar.realign`).
	Zoom of the hours ([#326](https://github.com/dascritch/machincast/issues/326)): the « 🔍 » list, at the end of the first row, shows 4, 8, 12 or 24 hours in the visible height of the grid (`calendar.ZOOMS`, « 12h view » at opening, the grid on 07:00); an hour is the visible height shared between these hours, at least `MINIMAL_HEIGHT` points (`Calendar.hour_height`), and follows the size of the window.
	Shift + wheel, in the grid, goes to the neighbouring zoom, upwards closer (`Calendar.zoom_in_notch`); the wheel alone scrolls.
	The zoom keeps the hour at the top of the grid.
- **Planned**: each occurrence of an event, recurrences included (`machincast.shared.grid.plan`, which follows the rules of `active_event`).
	A block is solid where its event would be on air, faded where another hides it (higher priority, or permanent thread that gives way).
	An occurrence without end is drawn until the next start of an equal or higher priority, at the latest at the end of its day of the calendar, midnight or the hour at which a day starts ([#756](https://github.com/dascritch/machincast/issues/756), `plan(…, day_start)`); what plays is computed with this end.
	An occurrence of 24 hours or more and a permanent background programming go into the whole-day band, between the name of the day and the hours; an occurrence that goes past the start of a day gives one block per day.
	Blocks that overlap are placed side by side, each at the first free column of their group.
	The fallback events, outside the grid, are not there.
	A deleted event ([#267](https://github.com/dascritch/machincast/issues/267)) keeps its occurrences started before its deletion, stopped at it (`read_grid(…, deleted_list=True)`, `grid.plan`), until the purge erases it; its tooltip says « Deleted on Tuesday 20 October at 08:00: the rest is no longer planned » ([#269](https://github.com/dascritch/machincast/issues/269)).
- **Broadcast**: the airplay, in narrow bands on the right of each day, on the background of the past.
	The successive plays of the same event make one band; a play without end lasts until the next play, or until now for the last one, ongoing.
	An event erased from the database is named « Deleted event ».
- **Priorities**: one box per priority (« Special », « Show », « Background programming »), all checked at opening, shows or hides its blocks and its bands; a square in the colour of its blocks (`COLOURS`, `colour_square`) precedes its name, and its tooltip names the colour (« Show or hide the shows, in blue », [#293](https://github.com/dascritch/machincast/issues/293)); what plays does not change.
	The airplay of a deleted event is always shown.
	A breaking event ([#402](https://github.com/dascritch/machincast/issues/402)), which is not scheduled, has no box: its blocks and its airplay, in purple (`#c48cf0`), are always shown, like the airplay of a fallback event.
- **Hover**: the tooltip of a block gives the event and its public name, its priority, its hours, its recurrence and what plays of it; that of a band, its hours to the second and its number of plays.
- **Double-click** on a block or a band: the card of its event ([§ 8.5](#85-details-screen-of-an-event)).
- **Skipped sessions** ([#273](https://github.com/dascritch/machincast/issues/273)): the right click on the block of an upcoming session of a recurring event, which is not deleted, offers « Skip this session », « Skip the sessions until… » and « Move this session… »; the second makes one choose the last day, from that of the session (`dialogs.choose_day`, Enter validates, Escape abandons), and skips the sessions of the event until it, included, those already skipped staying so (`grid.sessions`).
	A skipped session stays drawn, hatched, in the « skipped » state; it plays nothing, hides nothing, is clicked like a free hour, and its tooltip says « Skipped session: “Reinstate this session” on right click ».
	The right click on it, as long as it is upcoming, offers « Reinstate this session », refused if an event of the same priority has taken its place (`grid.overlap`): « Session of “Matinale” of Thursday 22 October not reinstated: it would overlap “Vacances” at 07:30. ».
	The status bar says what was skipped or reinstated (`Calendar.announces`), and the window asks Machin player to read the grid again (`Calendar.modified_grid`, [§ 5.4](#54-state-socket)).
	No other session is skipped: neither past, nor of an event without recurrence, nor of a permanent background programming.
	« Move this session… » ([#631](https://github.com/dascritch/machincast/issues/631), `Calendar.move_session`, `sessions.move`) makes one choose the new start (`dialogs.choose_moment`, proposed at the start of the session, not before now): the session is skipped, and a one-off copy of its event, without a recurrence day, plays it at the new moment, with the same duration; it takes its public name, its priority, its hiding, its end of list, its properties (fallbacks, plugins) and its elements, in the same order, and is called « {event} (session moved from {day}) », followed by a number if this name is taken.
	Nothing links the copy to the session in the database: no extra table nor column; reinstating the session leaves the copy.
	A move that would overlap an event of the same priority, other sessions of the same event included, is refused (`sessions.moved_overlap`): « Session of “Matinale” of Thursday 22 October not moved: it would overlap “Matinale” on Friday 23 October at 08:00. »; otherwise, « Session of “Matinale” of Thursday 22 October moved to Saturday 24 October at 10:00. ».
- **Click on a free hour** not yet past: `dialogs.confirm_creation` offers an event on the whole clicked hour, 13:00 – 14:00 for a click at 13:37 (« Create », by default, or « Cancel the creation »); « Create » opens the card of a new event, start and end checked, modified but not saved (`EventCard.plan`).

### 8.3 Details screen of a sound

- Editing of all the fields: artist, title, music metadata (year, etc.), crossfades, maximum of plays, state (active or disabled; expired, corrupt and deleted are shown, and the interface can bring them back to active), hiding, broadcasting period.
	Every field typed here is marked as edited by hand and is no longer modified by the indexer.
- Pre-listen in a window of the interface, on an output device necessarily different from that of the playing binary (implementation below).
- For a stream: choice between direct URL and feed, choice of the fallback event ([§ 4.7](#47-streams)), test of the stream on demand.
- Table of the last plays, with indication of the incidents.

Implementation ([#28](https://github.com/dascritch/machincast/issues/28), `machincast.interface.sound_card`, `machincast.interface.stream_trial`), with what is common to the cards (`machincast.interface.card`, [§ 8.4](#84-details-screen-of-a-bank)):

- **Frames** ([#190](https://github.com/dascritch/machincast/issues/190), [#223](https://github.com/dascritch/machincast/issues/223), `machincast.interface.expandable`): « Metadata », « Broadcasting », « Transition », « Relations » and « File » are collapsed at the first opening of a card; a click on their title, or Space and Enter when the frame has the focus, expands or collapses them.
	Only an inner container hides: what the card shows or hides in the frame according to the sound is not touched.
	« Sound » and « Stream » stay expanded.
	They are on two columns ([#728](https://github.com/dascritch/machincast/issues/728)): on the left, what the sound is, « Sound », « Stream », « Metadata » and « File »; on the right, how it goes on air, « Broadcasting », « Transition » and « Relations ».
	In a window too narrow for them, the two columns go one below the other (`scrolling.Scrolling`); they scroll under the timeline, which stays in place.
	« Last plays », below, over the whole width, takes the free room; expanded by default, it collapses likewise, and stays collapsed for the account (`fiche-sonore/encarts-replies`).
	The frames expanded or collapsed by hand are remembered for the account, in the settings of the views (`fiche-sonore/encarts-deplies`, `expandable.retain_in`): the sound cards opened afterwards, even after a restart of the interface, expand them likewise.
- **Timeline** ([#223](https://github.com/dascritch/machincast/issues/223), `SoundCard._refresh_timeline`): for a file, the timeline of the pre-listen, not interactive, over the whole width of the card, above the frames.
	Its waveform is computed in the background, once per file.
	Its plan follows at once the fields of the card, even not yet saved: crossfades, detected start and end, « Play without the detected silences », with the default crossfades and the positions of the fades of the preferences; its tooltip gives the summary of the plan; this plan is that of the pre-listen and of the broadcast ([#937](https://github.com/dascritch/machincast/issues/937)): all the properties of the sound, applied gain included, its own fade positions, and the removal of the silences that a bank containing it asks for.
	A stream has no timeline.
- **Full check** ([#190](https://github.com/dascritch/machincast/issues/190), `machincast.interface.check.FullCheck`): the button, next to « Pre-listen… », for a saved file, does the full audit of this single sound in the background, like `Machin indexer --full-audit --sound N`: decoding, tags, silences at the `silences.threshold` threshold.
	Already audited at the same threshold, with an unchanged file, it is not decoded again, and the status bar says so (« Already audited at the threshold of -40 dB, unchanged file: Neige, active. », [#206](https://github.com/dascritch/machincast/issues/206)).
	The button becomes « Checking… », inactive, and the card says « Full check running… »; at the end, the status bar gives the result (« Check finished: neige.flac, active. »), and a question (`dialogs.offer_refresh`) offers to refresh the card, which then shows what the indexer wrote.
	A card closed in the meantime asks nothing.
	A stream is not checked.
	During the check, the artist, the title, the duration and the detected start and end have the tooltip « Full check running: this value will be updated. », and the last full check is « running… »; everything comes back at the end ([#388](https://github.com/dascritch/machincast/issues/388)).
	The check does not take the lock of `Machin_indexer`: it runs even during an indexing.
- **Full analysis offered** ([#388](https://github.com/dascritch/machincast/issues/388)): under the fields, above the buttons, the card of a file never audited (empty `audited_at`) says « Never fully checked: its silences are not measured. « Full check » does it now. ».
	Fields that the indexer fills in, typed by hand (`sound_card.AUTOMATIC`: artist, title, duration, detected start and end, and the keys of the music metadata, `music_metadata.<key>`), are named after it (« Entered by hand: title, detected start. … »), with the « Back to the file values… » button.
	Confirmed (`dialogs.confirm_action`), it removes these fields from `edited_fields` (`queries.sounds.forget_edited`), then launches the forced full check (`FullCheck.launch(…, force=True)`), which reads the file again even already audited at the same threshold and unchanged, and rewrites these values.
	The button is only visible with such fields, and inactive on a modified card, with the tooltip « Save or cancel the changes of the card first. »; nothing is offered during a check.
- **Tab**: « Sound: » followed by the title, or the name of the file, or the address of a stream.
	One card per sound; a bank and a sound with the same identifier each have their own.
- **Fields**: artist, title, the keys of `music_metadata` maintained by the indexer (`year` and `track` as whole numbers); in « Broadcasting », in this order ([#223](https://github.com/dascritch/machincast/issues/223)): hiding of the artist and of the title (« According to the configuration », « Hidden », « Shown »), broadcasting period to check (« Broadcast from », « Broadcast until »), maximum of plays (0 = unlimited); in « Transition », for a file, the silence detection ([#146](https://github.com/dascritch/machincast/issues/146)): the `silence_detection` box (« Play without the detected silences »), and the detected start and end, to the hundredth of a second, each to check (unchecked: `NULL`, no silence detected on this side), which together stay shorter than the duration of the sound.
	They are called « Detected start » and « Detected end » as long as they are those of the indexer, « Start » and « End » as soon as they are typed by hand, in the card or before (`edited_fields`, `sound_card.MARKERS`, [#330](https://github.com/dascritch/machincast/issues/330)).
	Checked, each has a slider on the timeline of the card (`Timeline.show_sliders`): a dotted line, to grab with the mouse within `SLIDER_SOCKET_JACK` points, which slides and sets its box (`Timeline.moved_slider`), the start from the start of the file, the end from its end.
	The start never goes after the end: each slider is bounded by the other (`Timeline.bound`), each box has as maximum the duration minus the other checked silence (`SoundCard._bound_silences`), and the saving refuses two silences that cover the duration; then, for any sound, the start and end crossfades, to check: unchecked, not set, `NULL` ([#145](https://github.com/dascritch/machincast/issues/145)).
	Each crossfade is set with a horizontal slider (`machincast.interface.slider.DurationSlider`), from 0 to the maximum duration of the preferences (10 s by default), at their step, the value written on its right (« 2.5 s »); a saved crossfade that is longer lengthens the slider, without being trimmed.
	The state.
	The other keys of the metadata are shown, never modified.
	The texts are saved without the spaces that surround them; an empty field is NULL, or an absent key.
	Under the box, the frame names the banks that play the sound without its detected silences, their silence detection checked, even with its box unchecked: « Played without its detected silences by the banks “Jingles”, “Nuit”. » ([#672](https://github.com/dascritch/machincast/issues/672), `queries.sounds.relations`); only the banks have this setting, a sequence or an event plays the sound as its card sets it.
	With the loudness_normalization plugin, the « Level » frame likewise gives the gain of each bank that has its own target or ceiling, the manual adjustment included.
- **Write**: only the fields that differ from what the card read are written, under a lock of the row; the others keep what the indexing or the broadcasting put there in the meantime.
	Each is added to `edited_fields`, except the state.
	The end of the period must follow its start; a stream must have an address or a feed; a sound erased from the database in the meantime is not saved.
- **State**: the card shows all the states, in the order of the list of the sounds; only the state of the sound, then `active` and `disabled`, can be chosen, the others are greyed out ([#223](https://github.com/dascritch/machincast/issues/223)); a `preview` sound does not change state.
- **Stream**: direct address or existing feed (their management: [§ 8.13](#813-stream-feeds)); fallback event among the `fallback` events, or none.
	The **test on demand** decodes the stream of the typed address, without playing nor saving it, through GStreamer (`uridecodebin`, `fakesink`): it answers from one second of decoded sound, and then says the type of the stream and its bitrate, read in the tags of GStreamer (codec, nominal bitrate, otherwise measured; « of unknown type », « at unknown bitrate » without them, [#223](https://github.com/dascritch/machincast/issues/223)): « The stream answers: sound arrives, in MPEG-1 Layer 3 (MP3) at 128 kbit/s. »; it does not answer on an error or after 10 s.
	The bus is polled by a Qt timer: the interface stays usable.
	The connection closes at the end of the test, at the closing of the card and at that of the window.
- **Plays**: the last 50 play starts of the sound in `airplay`, with their end, and the rows of the log of this sound, of `warning` or `incident` level, noted between the start and the end of the play (or since the start, for the ongoing play).
	The « without incident » column of the airplay is no longer shown ([#125](https://github.com/dascritch/machincast/issues/125)): the incidents themselves say it.
- **Folder** ([#125](https://github.com/dascritch/machincast/issues/125)): a button opens the folder of the file in the file browser of the computer (`dialogs.open_folder`), for a file only.
- **Relations**: sequences (`sequence_items`), banks (`bank_sounds`) and events (`event_items`) that cite the sound directly, in this order, then by name; a double-click asks for their card (`requested_opening`).
	A bank out of whose durations the sound goes has the anomaly icon and a tooltip that says why ([#147](https://github.com/dascritch/machincast/issues/147)).
	The right click on a relation ([#331](https://github.com/dascritch/machincast/issues/331), `SoundCard.relation_menu`) offers « ➖ Remove from the sequence “…” », « … from the bank “…” » or « … from the event “…” », except for a deleted sound: the relation leaves the card, modified, and « Save » erases, in the same transaction, all the places of the sound in the list of the element (`RELATION_LISTS`); « Cancel the changes » restores it.
	From a bank one of whose directories contains the file, the removal first goes through the reinstatement warning of the card of the bank (`dialogs.confirm_removal`).
	Neither the file nor the element are touched otherwise.
- **File**, for a file: `mime_type` ([#121](https://github.com/dascritch/machincast/issues/121)); average encoding, size × 8 / duration, in kbit/s; size (decimal units) and modification date read by `stat` at the opening of the card, and creation date by `stat --format=%W` (statx), unknown if the file system does not keep it; `checked_at`, the last full check by the indexer.
- **Pre-listen** ([#116](https://github.com/dascritch/machincast/issues/116), [#29](https://github.com/dascritch/machincast/issues/29), `machincast.interface.preview`): the « Pre-listen… » button of the card, inactive for a new stream not yet saved, sends the sound to the pre-listen window (`Card.requested_preview`).
	The pre-listen window (`PreviewWindow`) is unique, and without a parent window ([#325](https://github.com/dascritch/machincast/issues/325)): a top-level window, without `transientParent`, which has its own entry in the task manager of the desktop and is not kept above the interface; the interface closes it when closing, and destroys it with it.
	Closed, it stops its playing, then its 50 ms polling, which resumes at its reopening ([#627](https://github.com/dascritch/machincast/issues/627)): hidden, it otherwise kept the interface busy, at the expense of the VU meter of the On air tab.
	The right click on the row of a sound also offers « Pre-listen… », at the head of the menu, separated from the other entries, with the icon of the button (`display.offer_preview`, [#226](https://github.com/dascritch/machincast/issues/226)): in the airplay of the On air tab (`DefaultScreen.airplay_menu`), the list of the sounds (`List.line_menu`, outside the choices), the elements of a sequence or of an event (`ItemList.line_menu`) and the sounds of a bank (`BankCard.sound_menu`).
	It applies to the sound of the clicked row, even in a selection; a row without a sound in the database (bank, sequence, dropped file not yet saved, play of a sound deleted since) does not have this entry, nor a menu if it has no other.
	Each screen emits `requested_preview`, which the main window connects to its pre-listen.
	This window is independent, and unique for the whole interface (`MainWindow.preview`): another sound replaces the previous one there, stopped; « View → Pre-listen… » brings it back to the foreground, with its sound, or opens it without a sound.
	It closes with the interface, and its closing stops the playing.
	- Fine playback settings ([#823](https://github.com/dascritch/machincast/issues/823), `machincast.interface.fine_settings`): under the timeline of a file, a collapsed table, `FineSettings`, sets the fades of the sound being pre-listened.
		Its columns are the start (fade-in) and the end (fade-out), its rows the playback (detected start and end), the fade with its auto, the fade point, the fade position and the fade duration, which never exceeds 10 seconds.
		A checked fade is a non-zero crossfade; unchecked, it is 0, and greys out the cells below it and its auto box.
		The auto fade, on the right of the fade in the same cell, when checked, leaves the crossfade not set by hand (column at NULL, hence that of the bank or of the configuration) and greys out the point, the position and the duration of its column; unchecked, the duration of the slider is the crossfade of the sound.
		The fade point is the one around which the fade is placed, according to its position: by default the detected silence, otherwise `properties` → `fade_in_point`, from the start of the file, and `fade_out_point`, from its end, in seconds, without a new column.
		The timeline follows every setting, before any saving, and four cursors can be dragged on it: the played start and end, two large red brackets « [ » and « ] », set the silences of the playback row, the end of the fade-in and the start of the fade-out set the point on their side.
		A sound provided by a bank that removes the detected silences is played without them in the pre-listen, which does not know which bank it comes from (`queries.banks_detect_silences`).
		Above the table, the box « Play without the detected silences » is that of the card of the sound (`silence_detection`), saved like the rest when the mouse leaves the table; the pre-listen also removes the silences if a bank that contains the sound asks for it.
		The open card of the sound is read again when the pre-listen closes, or when the focus comes back to the main window, if the table saved settings of this sound in the meantime; a modified card first asks what to do with its modifications.
		The cells have the precision of the tenth of a second: passing the mouse over them saves nothing of a finer value.
		The table has no « Save » button: when the mouse leaves it (`leaveEvent`), before moving to another sound and when the window closes, `save_changes` writes the changed settings, and nothing otherwise; the modified columns are added to `edited_fields`, then come the properties.
		The listening as on air follows the set plan at once, without reloading the pre-listen; « Back to previous settings » puts back the settings of the opening.
		The « Auto values » of the playback remove the silences from `edited_fields` and ask for the full audit of the sound, which measures them again ([#939](https://github.com/dascritch/machincast/issues/939)): while the audit lasts, `FineSettings.locked` greys out the table, its buttons and the silences box, shows the « One moment, recalculations in progress » pill and locks the cursors of the timeline (`Timeline.locked`); `FineSettings.finish_audit`, which the main window calls at the end of the audit, reads the database again and lifts the lock; those of the point remove the key from `properties`, those of the position and of the duration go back to the global settings.
		A stream has no active table.
	- Player: a GStreamer playbin3 pipeline (`machincast.audio.PLAYER`, [#284](https://github.com/dascritch/machincast/issues/284)), polled by a Qt timer.
		Its changes of state (playing, pause, stop), like those of the on-air VU meter, of the waveform and of the test of a stream, are done outside the thread of the interface, one by one in the requested order (`machincast.interface.states.Pilot`, [#259](https://github.com/dascritch/machincast/issues/259)): an audio server slow to answer, on returning from a locked screen, does not freeze the interface; an error of the output stops the pre-listen, which reports it.
		Buttons ([#732](https://github.com/dascritch/machincast/issues/732)): « Play », a green triangle before the word (`preview.play_icon`), the size of a « Pre-listen » button, hidden during the playing; « Stop » in its place, a grey square the height of the triangle (`stop_icon`).
		For a file, « Stop » keeps the position: it is its pause; « Play » resumes, and « ↺ Restart », shown beside it during the pause only, plays again from the start.
		A live source, the air, a stream or an audio input (`Source.live`), has neither pause nor « Restart »: « Stop » cuts it, « Play » resumes it at the present.
		The position of a file is set on its timeline, during its playing or its pause; time elapsed out of duration, the duration in the database before the playing, in the font of the clocks (`display.counter`).
		The end of the file goes back to stop; a missing file or a GStreamer error is reported (« Playback impossible: … »).
		Stuck player ([#504](https://github.com/dascritch/machincast/issues/504), `Player._blocked`, `_relaunch`): with GStreamer 1.28.2, playbin3 sometimes never starts, without error nor end, decodebin3 not creating a decoder (3 plays out of 300 of a one-second FLAC, under load).
		Like an on-air channel ([#281](https://github.com/dascritch/machincast/issues/281)), a file whose pipeline has not received sound (PAUSED or PLAYING state) 2 seconds after its construction (`GUARD_DELAY`) is relaunched in a new pipeline, in the requested state, playing or pause, twice at most (`RELAUNCHES`), then reported (« Playback impossible: no sound 2 s after its start, after 2 relaunches »).
		A seek requested before the pipeline has received sound, on the timeline or at the start of the played part, waits until it has some, relaunch included, instead of being lost.
		Each relaunch is noted in the log (« pre-listen: no sound 2 s after its start, playback relaunched (1/2) »).
		A stream, which has its connection timeout, and the listening to the air are not subject to it.
	- Audio input ([#732](https://github.com/dascritch/machincast/issues/732), `Player._build_input`): the stream of the feed of an audio input, of address `input:` and its device, is pre-listened by capturing the input (`antenna_port.input_source`, the test signal on the dummy output), on the pre-listen output, never on air; the line of the source says « Audio input: » and its device, without pre-decoded seconds, like the air.
	- Timeline of a file ([#224](https://github.com/dascritch/machincast/issues/224), `machincast.interface.timeline`): it stands in for the position bar, over the whole duration of the file; a stream, the air and the window without a sound have neither timeline nor position bar.
		It shows:
		- the waveform, computed in the background as soon as the file is loaded (`WaveShape`): a separate GStreamer pipeline (`uridecodebin`, `audioconvert`, `level`, `fakesink` without synchronisation) decodes the file as fast as it can, and collects the peak level and the average level (RMS) of the loudest channel ([#223](https://github.com/dascritch/machincast/issues/223)), by measurements of the duration of the file over 1,500, of at least 10 ms.
			The timer of the window polls its bus: the interface never waits, and the shape appears as the decoding goes.
			A poll only reads the bus for 20 ms at most (`WaveShape.read_budget`), then gives control back; the rest is read at the next poll: on a file of more than an hour, or of unknown duration (one measurement every 50 ms), the decoding posts measurements as fast as they are read, and without a budget the poll would only end with it, the interface frozen ([#949](https://github.com/dascritch/machincast/issues/949)).
The drawing of the waveform, including the computation of the columns and of the tint, is done in a worker thread: painting the timeline only copies the image already drawn, and the previous image stays shown until the new one arrives ([#949](https://github.com/dascritch/machincast/issues/949)).
Without a duration known from the database, the waveform reads it from the file when it is preloaded, before choosing the measurement step: it then has about 1,500 measurements, takes those of the disk cache if it has them, and the timeline keeps the proportion of what is already measured instead of stretching ([#951](https://github.com/dascritch/machincast/issues/951)).
While it is computed, the timeline is only refreshed for each minute of sound measured (about 60 times for a one-hour sound): the first drawing comes with the first measurement, the last at the end of the computation, and another size, colour or duration of the timeline redraws it at once ([#953](https://github.com/dascritch/machincast/issues/953)).

			The timeline draws the waveform into a kept image, which each paint only copies: another size draws it again entirely, one more measurement only draws the chunk of columns it touches, and a move of the playhead nothing ([#943](https://github.com/dascritch/machincast/issues/943)).
			The last four images of finished waveforms are kept with what they depend on, and a timeline that shows a waveform already drawn at its size, colour and duration takes it back at once: a sound that goes from « next » to « current » on the Antenna tab is not drawn again ([#957](https://github.com/dascritch/machincast/issues/957)).
			If the other timeline's width differs by less than 10 points, as with a window of odd width, the image is stretched instead of drawn again ([#957](https://github.com/dascritch/machincast/issues/957)).
			The measurements of a file decoded to the end are also kept in the disk cache of the user, `$XDG_CACHE_HOME/machincast/waveforms/ab/cd/<sha256 of the full path>.npz` (`ab` and `cd`: the first four characters of the hash), on 8 bits for the peaks and the average level: an entry weighs about 3 KB, 8 KB with a tint ([#945](https://github.com/dascritch/machincast/issues/945), `WaveformCache`).
			An entry is only taken back, at once and without decoding, if the size and the modification date of the file, the measurement step and the definition of the tint are the same; otherwise it is deleted and the file decoded again.
			A file of unknown duration has no entry: its measurements are too many.
			The cache fits in `interface.waveform_cache` MB (200 by default, 0: no cache) and always leaves 10% of free space on its mount point: the entries least recently read, a read updating their date, go first.
			It is trimmed when the interface opens, in the background, at the start of any indexing that it launches, and when free space is short while an entry is written.
			Missing, not writable or full, it hinders nothing: the file is decoded as without a cache, with no error shown.
			The file is only read.
			Another sound, or the closing of the window, stops the computation; a missing or unreadable file says so on the timeline (« Waveform unavailable: … »);
		- the detected silences (`detected_start`, `detected_end`, [§ 6.1](#61-check-of-the-existing-sounds-except-streams)): solid hatching, on a veil, if the sound is played without its silences (`silence_detection`), pale hatching if they are played;
		- the crossfades, as ramps set like the envelope of the broadcasting (`machincast.shared.fades.envelope`), around the silences removed according to the positions of the fades ([#234](https://github.com/dascritch/machincast/issues/234)): a ramp that overflows the file starts, or stops, at the volume it has at the edge of the file; the tooltip of a fade of a sound played without its silences says its position (« ends at the detected start »); a crossfade not set is that of the preferences ([§ 8.11](#811-menu)), and its tooltip marks it « (default) ».
			The rise only takes place on air if the previous sound has an end crossfade, which its tooltip says;
		- the playhead.
			A click, or a drag at its release, places the playing; with the keyboard, the arrows move it by a second.
			The tooltip names the zone under the mouse (« End silence: 0.50 s, removed on air »), or the moment (« 0:01.00 »).
			The zones are told apart by their pattern, not only by colour, those of the theme of the computer.
			Outside the playing, the timeline is inactive, but does not grey out: it keeps its colours.
		- Under the timeline, the part played on air and its duration (« Played on air: 0:01.00 → 0:38.00 (0:37.00) »), which follows the rule of the broadcasting (`machincast.shared.fades.put`, [#234](https://github.com/dascritch/machincast/issues/234)): the playing and its fades are placed around the silences according to the positions of the fades, followed by « · silences never measured » for a file never audited (`audited_at`).
			« Played start » places the playing at the start of the played part, « Played end » 5 seconds before the fade-out, or before the end of the played part without a fade, never before its start; both launch the playing if needed.
			« Listen as on air », checked when the window opens, with the button of the fine playback settings on its left ([#823](https://github.com/dascritch/machincast/issues/823)), only plays the played part: the playing starts there, stops at its end, and its volume (`volume` property of the playbin) follows the envelope of the fades, set at each poll; unchecked, the playing takes back its full volume.
		- The timeline shows the values saved in the database: a modified card is saved before being pre-listened.
			The bank through which the sound will go is not known: its crossfade and silence detection rules do not appear there.
	- VU meter: that of the On air tab ([§ 8.1](#81-default-screen)), horizontal: RMS level of each channel (`level` element), from -60 to 0 dB, orange beyond -12 dB, red beyond -3 dB, and peak on top, with its marker, like the breaking event towards a feed ([#796](https://github.com/dascritch/machincast/issues/796)); its scale in dB, under the channels, goes from -60 on the left to 0 on the right.
	- Information: format (codec), bitrate (that of the tags, otherwise « ≈ » the size of the file over its duration), sample rate, on the same line, and, for a stream received over the network, its **buffer** ([#803](https://github.com/dascritch/machincast/issues/803)): the gauge of the On air tab (`machincast.interface.buffer_gauge.BufferGauge`), « 1.2 s of 7 s », empty when stopped; it aims at the buffer of the feed of the stream, otherwise 5 seconds (`STREAM_BUFFER`), and the player receives as much sound in advance; neither the air nor an audio input has one.
	- **Failed connection** ([#803](https://github.com/dascritch/machincast/issues/803), `machincast.interface.connection_error`): « Playback impossible: connection to <address> failed: » followed, for an HTTP response in error, by its code and its message, read in the detail of the souphttpsrc error (« HTTP 404 Not Found »); otherwise, GStreamer only saying « Internal data stream error. », the pre-listen asks the network in a separate thread (`Diagnosis`), « looking for the cause… » while it answers: « server name not found: … », « connection refused by host:port », « no answer from host:port within 5 s », or the GStreamer message if the server accepts the connection.
	- Output: on the on-air output (`audio.output`), the `audio.preview` device, never the on-air one.
		The choice lists the devices of the computer that GStreamer sees, like `gst-device-monitor-1.0 Audio/Sink`, those of the configured output only (`machincast.audio.devices`), read on the only device monitor of the process, started at the first list and never stopped ([#305](https://github.com/dascritch/machincast/issues/305)): with GStreamer 1.28.2, reading it too early gave an incomplete list, and stopping it during its start ([#289](https://github.com/dascritch/machincast/issues/289)), or while outputs come and go with PipeWire 1.6.2, killed the interface ([Measuring the list of audio devices](developpement/poste.md#measuring-the-list-of-audio-devices)): PipeWire nodes, designated by their `node.name`, PulseAudio or ALSA devices, by their internal name; that of the broadcasting is greyed out there, followed by « (broadcast) », and cannot be chosen, even with the keyboard; the configured device comes first, « (not found) » if it is absent.
		The choice stops the playing, and is saved in `audio.preview` of the configuration file, which keeps its comments; without a file, it holds for the session.
	- Disabled ([#339](https://github.com/dascritch/machincast/issues/339)): on the « Dummy output » entry (`audio.preview = "dummy"`, `Audio.disabled_preview`), the pre-listen window never opens (`MainWindow._preview`), and each button and each menu entry that launches a pre-listen is greyed out, with the tooltip « Pre-listen disabled: its sound card is the dummy output (File → Interface preferences…, Audio page). » (`display.set_preview`): « Pre-listen… » of the « View » menu and of the context menus, « Pre-listen to the air » of the « Broadcast » menu and Alt+P, the « Pre-listen » button of the next sound, that of the card of a sound; a click on the VU meter or on the timeline of the next sound opens nothing.
		The main window follows the configuration at its opening, then the preferences, open cards included.
	- Listening to the air ([#24](https://github.com/dascritch/machincast/issues/24)): a click on the VU meter of the On air tab, the « On-air monitor » button of the cartouche of the state of the broadcasting, the headphones icon alone, in the colours of the other buttons, its label kept for accessibility, shown only when the broadcasting runs, dead air included, or during the listening to the air ([#531](https://github.com/dascritch/machincast/issues/531), [#604](https://github.com/dascritch/machincast/issues/604)), or « On-air monitor », at the head of the « Broadcast » menu, load the air into the pre-listen window, instead of the previous sound, and start it at once ([#223](https://github.com/dascritch/machincast/issues/223), [#245](https://github.com/dascritch/machincast/issues/245)).
		The title of the window is « ongoing: » followed by the public text of the current sound (`public_text` field of the state socket, `—` without), which it follows as long as the window listens to the air; the line of the source is this same public text, instead of the monitoring port ([#531](https://github.com/dascritch/machincast/issues/531)).
		The on-air monitor has neither time, nor « Played start », « Played end » and « Listen as on air » ([#604](https://github.com/dascritch/machincast/issues/604)): these commands are hidden; it has « Play » and « Stop », like any live source ([#732](https://github.com/dascritch/machincast/issues/732)); and the timeline is the waveform of the live (`machincast.interface.live_wave.LiveWave`), drawn on the fly, one column per reading of the level of the loudest channel, over the last thirty seconds; it empties at each new listening.
		Under PipeWire, when the air and the pre-listen are both there, the playing links in the PipeWire graph, through `pw-link` (`machincast.interface.binding`), each monitoring port of the air (`<antenne>:monitor_FL`) to the input of the same channel of the pre-listen device (`<preecoute>:playback_FL`); a single input, a mono headset, receives them all.
		It is a copy of the output stream, clocked by PipeWire, without replaying the sound; the pipeline (port, `audioconvert`, `audioresample`, `level`, `fakesink`) only measures for the VU meter.
		The pause, the stop, another sound, another device and the closing of the window undo these links; without ports, or without `pw-link`, the playing stops and says so.
		With the broadcast service ([#381](https://github.com/dascritch/machincast/issues/381)), the air is on the PipeWire of the service, and the pre-listen on that of the session, which `pw-link` does not link: the pipeline plays the monitoring port on the pre-listen output, as with PulseAudio.
		With PulseAudio, the pipeline plays this port on the pre-listen output.
		In both cases, like a stream: without position nor duration.

### 8.4 Details screen of a bank

- Editing of the internal name and of the public name ([#99](https://github.com/dascritch/machincast/issues/99)).
- Hiding of the artist and of the title.
- Mode « Descending order of the sounds table » (sequential), « Ascending order of the sounds table » ([#535](https://github.com/dascritch/machincast/issues/535)), random, or in the order of the file name, A→Z or Z→A ([#454](https://github.com/dascritch/machincast/issues/454)); only the two orders of the table are reordered by hand (`bank_card.TABLE_ORDERS`), the others are sorted by column.
- « Do not repeat » box: the bank never plays twice in a row ([#63](https://github.com/dascritch/machincast/issues/63)).
- « Silence detection » box, unchecked for a new bank: its sounds are played without their detected silences ([#146](https://github.com/dascritch/machincast/issues/146)).
- Minimum and maximum durations of the sounds ([#147](https://github.com/dascritch/machincast/issues/147)), optional: a sound that goes out of them is marked in the list of the card, according to its durations, even before the saving, with a tooltip (« 3:20: shorter than the minimum of the bank, 3:30. »).
	Only the durations of this bank mark its sounds: a sound outside the durations of another bank is not marked there ([#210](https://github.com/dascritch/machincast/issues/210)); nothing is refused, except a minimum that exceeds the maximum.
	The next indexing removes it from the bank ([#195](https://github.com/dascritch/machincast/issues/195)).
- Start and end crossfades ([#143](https://github.com/dascritch/machincast/issues/143)): for each, a rule, « Keep the sounds' own », « Apply if the sound has none » or « Impose on all sounds », and a duration, which cannot be changed as long as the bank keeps those of the sounds.
- « Transition » frame ([#728](https://github.com/dascritch/machincast/issues/728), `machincast.interface.expandable`): the silence detection, the crossfades, and the fade-in and the fade-out near a peak, under the name of the frame of the card of a sound.
	It is collapsed at the first opening of a card; expanded or collapsed by hand, it stays so for the account, in the settings of the views (`fiche-banque/encarts-deplies`, `expandable.retain_in`).
	Collapsed, its title sums up what the bank sets itself (`BankCard._summarize`, `expandable.summarize`), according to the fields, even before the saving: « Transition: without the silences · imposed start crossfade 2.5 s · end crossfade 1.0 s · forced fade-in · forbidden fade-out »; what the bank leaves to its sounds is not said there.
- List of the indexed directories: addition and removal.
- List of the linked sounds, reorderable by drag and drop in the order of the table, descending or ascending.
	Addition of sounds, including outside the directories of the bank.
- Reading by pages ([#383](https://github.com/dascritch/machincast/issues/383)): the list of the sounds first reads the first `interface.table_rows` (1,000 by default), in the order of the bank (`bank_card.PAGE`, by position, `LIMIT` of one more row to know whether some remain); reaching the bottom of the list reads the next page (`BankCard._scrolled`, `load_more`), without modifying the card.
	As long as some remain, the title of the group says « Sounds: N shown out of T, the rest is loaded as you scroll down », and the warning at the top of the card also counts the states of the sounds not yet read (`queries.banks.TAIL_STATES`).
	The addition of sounds and the drop of files first read everything (`load_all`): they go at the end of the bank.
	At saving, a list that the user has not touched is not rewritten (`_sounds_changed`); a modified list keeps, after it and in their order, the sounds not yet read, like those that an indexing attached in the meantime.
	A mass removal, emptying included, only runs the warning again once (`_in_bulk`): the saving of a bank of 30,000 sounds, without modification, went from 472 s to less than a second.
- Removal of a sound coming from a directory of the bank: the interface warns that it will be reinstated at the next indexing, and offers a link opening the file browser in its directory.
	The deletion of the file is done outside the tool, sometimes from another computer when the user has no write privilege on the location.
- **Filter and sort of the sounds** ([#393](https://github.com/dascritch/machincast/issues/393), `BankCard._filter_sounds`, `_follow_mode`): a « Filter… » field above the table hides the sounds of which no column contains the text, without capitals nor accents; it first reads all the pages (`load_all`), and the title of the group becomes « Sounds: n shown out of N ».
	A row added or dropped is filtered too.
	As long as a filter is filled in, the order does not change: drag and drop, « ↥ Move up » and « ↧ Move down » are inactive, a move between hidden rows being ambiguous.
	The sort by column (`SoundLine`, the duration by seconds, the other columns by their text without accents) only exists in random mode, where the order does not matter; it also reads all the pages.
	Each row carries its rank in the bank (`ORDER` role), renumbered at the entry into random mode; the switch to the order of the table, descending or ascending, disables the sort and, if a column was sorted, puts the rows back in this rank (`_restore_order`): a sorted order is never saved.
- Multiple selection of the linked sounds ([#114](https://github.com/dascritch/machincast/issues/114)): a State column; the right click on several sounds enables or disables them, at the saving of the card (« Cancel the changes » forgets it; a sound in preview stays in preview); « ➖ Remove the sound » removes them all, with a single warning for those of the directories of the bank; « Move up » and « Move down » only serve a single sound.
- Copy and paste of the sounds ([#129](https://github.com/dascritch/machincast/issues/129), `BankCard.copy_sounds`, `paste_sounds`, `machincast.interface.clipboard`): the same clipboard as the elements of an event or of a sequence, in both directions.
	The pasted sounds are read again in the database, and added once each: after the current row in the order of the table, without filter, at the end of the list or in their place in the sort otherwise.
	A copied bank or sequence is set aside (« Set aside, a bank only contains sounds: … »), like a stream not yet created; a sound already in the bank is not pasted (« Already in the bank, not pasted a second time: … »).
	A file not yet in the database is pasted like a dropped file, through the sieve of the service.

Implementation ([#31](https://github.com/dascritch/machincast/issues/31), `machincast.interface.bank_card`, `machincast.interface.choice`, `machincast.interface.dialogs`):

- **Tab**: the card opens in a tab of the window, « Bank: <internal name> », from the list of the banks; an already open card comes back to the foreground.
	The « New bank » button of the list opens an empty card, « New bank »: sequential, with inherited hiding, without « do not repeat ».
	Only the tabs of the cards close.
- **Saving**: the modifications stay in the card until « Save », which writes them in one transaction, then reads the bank again; during the saving, the whole card is greyed out ([#382](https://github.com/dascritch/machincast/issues/382), `Card.save`), and comes back at the end.
	Successful through « Save », the saving of a bank, an event, a sequence, a sound or a feed closes its tab (`Card.CLOSES_AFTER_SAVE`, `Card.finished`), without another announcement: only the problems are reported; the saving requested at the refresh of a modified card leaves it open; refused, the card stays open and says why; « Cancel the changes » reads it again without writing anything.
	Both buttons only serve a modified card.
	The names are saved without the spaces that surround them, an empty public name as NULL.
	An empty or already taken internal name, or an unreachable database, leaves the card modified, with a message.
- **Closing**: closing a modified card, or the window that has some, asks Save (Enter), Abandon or Cancel (Escape); a refused saving keeps the card open.
- **Warning** ([#328](https://github.com/dascritch/machincast/issues/328), `Card.warn`): what refuses nothing, but that the broadcasting will not play as planned, is shown at the top of the card, under the error, in a frame with a 4-pixel orange border (`card.WARNING_OUTLINE`, `#ef6c00`), named « Warning » for the screen readers, preceded by « ⚠️ »: an empty event, with what the broadcasting does with it according to its priority; a fallback that calls an external stream, a stream, directly, through a bank or through a sequence, added feeds included ([#403](https://github.com/dascritch/machincast/issues/403), `lists.calls_stream`): « A fallback that calls an external stream is not recommended: a network loss would silence it, like the stream it stands in for. »; an empty sequence; a bank without an active sound, or with corrupt or unsupported sounds (like the list of the banks), according to the states that the card shows, chosen ones included.
	The skipped calls of a « do not repeat » bank stay under the list of the elements.
	The `True` hiding is called « Hidden by the public name of the event », « … of the sequence » or « … of the bank ».
- **Errors** ([#270](https://github.com/dascritch/machincast/issues/270), `Card.flag_error`, valid for all the cards: event, sequence, bank, sound, feed): a refused saving (`Refus`, which names the fields at fault), or an impossible one, and a deletion or a restoration prevented or impossible, are shown at the top of the card, above everything, in a frame with a 4-pixel red border (`card.OUTLINE`, `#d32f2f`, readable in light as in dark theme), named « Error » for the screen readers.
	The label of each field at fault is preceded by « ⚠️ » (`card.REPORTED`): the label of its form row, or the checkbox that names it (internal name; priority and start for a show without a start; start and end for an end that does not follow the start; priority, start and end for an overlap; priority of a designated fallback; minimum and maximum durations; broadcasting start and end; detected start and end; direct address and feed of a stream; name and address of a feed).
	The error and the ⚠️ stay until the next saving, « Cancel the changes » or the rereading of the card.
	A cancel button says what it cancels ([#822](https://github.com/dascritch/machincast/issues/822)): « Cancel the changes » on a card, « Keep editing » on closing, « Cancel: <action> » on the confirmation of an action on several elements and on the choice of a day or of a moment, « Cancel the deletion », « the removal », « the creation », « the addition » or « the maintenance » on the other questions ([#983](https://github.com/dascritch/machincast/issues/983)), « Do not test » before saving a streaming flow.
	The message at the foot of the card only says what informs: ignored files of a drop, deleted element, copy whose original has disappeared.
- **Hiding**: « Inherited from the sound » (NULL), « Hidden » (true), « Shown » (false).
- **Directories**: saved in their normal form (`os.path.normpath`), without duplicate, sorted in the order of their characters.
- **Sounds**: reorderable by drag and drop or by « ↥ Move up » and « ↧ Move down », in the order of the table only, descending or ascending; a row is not dropped into another.
	« ↥ Move up » and « ↧ Move down » move all the chosen sounds together, by one rank, keeping their order ([#527](https://github.com/dascritch/machincast/issues/527)).
	The buttons of a row only serve a chosen row.
	The addition is done among the sounds already in the database (`Choice`, the filterable list of the sounds with multiple selection), or by a drop of files (below); the addition of files from the list of the sounds is described in [§ 8.8](#88-adding-a-sound).
	The reinstatement warning applies to a file under one of the directories of the card, subdirectories included, and opens the folder of the file.
	A double-click or Enter on a sound asks for its card (`requested_opening`, [#115](https://github.com/dascritch/machincast/issues/115)); a row of a dropped file, without an identifier, does not.
- **Drop from the file browser** (`machincast.interface.drop.FileDrop`, an event filter on the area of a list): folders on the directories, sound files on the sounds, in both modes.
	The drop is always accepted as a copy, never as a move that the file browser would complete by deleting the original ([#96](https://github.com/dascritch/machincast/issues/96)); a drag that does not offer the copy is refused.
	The paths are taken in their normal form.
	A file already in the database takes its sound again; a file not yet in the database becomes, at the saving only, a sound in the `preview` state ([§ 8.8](#88-adding-a-sound)).
	The rest is ignored, and the card says so.
	A drag without a local file (text, web address, row of a list) passes through.
- **Concurrent indexing**: at the saving, the list in the database is rewritten in the order of the card, followed by the sounds attached since the reading of the card, neither present in the card, nor removed by it.
	A sound erased from the database in the meantime is forgotten.

### 8.5 Details screen of an event

- Internal name and public name.
- Priority, chosen from the lowest to the highest, like `fallback` < `background_programming` < `show` < `special` ([#253](https://github.com/dascritch/machincast/issues/253)): fallback, background programming, show, special.
	The breaking event ([#402](https://github.com/dascritch/machincast/issues/402)) is not chosen there: the card of a breaking event in the database shows « Breaking », greyed out, with the tooltip « A breaking event is not scheduled: its priority is not chosen. »; it is saved keeping it, and refuses a checked day (« A breaking event does not repeat: no day is ticked. »).
- Hiding of the artist and of the title.
- Start and end dates and times, with the rules of [§ 3.1](#events).
- Recurrence: days of the week to check.
- **End of the list** ([#350](https://github.com/dascritch/machincast/issues/350)): « Replay the list » (by default), « Switch to the background programming », « Switch to a fallback », with the fallback to choose next to it, or « Lend its name to the background programming » ([#399](https://github.com/dascritch/machincast/issues/399): an empty list is then not an anomaly: the card does not warn about it ([#669](https://github.com/dascritch/machincast/issues/669)), the tooltip of the choice says « Empty list: the event below, most often the background programming, plays in its name during its slot. », and the list of the events does not mark it « empty event »), among the events of fallback priority; greyed out on « Replay the list » without a checked end, and for a background programming or a fallback.
	An unchecked end gives back « Replay the list ».
	« Switch to a fallback » without a chosen fallback refuses the saving.
	**Fallback of a dropped stream**: « The fallback of each stream » (by default) or a fallback, which wins over that of the stream; greyed out as long as the list has no stream, sound of stream type or added feed.
	A fallback event that an event designates keeps its priority, like that of a stream.
- Playlist of banks, sounds and/or sequences ([#99](https://github.com/dascritch/machincast/issues/99)), reorderable by drag and drop, duplicates allowed.
- Warning when a « do not repeat » bank takes two adjacent rows, including the last and the first of an event that loops: the second call will be ignored at broadcasting ([§ 4.4](#44-choice-of-a-sound-in-a-bank), [#63](https://github.com/dascritch/machincast/issues/63)).
	The warning does not prevent saving.
- Refusal of an overlap with an event of the same priority, from the time of the clock: a past overlap blocks nothing ([#271](https://github.com/dascritch/machincast/issues/271)); a skipped session, of the event or of the others, overlaps nothing ([#273](https://github.com/dascritch/machincast/issues/273)).
	An event that another plays, a show of an alternating slot, overlaps nothing either: it never plays its own slot, even set at the time of the slot ([#702](https://github.com/dascritch/machincast/issues/702), `grid.played_elsewhere`).
	The overlap is checked in the transaction of the saving, after the sections of the plugins (`Card._check_written`), on the grid read again: the event as written, with the rhythm that the section of a plugin has just written ([#712](https://github.com/dascritch/machincast/issues/712)).
- Saved, deleted or restored, the event applies at once on air ([#266](https://github.com/dascritch/machincast/issues/266)): the window asks Machin player to read the grid again (`BroadcastControl.modified_grid`), as for any other card, and the broadcasting recomputes the current sound and the upcoming sounds if what sets the air has changed ([§ 4.10](#410-immediate-playlist)).
- Skipped session ([#295](https://github.com/dascritch/machincast/issues/295), `machincast.interface.sessions`, `EventCard._announce_session`): the first skipped session of the event that is not past, ongoing or upcoming, is announced at the top of the card, under the error, on a 4-pixel orange border; a warning, which refuses nothing.
	The skip holds to the day: the announcement follows the time of the event.
	Its « Reinstate » button reinstates the session, without touching the fields of the card, with the rules of the right click of the calendar ([§ 8.2](#82-search-and-navigation)): inactive, with a tooltip that says why, for a session that has started or whose place an event of the same priority has taken.
	Reinstated, the session is announced in the status bar, and the window asks Machin player to read the grid again.

Implementation ([#32](https://github.com/dascritch/machincast/issues/32), `machincast.interface.event_card`, `machincast.interface.items`), with what is common to the cards (`machincast.interface.card`, [§ 8.4](#84-details-screen-of-a-bank)):

- **Tab**: « Event: <internal name> », from the list of the events; « New event » opens an empty card, with the `show` priority, with inherited hiding.
- **Fields**: names saved without the spaces that surround them, an empty public name as NULL, a unique internal name; priority; hiding « According to the sequence, the bank or the sound » (NULL), « Hidden » (true), « Shown » (false).
- **Grid**: start and end of the first occurrence, each to check, and seven day boxes.
	A day checked, « Start » and « End » only show the time of each occurrence ([#535](https://github.com/dascritch/machincast/issues/535), `EventCard._hour_only`); their date stays in the database, that of the first occurrence.
	An end time before that of the start is that of the next day, « 00:00 the next day » included, less than 24 hours after the start: « the next day » is shown next to it, and the saving sets the end on the day after the start ([#671](https://github.com/dascritch/machincast/issues/671), `EventCard._next_day`); the same time as the start stays refused.
	Checking a day places the first occurrence, start and end together, on the first checked day of the week of its start, from the first day of the week to the last ([#762](https://github.com/dascritch/machincast/issues/762)), at the time of the start, if it is not yet past; otherwise, on the first checked day that follows ([#606](https://github.com/dascritch/machincast/issues/606), `EventCard._align_first_occurrence`).
	Placed on Thursday 4 from the grid, a Monday 1, then Wednesday checked, the event starts on Wednesday 3, and all its sessions with it; an already past start, that of an event saved before, goes to the first checked day of its week; the saving does likewise.
	The loading of a card moves nothing.
	A checked start starts from the time of the clock, to the minute; a checked end that does not follow the start, from an hour after it.
	Without a start, the end and the days are unchecked and cannot be entered; the `fallback` priority unchecks the start.
	Refused: a show or a special without a start, an end that does not follow the start, an overlap ([§ 4.1](#41-choice-of-the-active-event)), named with the first common moment, and a change of priority of a fallback event that a stream designates, which the database would also refuse.
- **Playlist**: sounds, banks and sequences, like the list of a sequence ([§ 8.12](#812-details-screen-of-a-sequence)); « ➕ Add feeds… » ([#167](https://github.com/dascritch/machincast/issues/167), `ItemList._add_feeds`) adds, for each chosen feed, the first stream by title that follows it, or, without a stream that follows it, creates at the saving an active stream titled with the name of the feed, only one per feed; a feed erased in the meantime is forgotten; a sequence has as detail its number of elements.
- **Add buttons** ([#737](https://github.com/dascritch/machincast/issues/737), `ItemList._show_add_buttons`): in the card of an event as in that of a sequence, an add button is only shown if there is something to add, a non-deleted sound, bank or sequence, or a feed; the card reads it again at each read of its list, at its opening and with F5.
	An empty list is saved, to be completed later, with a warning according to the priority: an empty show or special leaves the air to the event of lower priority, an empty background programming falls silent with an alert, an empty fallback leaves the fallen stream to the event of lower priority ([§ 4.2](#42-transitions), [#140](https://github.com/dascritch/machincast/issues/140)).
	A row that stayed in the list keeps its identifier in `event_items`, which `airplay.event_item_id` designates ([§ 4.2](#42-transitions)).
- **Warning**: `rundown.ignored_calls_to_edges`, the list looping except for a show or a special without end; a sequence counts by the bank of its first row and that of its last.
	Recomputed at each change of the list, of the priority or of the end.

### 8.6 Incidents screen

Table of the incidents of the log: time, link to the sound, link to the bank, link to the event when it is filled in.

Implementation ([#35](https://github.com/dascritch/machincast/issues/35), `machincast.interface.incidents.IncidentScreen`):

- **« Incidents » tab**, the last of the fixed tabs; it is read again at each opening, like a list.
- **Entries**: `warning` and `incident` levels, and `info` on request (« Also show the information entries »); from the most recent to the oldest; the 500 most recent at most, which the count says.
	Columns: time (time of the computer), level, kind, message, sound (artist and title, or file, or address), bank, event.
- **Filter**: `FilterWithoutAccents`, like the lists ([§ 8.2](#82-search-and-navigation)).
- **Links**: a double-click on a cell of a sound, a bank or an event asks for its card (`IncidentScreen.opened`); elsewhere, nothing.
	A deleted element leaves its cell empty.

### 8.7 Simulation screen

The user enters a start and end date and time.
The interface launches the playing binary in simulation mode and presents the table of the sounds that would be played, exportable as .pls, .csv and .html.

Implementation ([#37](https://github.com/dascritch/machincast/issues/37), `machincast.interface.simulation`):

- **Tab**: « Simulation », which closes, unique; **View → Open the Simulation tab** opens it, or goes back to it with its last result.
- **Period**: two date and time fields, to the minute; at first from the current time, to the minute, to one hour later; a one-day period was built too slowly ([#879](https://github.com/dascritch/machincast/issues/879)) (`PERIOD`).
	An end that does not follow the start launches nothing (« The end must follow the start. »).
	No seed: each simulation draws at random (decision of the ticket).
- **Launch**: « Simulate » launches `Machin_player --simulation START END --directory R --name simulation` (`simulation_command`), with the Python of the interface and with its configuration, in a child process (`QProcess`), without waiting: the interface stays usable, and the simulation keeps the role of the player, without writing anything in the database ([§ 5.5](#55-simulation-mode)).
	`R` is a temporary directory, specific to the tab, never that of the outputs of the configuration; it is erased at the closing of the tab or of the window, which stops an ongoing simulation.
- **Result**: at the end of the process, the table shows the plays of its CSV: Start, End, Artist, Title (always the real ones, even masked to the public: internal information, [#878](https://github.com/dascritch/machincast/issues/878)), Location, Event, Sequence, Bank, then Public name broadcast ([#858](https://github.com/dascritch/machincast/issues/858)): what the listeners will read, read in the `public_text` column of the CSV.
	The summary counts the plays and the alerts or incidents; the list under the table gives the latter, read on the error output of the binary (the `simulation: …` lines).
	A failure shows « Simulation impossible: » followed by the last message of the binary.
	A new simulation replaces the previous one.
- **Export**: « Export… », active after a successful simulation, opens the file selector (`dialogs.choose_export`), whose filter chooses the copied output: .csv, .pls or .html.
	The proposed name is `default_name` of the period, and the file receives the extension of the format if it does not already have it (`with_extension`): an export never replaces a sound file ([#96](https://github.com/dascritch/machincast/issues/96)).
	The status bar announces the written path.

### 8.8 Adding a sound

- File: through a file selector or drag and drop.
	Dropping a file on the sounds of a bank already records it, in the `preview` state ([§ 8.4](#84-details-screen-of-a-bank)).
	The file is referenced where it is, without a copy.
	It can be synchronised from another computer and change content under the same name (prerecorded show, rerun of a live).
	It immediately goes through the check of the indexer.
	The requested checks are done one after the other, in a single thread; a request that arrives while it is ending launches another one, and is never lost (`check.Checker`, [#552](https://github.com/dascritch/machincast/issues/552)).
- Stream: direct URL or feed, and the fallback event.

Implementation ([#30](https://github.com/dascritch/machincast/issues/30), `machincast.interface.adding`, `machincast.interface.check`, `machincast.interface.sound_card`):

- **Files**: « ➕ Add files… » in the list of the sounds (`dialogs.choose_files`, several at a time), or drop of files on the list (`FileDrop`, copy only).
	The sound files enter the database in one transaction, under their normalised path, in the `preview` state; a file already in the database or chosen twice is not added again; the rest is ignored.
	The status bar announces the addition.
- **Immediate check**: `Checker` decodes the added sounds in a separate thread, one requested check after the other, with the code of the indexer (`check_sounds`, limited to these sounds by `identifiants`) and its role in the database (`Role.INDEXING`, on the socket and the database of the connection of the interface).
	Its end is announced in the status bar, with the state of each sound, and the open list is read again.
	A missing decoder or an unreachable database leaves the sounds in preview, for the next indexing.
	Closing the window waits for the end of the ongoing check.
	The files dropped on a bank, a sequence or an event are not checked at once (decision of the ticket).
- **Stream**: « New stream » opens an empty sound card; the direct address or the feed is required.
	The stream enters the database in the `active` state, and its other fields are written like a modification, marked as typed by hand.

### 8.9 Deletion

- A sound present in an event or a bank is only deleted after validation, recalling the events and banks where it appears.
- Deleting a sound removes it from the lists where it appears, **never its file**, which stays in its place ([#96](https://github.com/dascritch/machincast/issues/96)).
	If the file is still in the directory of a bank, the next indexing records it again as a new sound.
- Same rule for the deletion of a bank, a sequence or an event.
- **Deferred deletion** ([#267](https://github.com/dascritch/machincast/issues/267), part of [#251](https://github.com/dascritch/machincast/issues/251)): a deleted sound, bank, sequence or event stays in the database, marked « deleted » (`deleted_at`), until its expiry; it is no longer played, nor offered in the lists, the search, the choices, the suggestions and the grid.
	Its card reopens from the history, or from « Deleted elements… », and can be restored.
	A new element can take its name, or its slot: only the non-deleted elements count.
	A feed leaves the database.
- The `airplay` rows are kept until their expiry ([#268](https://github.com/dascritch/machincast/issues/268)).
- **Expiry** ([#268](https://github.com/dascritch/machincast/issues/268)): past the expiry duration (`database.retention`, 60 days by default, [§ 9](#9-configuration)), `Machin purge` erases from the database the deleted element, which can no longer be restored, and the sound whose file has disappeared (`missing_at`).
	Its list and directory rows go with it; the more recent airplay and log keep their rows, the reference set to empty.

Implementation ([#33](https://github.com/dascritch/machincast/issues/33), `machincast.interface.deletion`, `Card.delete`):

- **« ❌ Delete… » button** at the foot of each card, active as soon as the element is in the database.
	The confirmation is always asked (`dialogs.confirm_deletion`, Enter and Escape keep the element), even for an element that appears nowhere.
- **Question**: the banks, sequences and events whose list contains the element, by name, pointing out those that would have nothing left; for a sound, its file, which stays in place, and the banks one of whose directories contains it, which will reindex it; for a bank, its directories; for an event, the streams it stands in for.
- **Question**: it ends, except for a feed, with « Marked “deleted”, it can be restored from its card. ».
- **Deletion** (`deletion.delete`, in a transaction): the rows that cite the element in the lists of the banks, sequences and events are erased; an event no longer stands in for any stream (`fallback_event_id` emptied); then the element is marked, `deleted_at` at the time of the interface.
	Its own lists, its directories, and the references of the airplay and of the log remain.
	A feed is erased (`DELETE`).
	No file nor directory is touched.
	The card then closes without a question; an element already erased from the database simply closes its card.
- **Card of a deleted element** (`Card._show_deletion`): reopened from the airplay, the incidents or any cell that cites it, it says « Deleted on 19/10/2026 at 15:30, erased from the database after 18/12/2026: “Restore” puts it back into service. » (`deletion.marks`), the erasing date following the expiry duration of the interface; its fields, its lists and its buttons cannot be modified, and « Restore » replaces « ❌ Delete… ».
- **Restore** (`deletion.restore`): `deleted_at` becomes empty again; the element does not come back in the lists from which it had been removed, nor as fallback of the streams.
	It is refused if another element has taken its name, or, for a sound, its file: « Restoring impossible: another bank is already called “Publicité”. ».
	For an event, it is also refused if an event of the same priority has taken its slot, from the time of the interface ([#700](https://github.com/dascritch/machincast/issues/700)): « Restoring impossible: it overlaps the event “Réveil”, of the same priority, on 26/10/2026 at 08:00. ».
- **Deleted elements** ([#700](https://github.com/dascritch/machincast/issues/700), `machincast.interface.deleted_elements`): « Deleted elements… », of the « Maintenance » menu, opens a window that lists the deleted events, sequences, banks and sounds, from the most recent to the oldest: their nature, their name (the title of a sound, otherwise its file), the day of their deletion and the one after which `Machin purge` erases them.
	A double-click opens the card of the element, which restores it; the window is read again when it comes back to the foreground.
- **Check the grid** ([#703](https://github.com/dascritch/machincast/issues/703), `machincast.interface.grid_check`): the sessions are not stored, the grid recomputes them at each read; there is nothing to purge nor to rebuild.
	« Check the grid… », of the « Maintenance » menu, opens a window that lists what important changes in the events leave in the coming grid.
	First the out-of-date remnants: the cancelled sessions, upcoming, of a day that is no longer a session of their event, « Cancelled session of 27/10/2026 of “Matinale”, which no longer has a session that day », and what the plugins report at the « interface.grid_check » point.
	« ➖ Remove the out-of-date remnants » removes them all, after confirmation, without changing the sessions of the grid; Machin player reads it again anyway ([#710](https://github.com/dascritch/machincast/issues/710), `modified_grid`).
	Its two tables, like that of the deleted elements, have their columns remembered (`verifier-la-grille-restes`, `verifier-la-grille-chevauchements`, `elements-supprimes`) and their rows alternated.
	Then the upcoming overlaps, over six months, between events of the same priority, « “Matinale” overlaps “Réveil”, of the same priority, on 26/10/2026 at 08:00 »: they are fixed in the cards, and a double-click opens that of the first event.
- **Playing and indexing**: the grid ignores the deleted events; the indexing ignores the deleted sounds, and the directories of the deleted banks; it dates the disappearance of a file (`missing_at`).

### 8.10 Guaranteed background programming

If no event of background programming priority exists, the interface creates one again.

Implementation ([#39](https://github.com/dascritch/machincast/issues/39), `machincast.interface.background_programming.guarantee`, called by `MainWindow`):

- **When**: at the opening of the window, after the deletion of an event, and after the saving of an event (which may have changed priority).
- **What**: « Background programming », permanent (without start, nor end, nor days) and without an element; if this name is taken by another event, the first free one among « Background programming 2 », « Background programming 3 »…
	Its list remains to be filled in its card; meanwhile, the broadcasting falls silent and alerts when it is on air ([§ 4.2](#42-transitions)).
- **Report**: the status bar says so, and the log notes it as a warning.

Getting started at launch: the « Getting started » suggestions window ([#119](https://github.com/dascritch/machincast/issues/119)) is gone, replaced by `Machin prepare`, run at installation ([#372](https://github.com/dascritch/machincast/issues/372)).
`MainWindow.offer_to_launching`, called by `Machin_interface` once the window is shown, only shows the news of the version, then guarantees the background programming as above.
The `interface.suggestions` key is ignored: a file that still carries it loads.

### 8.11 Menu

- Add a sound, a bank, a sequence, an event.
- Start, stop the playing binary (through systemd and polkit, authentication by password or fingerprint).
- Launch a general reindexing of all the banks.
- Choose the audio output of the pre-listens.

Implementation of the menu ([#117](https://github.com/dascritch/machincast/issues/117), `MainWindow._fill_menus`):

- **File**: « Interface preferences… » and « Broadcast service settings… » ([#145](https://github.com/dascritch/machincast/issues/145), [#389](https://github.com/dascritch/machincast/issues/389), `machincast.interface.preferences`): the same window, `PreferencesWindow`, reduced to what each sets (`kind`).
	The service installed, « Broadcast service settings… » first asks polkit for the `org.machincast.service-settings` action ([#603](https://github.com/dascritch/machincast/issues/603), `machincast.interface.administrator`): `pkcheck --action-id org.machincast.service-settings --process <pid> --allow-user-interaction`, in a `QProcess`, never awaited in the thread of the interface, has the polkit agent ask for the password of an administrator, one's own for an administrator, kept a few minutes (`auth_admin_keep`, `auth_self_keep`).
	Refused, cancelled, or `pkcheck` absent, the window opens read only (`read_only`): titled « Broadcast service settings (consultation) », a banner says so, each page is read without being set, its tabs still selectable, and only « Close » remains.
	Without the service installed, on a trial computer, and for the preferences of the interface, nothing is asked.
	This lock is that of the interface: `machincast.toml` remains a file of the MachinCast account.
	The preferences of the interface, which apply at once and do not touch the broadcasting: the granularity of the crossfades and the silence threshold (« Crossfades and silences » page), the pre-listen card (« Audio » page), the « Database » page, the « Interface » page and the « Blank cards » page.
	The « Blank cards » page ([#667](https://github.com/dascritch/machincast/issues/667), `interface.blank_cards_page`, `machincast.blank_cards`) sets what a new card starts from, saved in the `[blank_cards]` section: « Artist and title » and « End of the list » of an event, « Artist and title » of a sequence, « Mode », « Artist and title », « Silence detection », « Minimum duration of the sounds » and « Maximum duration of the sounds » of a bank, « Play without the detected silences », « Start crossfade » and « End crossfade » of a sound.
	A new card of an event, a sequence, a bank or a stream takes them (`preferences.blank_cards`); an already saved card, or a copy, keeps its own.
	A new file that Machin indexer finds takes those of a sound (`indexer.queries.insert_file`), read in `machincast.toml`, or in the preferences for an indexing launched from the interface.
	The end of list of a new event, greyed out on « Replay the list » as long as it has no end, takes that of the blank cards when its end is checked.
	A bank duration at 0 seconds is shown « no limit »: the box of the card stays unchecked.
	The settings of the service, which Machin player only takes at its restart: the maximum and the default durations of the crossfades, the position of the fades and their timeline (« Crossfades » page), the peak threshold of the crossfades ([#823](https://github.com/dascritch/machincast/issues/823)), the output type, the on-air card and its level, the dead air in a sound (« Audio » page).
	The settings of the service also have the « Intranet » page, the last one ([#538](https://github.com/dascritch/machincast/issues/538), [§ 13.1](#131-https-server)).
	The settings of the service also have the « Backup » page ([#347](https://github.com/dascritch/machincast/issues/347)): the backups directory, typed or chosen through « Choose… », saved in `backup.directory` (the `[backup]` section only receives it if it differs from the home directory or was already there), and « Copy machincast.toml… », which copies the configuration file into a chosen directory, under the name `machincast-YYYY-MM-DDTHH-MM-SS.toml`, never over another file (`preferences.copy_configuration`), and says on the page where, or why it could not; greyed out without a configuration file.
	The settings of the service also have the « Plugins » page, after « Intranet » ([#587](https://github.com/dascritch/machincast/issues/587), `interface.plugins_page`, [§ 14](#14-plugins)): one expandable element per plugin of the plugins directory, then per plugin of `[plugins] enabled` that is no longer there, one under the other, without a table (`PluginEntry`): its arrow, its box, and its line « name version · can be enabled » or « · cannot be enabled », which the arrow or a click on the line expands; expanded, its description then « It cannot be enabled: » and each of its reasons (`plugins.availability`), for example « the table “cartwall__buttons” is missing: install the plugin with …/plugins/cartwall/install.sh »; a plugin whose tables are to be created can be enabled, and says « Its tables will be created when the settings are validated, after a backup of the database. »; a plugin that cannot be enabled is expanded from the start, never greyed out, so that its reasons can be read, and has no box, unless it is already enabled, to be unchecked.
	The checked list is saved in `[plugins] enabled`, in the order of the file then that of the page, without touching the `[plugins.<name>]` sections; without an enabled plugin, the section is not created; changed, it restarts the broadcast service like another setting, and the page says to restart the broadcasting, the indexing and the interface.
	Each window gives back as they are the settings it hides.
	A changed setting of the service (`preferences.service_changed`), broadcast service running, is saved then launches `systemctl restart machincast.service`, which asks for the password of an administrator (polkit rule); refused or in failure, the configuration file from before is rewritten, the settings from before come back in the interface, and the status bar says so (`MainWindow._restarted`).
	Service stopped, or without a service, they apply at the next start of Machin player.
	Its first page, « Crossfades » ([#234](https://github.com/dascritch/machincast/issues/234)), sets the granularity, the maximum duration and the default durations of the crossfades, and the position of the fades relative to the detected silences: « The fade-in, at the detected start » and « The fade-out, at the detected end », each « starts », « is ongoing » or « ends », saved in `crossfades.fade_in_position` and `crossfades.fade_out_position`.
	It also sets the silence threshold, from -100 to -0.1 dB, saved in `silences.threshold` ([#146](https://github.com/dascritch/machincast/issues/146), [#324](https://github.com/dascritch/machincast/issues/324)).
	A changed threshold launches the full audit at once, like the « Maintenance » menu (`MainWindow._audit_new_threshold`, [#401](https://github.com/dascritch/machincast/issues/401)); if a full audit launched from the interface is still running, it keeps the old threshold, and the status bar asks to launch it again at its end.
	A demonstration timeline, that of the pre-listen ([§ 8.3](#83-details-screen-of-a-sound)), not interactive, shows an invented 30 s sound, with silences of 3 s and 4 s removed on air, with an invented waveform (`timeline.demonstration_shape`), the typed default durations, even unchecked, and the chosen positions; it follows each setting, and its legend gives the played part.
	The « Audio » page sets, in its « Sound cards » group, the sound cards block ([#339](https://github.com/dascritch/machincast/issues/339); in service mode, on the PipeWire output, it adds the level of the on-air card (0 to 100 %) and its mute, read and set at once in the PipeWire of the service by `wpctl get-volume`, `set-volume` and `set-mute`, on the node found by `pw-dump` (`machincast.service_mixer`, [#381](https://github.com/dascritch/machincast/issues/381)), never saved in the configuration; unavailable, their tooltip says why, `machincast.interface.sound_cards.SoundCards`), which Machin prepare shares: the output type, `audio.output`, among PipeWire, PulseAudio and ALSA, the dummy output of the trials only if it is already configured; the on-air sound card and the pre-listen one, `audio.device` and `audio.preview`, each among the devices of the computer, the configured card at the top, « (to fill in) » for an air that has none, « (not found) » for an absent card, and the « Dummy output » entry (`factice`).
	The card of one is greyed out in the other, dummy output included, and « OK » never gives the same to both ([#116](https://github.com/dascritch/machincast/issues/116)).
	Another output type reads the cards again: the air goes back to « (to fill in) », except on the dummy output, and the pre-listen keeps its own if it is there, otherwise the first other card, otherwise the dummy output.
	The broadcast service, read by `systemctl` at the opening of the window (`service.read_state`): installed, the « Dummy output » entry of the air is greyed out, with the tooltip « Only without an installed broadcast service: the on-air output of a dedicated computer always plays on a sound card. », except on a PipeWire or PulseAudio output when a loaded plugin declares `virtual_output` in its manifest (`plugins.active().virtual_outputs`): the entry is then called « Virtual output (<plugins>) » and stays allowed, as at `install.sh --service` (`plugins.virtual_outputs`, [#822](https://github.com/dascritch/machincast/issues/822)); running, the output type, the on-air card and its « Test » button are greyed out, with the tooltip « Stop the broadcast to choose the on-air sound card. ».
	Each card has its « Test » button, which plays 2 seconds of a sine wave at 1000 Hz, at -3 dB (`sound_cards.sample_sound`), presented as « MachinCast interface », stream « Test sound », through the pilot of its pipeline, never in the thread of the interface: both buttons are greyed out during the sound, and the block says `Test sound on “Card”…`, then `Test sound played on “Card”.`, or `Test sound impossible on “Card”: …` (output that is not created, card that does not open, GStreamer error, or no end 5 seconds after the duration of the sound).
	« Test » is greyed out for an air to fill in (« Choose a sound card first. ») and for the dummy output (« The dummy output plays no sound. »).
	The hidden block stops its test sound; it also sets, in the « Dead air in a sound, on air » group, the switch to the fallback, the duration, from 1 to 300 s, and the level, from -100 to -0.1 dB, of dead air, saved in the `[dead_air]` section ([#122](https://github.com/dascritch/machincast/issues/122)); the settings of the crossfades are saved in the `[crossfades]` section of the configuration file by tomlkit, which keeps its comments; the cards opened afterwards follow them, and Machin player takes them at its next start; inactive without a configuration file; « Quit » (Ctrl+Q, [#854](https://github.com/dascritch/machincast/issues/854)), which closes the window like its close box, after the question about the modified cards.
	The « Database » page sets the expiry duration, from 1 to 3650 days, saved in `database.retention` ([#268](https://github.com/dascritch/machincast/issues/268)): the `[database]` section only receives it if it differs from 60 days or was already there; the cards opened afterwards date the erasing of a deleted element according to it, and `Machin purge` takes it at its next launch.
	The « Interface » page also shows or hides the « Clipping » light of the On air tab, saved in `interface.clipping`, and the On air tab follows it at once ([#191](https://github.com/dascritch/machincast/issues/191)).
	It sets the countdown of the next sound of the On air tab, « always » or from 0 to 60 seconds, saved in `interface.next_countdown` if it differs from 10 seconds or was already there, and the On air tab follows it at once ([#793](https://github.com/dascritch/machincast/issues/793)).
	It sets the rows loaded at a time by the list of the sounds of a bank card, that of the elements of a sequence or event card, and the list of the sounds, from 100 to 1,000,000, saved in `interface.table_rows` if they differ from 1,000 or were already there ([#383](https://github.com/dascritch/machincast/issues/383)); the cards opened afterwards follow them.
	It finally chooses the icon of the application ([#111](https://github.com/dascritch/machincast/issues/111)): a preview, the path of the image or « MachinCast icon », « Choose an image… » (SVG, PNG or JPEG; an image that Qt cannot read is not taken, and the page shows « Unreadable image: … ») and « MachinCast icon », which goes back to it.
	The image is saved in `interface.icon`, removed for the MachinCast icon.
	Its « Your installation » group ([#451](https://github.com/dascritch/machincast/issues/451)) sets the document, empty for that of the Desktop, which the field indicates, or chosen through « Choose the document… » (`dialogs.choose_document`, an existing file or one to create, never replaced), and the link of the team; « OK » is inactive as long as the link is not an `http://` or `https://` address; saved in `interface.notes` and `interface.team_link`, removed when they are empty.
	A changed icon applies at once to the windows, and to the shortcuts already installed in the applications menu and on the desktop (`machincast.shortcut.rewrite`), rewritten keeping their permissions, since under Wayland the taskbar and the menu take the icon of the shortcut; no shortcut is created.
	The status bar says where the icon was updated.
	At launch, an unreadable or missing icon leaves that of MachinCast, and the status bar says so.
- **View**: « Search… » (Ctrl+F) opens the tab of the global search ([#27](https://github.com/dascritch/machincast/issues/27), [§ 8.2](#82-search-and-navigation)); « Open the Sounds tab » and « Open the Feeds tab » open these lists ([#180](https://github.com/dascritch/machincast/issues/180)); « Open the Time grid tab » brings back to the foreground the fixed tab of the calendar, « Calendar » ([§ 8.2](#82-search-and-navigation)); « Open the Simulation tab » opens the tab of the simulation ([#37](https://github.com/dascritch/machincast/issues/37), [§ 8.7](#87-simulation-screen)); « Open the Airplay tab » opens the tab of the airplay ([#244](https://github.com/dascritch/machincast/issues/244), [§ 8.1](#81-default-screen)); « Open the API tab » opens the tab of the accounts of the intranet ([#537](https://github.com/dascritch/machincast/issues/537), [§ 8.15](#815-api-tab)); « Pre-listen… » opens the pre-listen window ([#116](https://github.com/dascritch/machincast/issues/116), [§ 8.3](#83-details-screen-of-a-sound)); after a separator, « Reopen the closed tab » (Ctrl+Shift+T) and the « Recently closed tabs » submenu, the last 5, the most recent at the top, read again at each opening, both inactive without a tab to reopen ([#428](https://github.com/dascritch/machincast/issues/428), `TabManager.add_reopening`).
	F5, without a menu entry since [#532](https://github.com/dascritch/machincast/issues/532) ([#148](https://github.com/dascritch/machincast/issues/148), `MainWindow.refresh`), reads again the open tab, the airplay of the On air tab and each open card (`Card.refresh`).
	A modified card asks the closing question (« before refreshing the card »): save then read again, abandon and read again, or leave it as it is; a refused saving leaves it too.
	The card of an element that is no longer in the database closes.
	The status bar names the cards left and closed.
	Switching to a tab also reads it again ([#241](https://github.com/dascritch/machincast/issues/241), `MainWindow._opened_tab`), if it is not being edited: a list, the incidents, the calendar, the search, the Airplay tab, the airplay of the On air tab, and a card that is not modified, without a question; a modified card stays as it is, and that of an element erased from the database closes (« Card closed, its element is no longer in the database: … »).
- **Broadcast**, at the top: « On-air monitor » ([#531](https://github.com/dascritch/machincast/issues/531)), with the headphones icon, then a separator ([#245](https://github.com/dascritch/machincast/issues/245)); it listens to the air at once in the pre-listen window ([§ 8.3](#83-details-screen-of-a-sound)).
	At the bottom, after a separator, « Regenerate the next titles » ([#858](https://github.com/dascritch/machincast/issues/858), `BroadcastControl.regenerate`) asks Machin player to draw again the next sound and the upcoming sounds, without stopping the current sound nor changing the grid; the status bar says « Next titles regenerated. »
	During the listening to the air, playing or paused, the entry, and the button of the cartouche of the state of the broadcasting of the On air tab, become « Stop the on-air monitor », which stops it; they become « On-air monitor » again at the stop, at the closing of the window or when it switches to a sound (`PreviewWindow.changed_listening`, [#256](https://github.com/dascritch/machincast/issues/256)).
	Alt+P does one or the other, in the main window; to leave it to it, « Public name » is reached by Alt+U in the cards.
	Then ([#25](https://github.com/dascritch/machincast/issues/25), `machincast.interface.control`): « Start the broadcast » or « Stop the broadcast », only the entry that serves being shown ([#530](https://github.com/dascritch/machincast/issues/530)); each entry that controls or modifies the air carries its icon, in this menu and in the right clicks of the On air tab (`icons`: `start`, `stop`, `restart`, `skip`, `insert`, `cut`), no emoji any more.
	With the `machincast.service` service ([§ 10](#10-installation-and-deployment)), each calls `systemctl start|stop|restart machincast.service` in a separate process (`QProcess`), without waiting: the polkit rule asks the polkit agent of the session for the authentication of an administrator; never `sudo`.
	This process has its own session, without a terminal (`control.systemctl`, [#558](https://github.com/dascritch/machincast/issues/558)): launched from a terminal, the interface does not let systemctl ask for the password there in text mode, competing with the shell that reads the same terminal.
	Without a polkit agent in the session (`ssh -X`, `su`), systemctl answers « Interactive authentication required » with systemd 255, or « Access denied as the requested operation requires interactive authentication… » with the recent versions, that of Ubuntu 26.04 included (`control.INTERACTIVE`): the same command opens in a terminal window (`control.authenticate_in_terminal`), where systemctl asks for the password, and the status bar says so; the interface follows the unit, until a new start (`InvocationID`, `service.invocation`) or its stop, for 2 minutes (`control.AUTHENTICATION_WINDOW`), then says how things stand, as after a successful command, or that nothing was authenticated.
	Without a terminal either, the status bar gives the `sudo systemctl …` command to run.
	The status bar says the success (« Broadcast started. », « Broadcast stopped. », « Broadcast restarted. ») or the failure, with the message of systemctl (« Broadcast not started: … »).
	`systemctl start` succeeds as soon as `Machin player` is launched ([#376](https://github.com/dascritch/machincast/issues/376)): the status bar then says « Broadcast starting… », and the interface follows the service (`machincast.service.read_startup`: `ActiveState`, `SubState`, `ExecMainStatus`), every second for 8 seconds (`control.STARTUP_WINDOW`).
	Running at the end of this delay, « Broadcast started. »; stopped, failed or restarted by systemd (`auto-restart`) before, an alert (`dialogs.warn_not_started`) and the status bar say « Broadcast not started: Machin player stopped, exit code 2. », followed by what the code means (`control.CODES`: 1, 2, 127), the alert with the last lines of the journal of the service since the request in details (`machincast.service.journal`, `journalctl --unit=machincast.service --output=cat`, readable by the `systemd-journal` group).
	The entries follow the state of the service (`ActiveState` of `systemctl show`, `machincast.service.read_state`), read again at launch, at the opening of the menu and after each command: stopped or failed, start; running, stop.
	As long as the broadcasting does not run (`arret` state of the state socket, [§ 5.4](#54-state-socket)), the status bar permanently shows « 🔇 Broadcast stopped » ([#322](https://github.com/dascritch/machincast/issues/322)).
	**Without the service**, the installation is not final: the status bar permanently reports it (« Non-final installation: broadcast without a service »), with a tooltip that says how to install the service; the menu then controls a **trial broadcast**, `Machin player` launched by hand (it is not `Machin player --simulation`, which plays nothing): « Start the trial broadcast » launches `bin/Machin player`, the very command of the service (`control.SERVICE_COMMAND`), which reads the configuration of the service, the `machincast.toml` of the MachinCast directory, and so broadcasts on the same device as it; in a terminal window (konsole, otherwise x-terminal-emulator), detached from the interface.
	An interface launched on another configuration says so in its status bar; `Machin player` announces at its start its output, its device and its configuration; « Stop the trial broadcast » sends `SIGTERM`, like `Ctrl-C`, to the process that answers on the state socket (its pid, read by `SO_PEERCRED`, `StateClient.player_pid`), and announces the stop when the socket closes.
	Start is only shown without a broadcasting on the socket, stop only with it.
- **Interruptions** ([#104](https://github.com/dascritch/machincast/issues/104), [#228](https://github.com/dascritch/machincast/issues/228), [#530](https://github.com/dascritch/machincast/issues/530), `machincast.interface.interruption.OnAirMenu`): after a separator, four submenus: « Restart » « this sound », « this sequence », « this event » ([#366](https://github.com/dascritch/machincast/issues/366)); « Skip » « to the next sound », « after this sequence »; « Insert after this sound » « a sequence », « a sound from a bank », each chosen in the submenu of the non-deleted sequences or banks, read again at its opening; « Cut » « this event by the background programming », « by a fallback ».
	They follow the state of the state socket: each is only active if its element is on air, the last outside the background programming (`event_priority`), and its tooltip names it (« “Café à minuit” ») or says why it is inactive (« Nothing on air », « No sequence on air », « The background programming is already on air », « A stream has no beginning »).
	Restarting the event names the one that lends its name, and stays active in the background programming.
	Destroyed by Qt without the interface asking for it ([#658](https://github.com/dascritch/machincast/issues/658), `OnAirMenu.alive`, `watched`), the entries are recreated at the next state, instead of raising an error at each state.
	A whole destroyed menu, « Broadcast » or « Plugins », or the entry of « Maintenance » that gives the read privileges, is set aside (`machincast.interface.lost`): neither the next state, nor the opening of a menu raise an error, and the log notes, once for each, the call stack that found it destroyed.
	The log notes once `entries of the Broadcast menu destroyed, recreated at the next state of Machin player`, with the call stack of their destruction, to find its cause; the entries of the « Tabs » menu, rebuilt at each opening, log it likewise (`TabManager._lost`).
	At the closing of the window, their destruction is not logged, nor that of the entries of the old submenus that a rebuild has deleted.
	Chosen, it sends the request at once, without a question (decision of [#104](https://github.com/dascritch/machincast/issues/104)); the status bar announces it (« Skip to the next sound requested. »), or says that `Machin_player` does not answer on its state socket.
	« Cut » « by a fallback » ([#323](https://github.com/dascritch/machincast/issues/323), `interruption.fill_fallback`): the non-deleted fallback events are read again at the opening of the menu and when the grid changes (`interruption.read_fallback`); inactive without them (« No fallback event ») or with nothing on air; with only one, it cuts by it, its tooltip naming it; with several, a submenu names them, by name.
	Chosen, it sends the `cut_by_fallback` request ([§ 5.4](#54-state-socket)), and the status bar announces it (« Cut by the fallback “Attente” requested. »), or « Cutoff impossible: Machin player does not answer on its state socket. ».
- **Plugins** ([#587](https://github.com/dascritch/machincast/issues/587), `plugins_page.fill_menu`), opened by Alt+U (Alt+P stays for the on-air monitor), read again at each opening: one entry « <name>… » per plugin of `[plugins] enabled`, in its order, or « No plugin enabled », greyed out.
	It opens the window of the plugin (`PluginWindow`), at least 70 characters wide, so that its texts can be read there: its name, its version and its description, in the language of MachinCast, then the settings it brings, a `QWidget` that it answers at the requested point `interface.plugin_window`, with the window as `parent` (`Points.collect_from`, the only plugin of the window); without settings, « This plugin brings no settings here. ».
	This window has no « Close » button: the cross and Escape close it, and a plugin that saves closes it at the end of its saving ([#959](https://github.com/dascritch/machincast/issues/959)).
	The « Save » button of a plugin window is greyed until a field has changed, and greyed again once saved ([#959](https://github.com/dascritch/machincast/issues/959)).
- **Empty screens** ([#882](https://github.com/dascritch/machincast/issues/882), `machincast.interface.empty_screen`): as long as a kind has no non-deleted element, its tab replaces its table (`List._show_invitation`), or its screen for the On air tab without any event (`DefaultScreen.show_empty`), by a centred invitation: a text that says what the kind is for, and buttons that create the first element.
	The text of an invitation is read over its whole height, whatever the width of the tab: its paragraphs are in a centred column, 640 pixels wide at most ([#898](https://github.com/dascritch/machincast/issues/898)).
	Each button starts with ➕ and emits `requested_first(kind, preset)`, which the window handles through `MainWindow._create_first`: a new card, prefilled for an event by `EventCard.prefill`: « continuous », a background programming named like the one that the interface creates; « show », a regular show of the next full hour, the day of the week ticked; otherwise the blank card.
	A filter that finds nothing keeps the table; the invitation is read again like the tab, at its opening and at F5.
	The launch creates a background programming, through the guarantee of the background programming ([§ 8.10](#810-guaranteed-background-programming)).
- **Kinds shown** ([#898](https://github.com/dascritch/machincast/issues/898), `machincast.interface.kinds`): a radio without a sequence, or with fewer than two non-deleted events or two banks, has nothing to distinguish there.
	The sequence shows as soon as one exists, the event and the bank as soon as there are two.
	A kind that is not shown has no column in the tables of the interface: the On air tab, the airplay tab, the incidents (bank, event) and the simulation (`Columns.absent`).
	It has no « Event », « Sequence » or « Bank » row either for the current sound and the next one of the On air tab (`DefaultScreen.show_kinds`), and its entries are absent from the « Broadcast » menu and from the right-click menus of the On air tab: « Restart this sequence », « Restart this event », « Skip after this sequence », « Cut this event by the background programming », « Insert a sequence » and « Insert a sound from a bank » (`OnAirMenu.show_kinds`).
	The kinds are read again like the invitation of the On air tab (`MainWindow._check_empty_screens`), and at each rereading of a table; an unreadable database shows them all.
	A column that the account had hidden stays hidden when its kind comes back, and a column hidden for its kind is never kept as hidden in the settings of the views.
- **Plugin banner** ([#822](https://github.com/dascritch/machincast/issues/822), `machincast.interface.plugin_banners`): under the banner of the connections to validate, above the tabs, an orange-bordered frame shows the texts that the plugins answer at the `interface.banners` point, asked every second, one line each; it disappears when no plugin has anything to say.
	An answer that is not a list of texts is recorded in the log, and left.
- **Maintenance**: « Output monitor… », to come; « Quick indexing » and « Full audit » (below).
- **Help**: « Help on … » and « Contextual help » first, then a separator ([#534](https://github.com/dascritch/machincast/issues/534), `machincast.interface.tab_help`).
	« Help on … » names the kind of the displayed tab, like « Help on the list of banks » or « Help on the card of an event », and opens its help page, `doc/<language>/utilisateur/aide/<page>.md` in the language of the session ([#769](https://github.com/dascritch/machincast/issues/769)), on GitHub, at the same version as « Documentation » (`tab_help.address`).
	Each kind of tab has its page: the On air tab, the five lists, the five cards, the time grid, the simulation, the airplay, the search and the incidents (`tab_help.KINDS`).
	A page describes each element of the screen on a numbered line, « 1. **Name**<!-- qt_name -->: what it does. », `qt_name` being the Qt object name of the widget, or its attribute in the screen, as a comment, invisible to the reader ([#975](https://github.com/dascritch/machincast/issues/975)); the number is that of its annotated image, `doc/fr/captures/aide/<page>.png`, and `doc/en/captures/aide/<page>.png` in English, which Machin dev-screenshots redoes.
	« Contextual help » (F1) takes these lines up as tooltips (`tab_help.ContextualHelp`): hovering a described element of the displayed tab shows its help, and clicking on it keeps it open, without passing on the click; the entry becomes « Disable contextual help » (F1), and the status bar recalls it.
	The contextual help follows the displayed tab; without the help page in the installation, it shows nothing.
	« Documentation » opens the on-air guide in the language of the session, `doc/fr/utilisateur/README.md` in French, `doc/en/utilisateur/README.md` otherwise ([#769](https://github.com/dascritch/machincast/issues/769)), on GitHub, in the web browser ([#128](https://github.com/dascritch/machincast/issues/128)): that of the `v<version>` tag when the installed code is that of the release (at the commit of the tag, or outside a git repository for a published version), that of `main` otherwise ([#208](https://github.com/dascritch/machincast/issues/208), `version.documentation`); « Your installation… » ([#451](https://github.com/dascritch/machincast/issues/451), `machincast.interface.installation_notes`) opens the document of the team, `interface.notes` or, without it, that of the Desktop (`xdg-user-dir DESKTOP`, the home directory otherwise), named « Votre installation MachinCast.md » in French (`machincast.notes`): if it is missing, it is created from the template of the language of the session (`templates/installation.<language>.md`, `installation.md` in English), never over a file.
	It always opens in a text editor, detached ([#491](https://github.com/dascritch/machincast/issues/491)): the first present of `EDITORS`, kate, kwrite, gnome-text-editor, gedit, mousepad, xed, pluma, featherpad, otherwise the application that the desktop associates with `text/plain` (`xdg-mime query default text/plain`, its `.desktop` looked for in `XDG_DATA_HOME` then `XDG_DATA_DIRS`), launched by `gio launch`; never that of the `.md` files, often a viewer like Okular; without an editor, the status bar says « Your installation: no text editor found; the document is … »; otherwise, the status bar says which one, and whether it has just been created.
	« Team link… » opens `interface.team_link` in the browser, inactive without it, with the tooltip « Address to give in File → Interface preferences…, Interface page. »; « Report a problem… » opens the GitHub tickets in the web browser (`dialogs.open_page`); « Version » shows the version number and the date of the last commit of the repository from which MachinCast is installed, in the time of the computer (`machincast.interface.version`, `dialogs.show_version`), or says that it is unknown outside a git repository or without git.
	For a published version ([#208](https://github.com/dascritch/machincast/issues/208)): `MachinCast 0.9.0, published on 2026-10-28, commit 1a2b3c4.` at the commit of its `v<version>` tag (`git describe --tags --long --match v<version>`), `…, plus 3 changes, the last on 2026-10-30 at 15:00, commit 5d6e7f8.` after it, `MachinCast 0.9.0, published on 2026-10-28.` outside a git repository; under this text, the links « Code » (the repository), « Author: DaScritch » (https://dascritch.com), « Co-author: Guillaume St Étienne » (https://fr.linkedin.com/in/guillaumese/fr) and « For: <FMR> » (https://radio-fmr.net), which open in the web browser ([#332](https://github.com/dascritch/machincast/issues/332), `dialogs.version_window`), then its news.
	The publication date and the news come from the news file of the language of the session ([#369](https://github.com/dascritch/machincast/issues/369), `version.news_file`): `src/machincast/interface/news.fr.md` in French, `news.md`, in English, for any language that does not have its own `news.<language>.md`; one `## <version> — <YYYY-MM-DD>` section per published version, the most recent first, the same as in `RELEASE.md`.
	The news of the installed version also open once, at the first launch that discovers it (`MainWindow._show_news`, `dialogs.show_news`), before the guarantee of the background programming; the version seen is remembered, for the account, in `vues.ini` (`nouveautes/vues` key).
	Publication procedure: [doc/fr/developpement/release.md](developpement/release.md).
- **To come**: an inactive entry, whose tooltip gives the ticket; it becomes active with its ticket.
	Adding an element is done from its list ([§ 8.2](#82-search-and-navigation)); the output of the pre-listens is chosen in the pre-listen window, which the « View » menu opens ([#29](https://github.com/dascritch/machincast/issues/29)).

Implementation of the reindexing ([#38](https://github.com/dascritch/machincast/issues/38), [#120](https://github.com/dascritch/machincast/issues/120), `machincast.interface.index`):

- **« Maintenance » menu**, with « Quick indexing » and « Full audit »: the two modes of `Machin_indexer` ([§ 6.0](#60-indexing-modes)).
	Then « Indexing status… » ([#392](https://github.com/dascritch/machincast/issues/392), `machincast.interface.indexing_status`): a window, unique, read again in the database every two seconds as long as it is open, which counts the directories of the active banks, each once, scanned since the last start of `Machin_indexer` noted in the log (`bank_directories.scanned_at`; without a noted start, those already scanned once) and to scan, and the non-deleted file sounds: detected, with the summary indexing only (`checked_at` without `audited_at`) and with the full indexing (`audited_at`); below, two pie charts drawn by the window, directories and sounds, with legend, numbers and proportions.
	After a separator, « Database maintenance… » ([#127](https://github.com/dascritch/machincast/issues/127)) first asks « Are you sure you want to launch this operation? », giving the absolute location where the backup will be saved (`dialogs.confirm_maintenance`, `control.maintenance_backups`).
	« Choose the location… » opens the directory selector on this location, then asks the question again with the chosen one; an abandoned choice keeps the previous one.
	Enter and Escape cancel it, and the status bar then says that nothing was launched.
	« Export the database… » ([#347](https://github.com/dascritch/machincast/issues/347), `control.Export`) launches `Machin backup-db --backups <backups directory>`, with the configuration of the interface, in a `QProcess`, without a terminal; the entry is inactive until its end, which the status bar announces: « Database exported into … », or « Database export impossible: … », with the last line of its output, without its timestamp.
	« Export the settings file… » ([#853](https://github.com/dascritch/machincast/issues/853), `parameters_export.run`) copies the `machincast.toml` of the interface into the backups directory of its configuration, created if needed, through `preferences.copy_configuration`, that of the « Copy machincast.toml… » button of the service settings.
	The copy, `machincast-YYYY-MM-DDTHH-MM-SS.toml`, never replaces another file, is readable only by its owner (0600) and is registered in the list of the files of MachinCast.
	The status bar says « Settings file exported to … », or « Export of the settings file impossible: … ».
	Confirmed, the maintenance opens `Machin maintenance-db --backups <location> --keep-open`, with the configuration of the interface, in a terminal of the computer (`control.launch_maintenance`, konsole or x-terminal-emulator); the status bar says that it is launched, or that no terminal was found.
	A quick indexing and a full audit can run together ([#401](https://github.com/dascritch/machincast/issues/401)): the entry of a mode is inactive as long as its indexing, launched from here, runs, and the database maintenance as long as one or the other runs (`MainWindow.launched_indexings`).
	Finally, « Give the broadcast service the right to read the sound files… » ([#381](https://github.com/dascritch/machincast/issues/381), `control.launch_grant_read`) opens `Machin grant-read --keep-open`, with the configuration of the interface, in a terminal; it is inactive without an account of the service, with a tooltip that says that Machin player then reads with the account that launches it.
	« Disk space… » ([#533](https://github.com/dascritch/machincast/issues/533)) opens the window of `machincast.interface.disk_space`: the mount points of the home directory of the sounds and of the directories of the banks that the account of the service reads, or, without a service, the account of the interface (`disk_space.mounts`), each once, with its free space and its size, then a line for the disk cache of the waveforms (`disk_space.waveform_line`, [#947](https://github.com/dascritch/machincast/issues/947)): its directory, the free space and the size of its mount point, and, if it does not write, why (“disabled: limit of 0 MB”, “not writing any more: under 10% of free space on this disk” or “not writing any more: directory not writable”); then a table of the directories indexed by a non-deleted bank (directory, bank, occupied volume, free space of its mount point).
	The volume is counted in a separate thread (`disk_space.Counter`, `occupied`), without following the links, « counting… » meanwhile, « unreachable » for an absent or unreadable directory; a double-click on the directory opens it in the file manager (`dialogs.open_folder`).
	Nothing is written.
	« Sound cards always awake » ([#499](https://github.com/dascritch/machincast/issues/499), `interface.power_save_switch`) is no longer in this menu, but in the settings of the service, « Audio » page, under the sound cards ([#532](https://github.com/dascritch/machincast/issues/532)): the box acts at once, without waiting for « OK », and writes under it what is done; it is checked when the settings of `machincast.power_save` are installed: without an account of the service, choosing it launches `pkexec` on `python -m machincast.power_save enable`, or `disable`, with the authentication of an administrator, and it says what is done, or that the authentication is refused (codes 126 and 127 of pkexec); with the service, it is inactive, install.sh --service holding the settings.
	The « Audio inputs » block ([#622](https://github.com/dascritch/machincast/issues/622), child ticket of [#513](https://github.com/dascritch/machincast/issues/513), `interface.audio_inputs.AudioInputs`), in the settings of the service only, « Audio » page, after the sound cards, lists the sound card inputs that MachinCast can put on air, like a stream, `audio.inputs`: a two-column table, « Name », editable, and « Input », the name that the computer gives to the device, its identifier as a tooltip.
	The inputs to add are those of the computer (`audio.input_devices`, `Audio/Source` class, without the `.monitor` monitors of the outputs; with the service, those of its PipeWire too), outside the air, the pre-listen and the inputs already listed; « Add this input » adds it under this name, « Remove the input » removes the chosen row.
	An input of the configuration that the computer no longer sees stays, « {device} (not found) ».
	An empty name, or one taken by two inputs, makes « OK » inactive, and the block says why; a name is saved without the spaces that surround it.
	Each input has, in a third « Level » column, its VU meter ([#624](https://github.com/dascritch/machincast/issues/624), `InputLevel`, `monitor.InputMonitor`), which shows its modulation as long as the block is shown, and stops when the window closes; an input not found says in its place « Not found: this computer does not see this audio input. », and is retried like a monitoring port.
	« 🎧 Pre-listen », active for a chosen row, listens to this input on the pre-listen output, never on air (`InputPreview`), until « ⏹ Stop the pre-listen »; a pre-listen on the dummy output makes it inactive, with the tooltip « The pre-listen output is the dummy output: nothing to hear. ».
	Both capture the input through `monitor.input_source`: under PipeWire, `pipewiresrc` locked on it, through the PipeWire of the service when it runs, like the on-air monitor; under PulseAudio or ALSA, `pulsesrc` or `alsasrc`; the test signal on the dummy output.
	They present themselves as the « Audio input monitoring » stream of « MachinCast interface ».
	The service installed, changed inputs are reserved right after « OK », without running `install.sh --service` again (`InputReservation`): `pkexec` launches `python -m machincast.input_reservation --config <configuration>`, with the authentication of an administrator, which rewrites the WirePlumber fragment of the sessions of the computer ([§ 10](#10-installation-and-deployment)) and restarts `machincast-wireplumber.service`; then the interface restarts the WirePlumber of its session (`systemctl --user restart wireplumber.service`), which releases the inputs.
	The status bar says « Audio inputs reserved for the broadcast service. », or why they are not: authentication refused (codes 126 and 127 of pkexec), pkexec absent, or the last line of the error.
	The command ends with 0 if the inputs are reserved, 1 if they could not be, 2 for an invalid configuration, without writing anything.
	With the service installed, the addition of a directory to a bank, or of files to the list of the sounds or to a bank, passes them through a sieve before adding them (`machincast.interface.service_access.screen`): what the service already reads is always accepted, even in `/home` (a directory like `/home/musiques`, opened to the `machincast` account by the administrator); unreadable in a home directory, they are refused, and the interface says to drop the sounds into `/home/machincast`; unreadable by the service in another sensitive tree, refused too; elsewhere, unreadable, they are added, and the interface offers to have the service read them (« Let it read them »).
	It says how things stand, in the card or the status bar.
- **Separate process**: the interface launches `Machin_indexer --window` (and `--full-audit`), with the Python of the interface and with its configuration (`indexing_command`), in a detached process (`launch_detached`, `QProcess.startDetached`).
	Closing the interface does not wait for it and does not stop it.
	As long as this process runs (`active_process`, looked at every second), the actions of the menu are inactive; at its end, the status bar says so, and refers to the refreshing of the tabs.
	A process that does not launch is reported in the status bar.
- **Log** (`machincast.interface.indexing_log.LogWindow`): the window of `Machin_indexer --window`.
	`Indexation` runs `indexer` there in a separate thread, with its role in the database, and relays as they come the lines that the indexer logs, as in the terminal ([§ 6.3](#63-outputs)): indexed sounds, anomalies, summary.
	At the end, the window concludes with the summary and the number of anomalies.
	A missing decoder, an unreachable database or another indexing of the same mode running interrupts the indexing, and the log says so; the transactions already done remain.
- **Closing of the log**: during the indexing, `dialogs.confirm_indexing_stop` asks whether to stop it (« Continue » by default, Escape too).
	« Stop » sets the stop of the indexer, which stops after the current file; the window then closes, and the process stops.

### 8.12 Details screen of a sequence

Decided with ticket [#99](https://github.com/dascritch/machincast/issues/99).

- Internal name and public name.
- Hiding of the artist and of the title.
- Ordered list of sounds and/or banks, reorderable by drag and drop, duplicates allowed, never another sequence.
	An empty sequence is saved, with a warning, and the list of the sequences reports it as an anomaly ([#138](https://github.com/dascritch/machincast/issues/138)).
- Warning when a « do not repeat » bank takes two adjacent rows: the second call will be ignored at broadcasting (`rundown.ignored_calls`, without loop).
	The warning does not prevent saving.
- List of the events where the sequence appears.
	Its deletion follows the rule of [§ 8.9](#89-deletion).

Implementation ([#112](https://github.com/dascritch/machincast/issues/112), `machincast.interface.sequence_card`), with what is common to the cards (`machincast.interface.card`, [§ 8.4](#84-details-screen-of-a-bank)):

- **Tab**: « Sequence: <internal name> », from the list of the sequences; « New sequence » opens an empty card, with inherited hiding.
- **Fields**: names saved without the spaces that surround them, an empty public name as NULL; hiding « According to the bank or the sound » (NULL), « Hidden » (true), « Shown » (false).
	An empty or already taken internal name leaves the card modified, with a message; a sequence without an element is saved, and the card warns that it plays nothing ([#138](https://github.com/dascritch/machincast/issues/138)).
- **Elements** (`machincast.interface.items`, common with the card of an event): kind, name (artist and title of a sound, the name of the file of a sound not yet decoded, the internal name of a bank) and detail (location of a sound; mode of a bank, and « do not repeat »).
	Reorderable by drag and drop or by « ↥ Move up » and « ↧ Move down », which move all the chosen rows together ([#527](https://github.com/dascritch/machincast/issues/527)); a row is not dropped into another.
	Copy and paste ([#129](https://github.com/dascritch/machincast/issues/129), `ItemList.copy`, `paste`, `machincast.interface.clipboard`): the rows can be chosen several at a time (Ctrl, Shift); Ctrl+C, or « Copy » on right click, puts the chosen rows, in their order, into the clipboard, in the `application/x-machincast-items` format (kind, identifier, file of a sound not yet in the database, feed of a stream to create) and as text, one line per element, its columns separated by tabs.
	Cut ([#528](https://github.com/dascritch/machincast/issues/528), `ItemList.cut`, `BankCard.cut_sounds`): Ctrl+X or « Cut » on right click copies the chosen rows then removes them; « Select all » on right click chooses them all, the last one current.
	The « Table » menu of the window, after « Tabs » (`machincast.interface.table_menu`), acts on the table of the displayed tab, the one that has or had the focus (`columns.of_widget`): « Copy lines », « Cut lines », « Paste lines », « Export lines… », « Reset the columns »; an entry that this table does not allow is inactive.
	Ctrl+V, or « Paste », reads the elements again in the database, adds them after the current row, or at the end of the list, and leaves them chosen, in the same card or another, of an event or of a sequence; « ➖ Remove the element » removes all the chosen rows.
	A sequence pasted in a sequence is set aside, and the card says so (« Set aside, a sequence does not contain a sequence: … »); an element erased from the database since the copy is not pasted.
	The addition is done among the sounds and banks already in the database (`Choix`, with the remark that an element can come back), or by a drop of sound files, as on the card of a bank: copy only, a file not yet in the database becoming a `preview` sound at the saving.
- **Pages** ([#383](https://github.com/dascritch/machincast/issues/383), `ItemList.load`, `load_more`, `load_all`): like the sounds of a bank ([§ 8.4](#84-details-screen-of-a-bank)), the elements are read by pages of `interface.table_rows`, in the order of the positions; reaching the bottom of the list reads the next one, without modifying the card (`loaded` signal, distinct from `changed`).
	As long as some remain, the title of the group says « Items: N shown out of T, the rest is loaded as you scroll down »; the « do not repeat » warning only bears on the rows read, and does not loop; the card of an event knows whether a stream remains among the elements not yet read (`tail_stream`), for its fallback of a fallen stream.
	A copy reads everything.
	The additions first read everything; at the saving, a list that the user has not changed is not rewritten (`ItemList.modified`), and a changed list first reads what remains, then is written in one query for the kept rows (`UPDATE … FROM unnest`) and one per kind for the new ones.
- **Write**: at the saving, a row that stayed in the list keeps its identifier in `sequence_items`, at its new position, so that `airplay.sequence_item_id` still designates it ([§ 4.3](#43-playlist-of-an-event)); the removed rows are deleted, the new ones added.
	A sound or a bank erased from the database in the meantime is forgotten.
- **Warning**: under the list, one line per skipped call, « Line N: the bank “…” has just played, and never plays twice in a row: this call will be skipped. », recomputed at each change of the list.
- **Links**: opening an element or an event opens its card, through `Card.requested_opening`, which the window handles as the opening of a list row.

### 8.13 Stream feeds

- Creation, modification and deletion of the feeds ([§ 3.1](#feeds)); a feed that a stream follows cannot be deleted.
- Pre-listen of the stream as the card sets it.

Implementation ([#34](https://github.com/dascritch/machincast/issues/34), `machincast.interface.feed_card`, `lists.FEEDS`):

- **Tab**: the list of the feeds (name, address, number of streams that follow it), with « New feed »; one card per feed, « Feed: <name> », with what is common to the cards ([§ 8.4](#84-details-screen-of-a-bank)).
- **Buffer** ([#351](https://github.com/dascritch/machincast/issues/351)): a slider from 2 to 10 seconds, by steps of one second, its value next to it (« 6 s »), 2 for a new feed, with its explanation: short, the stream starts quickly but it may be insufficient; long, it holds better but takes more time to start and to restart.
	It applies to the streams that follow the feed, at their next start.
- **Fields**: required and unique name, required address, saved without the spaces that surround them.
	The broadcasting reads the address of the feed at each play: a new address applies to all the streams that follow it.
- **Pre-listen…** ([#803](https://github.com/dascritch/machincast/issues/803), `FeedCard.source`, `FeedCard.requested_source`, `PreviewWindow.preview_source`): opens the pre-listen window ([§ 8.3](#83-details-screen-of-a-sound)) on the stream as the card sets it, even not yet saved: its address and its buffer, which the gauge of the pre-listen aims at; the title of the window is the typed name, « New feed » without a name.
- **Authentication** ([#804](https://github.com/dascritch/machincast/issues/804), `FeedCard.wanted_authentication`): a list, « None », « Account and password » or « HTTP header with a token »; the account for a password, the name of the header for a token (« Authorization » if empty), and the secret, « Password » or « Value », masked.
- **Fallback addresses** ([#805](https://github.com/dascritch/machincast/issues/805), `FeedCard.fallbacks`): an editable list, « + » adds a line to type, « − » removes the chosen one, « ▲ » and « ▼ » have it tried earlier or later; double-clicking an address changes it.
They are saved without the spaces around them, without the empty ones; an « input: » address is refused there.
The pre-listen tries them in order likewise, and tells the fallback address played, with the reason of the one left.
An audio input feed has none.
	An empty account, or an empty secret without a secret of the same kind in the database, is refused (« The account is required. », « The secret is required. »); a secret to write without a `parameters.key` key too (`MissingSecretKey`).
	The empty field, marked « unchanged », keeps the secret in the database; « None » removes the authentication.
	The eye reveals the secret, typed or decrypted: the service installed, a question explains that the password of the session is needed, not that of the stream, then `pkcheck` checks the `org.machincast.reveal-secret` action ([#797](https://github.com/dascritch/machincast/issues/797)); refused, the secret stays masked, and the card warns « Secret not revealed: … »; without the service, it is revealed without asking anything.
	The pre-listen authenticates likewise, with the typed secret, otherwise the one in the database.
	Without an address, the button is inactive, « Type the address of the feed to pre-listen to it »; on the « Dummy output » entry of the pre-listen, greyed out as everywhere ([#339](https://github.com/dascritch/machincast/issues/339)).
	It replaces the stream test, which the card of a feed no longer has; the card of a stream and the On air tab keep theirs.
- **Right click on a feed** ([#323](https://github.com/dascritch/machincast/issues/323), `List.item_menu`, `interruption.fill_feed`): « Pre-listen… » of the stream that follows the feed (an active one first, the oldest), if there is one; then « Cut the event by this feed », or, when the background programming is on air, « Cut the background programming by this feed », inactive with nothing on air or without an active stream that follows the feed; chosen, it sends at once the `cut_by_feed` request ([§ 4.9](#49-manual-interruption)), and the status bar announces it (« Cut by the feed “Studio mobile” requested. »).
- **Streams that follow it**: by title, or by the address for a stream without a title; opening one of them opens its card.
- **Audio input feed** ([#623](https://github.com/dascritch/machincast/issues/623), `machincast.interface.input_feeds`): saving the Broadcast service settings with changed inputs ([§ 8.11](#811-menu)) gives each new input its feed, and an active stream that follows it, with the name of the input; a renamed input renames its feed; a name taken by another feed leaves the input without a feed, or its feed under its old name, and the status bar says « Audio input “…” has no feed: another feed already has this name. ».
	A removed input keeps its feed and its stream: its card warns at the top « Audio input removed from the broadcast service settings: its streams no longer play anything. ».
	The card of an input feed shows « Audio input: » and its device, read only, without a buffer; its pre-listen captures the input; its name does not change there, its tooltip says where; the list shows its address, `input:` followed by the device.
	The card of a feed refuses an address that starts with `input:`: « An address starting with “input:” is reserved for the audio inputs of the broadcast service settings. ».
- **Deletion**: `deletion.question` raises `Prevented` for a feed that a stream follows (the foreign key is `ON DELETE RESTRICT`): the card names the streams, without asking a question.
	Otherwise, the usual confirmation ([§ 8.9](#89-deletion)).

### 8.14 Duplication

An event, a sequence or a bank is duplicated to make a variant of it without typing everything again ([#130](https://github.com/dascritch/machincast/issues/130)).

Implementation (`Card.copy`, `machincast.interface.card.copy_name`, `MainWindow._duplicate`):

- **Access**: the « Duplicate » button at the foot of the card, active for a saved element whose card is not modified; the right click on a row of the Events, Sequences and Banks lists, « Duplicate » entry (`List.line_menu`, `Source.duplicable`).
	The sounds and the feeds are not duplicated.
- **New card**: the copy opens in a new tab, « New sequence, copy of Passage pub », without writing anything in the database.
	Its internal name is that of the original followed by « (copy) », or « (copy 2) », « (copy 3) »… if it is taken, shortened to fit in the 255 characters; the public name is the same.
	The card is modified from its opening: « Save » creates the element, « Cancel the changes » reads the original again, and closing the tab asks what to do with the copy, as for any modified card.
- **What is copied**:

| Element | Copied | Not copied |
| --- | --- | --- |
| Sequence | public name, hiding, elements in order | the events where it appears |
| Event | priority, public name, hiding, playlist in order | start, end and recurrence days: a show or a special is not saved without a start, and the refusal of the overlaps applies as to any event |
| Bank | public name, mode, hiding, « do not repeat », crossfades, fade-in and fade-out near a peak, durations of the sounds, directories | the list of the sounds: the next indexing fills it from the directories |

- **Original intact**: the rows of a copied list are new rows of the copy (`ItemList.load(…, copies=True)`); the saving never takes a row of another sequence or of another event.
	If the original is erased from the database while its copy is open, « Cancel the changes » and the refresh leave the copy as it is, saying so; it is still saved.

### 8.15 API tab

The accounts of the intranet and of the API ([#537](https://github.com/dascritch/machincast/issues/537), child ticket of [#524](https://github.com/dascritch/machincast/issues/524)), in the « API » tab, which « Open the API tab » of the « View » menu opens (`machincast.interface.api_tab`).
The tab carries the key, `icons/api.svg`, closes, and reopens at the next launch like the Airplay tab.

- The table of the accounts (`api-utilisateurs` view) gives their name, their role, their state, `active` or `disabled`, and their creation date.
- « ➕ New user… » opens the window of an account (`ApiUserDialog`, `ui/api_user.ui`): name, password, confirmation, role.
	It stays open and says why as long as the input does not fit (`api_tab.refusal`): empty name, name outside the letters without accent, digits, dot, hyphen and underscore, name already taken, password of less than 12 characters (`passwords.MINIMUM_LENGTH`), different confirmation.
- The chosen account: « Role » changes it at once; « Change the password… » reopens the same window, without the name nor the role; « Disable » disables it, and becomes « Enable »; « ❌ Delete… » deletes it, after confirmation.
	Changing the password, like disabling the account, ends all its sessions, valid as to validate, and the status bar says how many; enabling it again revives none: a password that has leaked stops serving at once ([#548](https://github.com/dascritch/machincast/issues/548), `api_users.end_sessions`).
	Each action says so in the status bar.
- The password is never kept: only its salted scrypt hash, computed by the standard library (`machincast.shared.passwords`), goes into the database, and is checked in constant time.
- Under the accounts, the sessions of the chosen account ([#539](https://github.com/dascritch/machincast/issues/539), `api-sessions` view): their state (`to validate`, `valid`, `invalid`), their origin (`intranet` or `desk`), their opening, their deadline, the address and the browser of the remote computer, the most recent at the top.
	« Invalidate the session » cuts the chosen session, already invalid greyed out; « ➕ New API session… » generates one, valid at once for `intranet.session` hours, and shows its token only once (`api_tab.show_token`): the database only keeps its hash.

## 9. Configuration

- TOML format, read by `tomllib`.
- The `machincast.toml` file is in the directory of the project and is ignored by `.gitignore`.
	The versioned model, documented key by key, is `machincast.exemple.toml`.
- Without an option, each binary reads the `machincast.toml` of the MachinCast directory (local repository or unpacked release), whatever the current directory, whether it is called directly or through the wrapper.
	This directory is deduced from the location of the Python package, installed in editable mode; it is also that of the wrapper, which calls the binaries of its `.venv` ([#76](https://github.com/dascritch/machincast/issues/76)).
	The `--config <file>` option, common to all the binaries and passed by the wrapper, allows using another configuration, notably for the tests.
- Relative paths are resolved from the directory of the configuration file.
- Any unknown key or section is refused.
	A missing required key, an invalid type or a value outside the possible choices stops the binary with code 2 and a message that names the file and the key.
- New keys will be added as the project goes; each is documented in the model.
- Sections, keys and values are in English ([#357](https://github.com/dascritch/machincast/issues/357)), as are the comments of the model.
- The `[intranet]` section, optional ([#538](https://github.com/dascritch/machincast/issues/538)): `enabled` (false by default), `address` (IP address to listen on, `0.0.0.0` by default), `port` (from 1024 to 65535, 8443 by default), `validation` (minutes to validate a login at the desk, from 1 to 1440, 30 by default), `certificate` and `key` (a certificate and its key, in PEM, one with the other); see [§ 13](#13-intranet-and-api).
- The `[plugins]` section, optional ([#585](https://github.com/dascritch/machincast/issues/585)): `enabled` (the enabled plugins, a list of names, each once), `directory` (the directory of the plugins, `plugins/` of the repository by default), and one `[plugins.<name>]` section per plugin, its settings, which the plugin reads; see [§ 14](#14-plugins).
	An old French section (`[base]`, `[sorties]`, `[metadonnees]`, `[lecture]`, `[blanc_antenne]`, `[blancs]`, `configuration.OLD_SECTIONS`) is refused, and the message names its English name: no compatibility, the installations are redone from scratch.
	Since the switch of the code to English ([#359](https://github.com/dascritch/machincast/issues/359)), the code uses these same values: no mapping is done, at the reading as at the writing of the preferences, of the suggestions and of the pre-listen (`preferences.write_audio`).

| Key | Type | Required | Role |
| --- | --- | --- | --- |
| `database.socket` | text | yes | Directory of the Unix socket of PostgreSQL. |
| `database.production` | text | yes | Name of the production database. |
| `database.test` | text | yes | Name of the test database. Must differ from `database.production`. |
| `database.retention` | whole number of days, 1 at least | no | Expiry duration: `Machin purge` erases from the database the older airplay and log, and the elements deleted, or whose file has disappeared, for longer; 60 by default ([#268](https://github.com/dascritch/machincast/issues/268)). Settable in the preferences of the interface, « Database » page. |
| `audio.output` | `alsa`, `pulseaudio`, `pipewire` or `dummy` | yes | Audio output of the air. `dummy`, the dummy output, plays no sound (tests, trials). |
| `audio.device` | text | to broadcast | On-air device. Absent, `Machin_player` refuses to broadcast (code 2), except on the `dummy` output, and the interface reports it in its status bar; it is set in the preferences of the interface, « Audio » page ([#116](https://github.com/dascritch/machincast/issues/116)). `dummy`, the « dummy output » entry ([#339](https://github.com/dascritch/machincast/issues/339), `configuration.DUMMY`): the air plays on no sound card. Under PipeWire or PulseAudio, `Machin_player` plays it, for the time of its broadcasting, on the virtual card « MachinCast dummy on air » (node `machincast_antenne_factice`, `support.null-audio-sink`), created by a `pw-cli` tied to its process, which disappears with it, even killed; the VU meter and the on-air pre-listen of the interface listen to it like a real card ([#400](https://github.com/dascritch/machincast/issues/400), `machincast.player.virtual_card`). Without `pw-cli` or without a reachable PipeWire, the log says so (`virtual card “MachinCast dummy on air” not created (…): the dummy output plays no sound`), and, as under ALSA, the air plays nowhere and its VU meter shows a test signal; only without an installed broadcast service, and never at the same time as the pre-listen. |
| `audio.preview` | text | yes | Pre-listen device, different from the on-air one; the pre-listen window of the interface rewrites it when another output is chosen. `dummy`, the « dummy output » entry ([#339](https://github.com/dascritch/machincast/issues/339)): the pre-listen is disabled, its buttons and its menu entries greyed out. |
| `audio.inputs` | list of inline tables `{ device = "…", name = "…" }` | no | Audio inputs that MachinCast can put on air ([#622](https://github.com/dascritch/machincast/issues/622)): `device`, the device, `name`, its name; neither empty, nor surrounded by spaces, nor taken twice; neither the air nor the pre-listen. Set in the settings of the service, « Audio » page; reserved for the broadcast service when it is installed. |
| `outputs.csv` | path | yes | CSV airplay (private), one file per day: the date of the day in the ISO 8601 format is added to the name (`airplay.csv` gives `airplay-2026-10-15.csv`). |
| `outputs.pls` | path | yes | .pls playlist (private) of the last 100 files played. |
| `outputs.html` | path | yes | HTML page (public) of the sound on air and of the 20 previous ones. |
| `metadata.hide` | boolean | yes | Default hiding of the artist and of the title. |
| `metadata.public_text` | text, 255 characters at most | yes | Public text shown instead of the masked artist and title, when the event has no public name. |
| `crossfades.granularity` | `second` or `tenth` | no | Step of the crossfades in the interface, to the second or to the tenth of a second ([#145](https://github.com/dascritch/machincast/issues/145)); `tenth` by default. |
| `crossfades.maximum` | number of seconds, strictly positive | no | Longest crossfade that the interface offers; 10 by default ([#223](https://github.com/dascritch/machincast/issues/223)). |
| `crossfades.start`, `crossfades.end` | number of seconds, from 0 to `crossfades.maximum` | no | Crossfades of a sound that has none set, and that its bank does not set; absent, it has none. |
| `crossfades.fade_in_position`, `crossfades.fade_out_position` | `starts`, `ongoing` or `ends` | no | Where the fade-in is placed relative to the detected start, and the fade-out relative to the detected end, of a sound played without its silences, whatever its bank ([#234](https://github.com/dascritch/machincast/issues/234), [§ 5.1](#51-audio-playing)); `ends` and `starts` by default. |
| `crossfades.peak_limit` | number from −100 to 0 | no | Peak, in dBFS, beyond which the dynamics of a sound count as a peak: the fade-in ends before the first peak, and the fade-out starts after the last one, without changing duration (`machincast.shared.fades.put`), among the ten seconds that follow the start silence and precede the end one (`properties` → `loudness` → `start_peaks`, `end_peaks`); the threshold is counted after the gain that a normalisation plugin stores in the properties of the sound (`properties` → `applied_gain`, in dB: the played peak is the measured peak plus this gain). A sound sets its own, `properties` → `crossfade_peak_limit` ([#823](https://github.com/dascritch/machincast/issues/823), [§ 5.1](#51-audio-playing)); a bank forces (the peaks are ignored) or forbids (no crossfade) the fade-in or the fade-out of its sounds; −10 by default. |
| `silences.threshold` | number of dB, from -100 included to 0 excluded | no | Peak level below which the start and the end of a sound are a silence, measured by the full audit; -40 by default ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](#61-check-of-the-existing-sounds-except-streams)). Settable in the preferences of the interface, « Crossfades » page ([#324](https://github.com/dascritch/machincast/issues/324)), which then launch the full audit again ([#401](https://github.com/dascritch/machincast/issues/401)); changed by hand, the full audit is to be launched by oneself. |
| `dead_air.duration` | number of seconds, from 1 to 300 included | no | Duration during which a playing sound must stay below `dead_air.threshold` to present dead air; 10 by default ([#122](https://github.com/dascritch/machincast/issues/122), [§ 5.1](#51-audio-playing)). Settable in the preferences of the interface, « Audio » page. |
| `dead_air.threshold` | number of dB, from -100 included to 0 excluded | no | Peak level of dead air; -90 by default. Settable likewise. |
| `dead_air.fallback` | boolean | no | `true`: dead air moves on to the next sound, or to the fallback of a stream, which takes the air back when its sound returns; `false` by default: it is only noted. Settable likewise. Machin player takes the section at its next start. |
| `interface.icon` | path | no | SVG, PNG or JPEG image, icon of the windows, of the shortcuts and of the taskbar; the MachinCast icon without it, or if the image is missing; another extension is refused. Settable in the preferences, « Interface » page ([#111](https://github.com/dascritch/machincast/issues/111)). |
| `interface.notes` | path | no | The « Your installation » document, which Help → « Your installation… » opens; relative to the configuration file; without it, on the Desktop of the account, under a name in the language of the session ([#451](https://github.com/dascritch/machincast/issues/451)). Settable in the preferences, « Interface » page. |
| `interface.team_link` | web address | no | The address of the team, `http://` or `https://`, which Help → « Team link… » opens; another form is refused ([#451](https://github.com/dascritch/machincast/issues/451)). Settable in the preferences, « Interface » page. |
| `interface.clipping` | boolean | no | The « Clipping » light of the On air column of the tab of the same name is shown; `true` by default, settable in the preferences, « Interface » page ([#191](https://github.com/dascritch/machincast/issues/191)). |
| `interface.next_countdown` | integer or `"always"` | no | Seconds before the start of the next sound when the On air tab shows its countdown, from 0 to 60, 10 by default; `"always"`: always; settable in the preferences, « Interface » page ([#793](https://github.com/dascritch/machincast/issues/793)). |
| `interface.waveform_cache` | integer | no | MB that the disk cache of the waveforms takes at most, 200 by default; 0: no cache; it also leaves 10% of free space on its mount point ([#945](https://github.com/dascritch/machincast/issues/945)). |
| `blank_cards.event_hiding`, `blank_cards.sequence_hiding`, `blank_cards.bank_hiding` | `inherited`, `hidden` or `shown` | no | « Artist and title » of a new event, a new sequence, a new bank: inherited from what the card calls, hidden by its public name, or shown; `inherited` by default ([#667](https://github.com/dascritch/machincast/issues/667)). Settable in the preferences of the interface, « Blank cards » page. |
| `blank_cards.event_end_of_list` | `replay`, `background_programming`, `fallback` or `lend_name` | no | « End of the list » of a new event; `replay` by default. |
| `blank_cards.bank_mode` | `sequential`, `sequential_ascending`, `random`, `filename_ascending` or `filename_descending` | no | « Mode » of a new bank; `sequential` by default. |
| `blank_cards.bank_silence_detection`, `blank_cards.sound_silence_detection` | boolean | no | « Silence detection » of a new bank, « Play without the detected silences » of a new sound; `false` by default. |
| `blank_cards.bank_minimum_duration`, `blank_cards.bank_maximum_duration` | number of seconds, positive or zero | no | Minimum and maximum durations of the sounds of a new bank; 0: no limit. 2 and 0 by default. |
| `blank_cards.sound_start_crossfade`, `blank_cards.sound_end_crossfade` | number of seconds, positive or zero | no | Crossfades of a new sound, stream created in the interface or file found by Machin indexer; without the key, none: it comes from the bank or from `[crossfades]`. |
| `parameters.key` | text, 32 characters at least | no | The key that encrypts the secrets of the `parameters` table ([#123](https://github.com/dascritch/machincast/issues/123), [§ 3.1](#parameters)); `./install.sh` writes one, at random, of 64 characters, when it is missing. Without it, no secret is written nor read. |
| `[parameters.<scope>.<name>]` | section, and its `secret` subsection | no | A parameter to import into the database, at the installation (`machincast.installation parameters`) and at the start of Machin player and Machin interface (`machincast.parameters_file`), if it is absent from the database or if its row is older than the file: its plain settings replace those of the database, its secrets are added, encrypted, then removed from the file, each replaced by a dated comment, and its rows are marked up to date. A program that cannot write the file leaves the secrets there, and its log says to run `./install.sh`; at start, without a key, only the plain settings are imported. The scope and the name are of letters, digits, `_` and `-`. |
| `player.state_socket` | path | no | State socket of the playing binary, read by the interface ([§ 5.4](#54-state-socket)). By default `/run/machincast/lecture.sock` with the broadcast service, otherwise `$XDG_RUNTIME_DIR/machincast/lecture.sock`. |
| `schedule.daily` | time, `"HH:MM"` | no | Time of the daily task, which the timer of `install.sh --service` runs: `Machin purge`, then the full audit; `"10:00"` by default, when someone is probably at the studio ([#455](https://github.com/dascritch/machincast/issues/455), [§ 10](#10-installation-and-deployment)). Settable in the settings of the service, « Tasks » page, without administrator privilege. |
| `grid.first_day` | text | no | First day of the week, for all the binaries ([#762](https://github.com/dascritch/machincast/issues/762), `machincast.shared.week`): `"system"` by default, that of the locale of the computer (`LC_TIME`, read by `locale -k first_weekday week-1stday`), Monday for the `C` or `POSIX` locale; `"monday"` or `"sunday"` impose it; another value is refused. Each binary sets it at its start (`cli.launch`); the interface also when the settings of the service are validated, « Grille » page (`week_page.WeekPage`). It orders the days of the calendar of the interface, of the card of an event, of the lists, of the agenda of the intranet and of the API without a period, of the grid of the push plugin and of the schedule of the calendar plugin; the rotation of the plugin of the alternating shows keeps the ISO 8601 weeks, from Monday. |
| `grid.day_start` | integer | no | The hour at which a day of the displayed calendar starts, in the interface and on the `/calendar` page of the intranet: `0` (midnight, by default), `2`, `4` or `6`; another value is refused ([#756](https://github.com/dascritch/machincast/issues/756), [#787](https://github.com/dascritch/machincast/issues/787), `week.DAY_STARTS`). A day runs from this hour to the same hour the next day. A display setting only: the grid, the broadcast and the API do not depend on it; the export of the calendar plugin and the hour grid of the push plugin do ([#817](https://github.com/dascritch/machincast/issues/817)). Each binary sets it at its start (`cli.launch`, `week.configure_day`); the interface also when the broadcast service settings are validated, « Grid » page (`week_page.WeekPage`), under the first day of the week. |
| `service.language` | text | no | Language of Machin player and Machin webserver, their logs, their messages and the name of their streams in PipeWire ([#855](https://github.com/dascritch/machincast/issues/855), `service_language.relaunch`): `"system"` by default, the language of the session that launches them; `"en"` or `"fr"` impose it, without changing the global locale of the computer; another value is refused. The binary relaunches itself once with `LANGUAGE` before loading its messages (`cli.launch`), and at its next start when it changes. The interface keeps the language of its session; it sets that of the services when the broadcast service settings are validated, « Language » page (`language_page.LanguagePage`), and restarts the broadcasting if it changes. |
| `backup.directory` | path | no | Directory of the backups of `Machin backup-db` and `Machin maintenance-db`; relative to the configuration file; the home directory of the account by default ([#347](https://github.com/dascritch/machincast/issues/347)). Settable in the settings of the service, « Backup » page. |
| `intranet.enabled` | boolean | no | Switches on Machin webserver ([#538](https://github.com/dascritch/machincast/issues/538)); `false` by default: it refuses to start, code 4. Settable in the service settings, « Intranet » page, like `port`, `validation`, `first_login` and `second_factor`. |
| `intranet.address`, `intranet.port` | address, integer | no | The listening: `0.0.0.0`, all the IPv4 addresses of the computer, and 8443 by default. |
| `intranet.validation`, `intranet.session` | integer | no | The minutes to validate a connection at the desk, from 1 to 1440, 30 by default, and the hours a valid session lasts, from 1 to 720, 12 by default ([#539](https://github.com/dascritch/machincast/issues/539)). |
| `intranet.first_login` | `desk_code`, `desk` or `none` | no | The validation of the first connection of a browser ([#600](https://github.com/dascritch/machincast/issues/600), [§ 13.2](#132-login-validated-at-the-desk)); `desk_code` by default. |
| `intranet.second_factor` | `none`, `totp` or `desk` | no | The second factor of each connection ([#601](https://github.com/dascritch/machincast/issues/601), [§ 13.2](#132-login-validated-at-the-desk)); `none` by default. |
| `intranet.certificate`, `intranet.key` | paths | no | A given certificate and its key, in PEM, both or none; without them, a self-signed one ([§ 13.1](#131-https-server)). |

## 10. Installation and deployment

- Target: Ubuntu 26.04 LTS, and only LTS versions.
- Single-user installation: a single Unix account uses MachinCast, the one that installs it, and MachinCast goes into its home directory; only the installation of the broadcast service moves it, with consent, to `/opt/machincast` ([#381](https://github.com/dascritch/machincast/issues/381)).
- Delivery: `.tar.gz` archives published as releases on the git repository (on the repository <https://github.com/dascritch/machincast>).
- Each archive contains an `install.sh` ([#40](https://github.com/dascritch/machincast/issues/40)), to run from the MachinCast directory (unpacked release or git repository) with one's own account, never with sudo: it asks for sudo for the only steps that require it.
	It can be run again, and leaves in place each step already done.
	It opens on the banner of `Machin banner`: the MachinCast logo in ASCII, its diamond in orange, and on the right the version number ([#517](https://github.com/dascritch/machincast/issues/517)).
	Without `--verbose` nor `--simulation`, it hides its technical lines (`info`: links, SQL operations, files already up to date) and only shows the steps, the announcements (`annonce`, what must be read), the warnings (`avertissement`, text in yellow) and the failures (`echec`, bright yellow on a dark red background, on the error output).
	The colours (`choisir_couleurs`) only come on a terminal, never with `NO_COLOR`, and `FORCE_COLOR` forces them.
	A question (`interroger`) is shown in bold white in the terminal, or in a `kdialog` window when a graphical session is there, kdialog installed, outside an ssh connection (`graphique`).
	`./install.sh --simulation` shows the commands without running anything, with all the information; `./install.sh --verbose` also shows them while installing; `./install.sh --dev` also installs the tools of the development computer (packages `bats`, `shellcheck`, `desktop-file-utils`, `pipewire` and `wireplumber`, `[dev]` extra of pip, [#77](https://github.com/dascritch/machincast/issues/77)).
	It:
	- checks the system: Ubuntu LTS, the target being 26.04;
	- checks the access to the network ([#376](https://github.com/dascritch/machincast/issues/376)): a single one of the addresses `https://dascritch.net/machincast_test_its_connection`, `https://cpu.pm/machincast_test_its_connection` and `https://google.com` that answers is enough (`curl --head`, or the `python3` of the system without curl).
		Without a network, a first installation (without `.venv`) stops; an update continues, without apt nor pip, and says so;
	- lists the running MachinCast programs, under all the accounts of the computer (`machincast.programs`, standard library only, run by the `python3` of the system before the venv, [#254](https://github.com/dascritch/machincast/issues/254)): Machin player (broadcast service, according to its control group; trial broadcast; simulation), Machin indexer, Machin interface.
		If there are some, it asks to stop them during the installation (`--stop-programs`, `--leave-programs` answer in advance; without a terminal, they continue): the service by `systemctl stop`, the others by `SIGTERM`, then `SIGKILL` after 15 seconds, with `sudo` for another account.
		At the end, even after a failure (`trap … EXIT`), it restarts the service, and, for its account, the trial broadcast in a terminal and the interface, detached, with their arguments and from their directory; the state of the stopped programs goes through a JSON file, never through an evaluated command line.
		It says what remains to reopen by hand;
	- installs through apt only the system dependencies (compilation libraries of PyGObject, GStreamer and its plugins, PostgreSQL, bash completion);
	- creates an isolated Python virtual environment, **without** `--system-site-packages`, and installs all the Python dependencies in it through pip (PySide6, PyGObject, psycopg, yoyo-migrations, python-magic, tomlkit).
		The project thus follows the evolution of the packages without depending on the versions of the host distribution;
	- copies `machincast.exemple.toml` as `machincast.toml` if it does not exist;
	- registers in the list of the created files ([#652](https://github.com/dascritch/machincast/issues/652), below) the files that a version from before the list created, if they exist: those that the configuration designates (`machincast.installation created-files`: the configuration, the outputs of `Machin player`, among which the CSV of each day, the backups of the database, the installation document, `vues.ini`, the certificates and keys of the intranet, given or generated for the account), and those it installs (units, rules, fragments, shortcuts, icon); it lists them (`adopter_les_fichiers`);
	- takes up under their new names what Machin intranet, which became Machin webserver, had on a computer installed before ([#654](https://github.com/dascritch/machincast/issues/654), `renommer_machin_intranet`): it stops and removes `machincast-intranet.service`, renames the `machincast-intranet` account and group as `machincast-webserver` (`usermod --login`, `groupmod --new-name`), the PostgreSQL roles `machincast_intranet` and `machincast-intranet` as `machincast_webserver` and `machincast-webserver` (`ALTER ROLE … RENAME TO`, which keeps their privileges and memberships), and moves `/var/lib/machincast-intranet`, with the generated certificate, to `/var/lib/machincast-webserver`, and `~/.local/state/machincast/intranet` to `…/webserver`; in the list of the created files ([#652](https://github.com/dascritch/machincast/issues/652)), the old unit, adopted like the other installed files, leaves with its file, and the certificates go there at their new path; only what still carries the old name changes, and the old log `Machin_intranet.log` stays;
	- creates, as the `postgres` user, the PostgreSQL role of the current account, **without any particular privilege** (neither `CREATEDB`, nor `CREATEROLE`), the production and test databases of which this account becomes the owner, and the four group roles; the account then applies the schema, which the ownership of the databases allows it;
	- when it has just created the production database, offers, before the schema, to reimport into it a backup of a previous installation ([#347](https://github.com/dascritch/machincast/issues/347), `reimporter_une_sauvegarde`): « Vous semblez faire une installation neuve de MachinCast. L'aviez-vous déjà fait tourner sur ce poste ou sur un autre ? Faut-il récupérer sa base de données ? ».
		Through kdialog when a graphical session is there (`DISPLAY` or `WAYLAND_DISPLAY`, and kdialog installed): « Yes, import a backup » opens `kdialog --getopenfilename` on the home directory, filter `*.dump`; « No, start from scratch » passes.
		Otherwise, as through ssh, in the terminal: `[y/N]`, then the path, read by `read -e`, `~` included; without a terminal, nothing is asked, and it says that `--restore FILE` reimports one.
		It reimports it through `Machin_restore-db` of the venv; refused, the question comes back.
		`--restore FILE` reimports it without asking anything, and a refused backup stops install.sh before the schema; `--no-restore` offers nothing.
		A database that already existed is never concerned;
	- authorises the current account to take on the four MachinCast roles, as the `postgres` user; another account is added later the same way (see `INSTALL.md`, [#71](https://github.com/dascritch/machincast/issues/71));
	- imports into the production database the parameters of `machincast.toml`, `[parameters.<scope>.<name>]` sections, more recent than their row in the database, with the role of the interface, then removes from the file each of their secrets, encrypted in the database, replaced by a dated comment; without a `parameters.key` key, it first writes one, at random (`machincast.installation parameters`, `importer_parametres`, [#123](https://github.com/dascritch/machincast/issues/123)): this is how a deployment by Ansible sets its secrets;
	- adds the current account to the `systemd-journal` group, to follow the logs of the service with `Machin logs`;
	- installs in place: `/opt/machincast` is a link to the MachinCast directory, `Machin` is linked from `/usr/local/bin`, the completion from `/usr/share/bash-completion/completions`;
	- checks that GStreamer can decode each of the formats of the spec and create the configured audio output, without playing sound, and otherwise names the missing package (`python -m machincast.installation check`); it warns, without failing, if GStreamer or one of its plugins is older than the checked version, 1.28, that of Ubuntu 26.04 (`installation.CHECKED_VERSION`, [#284](https://github.com/dascritch/machincast/issues/284)), naming the package to update;
	- installs the shortcut of the interface ([#62](https://github.com/dascritch/machincast/issues/62)), written by `machincast.installation shortcut` (`machincast.shortcut`, with the icon of `interface.icon` when it exists, [#111](https://github.com/dascritch/machincast/issues/111); Desktop Entry Specification 1.5, validated by `desktop-file-validate`): `bin/Machin interface`, launched from the MachinCast directory (`Path` key), with the MachinCast icon, `src/machincast/interface/machincast.png`: the logo of the technical teams of the radio that commissions the software, an orange diamond-shaped road-works sign with a headset, square PNG of 512 pixels with transparent corners, readable from 16 to 256 pixels ([#213](https://github.com/dascritch/machincast/issues/213)).
		It goes into the applications menu of the account (`$XDG_DATA_HOME/applications`, by default `~/.local/share/applications`), without sudo.
		It also goes on the desktop of the account (`xdg-user-dir DESKTOP`), executable, so that Plasma launches it without a warning, if the administrator answers yes to the question asked at the first installation, or with `--desktop`; `--no-desktop` does not put it there, and without a terminal the question is not asked.
		A shortcut already on the desktop is updated at each new run.
		It also puts the « Your installation » document (`python -m machincast.notes create`, [#451](https://github.com/dascritch/machincast/issues/451)) at the location of `interface.notes` or on the Desktop, from its template, if it does not exist; a failure does not stop the installation, it says that the interface will create it.
		The Qt application carries the same icon, and claims the `machincast` shortcut (`setDesktopFileName`), so that the taskbar finds its name and its icon under Wayland.
- Files created by MachinCast ([#652](https://github.com/dascritch/machincast/issues/652), `machincast.created_files`): the `fichiers-machincast.txt` list, next to the configuration file, one absolute path per line, sorted, without duplicate.
	These are the only files that MachinCast modifies, replaces or erases, and those to back up for a business recovery: the configuration and the settings (`machincast.toml`, `vues.ini`, units, rules and fragments installed by `install.sh`, shortcuts and icon, settings of the sound cards always awake), and the data (outputs of `Machin player`, outputs of `Machin player --simulation`, reports of the full audit, exports of the interface, backups of the database, installation document, certificates and keys of the intranet, given by `intranet.certificate` and `intranet.key` or generated by `Machin webserver`).
	Not in it are the logs, the run-time files (sockets, PIDs, crash reports, temporary files, outputs of the Simulation tab), the venv and the repository.
	Before modifying, replacing or erasing one of these files, MachinCast checks the list (`created_files.check`): a file that exists outside the list is refused, never touched (`NotCreatedByMachinCast`, a `PermissionError`), with the message `<file>: not created by MachinCast, it is not in <list>: MachinCast does not touch it`; a refused output is the `inaccessible output` alert, a refused export says so in the status bar.
	A file that does not exist yet is created, then registered (`record`); erased by MachinCast, it leaves the list (`forget`).
	The loaded configuration is always allowed, and is registered at its first write.
	Settings of the views outside the list are not touched: the views are set for the time of the session in a run-time file, `machincast-<uid>/machincast/vues.ini` of the temporary directory, and the log says so once.
	Each binary holds the list of its configuration (`created_files.use`, in `machincast.cli.launch`); `install.sh` writes it through the `python3` of the system (`python3 -m machincast.created_files --list LIST add|forget|adopt|check FILE…`), before installing or removing a file (`verifier_le_fichier`, `inscrire`, `desinscrire`): a file that exists outside the list stops `install.sh`.
	With the service, the list belongs to the MachinCast account and the `machincast` group, mode `0660` (`machincast.installation tmpfiles`), which the service also writes; it is rewritten in place, under a lock (`flock`), and so keeps its group and its mode.
	The intranet server, under its account outside the group, only reads it (ACL `u:machincast-webserver:r--`): `install.sh --service` registers there in advance the certificate and the key it generates in its state directory, `/var/lib/machincast-webserver` (`CERTIFICATS_INTRANET`), and `record` does not reopen for writing a list that already has all its files.
- Broadcast service ([#22](https://github.com/dascritch/machincast/issues/22)), **optional**, for a computer dedicated to broadcasting only: `./install.sh --service` installs it, `--remove-service` removes it; without it, `Machin player` is launched by hand, to try the tool before installing it for good.
	As long as the service is not installed, the administration interface reports it in its status bar, and launches `Machin player` in a terminal window ([#25](https://github.com/dascritch/machincast/issues/25), [§ 8.11](#811-menu)).
	- On air ([#339](https://github.com/dascritch/machincast/issues/339)): first of all, `machincast.installation on-air` refuses (code 1, `on air on the dummy output: the broadcast service would play no sound; choose another sound card in Machin interface, File → Broadcast service settings…, Audio page, then run ./install.sh --service again`) an air on the dummy output, `audio.output` or the « Dummy output » entry (`Audio.dummy_on_air`), and an air on the PulseAudio output, which the service does not have (`on air on the PulseAudio output: the broadcast service plays through its own PipeWire; …`, [#381](https://github.com/dascritch/machincast/issues/381)): install.sh then stops without installing anything of the service.
		An air to fill in is only a warning: the service will refuse to start without it.
	- Account of the service ([#381](https://github.com/dascritch/machincast/issues/381)): `machincast`, system account and group of the same name (`installation.SERVICE_ACCOUNT`), without password nor shell, directory `/var/lib/machincast`; the MachinCast account joins the group, effective at its next login.
		PostgreSQL role `machincast`, `LOGIN`, which only takes on `machincast_player`, without inheriting its privileges (`WITH INHERIT FALSE, SET TRUE`).
	- Account of the intranet server ([#549](https://github.com/dascritch/machincast/issues/549)): `machincast-webserver`, system account and group of the same name (`installation.INTRANET_ACCOUNT`), without password nor shell nor directory, **outside the `machincast` group**: it reads neither the sounds, nor the PipeWire of the service, nor its logs.
		PostgreSQL role `machincast-webserver`, `LOGIN`, which only takes on `machincast_webserver`, without inheriting its privileges; `--remove-service` removes the role and the account.
		The service never reads a home directory, whose permissions never change: first of all, install.sh says that the computer becomes dedicated to broadcasting, the on-air card reserved, and asks to accept it (`--dedicated` without a question); MachinCast in a home directory is moved, with consent, to `/opt/machincast`, a link taking its place, then install.sh starts again from there and redoes the virtual environment.
		The home directory of the sounds, `/home/machincast` (`machincast.access.WELCOME`), belongs to the MachinCast account and the `machincast` group, mode `2750`.
		The bank directories and added files of the database in a home directory, which the service does not read (`installation personal-sounds`, `machincast.personal`; those it already reads stay in place), are moved there (`move-personal-sounds`), the database following in one transaction, or removed from the database (`forget-personal-sounds`), or stay, without going on air, at the choice of the administrator; the move is the only exception to [#96](https://github.com/dascritch/machincast/issues/96), justified in the code by `sonore déplacé avec accord :` (`protection.CONSENT_MARK`).
	- Directories (`/etc/tmpfiles.d/machincast.conf`, `machincast.installation tmpfiles`): the list of the created files, belonging to the MachinCast account and the `machincast` group, mode `0660` ([#652](https://github.com/dascritch/machincast/issues/652)); `/run/machincast`, `/var/log/machincast` and `/var/log/machincast/crash-dump`, belonging to the `machincast` account and group, mode `2770`, recreated at each start; the log of the intranet server, `Machin_webserver.log`, and the right of its account to cross `/var/log/machincast` ([#578](https://github.com/dascritch/machincast/issues/578)).
		Rotation of the logs (`/etc/logrotate.d/machincast`, `logrotate`): each week, 8 kept, compressed, by copy then truncation, which leaves valid the files opened by the binaries.
	- PipeWire of the service: units `machincast-pipewire.service` (`/usr/bin/pipewire`) and `machincast-wireplumber.service` (`/usr/bin/wireplumber`, tied to the first by `BindsTo`), written by `pipewire-unit` and `wireplumber-unit`, under `machincast`, supplementary group `audio` (the sound cards outside a session), `UMask=0007`, `HOME=/var/lib/machincast` (`StateDirectory`), `XDG_RUNTIME_DIR` and `PIPEWIRE_RUNTIME_DIR` at `/run/machincast`: the `pipewire-0` socket there belongs to the group.
		WirePlumber only reads `/etc/machincast/wireplumber` and `/usr/share/wireplumber` (`WIREPLUMBER_CONFIG_DIR`): its fragment `50-machincast.conf` (`wireplumber-service`) sets aside Bluetooth and the cameras.
		The fragment `/etc/wireplumber/wireplumber.conf.d/50-machincast.conf` (`wireplumber-desktop`) disables in the sessions of the computer the node of the air (`node.name` = `audio.device`, PipeWire output), and those of the audio inputs (`audio.inputs`, [#622](https://github.com/dascritch/machincast/issues/622)): two PipeWires do not open the same card at the same time. install.sh restarts the WirePlumber of the session when it changes; a change of on-air card requires running `./install.sh --service` again; a change of inputs, no: the settings of the service rewrite it at once (`machincast.input_reservation`).
	- Unit `/etc/systemd/system/machincast.service`, written by `machincast.installation unit`: `bin/Machin player` under the `machincast` account, with the same environment as its PipeWire, which it requires and follows (`Requires`, `After`); `Restart=on-failure` after 5 seconds, except after code 2, an invalid configuration or call, which restarting does not fix (`RestartPreventExitStatus=2`, [#376](https://github.com/dascritch/machincast/issues/376)): the service then goes into failure; stop by `SIGTERM`, which cleanly ends the ongoing play, 15 seconds at most; messages in journald, under the `machincast` identifier, and in `/var/log/machincast`; after the network, PostgreSQL and the sound; enabled for `multi-user.target`, like the PipeWire of the service.
	- Priorities ([#514](https://github.com/dascritch/machincast/issues/514), `machincast.installation.ON_AIR_PRIORITY`, `BACKGROUND_PRIORITY`): `machincast.service` and `machincast-pipewire.service` have `Nice=-10`, `IOSchedulingClass=best-effort`, `IOSchedulingPriority=0`, `CPUWeight=1000` and `IOWeight=1000`; `machincast-indexing.service` and `machincast-tasks.service`, `Nice=10`, `IOSchedulingClass=idle`, `CPUWeight=20` and `IOWeight=20`.
		The niceness decides between the processes of a same unit, the weights between the units; no real-time scheduling.
		Outside systemd, `Machin indexer` launched as a command steps aside by itself (`machincast.priority.to_background`): niceness raised to at least 10, never lowered, and `idle` input-output class (`ioprio_set`), before any thread; so the analyses that `Machin player` launches do not inherit its priority. account and its group, owner of the database, after PostgreSQL, except with `--no-timers`:
		the quick indexing, unit `machincast-indexing.service` (`machincast.installation indexing-unit`), `Type=oneshot`, `bin/Machin indexer`, identifier `machincast-indexing`, and its timer `machincast-indexing.timer` (`indexing-timer`), `OnCalendar=hourly`, `Persistent=true`;
		the regular tasks, unit `machincast-tasks.service` (`tasks-unit`), `Type=oneshot`, `StateDirectory=machincast-tasks`, `bin/Machin tasks`, identifier `machincast-tasks`, and its timer `machincast-tasks.timer` (`tasks-timer`), `OnCalendar=*:0/15`; what each run does is in the wrapper ([§ 7](#7-machin-wrapper)): today the daily task, the purge then the full audit, at the time of `schedule.daily`, which replaces the noon purge.
		`machincast.schedule` says the task is due when the time of `schedule.daily` of its last past occurrence has not been served, and claims it by noting its run in the state directory, before the task: a failed task is not run again every quarter of an hour; a missed task, computer switched off, runs at the quarter of an hour that follows its start; the changed time, without administrator privilege, applies from the same day.
		The code 3 of the indexer, an indexing of the same mode already running, is not a failure (`SuccessExitStatus=3` for the quick indexing, `Machin tasks` for the full audit); the units have no `Install` section, their timers are enabled for `timers.target`.
		They replace the timer of the noon purge, `machincast-purge.timer`, which `install.sh` removes with its unit, at the update as at the removal.
		Without `--service`, an update only checks the timers if they are installed: the choice of `--no-timers` holds.
		The watching of the directories of the banks by `.path` units is set aside: inotify follows neither the subdirectories, nor the network disks, and their list would change at each bank.
		`--remove-service` disables the timers and removes their files; it also removes the PipeWire of the service, its configurations, the `machincast` role and account; the logs stay, and `/home/machincast` too.
		It only removes a directory through `retirer_repertoires` ([#430](https://github.com/dascritch/machincast/issues/430)), which keeps the home directory of the sounds, even empty, and any directory that contains a sound file, whatever the case of its extension, and says so.
	- Rule `/etc/polkit-1/rules.d/50-machincast.rules`, written by `machincast.installation rule`: on `machincast.service` only, the `start`, `stop` and `restart` verbs of `org.freedesktop.systemd1.manage-units`, for the MachinCast account only, with the authentication of an administrator (password, or fingerprint if PAM offers it); it decides nothing else.
		An administrator account, of the `sudo` or `admin` groups (`installation.ADMINISTRATOR_GROUPS`), authenticates with its own password, which polkit keeps a few minutes (`AUTH_SELF_KEEP`); another account, with that of an administrator (`AUTH_ADMIN`), at the choice of the agent when there are several ([#558](https://github.com/dascritch/machincast/issues/558)).
		Never `sudo` to control the broadcasting.
		The same rule protects the on-air computer ([#448](https://github.com/dascritch/machincast/issues/448), `installation.POWER_ACTIONS`): the `power-off`, `reboot`, `halt`, `suspend` and `hibernate` actions of `org.freedesktop.login1`, and their `-multiple-sessions` and `-ignore-inhibit` variants, require the authentication of an administrator from any account, one's own for an administrator (`AUTH_SELF_KEEP`, otherwise `AUTH_ADMIN`), login screen included, when Ubuntu allows them to any active session (`allow_active` at `yes`).
		It is written in ES5, like Duktape, the engine of polkitd; its scenarios run it through `dukpy` ([#470](https://github.com/dascritch/machincast/issues/470)).
	- Protection of the computer ([#448](https://github.com/dascritch/machincast/issues/448)): the fragment `/etc/systemd/logind.conf.d/50-machincast.conf`, written by `machincast.installation logind`, ignores the power, reboot, suspend and hibernate keys, their long press, and the lid (`installation.LOGIND_KEYS`), which logind would handle without polkit; install.sh reloads it by `systemctl reload systemd-logind`, without closing the sessions.
		In a session, the desktop keeps control of the key, and goes through logind, hence through the rule; a long press on the power button, which the hardware handles alone, always switches off.
		The fragment `/etc/systemd/system.conf.d/50-machincast.conf`, written by `machincast.installation system-conf`, cancels the burst of Ctrl+Alt+Del on the console (`CtrlAltDelBurstAction=none`), reloaded by `systemctl daemon-reexec`; install.sh masks `ctrl-alt-del.target`, if it is not.
		`--remove-service` removes both fragments, unmasks `ctrl-alt-del.target` if it is masked, and reloads logind and systemd: the policy of Ubuntu comes back.
	- Sound cards always awake ([#499](https://github.com/dascritch/machincast/issues/499), `machincast.power_save`): `/etc/modprobe.d/machincast.conf` (`options snd_hda_intel power_save=0`, `machincast.installation power-save`) removes the power saving of the integrated sound cards, and `/etc/udev/rules.d/50-machincast-usb.rules` (`usb-power`) keeps the USB devices awake, USB sound cards included (`power/control` at `on`).
		install.sh installs them with the service (`garder_les_cartes_eveillees`), keeps them up to date, then runs `python -m machincast.power_save wake`, which applies them at once: 0 in `/sys/module/snd_hda_intel/parameters/power_save` if the module is loaded, then `udevadm control --reload` and `udevadm trigger --subsystem-match=usb --action=change`.
		`--remove-service` removes them and reloads udev: the power saving comes back at the next restart.
		Without the service, `python -m machincast.power_save enable` installs and applies them, `disable` removes them; `--root` designates another root, that of the scenarios.

## 11. Future developments

| Subject | Content | Reason for postponement |
| --- | --- | --- |
| Multi-bank anomaly | Report as a non-blocking anomaly a sound present in several banks. | Non-blocking. |
| Processing of the sound at the on-air output | After the mix: normalisation, compression, limiting ([#647](https://github.com/dascritch/machincast/issues/647)). The level of each file is already normalised by the `loudness_normalization` plugin ([#43](https://github.com/dascritch/machincast/issues/43)). | A hardware dynamics compressor is already plugged in before the on-air feeds. |
| SACEM declarations | ISRC, label, composer on the sounds. | Waiting for the legal team: the radio falls under a specific category with its own agreement with the SACEM. |
| Quotas | « Francophone » and « new release » properties, assignable at the level of the sound or of the bank. The « new release » will have a maximum duration per sound, counted from its indexing. | The radio has specific agreements on the quotas. |
| Nested sequences | A sequence that contains another, with a refusal of the cyclic calls. | Set aside with the sequences ([#99](https://github.com/dascritch/machincast/issues/99)): a sequence only contains sounds and banks. |

## 12. Points to confirm

No pending point.

### Settled points

- **Broadcast duration**: one airplay row per play, `started_at` and `ended_at`, which carries at its end the duration actually broadcast ([#48](https://github.com/dascritch/machincast/issues/48), [#674](https://github.com/dascritch/machincast/issues/674), see [§ 3.1](#airplay)).
- **Masked public display**: public name of the event, otherwise default public text of the configuration ([#49](https://github.com/dascritch/machincast/issues/49), see [§ 4.8](#48-public-metadata-and-hiding)).
- **Privileges on the feeds**: modifiable by the interface only; the playing binary reads them, the indexer does not access them ([#50](https://github.com/dascritch/machincast/issues/50), see [§ 3.2](#32-roles-and-privileges)).
- **« Do not repeat » bank**: an element that would call again a bank marked « do not repeat » right after it is skipped, even from one event to the next; if nothing else playable remains, the event ends and the lower event takes over ([#63](https://github.com/dascritch/machincast/issues/63), see [§ 4.4](#44-choice-of-a-sound-in-a-bank)).
- **State of a sound**: the `active` boolean becomes an `active`, `disabled`, `expired`, `corrupt` or `missing` state; only the indexer automatically restores a sound, when it had itself declared it `corrupt` ([#66](https://github.com/dascritch/machincast/issues/66), see [§ 3.1](#sounds)), or `missing` ([#563](https://github.com/dascritch/machincast/issues/563)).
- **Durations of a bank**: the indexing, quick or full, removes from a bank the sounds of known duration that go out of its durations, even added by hand, and does not attach to it a known sound outside its durations ([#195](https://github.com/dascritch/machincast/issues/195), see [§ 6.2](#62-indexing-of-the-directories-of-banks)).
- **Quick indexing**: by default, the indexer only decodes the new files, in the `preview` state, and those whose date or size has changed ([#10](https://github.com/dascritch/machincast/issues/10)), and spots the vanished files; the full audit (`--full-audit`) decodes what has not yet been audited at this silence threshold, or has changed since, and `--force` everything ([#69](https://github.com/dascritch/machincast/issues/69), [#206](https://github.com/dascritch/machincast/issues/206), see [§ 6.0](#60-indexing-modes)).
- **Silence detection**: measured by the full audit only, at the `silences.threshold` threshold (-40 dB by default); the detected end is counted from the end of the file; applied to a sound that enables it or provided by a bank that enables it, never by default; a sound without a detected silence is played in full ([#146](https://github.com/dascritch/machincast/issues/146), see [§ 5.1](#51-audio-playing) and [§ 6.1](#61-check-of-the-existing-sounds-except-streams)).
- **Virtual environment**: isolated from the system packages, all the Python dependencies go through pip ([#51](https://github.com/dascritch/machincast/issues/51), see [§ 10](#10-installation-and-deployment)).

## 13. Intranet and API

MachinCast works offline; an intranet server and its API open on demand ([#524](https://github.com/dascritch/machincast/issues/524)), split into child tickets.

### 13.1 HTTPS server

`Machin_webserver` ([#538](https://github.com/dascritch/machincast/issues/538), `machincast.webserver`) serves an ASGI application, without a framework (`machincast.webserver.app`), through Hypercorn, a runtime dependency.

- **Off by default**, for obvious security reasons: as long as `intranet.enabled` is not true, it refuses to start, code 4 (`DISABLED_CODE`), which is not that of an invalid configuration, 2.
- **HTTPS only**, even reached through a mere subnet IP address: Hypercorn has no plain-text address, and a plain-text connection gets no HTTP response.
	Each response carries `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` (not `no-referrer`, under which the browser sends « Origin: null » even towards the intranet itself, [#571](https://github.com/dascritch/machincast/issues/571)), a `Content-Security-Policy` that only accepts the intranet itself, and `Cache-Control: no-store`; no `Server` header.
	Another path gives 404, another method than GET and HEAD 405.
- **Certificate** (`machincast.webserver.certificate`): a given certificate, `intranet.certificate` and `intranet.key`, is never touched.
	Without it, Machin webserver generates a self-signed one, through the `openssl` command of the system: EC P-256 key, readable by the account only, valid 825 days, server certificate (`CA:FALSE`, `serverAuth`), in the name of the computer, of its internal domain name if it has one, of `localhost`, and of each of its IP addresses (`machincast.webserver.network`, through `ip -json address`, or guessed without iproute2).
	It redoes it when it no longer covers an address of the computer, after a change of address in DHCP, or less than 30 days before its expiry.
	It keeps it in its state directory: `STATE_DIRECTORY` under systemd, `/var/lib/machincast-webserver`, or `~/.local/state/machincast/webserver`.
	Its log gives, at start, the address to give and the SHA-256 fingerprint of the certificate, to compare with the one the browser shows at the first connection.
- **Address to give** (`network.to_give`): the one listened on; on all addresses, `0.0.0.0`, the internal domain name of the computer, if it has one, then each of its IP addresses, `https://10.0.0.12:8443/` for example.
- **Service**: `install.sh --service` installs and enables the `machincast-webserver.service` unit (`installation.intranet_unit`), under its own account, `machincast-webserver`, outside the group of the broadcast service, which only takes on the `machincast_webserver` role ([#549](https://github.com/dascritch/machincast/issues/549)); it starts with the computer and stops at once as long as the intranet is off, without systemd restarting it (`SuccessExitStatus` and `RestartPreventExitStatus` 4).
	The polkit rule allows the MachinCast account to start, stop and restart it, with the password of an administrator, like the broadcast service; `install.sh --remove-service` removes it.
- **Broadcast service settings** ([#603](https://github.com/dascritch/machincast/issues/603)): `install.sh --service` also installs the polkit policy of the `org.machincast.service-settings` action, `/usr/share/polkit-1/actions/org.machincast.service-settings.policy` (`machincast.installation policy`), the only directory where polkit reads the actions, without touching the permissions of the tree: `auth_admin_keep` for any session; the rule gives it to the MachinCast account like its services, `auth_self_keep` for an administrator.
- **Revealing a secret** ([#797](https://github.com/dascritch/machincast/issues/797)): the same policy declares the `org.machincast.reveal-secret` action, `auth_self` for any session, every time: the eye of the password of a stream destination, in its card (`streaming` plugin), checks it by `pkcheck` (`machincast.interface.administrator`), after a window explaining that it is the password of the session, not the one of the stream; without the service installed, the password is revealed without asking anything.
	`install.sh --remove-service` removes it.
	Exposed to the network, the unit is hardened (`installation.INTRANET_HARDENING`): the whole system read only (`ProtectSystem=strict`), the repository and `machincast.toml` included, except its state directory; no home directory (`ProtectHome`); in `/proc`, only its processes (`ProtectProc=invisible`, `ProcSubset=pid`, [#556](https://github.com/dascritch/machincast/issues/556)); no capability; only the Unix, IP and netlink sockets (`ip address`, for the addresses of the computer); the system calls of a service (`SystemCallFilter=@system-service`), without the privileged calls nor the setting of the resources, except `capset`, which `ip` calls to drop its capabilities ([#556](https://github.com/dascritch/machincast/issues/556)), without memory both written and executed.
	Its messages go into the journal of the system, `journalctl -u machincast-webserver`, and into `/var/log/machincast/Machin_webserver.log` ([#578](https://github.com/dascritch/machincast/issues/578), `installation.INTRANET_LOG`), for a log analyser.
	tmpfiles.d prepares it, for the `machincast-webserver` account and the `machincast` group, as `0660`, and only gives the account the right to cross `/var/log/machincast` (ACL `u:machincast-webserver:--x`), without listing it nor reading the other logs; the unit only opens this file for writing (`ReadWritePaths=-…`, and starts without it); logrotate rotates it with the others.
	A log file already there, which is writable, serves even in a directory that the executable cannot write (`log._writable`).
- **Log of the connections** (`machincast.webserver.portal`, [#578](https://github.com/dascritch/machincast/issues/578)): each connection, accepted or refused, and each validation code leave a line, the address of the client in brackets at the head of the message, then the typed name, never the password nor the code; a refusal as `WARNING`, the rest as `INFO`.
	`2026-11-21T18:52:01+01:00 WARNING [10.0.0.31] intranet connection refused, user “regie”: unknown user, disabled account or wrong password`.
	The address comes before anything the client types, and each translation keeps it at the head: an analyser finds it at the same place in all the languages.
	The typed name is cut at 64 characters, and its control characters, line breaks included, replaced by `�` (`portal.shown`): it cannot forge a line.
	It reads the state of Machin player on the socket it reserves for it ([§ 5.4](#54-state-socket)); without the service, Machin webserver reads that of its Machin player, next to its state socket.
	Without the service, `Machin webserver` is launched by hand, or through the « Intranet » page below ([#544](https://github.com/dascritch/machincast/issues/544)).
- **PID** (`machincast.webserver.process`): as long as it serves, Machin webserver notes its PID in its state directory, `machincast-webserver.pid`, and erases it when stopping.
	A PID left from an abrupt stop, or taken again by a program that is not Machin webserver, does not count ([#550](https://github.com/dascritch/machincast/issues/550)): only a process of the same account counts, one of whose arguments is the `Machin_webserver` executable, or `-m machincast.webserver`, element by element of `/proc/<pid>/cmdline` and never by substring, and which started before the writing of the file (`starttime` of `/proc/<pid>/stat`, within 2 seconds).
- **`--keep-open`**: a stop on an error keeps the terminal open on its reason, until it is closed; for the window that the interface opens.
- **Broadcast service settings**, « Intranet » page (`preferences.ui`, `PreferencesWindow._show_intranet`): « Switch on the intranet server, in HTTPS only », the port and the validation delay, greyed out with the server off, and the addresses to give to the other computers, for the intranet and its API: a bullet list, each as a link, which opens in the browser (`preferences.address_list`, [#604](https://github.com/dascritch/machincast/issues/604)).
	« OK » writes `enabled`, `port` and `validation` (`preferences._write_intranet`; an absent section does not receive the default values); the listening address and the certificate stay those of the file.
	A changed setting restarts the unit, or stops it, the intranet off (`machincast.interface.intranet_switch`); the status bar and an alert (`dialogs.warn_intranet`) say the answer of systemctl if it refuses, with what becomes of the saved setting: the server will start, or not, with the computer ([#558](https://github.com/dascritch/machincast/issues/558)).
	The authentication is asked as for the broadcast service ([§ 8.11](#811-menu)): systemctl in its own session, otherwise in a terminal window, otherwise an alert gives the `sudo systemctl …` command to run.
	Under the box, the page says the real state of the server, « Intranet server: running. » or « stopped. » (`intranet_switch.running`: the unit with the service, the noted PID without it), whatever the setting.
	systemctl succeeds as soon as Machin webserver is launched: the unit is followed a few seconds, like that of Machin player ([§ 8.11](#811-menu)), and « Intranet server switched on » is only announced, with the address, if it still runs; otherwise, its exit code, what it means, and the last line of its log ([#544](https://github.com/dascritch/machincast/issues/544)), in the status bar and in an alert.
	Without the service, a changed setting stops the Machin webserver that runs, by SIGTERM like <kbd>Ctrl</kbd>+<kbd>C</kbd>, found by its PID; then, the intranet switched on, launches it again in a terminal, like the trial broadcast: `bin/Machin --config <configuration of the interface> webserver --keep-open`.
	The status bar says the address to give, or that no terminal is found, or that Machin webserver still runs after 10 seconds.

### 13.2 Login validated at the desk

([#539](https://github.com/dascritch/machincast/issues/539), `machincast.webserver.portal`, `machincast.webserver.sessions`)

1. **Login page** (`GET /login`): user name and password, without password recovery.
	`POST /login` checks an active account; an unknown name, a disabled account or a wrong password give the same response, 401, in the same time (a decoy hash is checked for an unknown name).
	Five failures from the same address in a quarter of an hour make it wait a quarter of an hour, 429 (`portal.Throttle`, in memory).
	Five wrong codes from the same address, or from the same account, also make it wait a quarter of an hour, even before the password is read: the response does not say whether it was right ([#547](https://github.com/dascritch/machincast/issues/547), `Portal.codes`).
	A successful login erases the refused passwords of the address, but not its wrong codes: only a session validated at the desk erases them.
- **Known browser** ([#601](https://github.com/dascritch/machincast/issues/601)): a session that has become valid makes its browser remembered for its account, through the `machincast_browser` cookie (`Secure`, `HttpOnly`, `SameSite=Strict`, 400 days), of which `api_browsers` only keeps the hash; the cookie of another account does not count.
	The first login, below, only holds for a browser unknown to the account; a known browser only goes through the second factor.
- **Second factor** (`intranet.second_factor`, [#601](https://github.com/dascritch/machincast/issues/601)), set in the « Intranet » page, « Second factor », for each login, even from a known browser:
	`none`, by default, « None »: a known browser enters with the password alone, and the log says so as `INFO`;
	`desk`, « Validation at the desk »: the session waits for the acceptance at the desk, without a code, like the `desk` first login;
	`totp`, « Authentication app »: the session waits for the 6-digit code of the authentication app of the account (`machincast.shared.totp`, RFC 6238: HMAC-SHA1, step of 30 seconds, one step ahead or behind accepted), after the desk for a first login; an accepted code does not serve twice for the same account (`Portal.used`); a wrong code counts like that of the desk; an account without an authentication app does not log in, 403.
	The key is set in the « API » tab ([§ 8.15](#815-api-tab)), shown only once with its address `otpauth://totp/MachinCast <radio>:<account>?secret=…&issuer=…`.
- **Security of the first login** (`intranet.first_login`, [#600](https://github.com/dascritch/machincast/issues/600)), set in the « Intranet » page of the settings of the service, « First login »:
	`desk_code`, by default, « Validation at the desk, with a code », the steps below;
	`desk`, « Validation at the desk », the session to validate has no code: « Accept », at the desk, is enough, and the `/validation` page, which reloads every 5 seconds (`<meta http-equiv="refresh">`, the Content-Security-Policy accepting no script in the page), makes it valid and leads to the home page; a code sent is not read;
	`none`, « No validation », valid credentials open a valid session at once, and the log says so as `WARNING` (`sessions.open_valid`).
	In production, the intranet server installed as a service (`service.INTRANET_UNIT_FILE`), `none` is impossible: the « Intranet » page greys it out, with its tooltip, and Machin webserver, launched this way, requires `desk_code`, and says so in its log (`__main__.guarded`).
	Changing this setting has the intranet server switched on again.
2. **Session to validate**: valid credentials open a `pending` session, if the account does not already have two (`sessions.MAXIMUM_PENDING`, 429 otherwise; logging in again from the same browser replaces its session from before), a random 32-byte token in the `machincast_session` cookie (`Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`), of which the database only keeps the SHA-256 hash, and a 6-digit code; the response leads to `/validation`, which says that an action must be done at the desk.
3. **At the desk**: the interface reads again every 3 seconds the logins to validate (`machincast.interface.remote_connections`); an orange banner, above the tabs, names the account, the source IP address, the browser and the deadline.
	« Accept » shows the code to give, in two groups of three digits ([#547](https://github.com/dascritch/machincast/issues/547), `api_users.accept`): the studio decides whom it lets in before giving a code.
	« Refuse » makes the session invalid, accepted or not.
	A session that has already received wrong codes says so, « 3 wrong codes already typed »: perhaps someone trying to guess.
	The delay is `intranet.validation` minutes, 30 by default.
4. **Code** (`POST /validation`): before the desk accepts the login, no code is tried, not even the right one, nor counted, 409; afterwards, the exact code, spaces ignored, makes the session valid for `intranet.session` hours, 12 by default, and leads to the home page; a wrong code asks for it again, 400; at the fifth (`sessions.ATTEMPTS`), as when the delay has passed, the session is invalid, 401, and one must log in again.
	An address or an account that has typed five wrong codes in a quarter of an hour no longer tries any code, not even the right one, before a quarter of an hour, 429: a stolen password is not enough to force the code, which would take years at this rate.
5. **Valid session**: the same token serves the intranet and the API, as a cookie or as `Authorization: Bearer` (`portal.bearer`); a disabled account, or one whose password changes, loses all its sessions, which its enabling does not revive ([#548](https://github.com/dascritch/machincast/issues/548)).
	`POST /logout` makes the session invalid and erases the cookie.
- A form sent from another origin is refused, 403 (`Request.same_origin`, [#571](https://github.com/dascritch/machincast/issues/571)): first according to `Sec-Fetch-Site`, which the browser sets and which no script can forge, only `same-origin` accepted; without it, according to `Origin`, from another host or `null`; a body of more than 64 KiB, 413.
- A TLS connection that the browser has already closed, but on which it still sends data (`APPLICATION_DATA_AFTER_CLOSE_NOTIFY`), leaves no traceback in the log (`__main__.exception_handler`, [#572](https://github.com/dascritch/machincast/issues/572)): Hypercorn does not catch this error when closing the connection, already finished; any other exception of the asyncio loop stays written there.
- A repeated header is joined, by « , » (RFC 9110 § 5.3), and the `Cookie` headers by « ; »: in HTTP/2, which Hypercorn negotiates, a browser can send each cookie in its own header, and another service of the same computer shares the cookies of the host ([#551](https://github.com/dascritch/machincast/issues/551)).
- The times are those of the database (`clock_timestamp()`); an expired delay is judged at reading, without writing anything: only the login, the validation and the desk write the sessions ([#553](https://github.com/dascritch/machincast/issues/553)).
- The server reads the production database with the `machincast_webserver` role, one connection per request, outside the loop of the server (`asyncio.to_thread`).

### 13.3 REST API v1

([#540](https://github.com/dascritch/machincast/issues/540), `machincast.webserver.api`)

Under `/api/v1`, in GET only, for a valid session, whatever the role of the account: its token as a cookie, or as `Authorization: Bearer`.
Without a valid session, 401, with `WWW-Authenticate: Bearer`; another method, 405; an unknown path or element, 404.
The responses are in JSON, in UTF-8 (`api.dumps`): dates in ISO 8601, durations in seconds, an error `{"error": "…"}`.

| Path | Response |
| --- | --- |
| `/api/v1/live` | The air (`machincast.webserver.live`): `time`; `state` (`playing`, `dead_air` or `stopped`); `public_text`; `current`, the current sound, and its `position`; `next`, the next 5, the next one included; `previous`, the last 5 finished plays, the most recent at the top; `events`, the `previous`, `current` and `next` event, with `id`, `name`, `priority`, `start` and `end`, with their time offset. |
| `/api/v1/calendar` | The calendar of the days `?from=<date>&to=<date>`, `to` excluded, the current week by default, 62 days at most ([§ 13.5](#135-calendar-and-documentation)): `from`, `to`, and `events`, the occurrences in the order of their start. With `?format=html`, in hCalendar HTML. |
| `/api/v1/incidents` | `incidents`: the last 100 incidents of the log, `incident` level only, with the sound, the bank and the event concerned. |
| `/api/v1/openapi.json` | The OpenAPI 3.1 schema of the API, `MachinCast API`, of the installed version ([#602](https://github.com/dascritch/machincast/issues/602), `machincast.webserver.openapi`): each path below, its parameters and its responses; then the routes of the enabled plugins, each with its plugin as a tag (`tags`), the role it requires (`description` and `x-machincast-role`), and the summary that the plugin gives it (`Endpoint.summary`); the token as `Authorization: Bearer` or in the cookie of the session. The « Documentation » page of the intranet leads to it. |
| `/api/v1/events`, `/sequences`, `/banks`, `/sounds` | A page of the list, without the deleted elements, by identifier: `?after=<id>&limit=<n>` (100 by default, 1000 at most); `next`, the identifier to pass as `after` for the next page, or `null`. |
| `/api/v1/<list>/<id>` | The card of an element, even deleted, `deleted_at` filled in; its `items` (event, sequence) or its sounds (`items` of a bank, and its `directories`). |

- The current and upcoming sounds come from the state socket of Machin player ([§ 5.4](#54-state-socket)), which the MachinCast account reads; without Machin player, `state` is `stopped`, without a sound.
- The events come from the grid (`shared.grid.plan`), over the week before and the week after: an event advanced or ended by hand, which only Machin player knows, is not here; a time outside this period is `null`.
- The sessions of `consult` and `actions` role all read the API; the actions will come in a later version.
- A new path of `/api/v1` keeps the others as they are; a change of meaning or of form opens `/api/v2`.

### 13.4 « Machin webserver » template and live home page

([#541](https://github.com/dascritch/machincast/issues/541), `machincast.webserver.template`, `machincast.webserver.home`)

Each page of the intranet, once logged in, has the same minimalist template: a banner with the name of the radio (`metadata.public_text`), « Machin webserver », the state of the broadcasting, the links to the pages of the intranet, the current page marked, the logged-in account and **Log out**.
Its style sheet and its script are served by the intranet itself, under `/static/`: the Content-Security-Policy accepts no resource from elsewhere, nor a script in the page.
Under `/static/`, only `intranet.css` and `intranet.js` are served; any other path answers 404.
The icon of the intranet, `GET /favicon`, without a session, is that of the application, chosen in the interface (`interface.icon`), or that of MachinCast without it, or if it cannot be read ([#598](https://github.com/dascritch/machincast/issues/598)); each page declares it.
The countdowns of the sounds, the time left for the current sound and the wait for the next one, are written as big as the time.

**Templates** ([#597](https://github.com/dascritch/machincast/issues/597), `machincast.webserver.rendering`): each page comes from a Jinja2 template of `machincast/webserver/templates/`: `page.html.jinja`, the HTML page; `layout.html.jinja`, which extends it with the banner (`banner.html.jinja`); then `home.html.jinja` and the live air (`live.html.jinja`), `calendar.html.jinja`, `documentation.html.jinja`, `login.html.jinja`, `validation.html.jinja`, `forbidden.html.jinja`.
- A plugin loaded by Machin webserver overrides a template by providing, in its `templates/`, a file of the same name; the first plugin, in the order of `[plugins] enabled`, wins; the original stays reachable under `machincast/<name>`, to extend it.
- The HTML escaping is automatic; a missing variable is an error (`StrictUndefined`).
- The texts go through `_()`, that of MachinCast: `machincast.catalog` collects the `_("…")` of the templates, like those of the code.
- The page and the routes of a plugin render its templates, or those of the intranet, through `Tools.render`.
- The hour grid of the calendar and its hCalendar list also come from them ([#736](https://github.com/dascritch/machincast/issues/736)): `hour_grid.html.jinja`, `hour_grid_document.html.jinja`, `hcalendar.html.jinja`, `vcalendar.html.jinja` and `metadata.html.jinja`.
- The standalone documents of MachinCast, outside the intranet, come from `machincast/templates/`, set likewise (`machincast.templating`): the public page of the broadcasting, the simulation, the audit of the indexing and the export of the Airplay tab, which all extend `document.html.jinja`.

The home page, `GET /`, titled « MachinCast - » and the name of the radio, and not « Home » ([#598](https://github.com/dascritch/machincast/issues/598)), shows the live air, in this order:

1. the time;
2. the current public text, on the right of the time, on the same line, wrapped on a narrow screen;
3. the current event: its name, its start, its end and the time left;
4. the next event: its name, its start and its end;
5. the current sound: its name, its duration and the time left;
6. the next sound: its name, its duration and the time before its start;
7. the last sounds broadcast, with their start time.

- The current event and the next one are side by side, the current sound and the next one too; on a narrow screen, one goes under the other ([#579](https://github.com/dascritch/machincast/issues/579)).
- Durations and countdowns are written `HH:MM:SS`, without the fractions of a second, the hours beyond 24 included; an elapsed countdown stays at `00:00:00`.
- The time and the countdowns are written in the font of the clocks, DSEG7 Classic in bold italics ([#732](https://github.com/dascritch/machincast/issues/732), `machincast.counter_font`), which a separate sheet, `/static/compteurs.css`, loads from `/static/DSEG7Classic-Italic.woff2` and `/static/DSEG7Classic-BoldItalic.woff2`; a document exported by a plugin, which takes `intranet.css`, does not fetch it.
- The server writes the page as the air is at its loading, from the same sources as `/api/v1/live`; without JavaScript, it stays readable.
- The script reads `/api/v1/live` again every 5 seconds, and keeps the countdowns, to the second, at the time of the server; a session that has become invalid brings it back to the login page.
- The times are those of the broadcasting computer; the API gives them with their time offset.
- Without a session, the home page leads to the login page; a session to validate, to the validation page.

### 13.5 Calendar and documentation

([#542](https://github.com/dascritch/machincast/issues/542), `machincast.webserver.calendar`, `machincast.webserver.pages`)

The calendar comes from the grid (`shared.grid.plan`), like that of the interface ([§ 8.2](#82-search-and-navigation)): the occurrences of the events of a period, past as upcoming, even those of a deleted event from before its deletion.
It also gives the occurrences that an event of higher priority covers, like a show under a special.

- Each occurrence has `id`, `name`, `priority`, `start` and `end`, its drawn hours, and `on_air`, the moments when it would be on air.
- `covered`: entirely covered by others, `on_air` empty; `skipped`: a skipped session, which plays nothing; `deleted`: of a deleted event; `defined`: at the defined schedule, neither a permanent background programming, nor an occurrence without end, nor a fallback ([#599](https://github.com/dascritch/machincast/issues/599)).
- `colour`: the colour that a plugin gives to the event or to its priority (`grid.event_colour`, [#635](https://github.com/dascritch/machincast/issues/635)), `#rrggbb`, or `null`; the grid draws it through the attributes of its blocks.
- In hCalendar HTML, each occurrence is a `vevent` (and `h-event`): its name as `summary`, its hours as `dtstart` and `dtend`, its priority as `category`.
- The `/calendar` page shows a week as an hour grid, like the calendar of the interface ([#580](https://github.com/dascritch/machincast/issues/580), `machincast.webserver.hour_grid`): one column per day, from the first day of the week to the last, Monday or Sunday according to `grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762)), from 0 h to 24 h, or from `grid.day_start` to the same hour the next day ([#787](https://github.com/dascritch/machincast/issues/787), `entries(…, day_start)`, `hour_grid.week(…, day_start)`), the hours on the left, from this start; today in bold, the current time with a red line, and the week of today, those of the day of the calendar: at 2:30 on a Monday, when a day starts at 4 h, it is still Sunday.
	A block keeps its hours, in hCalendar as in its tooltip; the API keeps days from midnight to midnight.
  The grid shows 12 hours in its height, scrolls, and opens at 07:00; the names of the days stay at the top.
  Each day is a section of its own, a single `<svg>` of blocks placed in percentages of its column ([#758](https://github.com/dascritch/machincast/issues/758)): the `intranet.css` style sheet, without a script nor a style attribute, lines them up side by side, and shows only one under 40 rem, today, or the first day of a week where it is not.
  An anchor of the address, `#jour-3`, shows this single day at full width, with its « Previous day » and « Next day » links (the anchor of another day, or the neighbouring week at the edge of the week, with `#jour-7` or `#jour-1`), and « Whole week » brings back the columns: all of this is handled in the browser, without a new request.
  Each hour of each day has its anchor, `#jour-3-heure-07`, which shows this day and scrolls the grid to it ([#887](https://github.com/dascritch/machincast/issues/887)); each day has its strip of hours, of which the style sheet shows only one when the days are side by side.
  Under 40 rem, two links above the grid, « Today » (« First day » in a week without today) and « Whole week », the latter, `#semaine`, stacking the seven days, each with its strip, its name (a link to its anchor) and its whole-day band, the page scrolling.
  The standalone documents of the `calendar` and `push` plugins keep the whole week at printing; on screen, they have the same `viewport` as the intranet and switch like it, a phone without it drawing them at 980 px ([#889](https://github.com/dascritch/machincast/issues/889)).
  In the strip of the hours, the middle of each hour is on its line; « 00:00 », at the top edge, hangs under its own ([#717](https://github.com/dascritch/machincast/issues/717)).
  `?week=<a day of the week>` chooses the week; the page leads to the previous one, to that of today and to the next one.
  A block only says its name, its mentions and its details; `?details=1` adds its hours and its priority, which the tooltip always gives, and the page leads from one view to the other, « Show the hours and the priorities » or « Hide the hours and the priorities », the links of the weeks keeping this choice ([#717](https://github.com/dascritch/machincast/issues/717)).
- The page shows the **agenda** ([#599](https://github.com/dascritch/machincast/issues/599), `machincast.webserver.agenda`): a single layer, what will go on air; the API, for its part, keeps the whole calendar.
  Only the occurrences at the defined schedule (`defined`) are there, without a skipped session nor a deleted event, and only at the moments when they are on air: a show that a special replaces does not appear; one that a special cuts appears before and after it, in two blocks.
  Only what ends after now is there: the ongoing and the upcoming.
  Each piece is a block at its hours, in the colour of its priority, as in the interface; the pieces never overlap.
- The agenda is a reusable element: `agenda.items` and `agenda.week` give its pieces, `agenda.render` its HTML (`agenda.html.jinja`, a `<section class="agenda">` as an hour grid), which the page includes; a plugin takes it up for another use, a PDF export for example, through `Tools.agenda`.
  Hovering a block gives its name, its priority, its hours and what plays of it.
- The hour grid is taken up outside the intranet, in a standalone document ([#715](https://github.com/dascritch/machincast/issues/715), `hour_grid.document`): the exported schedule of the « calendar » plugin ([§ 14.16](#1416-the-calendar)) and the grid that the « push » plugin pushes ([§ 14.14](#1414-the-push-of-the-on-air-information)).
  Each session is an `hour_grid.Exported` there (its event, its name with its mentions, its priority, its hours, its colour, cancelled hatched, and its details, the metadata, in HTML under its name, `hour_grid.metadata_html`, and the address of its page, `link`, whose link its whole block is, `<a class="lien" aria-label="<name>">`, its frame thickened on hover and on focus, a value that is not an `http://` or `https://` address ignored, `hour_grid.web_address`, [#761](https://github.com/dascritch/machincast/issues/761)); `hour_grid.weeks` makes the weeks of them, from the first day of the week to the last, without a day in bold nor a line of the current time, the days starting at `grid.day_start` ([#817](https://github.com/dascritch/machincast/issues/817)); `hour_grid.typical_week` makes a typical week of them, without dates.
  The document is without a script, the style sheet of the intranet included (`hour_grid.stylesheet`), with what it adds: the whole day, without scrolling; at printing, one week per page, A4 landscape.
- A block coloured by a plugin writes its name in white (`texte-clair`) on a colour that is too dark: that of the air when it is there at the top of the block, otherwise its faded background ([#715](https://github.com/dascritch/machincast/issues/715)).
- The grid is in SVG, without a script nor a `style` attribute, which the Content-Security-Policy refuses: each block is placed by the attributes of its SVG, and its text stays in hCalendar.
  The script only opens it at 07:00; without it, it opens at 0 h.
- The `/documentation` page leads to the on-air guide and to this specification of the intranet, at the installed version: that of the tag of the release, or `main` (`interface.version.documentation`).

## 14. Plugins

A function is added to MachinCast through a plugin, without touching the core nor running its whole test suite again ([#348](https://github.com/dascritch/machincast/issues/348)), split into child tickets.
Developer guide: [Writing a plugin](developpement/plugins.md).

### 14.1 The foundation

([#585](https://github.com/dascritch/machincast/issues/585), `machincast.plugins`)

- **Directory**: a plugin is a directory of `plugins/`, at the root of the repository (or of `[plugins] directory`), with a name of letters, digits, `_` and `-`; it contains `README.md`, `manifest.json`, `check.py` (optional), `install.sh`, `src/machincast_<name>/`, `tests/`, `bin/` and `doc/`.
- **Manifest** (`machincast.plugins.manifest`): name, PEP 440 version, short description in English (200 characters at most), accepted versions of MachinCast, binaries it hooks into, required plugins, Python modules, programs and tables, name and description per language.
	An unknown key, a name that is not that of the directory, an unknown binary, an unreadable version or specifier refuse it, with their reason.
- **Enabling**: `machincast.toml`, `[plugins]` section, `enabled = [...]`, each name once; its settings in `[plugins.<name>]`.
	Each binary loads at start (`cli.launch`, `plugins.load`) the enabled plugins that hook into it.
- **Check** (`availability`): version of MachinCast, required plugins enabled and in their versions, importable Python modules, programs of the `PATH`, its migrations applied (`pending_migrations`, otherwise « its tables are not created: enable it in the settings of the broadcast service of Machin interface, which installs it, or run …/install.sh », except for the « Plugins » tab, `installing`), the tables it requires in the database (with the role of the binary, `to_regclass`; one that is missing says to run its `install.sh`), then `check(context)` of its `check.py`, which returns its reasons.
	A plugin set aside is so in the log, with its reasons; a plugin whose `register` raises an exception too; the binary starts anyway.
- **Requested plugins** ([#374](https://github.com/dascritch/machincast/issues/374), `PluginsPage._follow`): in the « Plugins » tab, a plugin whose requested plugins exist has its box, even if they are not yet enabled; ticking it also ticks those it requests, and unticking a plugin unticks those that request it.
- **Order**: a plugin is loaded after those it requires; plugins that require each other in a circle are set aside.
- **Loading**: the binary imports `machincast_<name>` from `src/` of the plugin, and calls `register(plugin)`; `plugin.context` gives the version of MachinCast, the binary, the configuration, the loaded plugins and their versions, the settings of the plugin, and the last state of the air when the binary knows it (`playing`).
- **Extension points** (`machincast.plugins.points`): a point has a name; those of the core are in `points.CORE`, those of a plugin are prefixed by its name (`plugin.declare`).
	A plugin subscribes to a declared point (`plugin.on`), otherwise the subscription is refused.
	A **notified** point is not awaited: each subscriber is called in the plugins thread, in the order of the notifications, which the binary waits for 5 seconds at most at its closing.
	A **requested** point returns the answer of each subscriber, in the loading order of the plugins.
	The exception of a subscriber is logged with the plugin and the point, and stops neither the caller nor the other subscribers.
- **Tests**: those of a plugin are in its `tests/`; `Machin dev-test` runs, after those of the core, one `mypy --strict` and one `pytest` per plugin that has tests; with `--scenarios`, only for the name `plugins`, which also runs `plugins.feature`.

- **Card of an event** ([#611](https://github.com/dascritch/machincast/issues/611), `machincast.interface.card.CardSection`): at the opening of the card, the « interface.event_card » point returns the section of each plugin, shown next to the playlist.
	It reads the event with the card, makes it modified at each change, is written in the same transaction as the event, and can refuse the saving; it can hide the list, which it replaces, place a widget, its box for example, under the days of the recurrence (`grid_widget`), put its own frame instead of that of the grid (`grid_replacement`, `replaces_grid`), follow the checked days of the recurrence (`days_changed`) and open the card of another element (`opens`, [#609](https://github.com/dascritch/machincast/issues/609)).
	It can also fix the settings of the event (`replaces_settings`, [#693](https://github.com/dascritch/machincast/issues/693)): the card then hides the rows of its form, except the internal name (public name, priority, artist and title, end of list and fallbacks, and those of the plugins), its list, and the sections of the other plugins, with what they place under the days or instead of the frame of the grid; these sections are no longer written, nor refuse the saving, and the hidden settings keep their value.
	Given back, they come back as they were.
	An answer of another type is logged, and left.

### 14.2 The schema of a plugin and its installation

([#586](https://github.com/dascritch/machincast/issues/586), `machincast.plugins.schema`, `machincast.plugins.installation`)

- The migrations of a plugin are in its `migrations/`, in the yoyo format of the core, prefixed by its name: `<name>.NNNN.<subject>.sql` and its rollback `.rollback.sql`; their identifiers never cross those of the core in `_yoyo_migration`, nor those of another plugin.
- Each table, view, sequence or type it creates starts with its name, its hyphen changed into `_`, then `__` (`cartwall__buttons`, `schema.prefix`); otherwise the installation is refused.
- A table of a plugin only refers to those of the core, never the reverse; its `GRANT`s only give to the roles of the binaries it hooks into (`plugins.ROLES`), otherwise the installation is refused.
- `plugins/<name>/install.sh` runs `python -m machincast.plugins.installation <directory>`: without an option, it applies its missing migrations, on the production database, after a backup (`maintenance.back_up`); `--remove` rolls them back, after a backup, without touching the tables of the core nor the files; `--simulation` says what would be done.
	An invalid manifest, badly named migrations, without rollback, that create a table without the prefix, that give to the wrong role, or without `install.sh`: code 2, nothing is done; a failed backup or database: code 1.
- Its tables are only created by its `install.sh`, which runs the core (`machincast.plugins.installation`): at the validation of the settings of the service, each plugin that they enable runs its `install.sh`, with `--backups` (the backups directory) and `--config` (the configuration of the interface), without a terminal, one after the other (`plugins_page.Installer`, [#587](https://github.com/dascritch/machincast/issues/587)); the status bar says « plugin “cartwall” installed », or the failure, its code and its last line; disabling a plugin does not remove its tables.
- `./install.sh` runs again the `install.sh` of each enabled plugin that has one, in the order of `[plugins] enabled`, after the database and its roles (`python -m machincast.installation plugins`, « Plugins » step); with `--simulation`, it passes it on; a failed `install.sh` stops the installation.
- `Machin maintenance-db` only applies the migrations of the core, never those of a plugin.
- A plugin enabled after the start of Machin interface is loaded at the opening of its window, « Plugins » menu (`plugins.load_late`); if it cannot be, its window says why, instead of its settings.
- At each opening of the « Plugins » menu, each enabled plugin reports there what asks for action in its window, at the « interface.plugin_notice » point ([#781](https://github.com/dascritch/machincast/issues/781), `plugins_page.notice`): its entry shows this short text after its name, « Push… — PHP implant to generate again: site », with the warning icon, and still opens its window.
- The scenarios of the core only count its own migrations, which start with a digit (`database_fixtures.purge_database`).

### 14.3 The pages and the routes of a plugin in the intranet

([#588](https://github.com/dascritch/machincast/issues/588), `machincast.webserver.extensions`)

- At start, Machin webserver requests the `intranet.extensions` point: each subscribed plugin answers an `Extension`, its pages, its API routes and the directory of its static files; another answer is logged and ignored.
- **Pages** (`Page`): in GET, under `/plugins/<name>/<path>` (`/plugins/<name>` for an empty path), in the « Machin webserver » template (§ 13.4); their function returns the HTML body.
	A page that has a label (`navigation`) enters the banner, after the pages of the intranet, on all the pages.
	Its style sheets and its scripts (`assets`) are taken among its static files: the content policy (`default-src 'self'`) refuses the styles and the scripts written in the page.
	Without a session, or with a session to validate, it leads to `/login` or to `/validation`; an account without the role it requires receives a 403 page.
- **API routes** (`Endpoint`): in GET or in POST, under `/api/v1/plugins/<name>/<path>`, in JSON, for a valid session, as a cookie or as `Authorization: Bearer`, otherwise 401; an account without the required role receives 403.
	A POST from another site is refused, as for the whole intranet.
- **Roles**: `consult` (by default) or `actions`; an « API actions » account can also do everything a « consult » account can.
- **Sections of the home page** (`HomeSection`): their HTML, a `<section>`, under the live air of the home page, in the loading order of the plugins, for an account of the role they require, with their style sheets and their scripts (`assets`); an empty section adds nothing, a failed section is logged, and the home page is shown without it ([#512](https://github.com/dascritch/machincast/issues/512)).
- **Static files**: those of a single directory, without a subdirectory nor a hidden file, under `/plugins/<name>/static/<file>`, of the types `.css`, `.js`, `.svg`, `.png`, `.woff2` and `.json`; any other file answers 404.
- A page or a route with an invalid path (something other than lowercase letters, digits, `_`, `-` and `/`) is not added, and it is logged.
- The function of a page or of a route receives a `Tools`: the session, the database with the `machincast_webserver` role (`database`), the last state of the air (`state`), and the requests to Machin player in the name of the account of the session, with their answer (`ask`, § 5.4).

### 14.4 The cartwall

([#512](https://github.com/dascritch/machincast/issues/512), `plugins/cartwall`, guide: [plugins/cartwall/doc/cartouchier.md](../../plugins/cartwall/doc/cartouchier.en.md))

- First plugin: it hooks into `Machin_webserver` and `Machin_interface`, and its migration creates, at its installation, its `cartwall__buttons` table, the buttons of each API account (`api_user_id`, cascading), in order (`position`), with their label, their `#rrggbb` colour, their action, what it targets (sequence, bank, fallback or feed, cascading) and, for an insertion, its blank; the intranet reads it, the interface sets it.
- On the home page, under the live air (§ 13.4), the « Cartwall » section: the buttons of the account, without a separate page nor an entry in the banner (`HomeSection`); an account without a button keeps the home page as it is; the buttons are greyed out for a « consult » account, or when a « do not repeat » bank gave the sound on air, or when their target is deleted; each button receives its colour from the script, the content policy refusing a style in the page.
- `GET /api/v1/plugins/cartwall/buttons` gives the buttons of the account, usable or not; `POST /api/v1/plugins/cartwall/press`, `{"button": N}`, with the « API actions » role, sends the request of the button to Machin player, in the name of the account (`Tools.ask`, § 5.4), which logs it with it: 200 done, 409 refused with its reason, 404 for the button of another account, 400 without a readable button.
- The actions are those of the « Broadcast » menu that act on the air, except start and stop: skip to the next sound, after the sequence, cut the event by the background programming, go back to the start of the sound, of the event or of the sequence, advance the published next event (`next_event`), cut by a fallback or by a feed, insert a sequence or a sound from a bank, with a blank of 5 seconds (§ 4.9).
- In the interface, the window of the plugin, « Plugins » menu, sets the buttons of each account: add, replace, move up, move down, remove, saved at once; as long as the label (128 characters at most) is not written, it is filled with the name of the action and of its target.
- Its texts have their own translation (`machincast_cartwall.texts`); its scenarios, in `plugins/cartwall/tests/`, take up the fixtures of the core, and roll back its migrations on the test database at the end of their session.

### 14.5 The alternating shows

([#609](https://github.com/dascritch/machincast/issues/609), child ticket of [#606](https://github.com/dascritch/machincast/issues/606), `plugins/alternation`, guide: [plugins/alternation/doc/alternance.md](../../plugins/alternation/doc/alternance.en.md))

- It hooks into `Machin_player`, `Machin_interface` and `Machin_webserver`, the binaries that read the grid, without a table nor a column: the alternation of a meta event is in its `properties` column, under the `alternation` key ([#607](https://github.com/dascritch/machincast/issues/607)): `mode`, the rhythm, `monthly` by default, `fortnightly`, `three_weekly` or `four_weekly`; `candidates`, the shows that share the slot; `rotation`, monthly from `1` to `5`, that of the n-th occurrence of the day in the month (`rotation.week`, from the 1st to the 7th the 1st, from the 8th to the 14th the 2nd…), fortnightly from `1` to `2`, one week in three from `1` to `3`, one week in four from `1` to `4`, from the week of the first occurrence of the event, from one month to the next (`rotation.cycle`), or `null`; `choices`, a show for a date, instead of the rotation.
- At the « grid.substitutions » point ([#608](https://github.com/dascritch/machincast/issues/608)), it returns the `candidates` of each meta event, outside the grid, and the show that plays each of its occurrences: the choice of the date, otherwise the rotation; a show that is not among the `candidates` is ignored; without a show, the meta event plays itself.
	The air, the calendar, the intranet and the public display thus play and show the show of the week, under its name, with its list; changing the alternation changes the fingerprint of the grid of Machin player, which recomputes the upcoming sounds.
- At the « interface.event_card » point ([#611](https://github.com/dascritch/machincast/issues/611)), its section of the card places under the days of the recurrence two lists ([#661](https://github.com/dascritch/machincast/issues/661)): the rhythm, **Weekly** (without the plugin), **Alternating slot**, **Fortnightly**, **Every 3 weeks**, **Every 4 weeks** or **Monthly**, and the week, greyed out weekly and in alternation; the rhythm can only be chosen once a day of the week is checked (`days_changed`; without a day, a chosen rhythm goes back to « Weekly », but is not saved).
	**Alternating slot** replaces the playlist; the non-deleted shows and specials to check, except the alternating slots themselves, which already play others, the rhythm, the rotation, monthly of the five weeks, named after the day of the event (« 1st Wednesday of the month ») or, if it comes back on several days, « week 1 of the month », fortnightly of the two weeks, one week in three or in four of the three or four, each with its next play (« week 1 of the fortnight, including 16/12/2026 », « week 1 out of 3, including 23/12/2026 »), and the next 8 plays, each « According to the rotation: … » or chosen; a choice of a past date is forgotten at the saving.
	The empty list of an alternating slot is not an anomaly, neither in the card, nor in the Events tab.
	Without a checked show, the saving is refused; back to « Weekly », the alternation is removed.
	**Fortnightly**, **Every 3 weeks**, **Every 4 weeks** and **Monthly** space out the event itself, without another show: under the `alternation` key, `{"frequency": "fortnightly", "week": 2}`, or `three_weekly`, `four_weekly`, `monthly`; the week, by the ISO number of the week, `((ISO week - 1) mod period) + 1` (fortnightly, « Odd week », `1`, and « Even week », `2`), monthly the n-th occurrence of the day (« 3rd Wednesday of the month »); the proposed week is that of the start of the event, otherwise of today.
	A year of 53 ISO weeks, like 2026, makes week 1 follow week 53: two odd weeks in a row, the spacing of one week in three or four shifted as much.
	At the « grid.substitutions » point, `occurs` only plays the event those weeks; the others, its slot goes back to what is below.
	A table of the 12 coming weeks, from the first day of this week ([#762](https://github.com/dascritch/machincast/issues/762); the rotation itself counts the ISO 8601 weeks, from Monday, whatever this setting), shows each play: « Plays », « Does not play », « Cancelled » or « No session »; its right click offers « Cancel this session » on a play that plays, « Reinstate this session » on a cancelled play, and « Schedule a session » on a week where it does not play: a one-off copy of the event, at its schedule that day, named « Name (session scheduled on 23/12) », which the status bar announces, like a cancelled session (`modified_grid`).
	Next to « Shows that share the slot », the « Create a show on this shared slot » button asks for a name and adds the show, « Name (to create) », checked; an empty name, already taken by a non-deleted event or by another show to create, is refused, under the list.
	It is only created at the saving of the meta event, in its transaction, so as never to be alone on the grid: a show with the start and end dates of the meta event, without a recurrence day, instead of its temporary identifier in the alternation; unchecked, it is not created.
	A created show fills the first empty choice of the next plays ([#661](https://github.com/dascritch/machincast/issues/661)).
	Its name is also its public name; it inherits from the meta event, as its card has just written it, its hiding (« Artist and title »), its end of list and its end-of-list and dropped-stream fallbacks ([#609](https://github.com/dascritch/machincast/issues/609)).
- In the card of a show that an alternation plays, the section puts instead of the frame of the grid its « Shared slot » frame (`grid_replacement`, `replaces_grid`, `machincast_alternation.sharing`): « This show shares the slot “Mercredi soir”, on Wednesday from 20h to 21h. », whose name is a link that opens its card ([#661](https://github.com/dascritch/machincast/issues/661)); the recurrence days of the meta event, or the date of its only occurrence.
	Below, a table of the shows of the alternation, by next play, that of the shown card included, in bold: the rotation rule that plays them (« 1st and 5th Wednesday of the month », « Chosen by hand », « Outside the rotation »), their next play within six months, and their name; a double click on the row of another show opens its card (`opens`).
- At the « interface.events_list » point ([#661](https://github.com/dascritch/machincast/issues/661)), the Events tab shows, in the Recurrence column, the rhythm of a spaced event (« Tuesday, 1st Tuesday of the month ») and, for a show that an alternation plays, its slot and its rule (« “Mercredi soir”: 2nd and 4th Wednesday of the month »); the empty list of an alternating slot is not an anomaly there.
- Its texts have their own translation (`machincast_alternation.texts`); its scenarios, in `plugins/alternation/tests/`, take up the fixtures of the core.

### 14.6 The extension points of Machin player

([#589](https://github.com/dascritch/machincast/issues/589), `machincast.player.plugin_points`)

- The broadcasting notifies the plugins of what it plays, through **notified** points: it never waits for them, and the error of a plugin is logged without stopping the air.
- `player.service_start` and `player.service_stop`: the start and the stop of the broadcasting, with the moment; the stop on an error gives it (`error`).
- `player.grid_reread` ([#303](https://github.com/dascritch/machincast/issues/303)): the interface asked to read the grid again, after an event or a session created, modified, cancelled or moved, with the moment.
- `player.event_start` and `player.event_stop`: the event on air that changes, the one that lends its name included (`playing` then says the one it plays), with its internal and public names, its priority, and the start and end times of the occurrence.
- `player.sequence_start` and `player.sequence_stop`: the sequence that begins or ends, with its names and its event.
- `player.sound_start` and `player.sound_stop`: the play of a sound, with its artist, its title, its path, its duration, its event, its sequence and its bank; its end says the time played, whether it is cut, its error, and its real start and end positions in the file, in seconds (none for a stream).
- `player.sound_start` also gives `public_text`, what the public page shows of the play, hiding applied ([#123](https://github.com/dascritch/machincast/issues/123)).
- The times are in ISO 8601, with their offset; the durations and positions in seconds.
- An end gives again the data of its start, at the moment of the end.
- In Machin player, `Context.playing` is the last published state, as the state socket gives it ([§ 5.4](#54-state-socket), [#123](https://github.com/dascritch/machincast/issues/123), `Broadcast.live`), even without a socket: a plugin reads there the next sound, the upcoming sounds and the next event; nothing in simulation.
- The data of a point are only read if a plugin is subscribed to it.
- In simulation, none of these notified points is called.
- `player.sound_gain` ([#643](https://github.com/dascritch/machincast/issues/643), `plugin_points.sound_gain`) is **requested** before playing a file, never a stream nor in simulation, with the connection, the sound, its bank, its event and its `properties`, its `loudness` measurement included: the first number answered is the gain of the sound, in dB, capped at +20, applied to its channel by a `volume` element (« gain ») between the measurement of the dead air and the volume envelope; without an answer, it plays as is.
- `player.sound_effects` ([#644](https://github.com/dascritch/machincast/issues/644), `plugin_points.sound_effects`) is **requested** before playing a sound, file or stream, never in simulation, with the data of `player.sound_gain` and `stream`: each answered description of GStreamer elements, in the loading order of the plugins, is chained to the others, and the whole (`Gst.parse_bin_from_description`) is inserted into the channel between its gain and its volume envelope (`Track.effects`); an invalid description is logged (« sound effects “…” refused »), and the sound plays without effect.
- `player.before_choice` ([#640](https://github.com/dascritch/machincast/issues/640), `machincast.player.rundown`) is **requested** before each sound chosen in the list of the active event, forecast of the upcoming sounds and simulation included, with the moment, the connection, the event, its priority, the candidate, its bank, its sequence, its duration, and `last_play`, the start of the last play of a set of banks, planned plays included.
	The first answered bank that provides a playable sound puts it before the candidate, like an inserted sound: the list does not move forward, and the candidate is chosen again at the next turn.
	Neither the rest of a sequence, nor a sound inserted by hand, nor the stream of a feed that cuts the air request it.

### 14.7 The extension points of Machin indexer

([#590](https://github.com/dascritch/machincast/issues/590), `machincast.indexer.plugin_points`)

- The indexing notifies the plugins of what it finds, through **notified** points: the error of a plugin is logged, and stops neither the scan nor the check.
- `indexer.sound_spotted`: the scan has just recorded a new file, in preview; with the sound, its path, and the bank whose directory made it found.
- `indexer.sound_detailed`: the check has just written what it found about a sound; with its state before and after, its duration, its artist, its title, its metadata, the type of the file, the silences detected at the start and at the end, whether it was audited, and its problem.
- An unchanged sound, which is not decoded again, says nothing of it.

### 14.8 log_incident, the warning of a serious incident

([#592](https://github.com/dascritch/machincast/issues/592), `machincast.plugins.incidents`)

- In each binary, the **notified** point `log_incident` notifies the plugins of each serious incident logged, without waiting for them:
	- an entry of the log of « incident » level (`machincast.player.saving.record`), with its kind, its message translated and what it concerns (sound, bank, event), and where the request comes from (`origin`);
	- an error of the journal of the binary, of ERROR or CRITICAL level, whatever the module that logs it: its kind is the name of the module.
- Its data: the binary (`executable`), the moment, the level (`incident`, `error` or `critical`), the kind, the message, what it concerns (`references`) and `origin`.
- An alert, an information or a warning is not one.
- A plugin that fails to notify does not create an incident in turn: what the journal logs while a subscriber of `log_incident` is called, its failure included, is left (`points.calling`).

### 14.9 The extension points of the cards and of the menus of the interface

([#591](https://github.com/dascritch/machincast/issues/591), `machincast.interface.card`)

- **Sections**: each card requests, at its first read, the « interface.<kind>_card » point (`event`, `bank`, `sequence`, `sound`, `feed`); each section (`CardSection`) is placed above the buttons of the card, or next to the playlist in that of an event (§ 14.1).
	It reads the element after the card, in a transaction, makes it modified at each change, and is written in the transaction of its saving, which it can refuse.
- **Reading**: `interface.load_<kind>` is notified when the card has read the element, with its kind, its identifier (none for a new element) and whether it is a copy.
- **Check**: `interface.presave_<kind>` is requested when the card is written, before the saving is committed, with its row in JSON, as written, the card and its connection; the first non-empty string of a plugin refuses it: the card reports it, and nothing is written.
- **Saving**: `interface.save_<kind>` is notified once the element is saved, with its row.
	The row is only read if a plugin is subscribed to one of these two points.
- **General menu**: `interface.menu` is requested at the opening of the window; each `QMenu` or `QAction` that a plugin returns is placed in the menu bar, before « Help ».
- **Context menu**: `interface.context_menu` is requested on a right click on a row of a list of the window, with the menu, the kind, the selection and the clicked row; the plugin adds its entries to it.
	A list without another action offers this menu as soon as a plugin is subscribed to it.
- **Columns of a list** ([#711](https://github.com/dascritch/machincast/issues/711)): `interface.list_columns` is requested at the construction of a list, with its kind; each `ListColumn` that a plugin returns, its title and its values by element identifier, is added after the columns of the list, except in the list of the sounds, read by pages.
	Its values are read at each read of the list, in a transaction; their error is logged, and the column stays empty.
- An answer of another type is logged, and left.
- At the creation of each plugin, the list of the entry points it offers is reviewed ([The entry points of a new plugin](developpement/plugins.md#the-entry-points-of-a-new-plugin)).

### 14.10 The show colours

([#628](https://github.com/dascritch/machincast/issues/628), `plugins/color_the_shows`, guide: [plugins/color_the_shows/doc/couleurs.md](../../plugins/color_the_shows/doc/couleurs.en.md))

- It hooks into `Machin_interface`, `Machin_webserver` and `Machin_player`, and its migration creates, at its installation, the `color_the_shows__genres` table, each genre with its unique name (64 characters at most) and its `#rrggbb` colour, at first « talk », « jazz », « metal » and « reggae », and the `color_the_shows__priorities` table, the colour of the specials (red), of the shows (green) and of the background programmings (grey); its window names them like the boxes of the calendar ([#981](https://github.com/dascritch/machincast/issues/981)).
- The genre of an event, one at most, is in its `properties` column, under the `color_the_shows` key: `{"color_the_shows": {"genre": <identifier>}}`; without a genre, the key is removed from it.
- At the « grid.event_colour » point ([#635](https://github.com/dascritch/machincast/issues/635)), it answers the colour of the genre of the event, otherwise that of its priority; nothing for a breaking event or a fallback, nor for an event without a genre in an airplay table, which does not give its priority.
	In Machin player, it answers for the grid that the « push » plugin publishes ([§ 14.14](#1414-the-push-of-the-on-air-information), [#303](https://github.com/dascritch/machincast/issues/303)): its second migration gives the role of the player the right to read its two tables, without modifying them.
	It answers from memory (`machincast_color_the_shows.palette`), and reads the database again at most every 30 seconds, or at once after the writing of the genre of an event by its section, or of its settings; an unreachable database leaves it its palette.
- At the « interface.event_card » point, its « Genre » section of the card of an event, a row of the form under « Fallback of a dropped stream », the section itself hidden, so as not to shift the playlist: « no genre », then the genres by name, each with a square of its colour; it is saved with the event.
- At the « interface.list_columns » point ([#711](https://github.com/dascritch/machincast/issues/711)), the Events tab has, as last column, « Genre »: the name of the genre of each event, empty without a genre, read again with the list (`machincast_color_the_shows.column`).
- The window of the plugin, « Plugins » menu, sets the genres, their name, which is typed, and their colour, chosen in the colour selector that a click on its cell opens, or Enter or Space, and the colours of the events without a genre; « Save » refuses an empty or duplicate name, without taking into account the case, and a colour that is not `#rrggbb`, then writes everything in one transaction: a removed genre leaves the events that had it.
- Its texts have their own translation (`machincast_color_the_shows.texts`); its scenarios, in `plugins/color_the_shows/tests/`, take up the fixtures of the core, and apply its migrations on the test database at each scenario that requires them, to start again from its default values.

### 14.11 The bank as an emoji

([#505](https://github.com/dascritch/machincast/issues/505), `plugins/bank_as_an_emoji`, guide: [plugins/bank_as_an_emoji/doc/banque-emoji.md](../../plugins/bank_as_an_emoji/doc/banque-emoji.en.md))

- It hooks into `Machin_interface`, without a table nor a column: the emoji of a bank is in the first characters of its internal name, followed by a space, « 🌟 Publicités »; the airplay and upcoming sounds tables, which show the internal name, show it with it.
- An emoji is a series of pictograms, with their variation selectors, their skin tones, their joiners and their tags (`names.split`); a name that does not start with an emoji followed by a space has none.
- At the « interface.bank_card » point, its section replaces, in the « Internal name » row of the card, the field of the internal name by the emoji button (« Emoji… » without an emoji), « ✕ » which removes it, then the name without its emoji; the field of the card, hidden, keeps the full name, which the card checks, copies and saves as before, and its label, its shortcut and its error reports go to the name without emoji.
- The button launches, detached, the emoji selector of KDE, `plasma-emojier`, which copies the chosen emoji into the clipboard and stays open: for ten minutes, or until the next choice, each copied emoji becomes that of the bank (`picker.KdePicker`); under Wayland, it arrives when the card gets the focus back.
	Without `plasma-emojier`, or if it does not launch, a grid of the proposed emojis opens under the button, with a field where to paste any other emoji, validated by Enter (`picker.EmojiGrid`).
	What is not an emoji, copied outside a choice or pasted, is ignored.
- An emoji without a name leaves the internal name empty, which the card refuses.
- Its texts have their own translation (`machincast_bank_as_an_emoji.texts`); its scenarios, in `plugins/bank_as_an_emoji/tests/`, take up the fixtures of the core.

### 14.12 The regular station ID

([#460](https://github.com/dascritch/machincast/issues/460), `plugins/timely_station_id`, guide: [plugins/timely_station_id/doc/station-id.md](../../plugins/timely_station_id/doc/station-id.en.md))

- It hooks into `Machin_player` and `Machin_interface`, without a table nor a column: its settings are the `[plugins.timely_station_id]` section of `machincast.toml`, `bank`, the bank of the station IDs, `watched`, the other identifiers of the station, banks whose play counts as a station ID, `minimum` and `maximum`, in minutes (12 and 18 by default), and `placement`, `before` (by default) or `after`; refused settings are logged, and no station ID is inserted.
- At the « player.before_choice » point ([#640](https://github.com/dascritch/machincast/issues/640)), in an event whose `properties` column has `{"timely_station_id": true}`, it answers the bank of the station IDs when the last play of one of the banks, planned ones included, dates from the maximum or more, or, with `before`, from the minimum or more and the candidate would make it go beyond the maximum; without a known play, at once.
	A candidate provided by one of these banks passes as is; a bank not found is logged once.
- At the « interface.event_card » point, the « Regular station ID » box of the card of an event, a row of the form under « Fallback of a dropped stream », the section itself hidden; its tooltip says the bank and the gap set.
- At the « interface.plugin_window » point, its window, « Plugins » menu (`machincast_timely_station_id.settings`): the bank of the station IDs, among the non-deleted banks (a set bank not found stays proposed), the other identifiers of the station, checked, the minimum and the maximum, in minutes, from 1 to 120, and the placement; « Save » refuses invalid settings, then replaces the `[plugins.timely_station_id]` section of the configuration file, which keeps its comments and its other sections.
	The next simulation takes them at once (it is launched by `Machin player --simulation`, which loads the plugin and its settings), like the tooltip of the card; Machin player at its next start.
- Its texts have their own translation (`machincast_timely_station_id.texts`); its scenarios, in `plugins/timely_station_id/tests/`, take up the fixtures of the core.

### 14.13 The loudness normalisation

([#43](https://github.com/dascritch/machincast/issues/43), `plugins/loudness_normalization`, guide: [plugins/loudness_normalization/doc/normalisation.md](../../plugins/loudness_normalization/doc/normalisation.en.md))

- It hooks into `Machin_player`, `Machin_indexer` and `Machin_interface`, without a table nor a column: its settings are the `[plugins.loudness_normalization]` section of `machincast.toml`, `target`, the target loudness in LUFS, from −40 to −5 (−23 by default), and `ceiling`, the peak ceiling in dBFS, from −12 to 0 (−1 by default); refused settings are logged, and no gain is applied.
	`mode = "peak"`, the « maximum dynamics » ([#677](https://github.com/dascritch/machincast/issues/677), `mode`, « loudness » by default): without a target loudness, the gain of a sound is the ceiling minus its measured peak, 0 without a measured peak; a bank that has its own target keeps it.
- The gain of a sound is the target minus its integrated loudness (`properties` → `loudness`, [#642](https://github.com/dascritch/machincast/issues/642)), 0 without a measured loudness, plus its manual adjustment (`properties` → `loudness_normalization` → `gain`, in dB), bounded so that its measured peak, gain included, stays under the ceiling; without a measured peak, nothing bounds it.
- At the « player.sound_gain » point ([#643](https://github.com/dascritch/machincast/issues/643)), it answers this gain; without the plugin, Machin player plays the sounds as they are.
- At the « indexer.sound_detailed » point, after a full audit that measured the sound: a manual adjustment beyond the highest value that keeps the peak under the ceiling is brought back to it, to the lower half decibel, the step of the slider of the card, in the plugin's own connection, with the role of the indexing, and an « incident » line, « level adjusted », says so in the log, in the name of the sound.
- A bank can have its own target and its own ceiling, each can be enabled (`properties` → `loudness_normalization` → `target`, `ceiling`): they replace those of the plugin for the sounds it provides, on air; the manual adjustment of a sound is bounded by the strictest ceiling, that of the plugin or of each bank that contains it, in its card as in Machin indexer.
- At the « interface.sound_card » point, the « Level » frame of the card of a sound, collapsible like its other frames, and remembered expanded or collapsed with them, right under the « File » frame; the section itself is hidden, and a stream has no « Level » frame, as no « File » frame: its measurement, or « Not measured yet », its manual adjustment, a « Manual adjustment » box and a slider from −20 to +20 dB by half decibel, at most the value that keeps the peak under the ceiling, rounded to the lower half decibel, greyed out when the box is unchecked, and the applied gain, then that of each bank that has its own settings; the adjustment is saved with the sound, the box unchecked or 0 removing the key of the plugin.
- At the « interface.bank_card » point, the « Level » frame of the card of a bank, expanded by default, which collapses with a click on its title and stays collapsed for the account, in the settings of the views (`fiche-banque/encarts-replies`): « Target loudness of its own » and « Peak ceiling of its own », each with its box and its slider, greyed out on the setting of the plugin when the box is unchecked; they are saved with the bank, the key of the plugin removed without either.
- At the « interface.plugin_window » point, its window: the target loudness and the peak ceiling, each by a slider by half decibel, written in `[plugins.loudness_normalization]`; the card takes them at once, Machin player and Machin indexer at their next start.
	A « Preset » list fills them ([#677](https://github.com/dascritch/machincast/issues/677), `settings.PRESETS`): « EBU R128: loudness −23 LUFS, ceiling −1 dBFS », « Maximum dynamics: peak at the ceiling of −1 dBFS, no target loudness », or « Custom », which it shows as soon as the settings move away from a preset; the « Target loudness » box, unticked, is the maximum dynamics, written `mode = "peak"`.
	« Save » writes the settings in `machincast.toml`, then updates the stored gain of each measured sound in a worker thread (`machincast_loudness_normalization.regain`), without freezing the interface ([#959](https://github.com/dascritch/machincast/issues/959)).
	The update is done in batches of 500 sounds (`gain.BATCH`), each in its own transaction, which waits for a lock held by another transaction for 2 seconds only (`gain.LOCK_TIMEOUT`): the broadcast never waits longer, and does not depend on this update.
	Only the sounds whose gain changes are written again.
	The window shows « Changes in the settings of the Sounds » and a progress bar of the advance in the database, then closes at the end.
	At the end of a successful saving, the status bar of the main window keeps the reminder to restart the broadcast and the indexing.
	If the database is unreachable or a lock exceeds its delay, it stays open, says « The gains cannot be updated: » and why, and « Save » is available again; the settings, already written in `machincast.toml`, stay written.
- Its texts have their own translation (`machincast_loudness_normalization.texts`); its scenarios, in `plugins/loudness_normalization/tests/`, take up the fixtures of the core.

### 14.14 The push of the on-air information

([#123](https://github.com/dascritch/machincast/issues/123), [#665](https://github.com/dascritch/machincast/issues/665), `plugins/push`, guide: [plugins/push/doc/push.md](../../plugins/push/doc/push.en.md))

- It hooks into `Machin_player` and `Machin_interface`, without a table nor a column of its own: destinations and publications are parameters of the `parameters` table ([§ 3.1](#parameters)), scopes `push_destination` and `push_publication` (`machincast_push.model`).
	An absent or invalid setting takes its default value.
- A destination says where and how to send: `label`, its name, `transport` (`http`, `implant`, or `local`, the local test, which writes the documents into `/tmp/machincast-push-<account>/<destination>`, one directory per account, at once, by a renaming, without sending anything, for the trials of the technician and of the scenarios; a file name that would go out of it is refused), `url`, `method` (`POST` or `PUT`), `authentication` (`none`, `basic`, `bearer` or `headers`), `username`, `headers` (the names of the free headers), `attempts` (from 1 to 10, 3 by default), `delay` (the wait between two attempts, from 0 to 300 seconds, 10 by default), `implant` and `public_key`; its secrets, encrypted: `password`, `token`, `headers` (the value of each free header), `private_key` and `implant_token`.
- A publication says what to send, when, and to whom: `enabled`, `trigger` (`on_air`, at each change of event or title; `grid`, at each change of the grid, and every hour, [#303](https://github.com/dascritch/machincast/issues/303)), `destinations` (their names) and `documents`, each `filename`, `template`, `source` (`template`, the rendered document, or `file`, the absolute path of a file of the computer that the template gives, read as is, 10 MiB at most, like the image of the current show), `content_type` and `encoding` (`utf-8`, `iso-8859-15`, `iso-8859-1`, `windows-1252` or `ascii`).
	A destination serves several publications, and a publication pushes several documents to several destinations, at each trigger.
- At the « player.event_start » and « player.sound_start » points, Machin player waits 2 seconds, the time to publish its new state, then reads destinations, publications and air (`machincast_push.antenna`): the current title and the past titles of the airplay, with the text of the public page, hiding applied; the next sound, the upcoming sounds and the next event, from `Context.playing`, masked as the public page would mask them; the past events, from the airplay.
	Close changes only make one sending.
- It renders the documents of each active publication triggered by the air, in a sandbox (`jinja2.sandbox`), an unknown variable being an error; towards each of its destinations only go the documents that have changed since their last successful sending to this destination.
	Tags: `event(rank)` and `title(rank)`, 0 for the current one, -1 for the next one, 1 for the previous one, each with `name`, `public_name`, `internal_name`, `artist`, `title`, `start`, `end` and `duration`, empty for an unknown rank; `now`; `channel`, the name of the publication.
	Filters, in addition to those of Jinja2: `xml`, `json`, `charset("iso-8859-15")`, `hour`, `iso` and `date`.
	A document that does not render is an incident of its publication; the others go.
- The on-air grid ([#303](https://github.com/dascritch/machincast/issues/303)): the publications triggered by `grid` are rendered at the « player.service_start » point, at the « player.grid_reread » point, 2 seconds after, and every hour, to follow the days that pass; like the others, they only go if they have changed.
	Their templates have `hour_grid()`, the grid as an hour grid, like the agenda of the intranet ([#715](https://github.com/dascritch/machincast/issues/715), [§ 13](#13-intranet-and-api)): a standalone HTML document, in the colours of the shows, whole weeks, from the first day of the week to the last ([#762](https://github.com/dascritch/machincast/issues/762)), from the current week to that of the last published day, the past days of the current week keeping their shows ([#760](https://github.com/dascritch/machincast/issues/760), `antenna.week_shows`, `Antenna.week_shows`): the published days say how far the grid goes, not where it starts, and `grid()` does not change, « (rerun of 02/12/2026) » after the name of a marked rerun, and, under the name, the value of the given metadata fields, `hour_grid("podcast")`, and, with `details=True`, the hours and the priority in each block ([#717](https://github.com/dascritch/machincast/issues/717)), and, with `link="site"`, the name of a metadata field, the whole block of a show whose field has an `http://` or `https://` address is its link, `<a class="lien">` named after the show, its metadata as text, another value ignored without error ([#761](https://github.com/dascritch/machincast/issues/761), `hour_grid.web_address`); the « Grid, in hour grid (HTML) » model writes it in `grille_horaire.html`, with `link="site"`.
	Their templates have `grid()`, the shows and the specials of the grid (`antenna.grid_shows`), from the first day of the current week, Monday or Sunday ([#762](https://github.com/dascritch/machincast/issues/762)), what has already been broadcast included, to the last of the days ahead that the publication sets, `days`, from 1 to 92, 14 by default, from the start of the day ([#760](https://github.com/dascritch/machincast/issues/760)): a session that ended before this Monday is not there; they are sorted by start, without the cancelled sessions nor the background programming, a moved session at its new time; each with `name` (its public name, otherwise its internal name), `public_name`, `internal_name`, `priority` (`show` or `special`), `start`, `end`, `event` (its identifier), `uid`, the stable identifier of the session, `<event>-<start in UTC>@machincast`, `colour`, the « #rrggbb » colour that a plugin gives at the « grid.event_colour » point ([§ 14.10](#1410-the-show-colours)), and `text_colour`, the most readable black or white text on it, both empty without a plugin that answers.
	The window only shows « Grid published », the number of days, for the trigger of the grid; the « Grid, in HTML » model colours each row in the colour of its show.
	A publication of the grid can mark the reruns (`reruns`, unchecked by default, « Mark the reruns » in the window, [#664](https://github.com/dascritch/machincast/issues/664)): `show.rerun` is then, for a rerun, the start of the replayed session (`Event.replaying`), empty otherwise; the « Grid, in iCalendar » and « Grid, in HTML » models write « (rerun of 02/12/2026) » (« (rediffusion du 02/12/2026) » in French) after its name, that of the rerun show, the one that an alternating slot played there.
	`show.metadata` and `event(rank).metadata` are the metadata of the event, which a plugin gives at the « grid.event_metadata » point ([§ 14.17](#1417-the-metadata), [#649](https://github.com/dascritch/machincast/issues/649)), a field without a value empty; the example air has the values of the radio.
	Filters of the grid: `short_date`, the day in the language of MachinCast, `ics`, the text escaped for iCalendar (`\`, `;`, `,` and the line breaks), and `ics_date`, the iCalendar time in UTC, `20261201T060000Z`.
	A document of type `text/calendar` has its lines ended by CRLF, without an empty line, and folded at 75 bytes, as RFC 5545 wants (`rendering.fold`).
	A smartphone calendar, Nextcloud or Google Calendar subscribe to the calendar through the address where a destination publishes it.
- Each destination sends in its own thread, one after the other: nothing waits for the air nor for the other destinations.
	In HTTP, an attempt makes one request per document, to the address where `{filename}` becomes the name of the file, with the method of the destination, with the content type of the document and the authentication, 10 seconds at most each, until the first response that is not 2xx.
	After its attempts, an abandoned sending is an incident in the log, `push failed`, « “rds”: onair: onair.xml: HTTP 503 », once per hour at most and per destination as long as it fails; a successful sending resets it, and the documents of an abandoned sending go again at the next trigger.
	« player.service_stop » stops the threads, without a new attempt.
	A destination saved in the interface applies without restarting Machin player ([#788](https://github.com/dascritch/machincast/issues/788), `Pusher.deliver_queued`, `Pusher.current`): a sending of the queue reads its destination again from the database before each attempt, and goes to the address, through the implant and with the secrets saved at that moment; deleted, the sending is dropped, without an incident.
	The queue of a destination keeps one sending per publication: a more recent sending merges into it, the most recent of each file (`pushing.merged`); a failing destination does not pile up sendings towards an outdated address.
	What is sent is remembered with the destination as it was (`Pusher.sent`): a modified destination receives again all the documents of its publications at the next trigger, even those that did not change.
- At the « interface.plugin_window » point, its window (`machincast_push.window`), in two tabs, the destinations first, then the publications that choose them.
	Each tab hides its form, and says to create or to choose a destination or a publication, as long as none is chosen: nothing is set before.
	A destination has the name that the team gives it, `label`, « site web », from which its key in the database is drawn, `site_web` (`model.slug`); the lists show it under this name.
	« ❌ Delete » asks for a confirmation ([#983](https://github.com/dascritch/machincast/issues/983)): for a destination, the question says the publications that send it their documents (`model.senders`); for a publication, that its documents and their templates are deleted with it.
	« Generate the PHP implant… » is only active with a chosen destination, reads again the key of the secrets of `machincast.toml`, which `./install.sh` may have written after the opening of the interface, and says in a window where the script is written, or why it is not.
	« Publications » (`publications_tab`): the publications, their trigger, their checked destinations, their documents, each added empty or from a model (`examples`): the air in XML, the grid in iCalendar or in HTML, and the template of the chosen document, editable in the window or in the text editor of the computer, through a temporary file that the window reads again; « Test the documents » renders them on an example on-air state, and shows the one that is chosen, or the error, its document and its line; « Test the sending » sends these example documents, and « Send again » those of the air of the moment (the database, and the first line of the state socket if Machin player broadcasts; the grid for a publication of the grid), to each checked destination, a single attempt each, in a thread, even for a disabled publication; « Save » refuses an empty or duplicate file name, or one that the implant of a checked destination would refuse.
	« Destinations » (`destinations_tab`): « Test the destination » sends to the destination as it is shown the test document `machincast_test.json`, `{"machincast": "test", "time": …}`, a single attempt, in a thread, and says in a window whether the communication goes through; the destinations and their settings, of which only those of the chosen sending mode and authentication are shown, the others hidden (a PHP implant has neither method, nor authentication, nor password, nor token, nor headers); a saved secret is never shown again, its empty field keeps it; « Save » refuses a secret without a key.
	A document read from a file of the computer shows no encoding.
- The PHP implant ([#665](https://github.com/dascritch/machincast/issues/665), `machincast_push.implant`): a destination with the sending mode `transport = "implant"` drops the documents, under their file names, next to a single-file PHP script, which « Generate the PHP implant… » generates, `implant_machincast_XXXX.php`, `XXXX` being 4 random `\w` characters; all the documents of a publication go in a single sending.
	The generation creates an Ed25519 key pair (`cryptography` Python library) and an 8-character `\w` token: the private key and the token are secrets of the destination, `private_key` and `implant_token`; the public key and the name of the script, `public_key` and `implant`, its plain settings; the script embeds the public key and the token, and is written in the chosen directory, registered in the list of the files of MachinCast.
	Generating again changes the key and the token: the old script no longer accepts anything.
	The script carries its version, `implant.VERSION`, 2 ([#781](https://github.com/dascritch/machincast/issues/781)), which only changes with it, `implant.CHANGES` saying why, and whose model `push.feature` keeps the SHA-256 digest of: changing the script without changing the version makes this scenario fail; it gives it in the `X-MachinCast-Implant-Version` header of its answer to an authenticated successful sending, and to it alone; an implant that does not give it is version 1, `implant.FIRST_VERSION`.
	The destination keeps the version of the implant generated for it, `implant_version`, a plain setting; a destination saved without it, with an implant, is version 1.
	An implant older than `implant.VERSION` (`Destination.outdated`) is reported at the « interface.plugin_notice » point, « PHP implant to generate again: <destinations> » (`machincast_push.notice`), and in the tab, whose note gives its version, that of the plugin and what the versions since bring, and whose button becomes « Generate the PHP implant again… ».
	« Test the destination » gives the version that the placed implant gives, « PHP implant version 2 », or says to generate it again and replace it if it is older.
	The tab shows the name of the script, selectable, and « Copy the name of the script » puts it in the clipboard, to paste it at the end of the address; « Test the destination » of an implant that answers 404, at an address that does not end with this name, says to add it there.
	A sending is a POST to the address of the script, its token as its only argument, `?XXXXXXXX`, with the JSON body `{"files": {"onair.xml": "<base64>"}}`, with `X-MachinCast-Time`, the time of the sending in Unix seconds, and `X-MachinCast-Signature`, the Ed25519 signature, in base64, of « time, line break, body ».
	The script answers 405 to another method; 403 to another argument, another token, a wrong signature or more than 300 seconds from its clock; 413 to a body of more than 10 MiB; 400 to a body without a file, or to a file name that does not follow `\w{4,16}\.(xml|json|html|svg|csv|jpg|ics)`: it writes nothing as long as everything is not valid, then replaces each file at once, by a renaming, in its own directory, and answers 200.
- The other sending modes have their tickets: sftp ([#679](https://github.com/dascritch/machincast/issues/679)), Samba ([#680](https://github.com/dascritch/machincast/issues/680)), NFS ([#681](https://github.com/dascritch/machincast/issues/681)), AWS S3 ([#682](https://github.com/dascritch/machincast/issues/682)), e-mail ([#683](https://github.com/dascritch/machincast/issues/683)), BlueSky ([#684](https://github.com/dascritch/machincast/issues/684)), Mastodon ([#685](https://github.com/dascritch/machincast/issues/685)) and Signal ([#686](https://github.com/dascritch/machincast/issues/686)); the incidents by e-mail ([#687](https://github.com/dascritch/machincast/issues/687), [#688](https://github.com/dascritch/machincast/issues/688)).
- Its texts have their own translation (`machincast_push.texts`); its scenarios, in `plugins/push/tests/`, take up the fixtures of the core, and send to a local HTTP server.

### 14.15 The reruns

([#664](https://github.com/dascritch/machincast/issues/664), `plugins/rerun`, guide: [plugins/rerun/doc/rediffusion.md](../../plugins/rerun/doc/rediffusion.en.md))

- It hooks into `Machin_player`, `Machin_interface` and `Machin_webserver`, the binaries that read the grid, without a table nor a column: a rerun is an event, its `properties` column has, under the `rerun` key, `source`, the show or the special rerun, `offset`, from `0` (the same day) to `15` days after the replayed session, and `sounds`, whether it replays the same sounds of it, `true`, or the list, `false`.
- At the « grid.substitutions » point, its occurrence that begins on a day replays the session of its source that began `offset` days before (`Substitution.replaying`, [#691](https://github.com/dascritch/machincast/issues/691)): played by what played it, the show that an alternating slot played there ([§ 14.5](#145-the-alternating-shows)), under its name, with its settings; it does not play after a skipped session, or on a day that its source, spaced, does not play; with `sounds`, the same files, in the same order ([§ 4.3](#43-playlist-of-an-event), [#692](https://github.com/dascritch/machincast/issues/692)).
- At the « interface.event_card » point, its « Reruns » section of the card of an event (`machincast_rerun.section`): one row per rerun, the day, from « The same day » to « D+15 (Tuesday) », named after the day of the source when it only has one, the time, « Its same sounds » or « Its list, drawn again », and « After each session » or « Once, after the session of … », one of its next eight non-skipped sessions.
	At the saving of the source, in its transaction, each row creates or updates its event: « Matinale ® J+1 », always marked « ® » ([#701](https://github.com/dascritch/machincast/issues/701)), « Matinale ® J+1 2 » for a second one with the same offset, with the priority of the source, without a public name nor a list, on the day of the first session of the source, or of the chosen session, shifted, at its time, with the duration of a session of the source, on the days of the source shifted, or without a day; a removed row deletes its own.
	Only a show or a special, with a start, can be rerun; the saving is refused if a rerun overlaps, over the twelve coming weeks, an event of the same priority or higher, its source and the other reruns included (`machincast_rerun.checking`), « The rerun of 08/12/2026 at 21:00 overlaps “Journal”, of the same priority or higher. ».
- In the card of a rerun, the section fixes its settings (`replaces_settings`, [#693](https://github.com/dascritch/machincast/issues/693)) and says « Rerun of “Matinale”, D+1 (Tuesday): its same sounds. Its settings are those of the replayed session. », the name of the source a link that opens its card.
- At the « interface.events_list » point, the Events tab gives the recurrence of a rerun, « Rerun of “Matinale”, D+1 », and its empty list is not an anomaly there.
- Its texts have their own translation (`machincast_rerun.texts`); its scenarios, in `plugins/rerun/tests/`, take up the fixtures of the core, and load the `alternation` plugin for an alternating slot.

### 14.16 The calendar

([#662](https://github.com/dascritch/machincast/issues/662), `plugins/calendar`, guide: [plugins/calendar/doc/calendrier.md](../../plugins/calendar/doc/calendrier.en.md))

- It hooks into `Machin_interface` alone, without a table nor a column: at the « interface.plugin_window » point, its window (`machincast_calendar.window`) exports the schedule of the shows and of the specials, without background programming nor fallback, read in the grid with the role of the interface (`machincast_calendar.planning`), the deleted events included for their sessions from before their deletion.
- It asks for the layout, « By week » (one column per day, from the first day of the week to the last, [#762](https://github.com/dascritch/machincast/issues/762), each week on its page in PDF) « By day » (one table per day: start, end, show) or « Typical week » ([#817](https://github.com/dascritch/machincast/issues/817), see below); the names, « Public names » (the public name, otherwise the internal name) or « Internal names »; « Include the cancelled sessions », unchecked, each marked « (cancelled) »; « Mark the reruns », checked, « (rerun of 02/12/2026) »; « Colours of the shows », checked; the dates, « From » and « To »; and the format, PDF, HTML or CSV.
- The proposed dates are the four weeks that begin on the first day of the current week, Monday or Sunday ([#762](https://github.com/dascritch/machincast/issues/762)); the possible dates go from the oldest day that the database keeps, `database.retention` days counting today, to as many days after today.
- The schedule is the one the grid plays: an alternating slot ([§ 14.5](#145-the-alternating-shows)) has the names of the show that the rotation plays there, a rerun ([§ 14.15](#1415-the-reruns)) those of the rerun show and the start of the replayed session (`Event.replaying`); the colour of a session is the one a plugin gives at the « grid.event_colour » point ([§ 14.10](#1410-the-show-colours)), with the most readable black or white text on it.
- « By week », the HTML is the hour grid of the agenda of the intranet ([#715](https://github.com/dascritch/machincast/issues/715), `hour_grid.document`), the options included: the chosen names, a cancelled session hatched and marked « (cancelled) », the reruns marked, the colours, the metadata under the name, and, with « Hours and priority in the blocks, by week », unchecked by default and kept with the settings, the hours and the priority of each block ([#717](https://github.com/dascritch/machincast/issues/717)); its PDF is this page, printed by the web engine of Qt (`QWebEnginePage.printToPdf`, `machincast_calendar.printing`), one week per page, A4 landscape.
- « By day », the PDF is the HTML printed by Qt (`QTextDocument`, `QPdfWriter`), in A4, portrait; the CSV has one session per line, separated by semicolons: `Day;Start;End;Show;Priority;Rerun of;Cancelled;Colour`, without a layout to choose.
- A day of the calendar starts at the hour of `grid.day_start` ([#817](https://github.com/dascritch/machincast/issues/817), `week.day_start`): the sessions of the period are those that start from the beginning of the first day to that which follows the last (`planning.sessions`, `plan(…, day_start)`); the hour grid starts at this hour (`hour_grid.weeks`), « By day » groups the sessions by calendar day (`week.grid_day`), and the « Day » column of the CSV says this day, the hours staying those of the clock: at 4 a.m., a Monday session at 2 a.m. belongs to Sunday.
- « Typical week » ([#817](https://github.com/dascritch/machincast/issues/817)) is the view of the same name of the calendar of the interface ([#757](https://github.com/dascritch/machincast/issues/757)): the blocks of `interface.calendar.typical_blocks` over the seven days of a week without dates (`planning.typical_days`), shows and specials only (`planning.typical_sessions`), in a single hour grid (`hour_grid.typical_week`, days without dates: « Monday »), titled « Typical week ».
	A block alone on its slot takes the share of the width of the cell of its day that a plugin gives it, half for 0.5 ([#856](https://github.com/dascritch/machincast/issues/856), `EventNote.share` and `slots_share`, `Exported.share`): the core has no rule, that of « once every 4 weeks » belongs to the alternation plugin (`machincast_alternation.notes`).
- « Metadata to show » ([#649](https://github.com/dascritch/machincast/issues/649)): one box per field that a plugin gives at the « grid.event_metadata » point ([§ 14.17](#1417-the-metadata)), no box without a plugin; in HTML and in PDF, under the name, the value of each checked field, a clickable link (`http://`, `https://`), an e-mail address (`mailto:`), an image of the computer (an absolute path of an image, 32 pixels high) or a text; in CSV, one column per checked field, under its name.
- « Keep these settings for the next exports », checked by default, keeps at each successful export the layout, the names, the cancelled sessions, the reruns, the colours, the metadata shown, the format and the duration of the period, in days, in the `parameters` table ([§ 3.1](#parameters)), scope `calendar`, name `export`, without a secret (`machincast_calendar.settings`); the window takes them up at its opening, the period starting again from the first day of the current week, which the tooltip of the box gives.
	Unchecked, only this refusal is kept, `{"keep": false}`, and the window offers the default settings again.
	An absent or invalid setting takes its default value.
- « Export… » asks where to write the file, whose extension follows the format; it is registered in the list of the files of MachinCast, and a file of the same name that is not in it is not replaced.
- Its texts have their own translation (`machincast_calendar.texts`); its scenarios, in `plugins/calendar/tests/`, also load the `alternation` and `rerun` plugins.

### 14.17 The metadata

([#649](https://github.com/dascritch/machincast/issues/649), `plugins/metadata`, guide: [plugins/metadata/doc/metadonnees.md](../../plugins/metadata/doc/metadonnees.en.md))

- It hooks into `Machin_interface` and `Machin_player`, without a table nor a column of its own: each field is a parameter of the `parameters` table ([§ 3.1](#parameters)), scope `metadata_field`, named after its internal name, with `kind` (`url`, `text`, `image` or `email`), `inherit`, whether it takes the value of the radio when a show does not have its own, `value`, the value of the radio, and `position`, its rank; the directory of the documents is the `directory` parameter of the `metadata_settings` scope, `path` (`machincast_metadata.fields`).
	An internal name only has lowercase letters without accent, digits and `_`, and starts with a letter; a link starts with `http://` or `https://`; an e-mail address has an `@` and a domain.
- The values of a show or of a special are in its `properties` column, under the `metadata` key: `{"metadata": {"podcast": "https://…"}}`; without a value, the key is removed from it.
- At the « grid.event_metadata » point (`machincast.shared.metadata`, [#649](https://github.com/dascritch/machincast/issues/649)), it answers from memory (`machincast_metadata.catalogue`), read again at most every 30 seconds, or at once after a saving of the card or of the window: without an event, each field and the value of the radio; for a non-deleted show or special, the value of each field, otherwise that of the radio for a field that takes it; nothing for another event.
- At the « interface.event_card » point, the « Metadata » frame of the card of an event (`machincast_metadata.section`), a row of the form under « Fallback of a dropped stream », the section itself hidden, shown for a show or a special that has fields: one input field per field, the value of the radio as greyed placeholder text for a field that takes it; « Choose the image… » for an image.
	At the saving, an invalid link or address refuses the card; a chosen image is copied into the directory of the documents, under `<field>-<event><extension>` (`machincast_metadata.documents`), after `protection.check_writing` and `created_files.check`, and registered in the list of the files of MachinCast; the old copy, with another extension, is erased by `created_files.delete` if it is in it; without a directory, the image is refused.
	The original is never touched.
- At the « interface.plugin_window » point, its window (`machincast_metadata.settings`): the table of the fields, internal name, type, « Value of the station if missing » and value of the radio, « ➕ Add a field », « ➖ Remove the field », « Choose the image… » for the value of the radio of an image field, copied under `<field>-radio<extension>`, and « Directory of the documents »; « Save » refuses an invalid or duplicate internal name and an invalid value of the radio, then writes everything in one transaction: a removed field leaves the shows that had a value for it.
- The push ([§ 14.14](#1414-the-push-of-the-on-air-information)) writes them through `event(0).metadata.podcast` and `show.metadata.podcast`, the calendar ([§ 14.16](#1416-the-calendar)) exports them, field by field.
- Its texts have their own translation (`machincast_metadata.texts`); its scenarios, in `plugins/metadata/tests/`, take up the fixtures of the core.

### 14.18 The spectrum wave

([#807](https://github.com/dascritch/machincast/issues/807), `plugins/spectrum_wave`, guide: [plugins/spectrum_wave/doc/arc-en-ciel.en.md](../../plugins/spectrum_wave/doc/arc-en-ciel.en.md))

- The core point « interface.wave_tint » is requested, without data, at the building of each waveform of Machin interface (`machincast.interface.timeline.WaveShape`: the pre-listen, the card of a sound and the On air tab).
	The plugin answers a `machincast.interface.wave_tint.WaveTint`: its frequency bands, in hertz, from the lower bound included to the upper bound excluded, and the colour it gives to a column of the timeline from the level of each band and the colour of the text.
	The first valid answer wins; another is recorded, and left.
- With a tint, the waveform measures, besides its peaks and its mean level, the level of each band of each measure, by FFT: the `spectrum` element of GStreamer, at 48 kHz and 385 bands, that is 62.5 Hz per band, in the same pipeline as the level, which is still measured before the resampling.
	The level of a band is the root of the power of the bands of the spectrum whose central frequency falls in it, without that of the measurement threshold (`WaveShape.bands`).
	Without an answer at the point, the waveform measures no band, and the timeline draws it as before, in grey.
- The timeline colours each column with the colour of the plugin, from the mean of the levels of the measures that fall in it (`timeline.tinted_columns`), with the opacities of the two curves, peaks then mean level on top: the height and the brightness do not change.
	A column without a band measure takes the colour of the text; a plugin whose colour fails is recorded, and the waveform becomes grey again.
- The plugin hooks into `Machin_interface`, without a table, column or setting.
	It asks for three bands, from 0 to 100 Hz, from 100 Hz to 1 kHz and from 1 to 20 kHz, whose levels are the red, the green and the blue of a colour, relative to the strongest (`machincast_spectrum_wave.colours`).
	The hue is that of this colour; the saturation is what the weakest of the three leaves to the strongest; the column is the full colour of this hue, mixed with that of the text according to the saturation.
	A silent column, or one with three equal levels, keeps the colour of the text.
- Its scenarios, in `plugins/spectrum_wave/tests/`, take the fixtures of the core; those of the point, in `tests/features/wave_tint.feature`.

### 14.19 The virtual plugins

([#374](https://github.com/dascritch/machincast/issues/374), guide: [doc/en/developpement/plugins.md](developpement/plugins.md#a-virtual-plugin-a-function-of-the-core))

- A virtual plugin is a directory of `plugins/` whose manifest says `"virtual": true`: it has neither `src/` nor `register`, and its state is read by the core (`plugins.active().enabled(name)`).
	The function stays in the core; the structure of the database does not change, and the documentation of the function stays linked to the general documentation.
- It is disabled by default, and is enabled like the others: « Plugins » tab of the service settings, or `[plugins] enabled`.
	The function hides its interface elements as long as it is not enabled.

### 14.20 The virtual plugin « feed »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/feed`, guide: [plugins/feed/doc/feed.en.md](../../plugins/feed/doc/feed.en.md))

- The « feed » plugin is a virtual plugin ([§ 14.19](#1419-the-virtual-plugins)) that hooks into `Machin_interface`; it has no settings window, table or column.
- Without it, and without any feed in the database, Machin interface opens neither the « Feeds » tab nor the « Open the Feeds tab » entry of the « View » menu (`MainWindow.feeds_offered`); a « Feeds » tab remembered from one launch to the next is not reopened.
	The buttons to add feeds in the cards are already hidden without a feed in the database ([#737](https://github.com/dascritch/machincast/issues/737)).
- With it, or with a feed in the database, the function is offered as before: an installation that has feeds loses nothing, without ticking or writing anything in `machincast.toml`.
- Its scenarios, in `plugins/feed/tests/`, take the fixtures of the core; those of the cards and of the audio inputs, moved from the core, enable the plugin in their context (`Context.feed_plugin`).

### 14.21 The virtual plugin « api »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/api`, guide: [plugins/api/doc/api.en.md](../../plugins/api/doc/api.en.md))

- The « api » plugin is a virtual plugin ([§ 14.19](#1419-the-virtual-plugins)) that hooks into `Machin_interface`; it has no settings window, table or column.
- Without it, without an API account in the database and without `intranet.enabled` true in `machincast.toml`, Machin interface has neither the « Open the API tab » entry of the « View » menu (`MainWindow.api_offered`), nor the « Intranet » page of the service settings; an « API » tab remembered from one launch to the next is not reopened.
	The values of the hidden page stay those of the file.
- The API, Machin webserver and the web space do not change: they stay in the core.
- With it, with an account in the database or with the intranet already switched on, the function is offered as before: an installation that uses it loses nothing, without ticking or writing anything in `machincast.toml`.
- Its scenarios, in `plugins/api/tests/`, take the fixtures of the core; those of the accounts, moved from the core, enable the plugin in their context (`Context.api_plugin`).

### 14.22 The virtual plugin « web_space »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/web_space`, guide: [plugins/web_space/doc/web-space.en.md](../../plugins/web_space/doc/web-space.en.md))

- The « web_space » plugin is a virtual plugin ([§ 14.19](#1419-the-virtual-plugins)) that hooks into `Machin_webserver`; it requires the « api » plugin, which therefore hooks there too, and ticking it ticks « api » ([§ 14.1](#141-the-foundation)).
- Without it and without an already connected browser (a session of origin `intranet` in `api_sessions`), Machin webserver serves neither the home, nor the calendar, nor the documentation of the intranet.
	The login, its static files and the API stay served.
- With it, or with an already connected browser, the pages are served as before: an installation that uses it loses nothing, without ticking or writing anything in `machincast.toml`.
- If the database is unreadable, the pages are served and the error is logged.
- Its scenarios are in `plugins/web_space/tests/`.

### 14.23 The virtual plugin « simulation »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/simulation`, guide: [plugins/simulation/doc/simulation.en.md](../../plugins/simulation/doc/simulation.en.md))

- The « simulation » plugin is a virtual plugin ([§ 14.19](#1419-the-virtual-plugins)) that hooks into `Machin_interface`; it has no settings window, table or column.
- No data proves that the simulation is useful: it is disabled by default, and to be ticked; an installation that uses it ticks it.
- Without it, Machin interface has no « Open the Simulation tab » entry in the « View » menu (`MainWindow.simulation_offered`); a « Simulation » tab remembered from one launch to the next is not reopened.
- The simulation of Machin player (`--simulation`) does not change: it stays in the core.
- Its scenarios, in `plugins/simulation/tests/`, take the fixtures of the core; those of the tab, moved from the core, enable the plugin in their context (`Context.simulation_plugin`).

### 14.24 The virtual plugin « public_title »

([#374](https://github.com/dascritch/machincast/issues/374), `plugins/public_title`, guide: [plugins/public_title/doc/titrage-public.en.md](../../plugins/public_title/doc/titrage-public.en.md))

- The « public_title » plugin is a virtual plugin ([§ 14.19](#1419-the-virtual-plugins)) that hooks into `Machin_interface`; it has no settings window, table or column.
- No data proves that the public titling is useful: it is disabled by default, and to be ticked.
- Without it, the cards of sound, bank, sequence and event no longer have the choice of hiding the artist and the title, and those of bank, sequence and event, no longer have the public name (`public_title.conceal`).
	The values already typed are kept and written back as they are; the broadcast still applies them ([§ 4.8](#48-public-metadata-and-hiding)), as well as the default public text of the configuration.
- Its scenarios, in `plugins/public_title/tests/`, take the fixtures of the core; those of the cards, which touch it, enable the plugin in their context (`Context.public_title_plugin`).

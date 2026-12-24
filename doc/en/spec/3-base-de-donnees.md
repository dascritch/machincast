# 3. Database

Two databases with a strictly identical structure: the production database and the test database, used notably for TDD.
The schema is managed by **yoyo-migrations** migrations, applied to both databases.

## 3.1 Tables

### `sounds`

| Field | Description |
| --- | --- |
| `id` | Identifier. |
| `type` | `file` or `stream`. |
| `location` | Path of the file. Unique key for the files that are not deleted. Empty for a stream. |
| `deleted_at` | Deletion request from the interface; empty for a sound in service ([#267](https://github.com/dascritch/machincast/issues/267), [§ 8.9](8-interface-graphique/8.9-suppression.md)). Same column for `banks`, `sequences` and `events`, whose internal name is only unique among those that are not deleted. |
| `missing_at` | Disappearance of the file, noted by the indexing (`missing` state); empty when it has not disappeared ([#267](https://github.com/dascritch/machincast/issues/267)). |
| `stream_url` | Direct URL of a single-use stream (for example with a SESSIONID in the URL). |
| `feed_id` | Reference to a stream feed. |
| `fallback_event_id` | Stream only: event of `fallback` priority that plays instead of the stream when its flow falls. Empty = the event of lower priority (background programming). See [§ 4.7](4-ordonnancement.md#47-streams). |
| `artist`, `title` | Public metadata, prefilled from the tags at indexing. They are columns, since they serve the hiding, the search and the airplay. |
| `music_metadata` | JSON object of the non-critical metadata, prefilled from the tags ([#8](https://github.com/dascritch/machincast/issues/8)): `year`, `album`, `album_artist`, `genre`, `composer`, `label`, `track`. Extensible without migration: the other keys are never touched by the indexer. |
| `crossfade_start`, `crossfade_end` | Crossfade times at the start and at the end of the sound. Optional ([#145](https://github.com/dascritch/machincast/issues/145)): `NULL` is not set, and 0 seconds is a set crossfade. |
| `max_plays` | Maximum number of plays over the whole history. Empty = unlimited. |
| `detected_start`, `detected_end` | Silences at the start and at the end of the file, measured by the full audit at the `silences.threshold` threshold ([#146](https://github.com/dascritch/machincast/issues/146), [§ 6.1](6-binaire-indexation.md#61-check-of-the-existing-sounds-except-streams)); the detected end is counted from the end of the file. Positive or zero; `NULL` = no silence detected on this side. The file is never modified. |
| `silence_detection` | The sound is played without its detected silences, even placed directly in an event or a sequence, or provided by a bank that does not remove them ([§ 5.1](5-binaire-lecture.md#51-audio-playing)). False by default. |
| `state` | State of the sound ([#66](https://github.com/dascritch/machincast/issues/66), [#69](https://github.com/dascritch/machincast/issues/69)): `preview`, `active`, `disabled`, `expired`, `corrupt`, `unsupported` ([#121](https://github.com/dascritch/machincast/issues/121)) or `missing` (see below). Only an `active` sound can be played. |
| `mime_type` | MIME type of the file, read by libmagic at the last examination of the indexer ([#121](https://github.com/dascritch/machincast/issues/121)); NULL before, and for a stream. |
| `hide_metadata` | Hiding of the artist and of the title at the level of the sound. Empty = inherits from the lower level. |
| `properties` → `loudness` | The measurement of the level of the file by the full audit ([#642](https://github.com/dascritch/machincast/issues/642), [§ 6.1](6-binaire-indexation.md#61-check-of-the-existing-sounds-except-streams)): `integrated`, the EBU R128 integrated loudness in LUFS, and `peak`, the absolute peak in dBFS, to the tenth; `null` without a possible measurement. They are joined, for the peak threshold of the crossfades ([#823](https://github.com/dascritch/machincast/issues/823)), by `start_peaks`, the peak of each of the ten seconds that follow the start silence, in order, with `start_from`, the seconds of this silence, and `end_peaks`, that of the ten seconds that precede the end silence, from the last to the first, with `end_from`; fewer than ten for a shorter sound. No peak is searched further: no fade is so long on the radio. |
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
| `expired` | expired | playing binary | maximum of plays reached or end of the broadcasting period ([§ 4.5](4-ordonnancement.md#45-playable-sound)) | by the interface only |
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

### `feeds`

| Field | Description |
| --- | --- |
| `id`, `name`, `url` | A reusable stream URL, often working intermittently. An audio input feed ([#623](https://github.com/dascritch/machincast/issues/623)) has as address `input:` followed by the device of an input of `audio.inputs` (`audio.INPUT_ADDRESS`), without an extra column nor migration; only the Broadcast service settings give such an address, which the card of a feed refuses, and its buffer is not used. |
| `buffer_duration` | Buffer of its streams, from 2 to 10 seconds, 2 by default ([#351](https://github.com/dascritch/machincast/issues/351), `feeds_buffer_duration`): the stream waits for it to be full to play ([§ 4.7](4-ordonnancement.md#47-streams)). |
| `properties` → `authentication` | The authentication of its stream ([#804](https://github.com/dascritch/machincast/issues/804), `machincast.shared.feed_access`): `kind` (`basic`, an account and its password, HTTP Basic or Digest; `header`, an HTTP header with a token), `user` or `header`, and `secret`, the password or the value of the header, encrypted by pgcrypto (`pgp_sym_encrypt`, AES-256) with the `parameters.key` key of `machincast.toml`, then put in ASCII text (`armor`); the key is never in the database. Without it, no authentication. |
| `properties` → `fallback_urls` | The fallback addresses of its stream, in order ([#805](https://github.com/dascritch/machincast/issues/805), `machincast.shared.feed_access`): a list of texts, without the empty ones. |

### `banks`

| Field | Description |
| --- | --- |
| `id`, `internal_name` | Identification. |
| `public_name` | Shown instead of the masked artist and title, after those of the event and of the sequence ([§ 4.8](4-ordonnancement.md#48-public-metadata-and-hiding), [#99](https://github.com/dascritch/machincast/issues/99)). Empty = none. |
| `mode` | `sequential`, `sequential_ascending`, `random`, `filename_ascending` or `filename_descending` ([#454](https://github.com/dascritch/machincast/issues/454), migration `0003.bank-filename-modes`; [#535](https://github.com/dascritch/machincast/issues/535), migration `0004.bank-table-ascending`). |
| `hide_metadata` | Hiding at the level of the bank. Empty = inherits. |
| `no_repeat` | The bank cannot play twice in a row, even from one event to the next (see [§ 4.4](4-ordonnancement.md#44-choice-of-a-sound-in-a-bank), [#63](https://github.com/dascritch/machincast/issues/63)). False by default. |
| `crossfade_start_rule`, `crossfade_start`, `crossfade_end_rule`, `crossfade_end` | Crossfades of the sounds played through the bank, each side with its rule (`crossfade_rule` type): `sonore` keeps that of the sound (by default), `default` gives that of the bank to the sound that has none (0 seconds), `forced` gives it to every sound ([#143](https://github.com/dascritch/machincast/issues/143)). |
| `properties` → `automatically_created_for` | The canonical name, in English, of the bank that Machin prepare created (`Station identifier`, `Music heavy rotation`…), so that it no longer offers it, even renamed or created in another language ([#825](https://github.com/dascritch/machincast/issues/825), `machincast.prepare`). Absent from a bank made by hand. |
| `min_duration`, `max_duration` | Minimum and maximum durations, optional (`NULL`), of the sounds of the bank: strictly positive, the minimum at most equal to the maximum. A sound that goes out of them is reported by the interface, in the card of this bank and among the relations of the sound, never elsewhere ([#210](https://github.com/dascritch/machincast/issues/210)), and removed from the bank by the indexing ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](6-binaire-indexation.md#62-indexing-of-the-directories-of-banks)); the broadcasting does not take them into account ([#147](https://github.com/dascritch/machincast/issues/147)). They are compared with the full duration of the file, never with the one without its silences. |
| `silence_detection` | The sounds played through the bank are played without their detected silences ([#146](https://github.com/dascritch/machincast/issues/146), [§ 5.1](5-binaire-lecture.md#51-audio-playing)). False by default. |
| `modified_at` | Timestamp of the last modification. |

### `bank_directories`

| Field | Description |
| --- | --- |
| `bank_id`, `directory` | Indexed directories of a bank. A bank can have several (for example « Habillages Noël » = off-season, winter and Christmas directories), and the same directory can feed several banks. |
| `scanned_at` | End of the last full scan of the directory by the indexer ([#392](https://github.com/dascritch/machincast/issues/392), migration `0002.bank-directories-scanned-at`); empty if it has never been scanned. The status of the indexings counts the directories scanned since the last start of `Machin_indexer`. |

### `bank_sounds` (many-to-many)

| Field | Description |
| --- | --- |
| `bank_id`, `sound_id` | Link. A sound can belong to several banks. |
| `position` | Order in the bank, reorderable by drag and drop. A sound added by the indexer goes at the end of the list. |

A sound present in several banks is allowed.
It will later be reported as a non-blocking anomaly.

A sound located outside the directories of a bank can be added to it by hand.

### `events`

| Field | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. The internal name is unique ([#32](https://github.com/dascritch/machincast/issues/32)). |
| `priority` | `fallback` < `background_programming` < `show` < `special` < `breaking`; `breaking`, the breaking event ([#402](https://github.com/dascritch/machincast/issues/402)), signals a situation that is not scheduled, like a civil-protection alert: it comes before any other event, has a start, and a single occurrence (`events_breaking_once`: never recurrence days); it chooses its end of list like a special. It cannot be chosen in the card of an event. `fallback` is outside the grid ([#16](https://github.com/dascritch/machincast/issues/16)): a fallback event never goes on air through the grid, only instead of a fallen stream ([§ 4.7](4-ordonnancement.md#47-streams)). |
| `starts_at`, `ends_at` | Date and time of start and end of the first occurrence. See the rules below. |
| `recurrence_days` | Days of the week when the event repeats, named from `monday` to `sunday` (several days possible). Empty = no recurrence. All days checked = daily. |
| `hide_metadata` | Hiding at the level of the event. Empty = inherits. |
| `end_of_list` | What follows the end of its list, before the end of its occurrence ([#350](https://github.com/dascritch/machincast/issues/350)): `replay` (by default), play it again; `background_programming`, leave the air to the event below, the background programming; `fallback`, go to its end-of-list fallback. `lend_name` ([#399](https://github.com/dascritch/machincast/issues/399)), lend its name to the event below, most often the background programming: it plays its list under the name, the public name and the hiding of the show until its end, from its start if its list is empty. Other than `replay` only for a show, a special or a breaking event ([#402](https://github.com/dascritch/machincast/issues/402)) that has an end (`events_end_of_list`). |
| `properties` → `end_fallback_event` | The end-of-list fallback, for `fallback`; an event of `fallback` priority. Erased, the end of list leaves the air to the background programming. A `end_fallback_event_id` column until the `0012.properties` migration ([#607](https://github.com/dascritch/machincast/issues/607)). |
| `properties` → `stream_fallback_event` | The fallback of a stream of its list that falls; an event of `fallback` priority, which wins over that of the stream ([§ 4.7](4-ordonnancement.md#47-streams)). Empty: that of each stream. A `stream_fallback_event_id` column until the `0012.properties` migration. |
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

### `event_items`

| Field | Description |
| --- | --- |
| `event_id`, `position` | Ordered list, reorderable by drag and drop. |
| `bank_id`, `sound_id`, `sequence_id` | Exactly one of the three is filled in. |

The same element can appear several times in the list (for example a jingle between each track).

### `event_skips`

Skipped sessions of a recurring event ([#273](https://github.com/dascritch/machincast/issues/273)).

| Field | Description |
| --- | --- |
| `event_id` | The event; its skips go with it. |
| `day` | The day the skipped session starts: a recurring event only starts one per day, and the skip holds even if the time of the event changes. A session is only skipped once (primary key). |

### `sequences`

Series of sounds and banks reusable in the events ([#99](https://github.com/dascritch/machincast/issues/99)).

| Field | Description |
| --- | --- |
| `id`, `internal_name`, `public_name` | Identification. The public name is shown instead of the masked artist and title, after that of the event ([§ 4.8](4-ordonnancement.md#48-public-metadata-and-hiding)). |
| `hide_metadata` | Hiding at the level of the sequence. Empty = inherits. |
| `modified_at` | Timestamp of the last modification. |

### `sequence_items`

| Field | Description |
| --- | --- |
| `sequence_id`, `position` | Ordered list, reorderable by drag and drop, possibly empty: an empty sequence is saved, to be completed later, and the broadcasting skips it ([#138](https://github.com/dascritch/machincast/issues/138)). |
| `bank_id`, `sound_id` | Exactly one of the two is filled in. A sequence never contains another sequence, to rule out any cyclic call; nesting is a [future development](11-developpements-ulterieurs.md). |

As in an event, the same element can appear several times (for example two calls to the advertising bank).

### `airplay`

The broadcast history.
Its rows remain, even when the sound, the bank or the event is deleted; only the purge ([#268](https://github.com/dascritch/machincast/issues/268), [§ 7](7-wrapper.md)) erases the plays finished for longer than the expiry duration (`database.retention`).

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

### `log`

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

### `api_users`

The accounts of the intranet and of the API ([#537](https://github.com/dascritch/machincast/issues/537)), which the « API » tab of the interface manages ([§ 8.15](8-interface-graphique/8.15-onglet-api.md)).

| Field | Description |
| --- | --- |
| `id`, `created_at`, `modified_at` | |
| `name` | Unique; letters without accent, digits, dot, hyphen and underscore, to be typed in an address, `https://name@address` (`CHECK`). |
| `password_hash` | Salted scrypt hash of the password, `scrypt$n$r$p$salt$hash` (`machincast.shared.passwords`); never the password itself. |
| `role` | `consult` (the intranet and the API read only) or `actions` (likewise, and the actions of the plugins, [§ 13](13-intranet-et-api.md)), `api_role` type. |
| `disabled_at` | Filled in, the account is disabled: it can no longer log in. |
| `totp_secret` | The key of its authenticator application, in base32, 32 characters (`CHECK`), set by the « API » tab, read by the intranet; empty without an application ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`). |

### `api_browsers`

The known browsers of each account ([#601](https://github.com/dascritch/machincast/issues/601), migration `0011.api-second-factor`): a browser one of whose sessions has become valid no longer goes through the first login of the account again.

| Field | Description |
| --- | --- |
| `id`, `user_id` | The account; its browsers disappear with it. |
| `token_hash` | SHA-256 hash of the `machincast_browser` cookie, unique; never the cookie itself. |
| `user_agent` | The browser of the session that made it known. |
| `created_at`, `used_at` | Its first validated login, its last login. |

The intranet adds some and notes their last login; only the interface forgets some, from the « API » tab, and when the password of an account changes or it is disabled.

### `api_sessions`

The sessions of the intranet and of the API ([#539](https://github.com/dascritch/machincast/issues/539), [§ 13.2](13-intranet-et-api.md#132-login-validated-at-the-desk)).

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

### `parameters`

The parameters of the plugins ([#123](https://github.com/dascritch/machincast/issues/123), migration `0014.parameters`, `machincast.shared.parameters`): one row per scope, the plugin, and per name, what it sets, like the « rds » destination of the « push » plugin, scope `push_destination`.

| Field | Description |
| --- | --- |
| `scope`, `name` | The scope and the name, the key of the table, of letters, digits, `_` and `-` (`CHECK`). |
| `public` | The plain settings, a JSON object (`CHECK`). |
| `secret` | The secrets, a JSON object encrypted by pgcrypto (`pgp_sym_encrypt`, AES-256), whose key is `parameters.key` of `machincast.toml`, never in the database; empty without a secret. |
| `updated_at` | The last saving. |

The migration creates the `pgcrypto` extension, a trusted one: the owner of the database creates it without any particular privilege on the server; its rollback leaves it.
A saving replaces the plain settings, and only changes the secrets it gives, an empty secret being removed.
At their start, Machin player and Machin interface read again the parameters of `machincast.toml` more recent than their row in the database, like the installation ([§ 9](9-configuration.md), `machincast.parameters_file.reread`).
Without a key, the plain settings are read and written, and a secret to write is refused (`MissingSecretKey`); a key that does not decrypt the secrets in the database is refused (`WrongSecretKey`), without reading nor writing anything.

### Views

The joins that come back in three queries or more ([#780](https://github.com/dascritch/machincast/issues/780), migration `0019.views`): each one only reads, and keeps no data.

| View | What it gives | Fields |
| --- | --- | --- |
| `targets` | What an action can aim at: sequences, banks, events and feeds, deleted ones included. | `kind` (`sequence`, `bank`, `event` or `feed`), `id`, `name`, `deleted_at` (empty for a feed) |
| `located_sounds` | A sound with its address. | `id`, `type`, `state`, `artist`, `title`, `duration`, `audit_requested`, `deleted_at`, `location`; `stream`, the direct URL of a stream, or that of the feed it follows; `address`, its file, otherwise `stream` |
| `indexed_directories` | The directories of the banks that are not deleted. | `directory`, `scanned_at`, `bank_id`, `bank` |
| `unfolded_items` | The list of an event, its sequences unfolded; an empty sequence keeps its row, with neither bank nor sound. | `event_id`, `position`, `sequence_id`, `sequence_position`, `bank_id`, `sound_id` |
| `named_plays` | A play of `airplay` with the name of what had it played. | those of the play; `named_event_id`, the event that lends it its name, otherwise its own; `event`, `event_priority`, `sequence`, `bank`; `public_name`, the first public name among the event, the sequence and the bank; `event_hides`, `sequence_hides`, `bank_hides`, their masking |

### Modelling choices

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
- Deletions: a bank link, an event element or a sequence element disappears with the bank, the sound, the sequence or the event it references, and when the interface marks it deleted ([§ 8.9](8-interface-graphique/8.9-suppression.md)); `airplay` and `log` keep their rows, with the reference set to empty.
	A feed used by a sound cannot be deleted.
	The prior validation of the deletions is done by the interface ([§ 8.9](8-interface-graphique/8.9-suppression.md)).
- For a stream, the `location` column of `airplay` copies the broadcast URL.
- `modified_at` is updated by a trigger at each modification of `sounds`, `banks`, `events` and `sequences`.

## 3.2 Roles and privileges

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
It only deletes rows of `bank_sounds`, to remove from a bank the sounds outside its durations ([#195](https://github.com/dascritch/machincast/issues/195), [§ 6.2](6-binaire-indexation.md#62-indexing-of-the-directories-of-banks)).
The indexing notes its starts and its ends in the log without reading it: the `machincast_previous_start(program)` function, `SECURITY DEFINER`, executable by it alone among the roles, only returns to it the time, the pid and the end of the last noted start of a program ([#341](https://github.com/dascritch/machincast/issues/341), [§ 5.2](5-binaire-lecture.md#52-writes)).
When the interface deletes an element, the references in `airplay` and `log` are set to empty with the privileges of the owner of the tables; the interface does not need a write privilege on these two tables.

# Configuration and rights

[Administration guide](README.md) › Configuration and rights

- [Configuration](#configuration)
- [Sections and pages of the interface](#sections-and-pages-of-the-interface)
- [Waveform cache](#waveform-cache)
- [Sound files are never modified](#sound-files-are-never-modified)
- [Outputs of the broadcast](#outputs-of-the-broadcast)
- [Blank cards](#blank-cards)
- [Interface settings, per account](#interface-settings-per-account)
- [Files created by MachinCast](#files-created-by-machincast)
- [Plugins](#plugins)
- [Plugin parameters, and their secrets](#plugin-parameters-and-their-secrets)
- [Expiry duration](#expiry-duration)
- [First day of the week](#first-day-of-the-week)
- [Language of the services](#language-of-the-services)
- [Rights of each program in the database](#rights-of-each-program-in-the-database)
- [Intranet accounts](#intranet-accounts)

## Configuration

Each program reads its configuration from the `machincast.toml` file **of the MachinCast directory**, whatever the directory it is launched from ([#76](https://github.com/dascritch/machincast/issues/76)). `Machin --help` shows its full path. Another configuration, also placed in the MachinCast directory, is designated with `--config`.

The commented template is `machincast.exemple.toml`, and the [table of keys of the specification](../spec/9-configuration.md) gives the type and the role of each one. Any unknown key is refused, to detect typing errors: the program then stops with code 2 and a message that names the file and the key, for instance:

```text
2026-10-15T08:15:00+02:00 invalid configuration: /home/xavier/machincast/machincast.toml: unknown key audio.sortei
```

The relative paths of the file (CSV, HTML and .pls outputs) are understood from the directory of the configuration file.

## Sections and pages of the interface

The interface sets almost everything, in **File → Interface preferences…** and **File → Broadcast service settings…**; the rest is set in the file.

| Section | What it sets | Page of the interface |
| --- | --- | --- |
| `[database]` | The databases, their socket, the [expiry duration](#expiry-duration) | Preferences, « Database », for `retention` only |
| `[audio]` | The output, the on-air and pre-listen cards, the audio inputs | Broadcast service settings and preferences, « Audio » |
| `[outputs]` | The paths of the [outputs of the broadcast](#outputs-of-the-broadcast) | — |
| `[metadata]` | The name of the radio and the default hiding | — (the name, by [Machin prepare](commandes.md#first-steps-of-an-installation-machin-prepare)) |
| `[player]` | The [sockets](securite.md#the-sockets-of-machin-player) of Machin player | — |
| `[crossfades]` | The fades: durations, position, peak limit, granularity | Broadcast service settings, « Crossfades »; the granularity, in the preferences |
| `[silences]` | The threshold of the [silence detection](indexation.md#silence-detection) | Preferences, « Crossfades and silences » |
| `[dead_air]` | Dead air in a sound, on air | Broadcast service settings, « Audio » |
| `[interface]` | The On air tab, the icon, the document and the link of the team, the rows loaded; the [waveform cache](#waveform-cache), in the file only | Preferences, « Interface » |
| `[blank_cards]` | The [blank cards](#blank-cards) | Preferences, « Blank cards » |
| `[grid]` | The [first day of the week](#first-day-of-the-week) and the start of a day | Broadcast service settings, « Grid » |
| `[service]` | The [language of the services](#language-of-the-services) | Broadcast service settings, « Language » |
| `[schedule]` | The time of the [daily task](commandes.md#regular-tasks-machin-tasks) | Broadcast service settings, « Tasks » |
| `[backup]` | The directory of the [backups](commandes.md#database-export-and-reimport-machin-backup-db-machin-restore-db) | Broadcast service settings, « Backup » |
| `[intranet]` | The [intranet server](commandes.md#intranet-server-machin-webserver); the listening address, the certificate and the duration of a session, in the file only | Broadcast service settings, « Intranet » |
| `[plugins]` | The enabled [plugins](#plugins), and their settings | Broadcast service settings, « Plugins », and the **Plugins** menu |
| `[parameters]` | The key of the secrets, and the [parameters](#plugin-parameters-and-their-secrets) to import into the database | — |

## Waveform cache

The interface keeps on disk the waveforms already decoded ([#945](https://github.com/dascritch/machincast/issues/945)), to show the timeline of a sound at once: in `$XDG_CACHE_HOME/machincast/waveforms`, `~/.cache/machincast/waveforms` by default.
`interface.waveform_cache` sets its size, 200 MB by default; `0` removes it.
It always leaves 10% of free space on its disk: below that, it erases its least recently read entries, then no longer writes, and the files are decoded each time.
**Maintenance → Disk space…** says whether it still writes ([#947](https://github.com/dascritch/machincast/issues/947)).
It can be erased safely: it is rebuilt with use.

## Sound files are never modified

MachinCast only **reads** the sound files ([#96](https://github.com/dascritch/machincast/issues/96)). None of its programs deletes, renames, moves or replaces them, nor writes to them, whatever happens to their entry in the database:

- a sound moved to the `missing`, `disabled`, `expired` or `corrupt` state keeps its file as it is;
- a sound whose location, artist or title changes keeps its file as it is;
- a sound deleted from the database, from [its card](../utilisateur/listes.md#deleting-an-element), keeps its file: if it is still in the directory of a bank, the next indexing records it again, as a new sound in the `preview` state, then `active` once checked.

Deleting a sound file from the disk remains a human decision, taken outside MachinCast.

For the same reason, an output cannot be placed on a sound file. The configuration refuses a path of `outputs.csv`, `outputs.pls`, `outputs.html` or `player.state_socket` that ends with the extension of a sound file (`.mp3`, `.m4a`, `.aac`, `.ogg`, `.flac`, `.wav`, `.aiff`, `.aif`, in upper as in lower case), with exit code 2:

```text
2026-10-15T08:15:00+02:00 invalid configuration: /home/xavier/machincast/machincast.toml: key outputs.csv: “musique/airplay.mp3” bears the extension of a sound file, and MachinCast never writes to a sound file
```

If an output were nevertheless to fall on such a path, it is not written: it is reported in the log by the `inaccessible output` warning, which mentions a protected sound file, and the broadcast goes on. Likewise, the state socket is then not opened: the `state socket unavailable` warning is noted, and the broadcast goes on without it. The files of a simulation always end with `.csv`, `.pls` or `.html`: whatever their name, they never replace a sound file.

## Outputs of the broadcast

`Machin player` publishes what it broadcasts on several outputs ([#19](https://github.com/dascritch/machincast/issues/19)), at the paths of the `[outputs]` section of the configuration, understood from the directory of the configuration file (by default, the `sorties` folder of the MachinCast directory, created if needed):

| Output | For whom | Content |
| --- | --- | --- |
| Standard output | team | A line `on air: artist – title (event)` at each play, and a line at each start or end of an event or a sequence, as in the log: `event start: “Journal”, show, from 20:00 to 20:30` ([#153](https://github.com/dascritch/machincast/issues/153)). |
| Error output | team | The warnings and incidents of the log, and the errors of the program. |
| CSV (`outputs.csv`) | team | One file per day, named with its date: `airplay.csv` gives `airplay-2026-10-15.csv`. One line per finished play: start, end, duration, artist, title, location, event, sequence, bank, without incident (yes or no). Separator `;`, opens directly in LibreOffice or Excel. Never rewritten. |
| `.pls` playlist (`outputs.pls`) | team | The last 100 files played, streams included, from the oldest to the most recent: to listen again to what has played. |
| HTML page (`outputs.html`) | public | The sound on air and the 20 previous ones, with the time. Static page, to publish on the station's website; it reloads on its own every 30 seconds and never shows the location of a file. |

**Hiding the artist and the title.** On the public page only, the artist and the title of a play can be hidden. The choice is made at five levels: the event, then the sequence that played the sound ([#99](https://github.com/dascritch/machincast/issues/99)), then the bank that provided it, then the sound, then `metadata.hide` in the configuration. The first level set decides: an event that says « show » prevails over a sound that says « hide ». Hidden, the artist and the title give way to the first public name set, in the same order: that of the event, then of the sequence, then of the bank; if there is none, to `metadata.public_text`. The other outputs always say everything.

An output impossible to write (folder without write permission, full disk) is reported once in the log by the `inaccessible output` warning, with the path and the error. The broadcast goes on.

## Blank cards

The `[blank_cards]` section ([#667](https://github.com/dascritch/machincast/issues/667)) gives what a new card starts from; the interface also sets it, **File → Interface preferences…**, **Blank cards** page.
A new card of an event, a sequence, a bank or a stream takes its values; a card already saved, or a copy, keeps its own.
A new file found by `Machin indexer` takes those of a sound: `sound_silence_detection`, `sound_start_crossfade` and `sound_end_crossfade`.
A new bank has by default a minimum duration of the sounds of 2 seconds: a shorter sound is often a failed file.
An unknown value, or a negative duration, is refused (code 2); `machincast.exemple.toml` gives each key.

## Interface settings, per account

The interface keeps, for each account, the layout of the columns of each of its tables: their order, the hidden columns and the chosen widths ([#207](https://github.com/dascritch/machincast/issues/207), [Table columns](../utilisateur/listes.md#table-columns)). It is not a setting of the computer: it is not in `machincast.toml`, but in `~/.config/machincast/vues.ini` (or `$XDG_CONFIG_HOME/machincast/vues.ini`), one section per table, such as `[liste-sonores]` or `[fiche-banque-sonores]`. Deleting this file gives all the tables of the account their original layout back; « Reset the columns », in the interface, does it for a single one. A layout kept for other columns, by a previous version of MachinCast, is forgotten.

## Files created by MachinCast

MachinCast keeps the list of the files it has created ([#652](https://github.com/dascritch/machincast/issues/652)): `fichiers-machincast.txt`, next to the configuration file, one full path per line, in alphabetical order. They are **the only files it modifies, replaces or erases**, and those to **back up to resume the activity** on another computer, with a backup of the database:

- the configuration and the settings: `machincast.toml`, the view settings of each account (`vues.ini`), the units, rules and fragments that `./install.sh --service` installs in `/etc` and `/usr/share/polkit-1`, the shortcut of the interface and its icon, the settings of the sound cards kept awake;
- the data: the outputs of `Machin player` (the CSV of each day, the `.pls` playlist, the HTML page), the files of `Machin player --simulation`, the reports of the full audit, the exports of the interface (airplay, tables, simulation), the database backups of `Machin backup-db` and `Machin maintenance-db`, the « Your installation » document, and **the certificates and keys of the intranet**, those designated by `intranet.certificate` and `intranet.key` as well as those generated by `Machin webserver` (in `/var/lib/machincast-webserver` with the service, which the backup reads as administrator).

Not in it: the logs (`/var/log/machincast`), the runtime files (sockets, PID, crash reports, temporary files, files of the Simulation tab), the virtual environment and the repository.

**A file that exists outside the list is never touched**, even if it bears the name MachinCast expects: an output set on a document of the station, an export that would fall on an existing file. The writing is refused with the message:

```text
/home/xavier/machincast/sorties/airplay.html: not created by MachinCast, it is not in /home/xavier/machincast/fichiers-machincast.txt: MachinCast does not touch it
```

For an output of `Machin player`, it is the `inaccessible output` warning, and the broadcast goes on; for an export of the interface, the status bar says so; for `install.sh`, the installation stops, naming the file. View settings outside the list stay as they are: the tables are then set for the time of the session, and the journal says so once. For MachinCast to take such a file back, move it, or add its full path to the list.

At the update, `install.sh` adds to the list the files that a version from before the list had created, if they exist, and lists them: those designated by the configuration, those it installs. With the broadcast service, the list belongs to the MachinCast account and to the `machincast` group, in `0660`: the service writes its outputs into it. The intranet server, under its own account, can only read it: `./install.sh --service` writes into it in advance the certificate and the key it generates.

## Plugins

A plugin adds a function to MachinCast ([#348](https://github.com/dascritch/machincast/issues/348)): it is a directory of `plugins/`, in the MachinCast directory.
It is enabled in the `[plugins]` section, and its settings, if any, go in its own section ([#585](https://github.com/dascritch/machincast/issues/585)):

```toml
[plugins]
enabled = ["cartwall"]

[plugins.cartwall]
# The settings of the plugin, described by its README.md.
```

Without editing the file, the “Plugins” tab of the “Broadcast service settings…” (menu “File”) lists each plugin, with its name and its version; unfolded, its description and, if it cannot be enabled, why, for instance its table missing until its `install.sh` has been run; its box enables or disables it, in `[plugins] enabled`, without touching the settings of the plugins ([#587](https://github.com/dascritch/machincast/issues/587)).
The “Plugins” menu of the main window opens the window of each enabled plugin: its name, its version, its description and the settings it brings. A plugin reports there what asks for action in its window, after its name, with the warning icon: « Push… — PHP implant to generate again: site », for instance ([#781](https://github.com/dascritch/machincast/issues/781)).
A « virtual » plugin brings no code: it offers or hides a function of MachinCast, to simplify the interface ([#374](https://github.com/dascritch/machincast/issues/374)). It is disabled as long as you do not tick it.
The intranet and its API only open to the network with theirs, « API » and « Web space », even switched on ([#999](https://github.com/dascritch/machincast/issues/999)).
Ticking a plugin also ticks those it requires, and unticking one unticks those that require it ([#374](https://github.com/dascritch/machincast/issues/374)).
Enabling takes effect when each program starts: restart the broadcast, the indexing, the interface and the intranet server.
When the “Broadcast service settings…” are validated, the intranet, if switched on, restarts by itself when a plugin that concerns it is ticked or unticked ([#999](https://github.com/dascritch/machincast/issues/999)).
Each program only loads the plugins that concern it, and only if they can be enabled: a version of MachinCast that suits them, the plugins they require, their libraries, their programs and their tables.
A plugin set aside is so in the journal of the program (`Machin logs` for the broadcast), with its reasons, for instance `plugin “cartwall” not loaded: the program “ffmpeg” is missing`; the program starts anyway.
A misspelled plugin name, or one given twice, refuses the configuration (code 2).

The tables of a plugin are only created by its `install.sh`, after a backup of the database ([#586](https://github.com/dascritch/machincast/issues/586)), all prefixed with its name and `__` (`cartwall__buttons`): when the “Broadcast service settings…” are validated, each plugin they enable runs its `install.sh` ([#587](https://github.com/dascritch/machincast/issues/587)); the status bar tells the end, or the failure and its reason.
`./install.sh`, the one of MachinCast, also runs again the `install.sh` of each enabled plugin, after the database and its roles, for its updates; `./install.sh --simulation` passes it `--simulation`.
By hand, `plugins/cartwall/install.sh` creates its tables, after a backup of the database, `--simulation` says what it would do, `--remove` takes them away, always after a backup; disabling a plugin does not take its tables away.
As long as its tables are not created, each program sets it aside, and its journal says how to install it.
Each program checks it under its own role only, by reading the applied migrations ([#759](https://github.com/dascritch/machincast/issues/759)): under the broadcast service, Machin player thus loads a plugin that has tables, such as « color_the_shows » for the grid that « push » pushes.
A database from before MachinCast 0.9.4 receives this read right at `./install.sh` or `Machin maintenance-db`; until then, the journal of the service says `plugin “color_the_shows” not loaded: its tables cannot be checked: …`.
Neither touches the tables of MachinCast nor the sound files.
`Machin maintenance-db` does not touch the tables of the plugins.

## Plugin parameters, and their secrets

Some plugins, such as « push » and its destinations, keep their settings in the database, in the `parameters` table, their secrets (password, token, API key) encrypted ([#123](https://github.com/dascritch/machincast/issues/123)).
The key that encrypts them is `parameters.key`, 32 characters at least, in `machincast.toml`, never in the database: `./install.sh` writes one, at random, when it is missing; without it, the interface refuses to save a secret, saying so.
A key too short refuses the configuration (code 2).

To deploy a computer without typing the secrets by hand, with Ansible for instance, `machincast.toml` can give the parameters, each in its `[parameters.<scope>.<name>]` section, its secrets in its `secret` subsection:

```toml
[parameters]
key = "…"

[parameters.push_destination.rds]
url = "https://rds.example/push/{filename}"
authentication = "bearer"

[parameters.push_destination.rds.secret]
token = "…"
```

The « Parameters » step of `./install.sh` (`.venv/bin/python -m machincast.installation parameters --config machincast.toml`) writes them into the production database, then removes each secret from the file, replaced by a comment, `# token : stored encrypted in the database on 2026-12-01, removed from this file`; the other lines and the comments stay.
At each installation, and at each start of Machin player and Machin interface, a parameter of the file is read again if it is missing from the database, or if the file has been modified after its last modification in the database: its plain settings replace those of the database, its secrets are added to it, and the secrets already imported stay in the database.
A channel set in the interface after the last modification of the file therefore keeps its settings.
The broadcast service, under its own account, cannot always rewrite the file: it then imports the secrets without removing them, and its journal says to run `./install.sh`, which removes them.
Without a key, at the start, only the plain settings are read again, and the journal says so.
A failure, unreachable database or key that does not decrypt the secrets already in the database, stops the installation (code 1), without touching the file.
See also [Security, secrets of the plugins](securite.md#secrets-of-the-plugins).

## Expiry duration

`database.retention` ([#268](https://github.com/dascritch/machincast/issues/268)) is the duration, in whole days, 1 at least, after which [`Machin purge`](commandes.md#database-purge-machin-purge) erases from the database the airplay plays, the rows of the log, and the elements deleted or whose file has disappeared. 60 days by default; a decimal number, a text or 0 are refused (code 2). The interface also sets it, **File → Interface preferences…**, **Database** page, which writes it to the `[database]` section, and the card of a deleted element gives the day it will be erased.

```toml
[database]
retention = 90
```

## First day of the week

`grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762)) says when the week begins, for all the programs: the calendars of the interface, the order of the days in the card of an event and in the lists, the agenda of the intranet, and the documents that the plugins publish, like the grid of the push plugin or the schedule of the calendar plugin.
`"system"`, by default, takes that of the locale of the computer (`LC_TIME`), and Monday for the `C` or `POSIX` locale, that of a service launched without a locale; `"monday"` or `"sunday"` impose it. Another value is refused (code 2).
The interface sets it too, **File → Broadcast service settings…**, **Grid** page, which writes it in the `[grid]` section: the interface takes it at once, Machin player and Machin webserver at their next start.
The even and odd weeks of the plugin of the alternating shows remain those of the ISO 8601 standard, which begin on Monday, whatever this setting: it moves no play.

```toml
[grid]
first_day = "sunday"
```

`grid.day_start` ([#787](https://github.com/dascritch/machincast/issues/787)) says at which hour a day of the displayed calendar starts, in the interface and on the `/calendar` page of the intranet: `0` (midnight, by default), `2`, `4` or `6`; another value is refused (code 2).
A day then runs from this hour to the same hour the next day: a night of programming reads in one piece, with the evening before it.
It is a display setting only: a show set on Monday at 2 h, when a day starts at 4 h, does start on Monday at 2 h, and is drawn in Sunday's column. The grid, the broadcast, the API and the documents of the plugins do not depend on it.
The interface sets it too, **Grid** page of the broadcast service settings, under the first day of the week: it takes it at once, Machin webserver at its next start.

```toml
[grid]
day_start = 4
```

## Language of the services

`service.language` ([#855](https://github.com/dascritch/machincast/issues/855)) says in which language `Machin player` and `Machin webserver` speak: their logs, their messages and the name their streams carry in PipeWire.
A service runs under an account whose session is not always in the language of the radio; this key avoids changing it.
`"system"`, the default, keeps the language of the session that starts the service; `"en"` or `"fr"` impose it, without touching the language of the computer or that of the interface.
Any other value is refused (code 2).
The service takes it at its next start: it restarts once by itself in this language.
The interface also sets it, **File → Broadcast service settings…**, **Language** page, which writes it in the `[service]` section and restarts the broadcast.

```toml
[service]
language = "en"
```

## Rights of each program in the database

Each program acts in the database with its own rights: the account that launches it has access to nothing by itself, and the program assumes its PostgreSQL role from the connection. A program therefore cannot do more than what follows, even launched by an account that has the four roles.

| Program | PostgreSQL role | What it can do |
| --- | --- | --- |
| `Machin player` | `machincast_player` | Read the programming, sequences included, the applied migrations, and the parameters of the plugins, and read again there, at its start, those of `machincast.toml`; move a sound to `expired`; add rows to the airplay and the log, without ever modifying or deleting them. |
| `Machin indexer` | `machincast_indexer` | Read the banks and their directories; add and update sounds, place them in the banks, and remove from them those outside their durations; note the end of the browsing of each directory. It deletes no sound, and only adds its starts and ends to the log ([Starts and ends in the log](commandes.md#starts-and-ends-in-the-log)). |
| `Machin interface` | `machincast_interface` | Modify everything in the sounds, the banks, the sequences and the events; read the airplay and the log, without modifying them; manage the intranet accounts ([#537](https://github.com/dascritch/machincast/issues/537)), their authenticator app, and forget their known browsers ([#601](https://github.com/dascritch/machincast/issues/601)); set the parameters of the plugins ([#123](https://github.com/dascritch/machincast/issues/123)). |
| Intranet server | `machincast_webserver` | Read the intranet accounts, without modifying them ([#537](https://github.com/dascritch/machincast/issues/537)); open, validate and close their sessions ([#539](https://github.com/dascritch/machincast/issues/539)); remember their known browsers, without forgetting them ([#601](https://github.com/dascritch/machincast/issues/601)); read the programming, the airplay and the log for the API, without writing anything to them ([#540](https://github.com/dascritch/machincast/issues/540)). |

`Machin maintenance-db`, `Machin backup-db`, `Machin restore-db` and `Machin purge` assume no role: they act as owner of the database, which the MachinCast account is. Only the purge erases rows of the airplay and the log.

The details, table by table, are in the [specification, § 3.2](../spec/3-base-de-donnees.md#32-roles-and-privileges). Adding another account is described in [INSTALL.md](../../../INSTALL.md#adding-another-account).

## Intranet accounts

The intranet and its API ([#524](https://github.com/dascritch/machincast/issues/524)) only let in the accounts created in the **API** tab of the interface, opened by **View → Open the API tab** ([#537](https://github.com/dascritch/machincast/issues/537)).
The [help of the tab](../utilisateur/aide/api.md) describes each of its elements.

- **➕ New user…** asks for a name, a password, its confirmation and a role.
	The name is typed in the address of the intranet, `https://name@address`: letters without accents, digits, dot, hyphen and underscore.
	The password has at least 12 characters.
- **Role**: `consult` gives the intranet and the API read-only; `API actions` gives the same, and the actions of the plugins, such as the buttons of the [cartwall](../../../plugins/cartwall/doc/cartouchier.en.md).
- **Change the password…**, **Disable** (then **Enable**) and **❌ Delete…** act on the chosen account.
	A disabled or deleted account no longer connects.
- There is no password recovery: a forgotten password is changed here.
- MachinCast never keeps a password, only its salted scrypt hash: even the database does not allow finding it.
- The accounts are only used once the intranet server is switched on ([#538](https://github.com/dascritch/machincast/issues/538)) and the « API » plugin enabled ([#999](https://github.com/dascritch/machincast/issues/999)): see [Intranet server](commandes.md#intranet-server-machin-webserver).

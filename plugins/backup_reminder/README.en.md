# Backup reminder (backup_reminder)

A banner that reminds you to redo the exports of the database and of the parameters, and to copy the sounds off the computer, for a disaster recovery plan ([#828](https://github.com/dascritch/machincast/issues/828)).
The plugin copies nothing itself.

- User guide: [doc/rappel-pra.md](doc/rappel-pra.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It has no table nor column of its own: its delays are a parameter of the `parameters` table of the core, scope `backup_reminder`.
Then restart the interface, which loads it at startup.

## Deploying with Ansible

The delays can come from `machincast.toml`, imported into the database by `./install.sh`, or at the start of Machin interface:

```toml
[plugins]
enabled = ["backup_reminder"]

[parameters.backup_reminder.reminder]
first = 60   # remind 60 days after an export, from 30 to 90
later = 30   # « Remind me later » waits 30 days, from 30 to 90
```

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface`. |
| `src/machincast_backup_reminder/reminder.py` | The last export of each kind, from the names in `fichiers-machincast.txt`, and those to redo; neither Qt nor database. |
| `src/machincast_backup_reminder/watch.py` | The banner and its button, through the point « interface.banners ». |
| `src/machincast_backup_reminder/settings.py` | The window of the plugin, « Plugins » menu: the last exports, and both delays. |
| `src/machincast_backup_reminder/reminder_repository.py` | The port through which the plugin reads and keeps its delays. |
| `src/machincast_backup_reminder/reminder_postgres.py` | Its parameter in the `parameters` table. |
| `src/machincast_backup_reminder/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core: its rules in memory (`reminder_rules.feature`), the plugin in Machin interface (`backup_reminder.feature`), and the contract suite of its port (`contrat/`). |

## Its data

```json
{"scope": "backup_reminder", "name": "reminder", "public": {"first": 60, "later": 30, "silent_until": "2027-01-30T12:00:00+01:00"}}
```

`silent_until` is the instant until which « Remind me later » silences the banner.

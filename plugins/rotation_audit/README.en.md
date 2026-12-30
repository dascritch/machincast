# Rotation audit (rotation_audit)

The estimated time between two plays of a same title of each bank of the list of an event, the background programming by default, and the number of plays of a title per week, compared to the targeted rotation: « heavy rotation », a title every 4 hours, give or take one hour; « medium rotation », every 8 hours, give or take two hours ([#433](https://github.com/dascritch/machincast/issues/433)).
The plugin is only an indicator: it forces nothing.

- User guide: [doc/rotations.md](doc/rotations.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and set the targeted rotations in its window, « Plugins » menu, « Rotation audit ».
It has no table nor column of its own: the targeted rotations and the estimated event are parameters of the `parameters` table of the core, scopes `rotation_audit` and `rotation_audit_settings`.
Then restart the interface, which loads it at startup.

## Deploying with Ansible

The targeted rotations can come from `machincast.toml`, imported into the database by `./install.sh`, or at the start of Machin interface, under the number of the bank in the database:

```toml
[plugins]
enabled = ["rotation_audit"]

[parameters.rotation_audit.bank-12]
interval = 4.0   # a title every 4 hours
margin = 1.0     # give or take one hour

[parameters.rotation_audit_settings.event]
event = 3        # the estimated event; without it, the first background programming
```

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface`. |
| `src/machincast_rotation_audit/estimate.py` | The estimation: the cycle of the list, the interval of a title, its plays per week, the state against the targeted rotation. |
| `src/machincast_rotation_audit/targets.py` | The targeted rotations, the estimated event, and the estimation of an event in the database. |
| `src/machincast_rotation_audit/settings.py` | The window of the plugin, « Plugins » menu: the estimated event, its rotations, the targeted rotations. |
| `src/machincast_rotation_audit/section.py` | The warning of the card of a bank, through the « interface.bank_card » point. |
| `src/machincast_rotation_audit/queries.py` | Its queries, read-only. |
| `src/machincast_rotation_audit/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

## Its data

```json
{"scope": "rotation_audit", "name": "bank-12", "public": {"interval": 4.0, "margin": 1.0}}
```

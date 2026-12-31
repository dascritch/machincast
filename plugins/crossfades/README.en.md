# Mix adjustments (crossfades)

See, hear and adjust how one sound follows another on air: the « Transitions » tab ([#1006](https://github.com/dascritch/machincast/issues/1006)).

It is a virtual plugin: it has no code, the function stays in the core and the plugin only offers or hides it ([Writing a plugin](../../doc/en/developpement/plugins.md)).

- User guide: [doc/enchainements.md](doc/enchainements.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… », then restart the interface.
It is disabled by default.
Its window, in the « Plugins » menu, has no setting: a button there opens the tab, and closes it.
It has no table or column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["crossfades"]
```

## What it hides

Disabled, the interface has no « Open the Transitions tab » entry in the « View » menu, and does not reopen a « Transitions » tab kept from one launch to the next.
The broadcast does not change: the fades of the sounds, of their banks and of the service settings apply with or without it.

## Its tests

The scenarios of the plugin are in `tests/`; they reuse MachinCast fixtures, on the same test database.
Those of the tab, `tests/features/transitions.feature`, need neither database nor sound.

# Public titling (public_title)

Change the artist and title shown to the public according to the situation: the hiding choice and the public name ([#374](https://github.com/dascritch/machincast/issues/374)).

It is a virtual plugin: it has no code, the function stays in the core and the plugin only offers or hides it ([Writing a plugin](../../doc/en/developpement/plugins.md)).

- User guide: [doc/titrage-public.md](doc/titrage-public.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… », then restart the interface.
It is disabled by default: no data shows that public titling is used, so it has to be ticked.
It has no settings window, table or column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["public_title"]
```

## What it hides

Disabled, the sound, bank, sequence and event cards no longer have the « Artist and title » choice (the hiding), and the bank, sequence and event cards no longer have the « Public name ».
Values already entered are kept, and the broadcast keeps applying them; the default public text of the configuration does not change.

## Its tests

The scenarios are in `tests/`; they reuse MachinCast fixtures, on the same test database.

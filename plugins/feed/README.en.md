# Feeds (feed)

Use one or several external feeds (streams, sound card inputs) as a sound source: the « Feeds » tab and their card ([#374](https://github.com/dascritch/machincast/issues/374)).

It is a virtual plugin: it has no code, the function stays in the core and the plugin only offers or hides it ([Writing a plugin](../../doc/en/developpement/plugins.md)).

- User guide: [doc/feed.md](doc/feed.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… », then restart the interface.
It is disabled by default, unless a feed already exists in the database: the « Feeds » tab is then offered without ticking anything.
It has no settings window, no table, no column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["feed"]
```

## What it hides

Disabled, with no feed in the database, the interface has neither the « Feeds » tab nor the « Open the Feeds tab » entry of the « View » menu; the buttons adding a feed in the cards hide by themselves without a feed.

## Its tests

The scenarios are in `tests/`; they reuse the fixtures of MachinCast, on the same test database.

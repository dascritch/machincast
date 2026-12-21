# Web space (web_space)

Open a private web space: the intranet pages, home, calendar and documentation ([#374](https://github.com/dascritch/machincast/issues/374)).

It is a virtual plugin: it has no code, the function stays in the core and the plugin only offers or hides it ([Writing a plugin](../../doc/en/developpement/plugins.md)).
It requires the « api » plugin: ticking it also ticks « API ».

- User guide: [doc/web-space.md](doc/web-space.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… », then restart Machin webserver.
It is disabled by default, unless a browser has already logged in to the intranet: the pages are then served without ticking anything.
It has no settings window, table or column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["api", "web_space"]
```

## What it hides

Disabled, with no browser login in the database, Machin webserver no longer serves the home, the calendar nor the documentation; the login, its static files and the API stay served.

## Its tests

The scenarios are in `tests/`; they reuse MachinCast fixtures, on the same test database.

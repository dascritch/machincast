# Web space (web_space)

Open a private web space: the intranet pages, home, calendar and documentation ([#374](https://github.com/dascritch/machincast/issues/374)).

It is a virtual plugin: it has no code, the function stays in the core, and the plugin opens or closes it ([Writing a plugin](../../doc/en/developpement/plugins.md)).
It requires the « api » plugin: ticking it also ticks « API ».

- User guide: [doc/web-space.md](doc/web-space.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… »: the intranet, if switched on, restarts by itself.
It is disabled by default.
It has no settings window, table or column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["api", "web_space"]
```

## What it opens

Disabled, Machin webserver serves neither the home, the calendar and the documentation, nor the pages of the plugins; the login, its static files and the API stay served.
Nothing else opens these pages, neither a past connection nor a database that does not answer ([#999](https://github.com/dascritch/machincast/issues/999)).

## Its tests

The scenarios are in `tests/`; they reuse MachinCast fixtures, on the same test database.

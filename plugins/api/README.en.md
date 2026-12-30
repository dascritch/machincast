# API (api)

Open an API and a private web space: the « API » tab of the accounts and the « Intranet » page of the service settings ([#374](https://github.com/dascritch/machincast/issues/374)).

It is a virtual plugin: it has no code, the function stays in the core, and the plugin opens or closes it ([Writing a plugin](../../doc/en/developpement/plugins.md)).

- User guide: [doc/api.md](doc/api.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… », then restart the interface; the intranet, if switched on, restarts by itself.
It is disabled by default.
It has no settings window, no table, no column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["api"]
```

## What it opens

Disabled, Machin webserver does not start, even with the intranet switched on: no login, no API, no page ([#999](https://github.com/dascritch/machincast/issues/999)).
Enabled alone, it opens the login and the API; the pages also need the [« Web space »](../web_space/README.en.md) plugin.

## What it hides

Disabled, with no account and no intranet turned on, the interface has neither the « Open the API tab » entry of the « View » menu, nor the « Intranet » page of the service settings; the values of that page stay those of `machincast.toml`.
An account in the database, or `intranet.enabled` true in `machincast.toml`, keep them in the interface, to manage these accounts or switch the intranet off.

## Its tests

The scenarios are in `tests/`; they reuse the fixtures of MachinCast, on the same test database.

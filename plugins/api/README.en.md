# API (api)

Open an API and a private web space: the « API » tab of the accounts and the « Intranet » page of the service settings ([#374](https://github.com/dascritch/machincast/issues/374)).

It is a virtual plugin: it has no code, the function stays in the core and the plugin only offers or hides it ([Writing a plugin](../../doc/en/developpement/plugins.md)).

- User guide: [doc/api.md](doc/api.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… », then restart the interface.
It is disabled by default, unless an API account already exists in the database, or `intranet.enabled` is already true in `machincast.toml`: the function is then offered without ticking anything.
It has no settings window, no table, no column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["api"]
```

## What it hides

Disabled, with no account and no intranet turned on, the interface has neither the « Open the API tab » entry of the « View » menu, nor the « Intranet » page of the service settings; the values of that page stay those of `machincast.toml`.
The API and Machin webserver stay in the core and do not change.

## Its tests

The scenarios are in `tests/`; they reuse the fixtures of MachinCast, on the same test database.

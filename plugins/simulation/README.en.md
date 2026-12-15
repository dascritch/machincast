# Simulations (simulation)

Simulate the antenna and the programming over a period: the « Simulation » tab ([#374](https://github.com/dascritch/machincast/issues/374)).

It is a virtual plugin: it has no code, the function stays in the core and the plugin only offers or hides it ([Writing a plugin](../../doc/en/developpement/plugins.md)).

- User guide: [doc/simulation.md](doc/simulation.en.md).

## Enabling

Tick it in the « Plugins » tab of the « Broadcast service settings… », then restart the interface.
It is disabled by default: no data shows that the simulation is used, so it has to be ticked.
It has no settings window, table or column: the database does not change.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["simulation"]
```

## What it hides

Disabled, the interface no longer has the « Open the Simulation tab » entry of the « View » menu, and does not reopen a « Simulation » tab kept from one launch to the next.
The command-line simulation (`Machin player --simulation`) does not change.

## Its tests

The scenarios are in `tests/`; they reuse MachinCast fixtures, on the same test database.

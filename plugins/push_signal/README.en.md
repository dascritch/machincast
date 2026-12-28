# Signal for Push (push_signal)

One more sending mode for the [push](../push/README.en.md) plugin: the documents of a publication make a Signal message, through the [signal-cli-rest-api](https://github.com/bbernhard/signal-cli-rest-api) gateway ([#686](https://github.com/dascritch/machincast/issues/686)).

- User guide: [doc/signal.en.md](doc/signal.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
The gateway is installed separately: the [guide](doc/signal.en.md#installing-the-gateway) says how.
It has no window, no table and no column: its fields are in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.team]
label = "Team"
transport = "signal"
url = "http://127.0.0.1:8080"     # the gateway

[parameters.push_destination.team.signal]
number = "+33639980000"
recipients = "+33639980011, group.QUJD…"
contact = "Claire Martin, claire@radio.example"   # the person who unsubscribes a recipient; required
```

## Its tests

The scenarios are in `tests/`, without a database or a network: the gateway is in memory there. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

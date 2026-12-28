# Bluesky for Push (push_bluesky)

One more sending mode for the [push](../push/README.en.md) plugin: the documents of a publication make a public message on Bluesky ([#684](https://github.com/dascritch/machincast/issues/684)).

- User guide: [doc/bluesky.en.md](doc/bluesky.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
It has no window, no table and no column: its fields are in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.bluesky]
label = "Bluesky"
transport = "bluesky"
url = ""                          # empty: https://bsky.social; otherwise, the server of the account

[parameters.push_destination.bluesky.bluesky]
handle = "radio.bsky.social"
gap = 30                          # minutes between two messages, at least

[parameters.push_destination.bluesky.secret.bluesky]
password = "xxxx-xxxx-xxxx-xxxx"  # an app password
```

## Its tests

The scenarios are in `tests/`, without a database or a network: Bluesky is in memory there. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

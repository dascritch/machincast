# Mastodon for Push (push_mastodon)

One more sending mode for the [push](../push/README.en.md) plugin: the documents of a publication make a message on Mastodon ([#685](https://github.com/dascritch/machincast/issues/685)).

- User guide: [doc/mastodon.en.md](doc/mastodon.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
It has no window, no table and no column: its fields are in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.mastodon]
label = "Mastodon"
transport = "mastodon"
url = "https://mastodon.example"  # the server of the account

[parameters.push_destination.mastodon.mastodon]
visibility = "public"             # public, unlisted (quiet), private (followers)
gap = 30                          # minutes between two messages, at least

[parameters.push_destination.mastodon.secret.mastodon]
token = "…"
```

## Its tests

The scenarios are in `tests/`, without a database or a network: Mastodon is in memory there. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

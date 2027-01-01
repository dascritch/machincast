# Slack for Push (push_slack)

One more sending mode for the [push](../push/README.en.md) plugin: the documents of a publication make a message in a Slack channel, through an incoming webhook ([#395](https://github.com/dascritch/machincast/issues/395)).

- User guide: [doc/slack.en.md](doc/slack.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
It has no window, no table and no column: its field is in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.technical]
label = "Technical channel"
transport = "slack"

[parameters.push_destination.technical.secret.slack]
webhook = "https://hooks.slack.com/services/…"     # a secret: whoever has it writes in the channel
```

## Its tests

The scenarios are in `tests/`, without a database or a network: the channel is in memory there.
They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

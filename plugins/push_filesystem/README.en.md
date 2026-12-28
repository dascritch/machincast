# Directory for Push (push_filesystem)

One more sending mode for the [push](../push/README.en.md) plugin: the documents are published in a directory of the computer, or of a network share that the administrator mounted there, NFS for instance ([#681](https://github.com/dascritch/machincast/issues/681)).

- User guide: [doc/repertoire.en.md](doc/repertoire.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
It has no window, no table and no column: its fields are in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.site]
label = "Website"
transport = "local"

[parameters.push_destination.site.local]
directory = "/mnt/share/antenna"     # empty: a trial, in /tmp
network = true                       # write nothing if the share is not mounted
```

## Its tests

The scenarios are in `tests/`, without a database; the sending mode plays on in-memory directories, and the writing on a temporary directory. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

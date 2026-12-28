# Windows share for Push (push_samba)

One more sending mode for the [push](../push/README.en.md) plugin: the documents are placed on a Windows or Samba share, without mounting it ([#680](https://github.com/dascritch/machincast/issues/680)).

- User guide: [doc/samba.en.md](doc/samba.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
It requires the `smbprotocol` Python library, a dependency of MachinCast: after an update, run `./install.sh` again.
It has no window, no table and no column: its fields are in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.nas]
label = "Newsroom NAS"
transport = "samba"
url = "smb://nas.radio/share/antenna"

[parameters.push_destination.nas.samba]
username = "radio"
domain = ""                       # empty without a Windows domain

[parameters.push_destination.nas.secret.samba]
password = "…"
```

## Its tests

The scenarios are in `tests/`, without a database; the sending mode plays on an in-memory share. The SMB client is tried on a real Samba server, `apt install samba`, started by root on `127.0.0.1`; without it, these scenarios are skipped. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

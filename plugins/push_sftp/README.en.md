# SFTP for Push (push_sftp)

One more sending mode for the [push](../push/README.en.md) plugin: the documents are placed on a server, over SFTP ([#679](https://github.com/dascritch/machincast/issues/679)).

- User guide: [doc/sftp.en.md](doc/sftp.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
It requires the `asyncssh` Python library, a dependency of MachinCast: after an update, run `./install.sh` again.
It has no window, no table and no column: its fields are in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.rds]
label = "RDS"
transport = "sftp"
url = "sftp://sftp.partner.example:22/antenna"      # /~/antenna: in the directory of the account

[parameters.push_destination.rds.sftp]
username = "radio"
fingerprint = "SHA256:…"          # ssh-keyscan sftp.partner.example | ssh-keygen -lf -

[parameters.push_destination.rds.secret.sftp]
password = "…"                    # or private_key, an OpenSSH key without a passphrase
```

## Its tests

The scenarios are in `tests/`, without a database; the sending mode plays on an in-memory server, and the SFTP client on a server started in the process, on `127.0.0.1`. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

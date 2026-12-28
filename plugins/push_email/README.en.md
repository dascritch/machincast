# E-mail for Push (push_email)

One more sending mode for the [push](../push/README.en.md) plugin: the documents of a publication make an e-mail ([#683](https://github.com/dascritch/machincast/issues/683)).

- User guide: [doc/e-mail.en.md](doc/e-mail.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the “Plugins” tab of the “Broadcast service settings…”, then validate: “Push” is ticked with it.
The broadcast restarts to load it; the interface takes it at once.
It has no window, no table and no column: its fields are in the “Destinations” tab of Push.

## Deploying with Ansible

A destination can come from `machincast.toml`, like those of [Push](../push/README.en.md):

```toml
[parameters.push_destination.press]
label = "Press"
transport = "email"

[parameters.push_destination.press.email]
host = "smtp.radio.example"
port = 587
security = "starttls"             # starttls, tls, or none
username = "antenna"
sender = "Radio <antenna@radio.example>"
recipients = "a@press.example, b@press.example"
contact = "Claire Martin, claire@radio.example"   # the person who unsubscribes a recipient; required
subject = "On air"                # or a document subject.txt

[parameters.push_destination.press.secret.email]
password = "…"
```

## Its tests

The scenarios are in `tests/`, without a database; the sending mode plays on an in-memory server, and the SMTP client on a small server started in the process, on `127.0.0.1`. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

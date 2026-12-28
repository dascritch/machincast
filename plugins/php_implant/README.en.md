# PHP implant for Push (php_implant)

One more sending mode for the [push](../push/README.en.md) plugin: a small PHP script, placed on a website, drops there the documents that MachinCast sends it, signed ([#665](https://github.com/dascritch/machincast/issues/665), [#1138](https://github.com/dascritch/machincast/issues/1138)).

- User guide: [doc/implant-php.en.md](doc/implant-php.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate: « Push » is ticked with it.
Then restart the broadcast and the interface, which load it at startup.
It has no window, no table and no column: its fields are in the « Destinations » tab of Push, and what it keeps, in the settings and the secrets of each destination.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["push", "php_implant"]
```

## What it keeps

A `transport = "implant"` destination drops the documents next to a PHP script that the window of Push generates, `implant_machincast_XXXX.php`, with its Ed25519 key pair and its token ([#665](https://github.com/dascritch/machincast/issues/665)): its private key and its token are secrets of the destination, `private_key` and `implant_token`, its public key and the name of the script, `public_key` and `implant`, its plain settings.
All the documents of a publication go in a single sending; a same implant receives the documents of all the publications that designate it.
The signatures need the Python library `cryptography`, a dependency of MachinCast.

## Its tests

The scenarios are in `tests/`, without a database; they use the steps of Push (`plugins/push/tests/push_steps.py`), and serve the script with PHP itself (`php-cli`).

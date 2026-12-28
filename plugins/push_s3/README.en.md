# S3 storage for Push (push_s3)

One more sending mode for the [push](../push/README.en.md) plugin: the documents are placed in an S3 storage, that of AWS or a compatible one, Scaleway, OVHcloud, MinIO… ([#682](https://github.com/dascritch/machincast/issues/682)).

- User guide: [doc/s3.en.md](doc/s3.en.md).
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
transport = "s3"
url = "https://s3.fr-par.scw.cloud/my-radio/antenna"   # endpoint, bucket, prefix

[parameters.push_destination.site.s3]
region = "fr-par"
access_key = "…"
public = true                     # readable by everyone (x-amz-acl: public-read)

[parameters.push_destination.site.secret.s3]
secret_key = "…"
```

## Its tests

The scenarios are in `tests/`, without a database or a network: the web is in memory, and the signature is compared with those given by botocore, the library of Amazon. They reuse the steps of Push (`plugins/push/tests/push_steps.py`).

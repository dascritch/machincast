# Metadata (metadata)

The metadata of the shows and of the station: the link of the podcast, the Facebook page, the partner, the logo…, links, texts, e-mail addresses and images, which the « push » plugin pushes and the « calendar » plugin exports ([#649](https://github.com/dascritch/machincast/issues/649)).

- User guide: [doc/metadonnees.md](doc/metadonnees.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and set its fields in its window, « Plugins » menu, « Metadata ».
It has no table nor column of its own: its fields and the directory of the documents are parameters of the `parameters` table of the core, scopes `metadata_field` and `metadata_settings`; the values of a show are in its `properties` column.
Then restart the broadcast and the interface, which load it at startup.

## Deploying with Ansible

The fields can come from `machincast.toml`, imported into the database by `./install.sh`, or at the start of Machin player and Machin interface:

```toml
[plugins]
enabled = ["metadata", "push"]

[parameters.metadata_field.podcast]
kind = "url"          # url, text, image or email
inherit = true        # a show without a link takes that of the station
value = "https://radio.example/podcasts"
position = 0          # the order of the fields in the card

[parameters.metadata_settings.directory]
path = "/srv/machincast/documents"   # where the images are copied
```

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface` and `Machin_player`. |
| `src/machincast_metadata/fields.py` | The fields, their types, the value of the station, and the directory of the documents. |
| `src/machincast_metadata/catalogue.py` | Its answer to the « grid.event_metadata » point, from memory, read again at most every 30 seconds. |
| `src/machincast_metadata/section.py` | The « Metadata » box of the card of an event, through the « interface.event_card » point. |
| `src/machincast_metadata/settings.py` | The window of the plugin, « Plugins » menu: the fields and the directory of the documents. |
| `src/machincast_metadata/documents.py` | The copy of the images into the directory of the documents. |
| `src/machincast_metadata/queries.py` | Its queries, and the writing of `properties`, under the key of the plugin only. |
| `src/machincast_metadata/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

## Its data

```json
{"metadata": {"podcast": "https://radio.example/matinale", "logo": "/srv/machincast/documents/logo-12.png"}}
```

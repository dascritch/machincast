# Push (push)

The information of the antenna, the event and the title, pushed towards the partners of the station at each change: the RDS provider in FM and DAB+, a website, an app ([#123](https://github.com/dascritch/machincast/issues/123)).
Several documents at once (XML, JSON, HTML, the image of the show…), from Jinja2 templates, over HTTP, or through the sending mode that another plugin adds, like [the PHP implant](../php_implant/README.en.md).

- User guide: [doc/push.md](doc/push.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate, and set its destinations and its publications in its window, « Plugins » menu, « Push ».
It has no table nor column of its own: destinations and publications are parameters of the `parameters` table of the core, scopes `push_destination` and `push_publication`, the secrets of the destinations encrypted by the `parameters.key` key of `machincast.toml`, which `./install.sh` writes.
Then restart the broadcast and the interface, which load it at startup; what is saved applies at once, at the next change of event or title.

## Deploying with Ansible

Destinations and publications can come from `machincast.toml`, imported into the database by `./install.sh`, or at the start of Machin player and Machin interface, which then remove the secrets from the file ([Security, secrets of the plugins](../../doc/en/administration/securite.md#secrets-of-the-plugins)):

```toml
[plugins]
enabled = ["push"]

# A destination: where and how to send.
[parameters.push_destination.rds]
label = "RDS FM"                   # the name that the window of the plugin shows
transport = "http"                 # http, local (trials in /tmp), or the mode of another plugin (implant)
url = "https://rds.example/push/{filename}"
method = "POST"
authentication = "bearer"          # none, basic (username and password), bearer (token), headers
attempts = 3
delay = 10

[parameters.push_destination.rds.secret]
token = "…"

# A publication: what to send, when, and to whom.
[parameters.push_publication.onair]
trigger = "on_air"                 # at each change of event or title
destinations = ["rds"]

[[parameters.push_publication.onair.documents]]
filename = "onair.xml"
content_type = "application/xml"
encoding = "utf-8"
template = """<?xml version="1.0" encoding="UTF-8"?>
<onair><title>{{ title(0).name | xml }}</title></onair>
"""

[[parameters.push_publication.onair.documents]]
filename = "emission.jpg"
content_type = "image/jpeg"
source = "file"                    # the template gives the path of a file of the computer, sent as it is
template = "/srv/images/{{ event(0).internal_name }}.jpg"

# The grid, as a calendar, at each change of the grid, and every hour
# (https://github.com/dascritch/machincast/issues/303).
[parameters.push_publication.grille]
trigger = "grid"
days = 14                          # the published days ahead, from 1 to 92; the grid starts from the first day of the current week
reruns = false                     # show.rerun: mark the reruns (https://github.com/dascritch/machincast/issues/664)
destinations = ["rds"]

[[parameters.push_publication.grille.documents]]
filename = "grille.ics"
content_type = "text/calendar"
template = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//MachinCast//push//FR
{% for show in grid() %}BEGIN:VEVENT
UID:{{ show.uid }}
DTSTAMP:{{ now | ics_date }}
DTSTART:{{ show.start | ics_date }}
DTEND:{{ show.end | ics_date }}
SUMMARY:{{ show.name | ics }}{% if show.rerun %} (rerun of {{ show.rerun | short_date }}){% endif %}
END:VEVENT
{% endfor %}END:VCALENDAR
"""
```

Over HTTP, `{filename}` in the address becomes the file name of each document: one request per document.
With `authentication = "headers"`, `headers = ["X-Api-Key"]` names the headers, and `[parameters.push_destination.rds.secret.headers]` gives their values.

## One more sending mode

The plugin declares the `push.transports` point ([#1138](https://github.com/dascritch/machincast/issues/1138)): another plugin answers it a `machincast_push.transport.Transport`, a sending mode, with its fields in the « Destinations » tab (`machincast_push.panel.Panel`).
It requires `push` in its manifest, and keeps its settings and its secrets in those of the destination, under its own keys.
[php_implant](../php_implant/README.en.md) is the example.

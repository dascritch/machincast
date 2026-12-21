# Push (push)

Les informations de l'antenne, l'événement et le titre, poussées vers les partenaires de la station à chaque changement : le prestataire du RDS en FM et en DAB+, un site, une application ([#123](https://github.com/dascritch/machincast/issues/123)).
Plusieurs documents à la fois (XML, JSON, HTML, l'image de l'émission…), d'après des templates Jinja2, en HTTP ou par un implant PHP posé sur un site ([#665](https://github.com/dascritch/machincast/issues/665)).

- Guide d'utilisation : [doc/push.md](doc/push.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et régler ses destinations et ses publications dans sa fenêtre, menu « Plugins », « Push ».
Il n'a ni table ni colonne à lui : destinations et publications sont des paramètres de la table `parameters` du cœur, portées `push_destination` et `push_publication`, les secrets des destinations chiffrés par la clé `parameters.key` de `machincast.toml`, qu'écrit `./install.sh`.
Relancer ensuite la diffusion et l'interface, qui le chargent au démarrage ; ce qui est enregistré vaut aussitôt, au prochain changement d'événement ou de titre.

## Déployer par Ansible

Destinations et publications peuvent venir de `machincast.toml`, importées en base par `./install.sh`, ou au démarrage de Machin player et de Machin interface, qui retirent ensuite les secrets du fichier ([Sécurité, secrets des plugins](../../doc/fr/administration/securite.md#secrets-des-plugins)) :

```toml
[plugins]
enabled = ["push"]

# Une destination : où et comment envoyer.
[parameters.push_destination.rds]
label = "RDS FM"                   # le nom que montre la fenêtre du plugin
transport = "http"                 # http, implant (l'implant PHP, généré par la fenêtre du plugin), ou local (essais dans /tmp)
url = "https://rds.example/push/{filename}"
method = "POST"
authentication = "bearer"          # none, basic (username et password), bearer (token), headers
attempts = 3
delay = 10

[parameters.push_destination.rds.secret]
token = "…"

# Une publication : quoi envoyer, quand, et à qui.
[parameters.push_publication.onair]
trigger = "on_air"                 # à chaque changement d'événement ou de titre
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
source = "file"                    # le template donne le chemin d'un fichier du poste, envoyé tel quel
template = "/srv/images/{{ event(0).internal_name }}.jpg"

# La grille, en calendrier, à chaque changement de la grille, et chaque heure
# (https://github.com/dascritch/machincast/issues/303).
[parameters.push_publication.grille]
trigger = "grid"
days = 14                          # les jours à venir publiés, de 1 à 92 ; la grille part du premier jour de la semaine en cours
reruns = false                     # show.rerun : signaler les rediffusions (https://github.com/dascritch/machincast/issues/664)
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
SUMMARY:{{ show.name | ics }}{% if show.rerun %} (rediffusion du {{ show.rerun | short_date }}){% endif %}
END:VEVENT
{% endfor %}END:VCALENDAR
"""
```

En HTTP, `{filename}` dans l'adresse devient le nom de fichier de chaque document : une demande par document.
Avec `authentication = "headers"`, `headers = ["X-Api-Key"]` nomme les en-têtes, et `[parameters.push_destination.rds.secret.headers]` donne leurs valeurs.

## Implant PHP

Une destination `transport = "implant"` dépose les documents à côté d'un script PHP que la fenêtre du plugin génère, `implant_machincast_XXXX.php`, avec sa paire de clés Ed25519 et son jeton ([#665](https://github.com/dascritch/machincast/issues/665)) : sa clé privée et son jeton sont des secrets de la destination, `private_key` et `implant_token`, sa clé publique et le nom du script, `public_key` et `implant`, ses réglages en clair.
Tous les documents d'une publication partent dans un seul envoi ; un même implant reçoit les documents de toutes les publications qui le désignent.
Les signatures demandent la bibliothèque Python `cryptography`, dépendance de MachinCast.

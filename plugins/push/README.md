# Push (push)

Les informations de l'antenne, l'événement et le titre, poussées vers les partenaires de la station à chaque changement : le prestataire du RDS en FM et en DAB+, un site, une application ([#123](https://github.com/dascritch/machincast/issues/123)).
Plusieurs documents à la fois (XML, JSON, HTML, l'image de l'émission…), d'après des templates Jinja2, en HTTP, ou par le mode d'envoi qu'un autre plugin ajoute, comme [l'implant PHP](../php_implant/README.md).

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
transport = "http"                 # http, ou le mode d'un autre plugin (local, sftp, email…)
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

## Un mode d'envoi de plus

Le plugin déclare le point `push.transports` ([#1138](https://github.com/dascritch/machincast/issues/1138)) : un autre plugin y répond un `Transport`, un mode d'envoi, avec ses champs dans l'onglet « Destinations ».

Il n'importe que le contrat de `push` :

| Module | Ce qu'il donne |
| --- | --- |
| `machincast_push.api`, sans Qt | `Transport`, le mode à écrire ; `Outcome`, le résultat d'une tentative ; `Destination` et `Rendered`, à qui et quoi envoyer ; `Deposit`, la base d'un mode qui dépose des fichiers, `Messenger`, celle d'un mode qui envoie des messages, avec `farewell`, sa dernière phrase quand il écrit à des personnes, et `Social`, celle d'un réseau social ; `Refused`, ce que lève un envoi qui n'a pas eu lieu ; `Web`, `post` et `ask`, les demandes HTTP ; `POINT`, le nom du point |
| `machincast_push.api_panel` | `Field` et `FormPanel`, des champs à déclarer, avec `contact_field`, la personne qui désinscrit un destinataire ; `Panel`, des champs à écrire ; `Editor`, ce que la fenêtre leur prête |

Le reste du plugin, ses écrans, ses dépôts et ses adaptateurs, change sans prévenir.
La forme exacte du contrat est dans [contract.feature](tests/features/contract.feature).
Une addition demande une version mineure de `push`, une rupture une version majeure : l'autre plugin demande `"push": ">=0.4,<1"`.

- **Ses champs** ([#1152](https://github.com/dascritch/machincast/issues/1152)) : il les déclare (`FormPanel`), et ses réglages et ses secrets sont rangés sous son nom, dans ceux de la destination ; `destination.option("region", "")` et `destination.hidden("password")` les lisent.
	Un mode qui veut des boutons ou des notes à lui écrit son `Panel`, comme [php_implant](../php_implant/README.md).
- **Un message ou un fichier** : un mode dont les envois se lisent une fois, e-mail ou réseau social, met `message = True` ; ils ne partent alors que quand leur contenu change.
	`Messenger` le fait pour lui, et lui donne un `Message` : son texte, son objet, ses images et ses pièces jointes.
- **Le réseau derrière un port** : ce qui se connecte reçoit un port, et ses scénarios jouent sur une doublure en mémoire.

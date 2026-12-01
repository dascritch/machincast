# Push (push)

Les informations de l'antenne, l'événement et le titre, poussées vers les partenaires de la station à chaque changement, d'après un template Jinja2, en HTTP : le prestataire du RDS en FM et en DAB+, un site, une application ([#123](https://github.com/dascritch/machincast/issues/123)).

- Guide d'utilisation : [doc/push.md](doc/push.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et créer ses canaux dans sa fenêtre, menu « Plugins », « Push ».
Il n'a ni table ni colonne à lui : chaque canal est un paramètre de la portée `push` de la table `parameters` du cœur, ses secrets chiffrés par la clé `parameters.key` de `machincast.toml`, qu'écrit `./install.sh`.
Relancer ensuite la diffusion et l'interface, qui le chargent au démarrage ; un canal enregistré vaut aussitôt, au prochain changement d'événement ou de titre.

## Déployer par Ansible

Un canal peut venir de `machincast.toml`, importé en base par `./install.sh`, qui retire ensuite ses secrets du fichier ([Sécurité, secrets des plugins](../../doc/fr/administration/securite.md#secrets-des-plugins)) :

```toml
[plugins]
enabled = ["push"]

[parameters.push.rds_fm]
url = "https://rds.example/push"
method = "POST"
content_type = "application/xml"
encoding = "utf-8"
# none, basic (username et password), bearer (token) ou headers (les en-têtes nommés, leurs valeurs dans les secrets).
authentication = "bearer"
attempts = 3
delay = 10
template = """<?xml version="1.0" encoding="UTF-8"?>
<onair><title>{{ title(0).name | xml }}</title></onair>
"""

[parameters.push.rds_fm.secret]
token = "…"
```

Avec `authentication = "headers"`, `headers = ["X-Api-Key"]` nomme les en-têtes, et `[parameters.push.rds_fm.secret.headers]` donne leurs valeurs.

## Implant PHP

Un canal `transport = "implant"` dépose son document, sous le nom `filename`, à côté d'un script PHP que la fenêtre du plugin génère, `implant_machincast_XXXX.php`, avec sa paire de clés Ed25519 et son jeton ([#665](https://github.com/dascritch/machincast/issues/665)) : sa clé privée et son jeton sont des secrets du canal, `private_key` et `implant_token`, sa clé publique et le nom du script, `public_key` et `implant`, ses réglages en clair. Les signatures demandent la bibliothèque Python `cryptography`, dépendance de MachinCast.

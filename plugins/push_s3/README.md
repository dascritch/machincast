# Stockage S3 pour Push (push_s3)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents sont déposés dans un espace de stockage S3, celui d'AWS ou un compatible, Scaleway, OVHcloud, MinIO… ([#682](https://github.com/dascritch/machincast/issues/682)).

- Guide d'utilisation : [doc/s3.md](doc/s3.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.site]
label = "Site web"
transport = "s3"
url = "https://s3.fr-par.scw.cloud/ma-radio/antenne"   # point d'accès, bucket, préfixe

[parameters.push_destination.site.s3]
region = "fr-par"
access_key = "…"
public = true                     # lisible par tous (x-amz-acl: public-read)

[parameters.push_destination.site.secret.s3]
secret_key = "…"
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ni réseau : le web est en mémoire, et la signature se compare à celles qu'a données botocore, la bibliothèque d'Amazon. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

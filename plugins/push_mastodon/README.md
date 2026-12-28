# Mastodon pour Push (push_mastodon)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents d'une publication font un message sur Mastodon ([#685](https://github.com/dascritch/machincast/issues/685)).

- Guide d'utilisation : [doc/mastodon.md](doc/mastodon.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.mastodon]
label = "Mastodon"
transport = "mastodon"
url = "https://mastodon.example"  # le serveur du compte

[parameters.push_destination.mastodon.mastodon]
visibility = "public"             # public, unlisted (discrète), private (abonnés)
gap = 30                          # minutes entre deux messages, au moins

[parameters.push_destination.mastodon.secret.mastodon]
token = "…"
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ni réseau : Mastodon y est en mémoire. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

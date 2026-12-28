# Bluesky pour Push (push_bluesky)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents d'une publication font un message public sur Bluesky ([#684](https://github.com/dascritch/machincast/issues/684)).

- Guide d'utilisation : [doc/bluesky.md](doc/bluesky.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.bluesky]
label = "Bluesky"
transport = "bluesky"
url = ""                          # vide : https://bsky.social ; sinon, le serveur du compte

[parameters.push_destination.bluesky.bluesky]
handle = "radio.bsky.social"
gap = 30                          # minutes entre deux messages, au moins

[parameters.push_destination.bluesky.secret.bluesky]
password = "xxxx-xxxx-xxxx-xxxx"  # un mot de passe d'application
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ni réseau : Bluesky y est en mémoire. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

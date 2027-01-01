# Slack pour Push (push_slack)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents d'une publication font un message dans un canal Slack, par un webhook entrant ([#395](https://github.com/dascritch/machincast/issues/395)).

- Guide d'utilisation : [doc/slack.md](doc/slack.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
Il n'a ni fenêtre, ni table, ni colonne : son champ est dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.technique]
label = "Canal technique"
transport = "slack"

[parameters.push_destination.technique.secret.slack]
webhook = "https://hooks.slack.com/services/…"     # un secret : qui l'a écrit dans le canal
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ni réseau : le canal y est en mémoire.
Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

# Signal pour Push (push_signal)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents d'une publication font un message Signal, par la passerelle [signal-cli-rest-api](https://github.com/bbernhard/signal-cli-rest-api) ([#686](https://github.com/dascritch/machincast/issues/686)).

- Guide d'utilisation : [doc/signal.md](doc/signal.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
La passerelle s'installe à part : le [guide](doc/signal.md#installer-la-passerelle) dit comment.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.equipe]
label = "Équipe"
transport = "signal"
url = "http://127.0.0.1:8080"     # la passerelle

[parameters.push_destination.equipe.signal]
number = "+33639980000"
recipients = "+33639980011, group.QUJD…"
contact = "Claire Martin, claire@radio.example"   # la personne qui désinscrit un destinataire ; obligatoire
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ni réseau : la passerelle y est en mémoire. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

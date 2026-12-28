# Partage Windows pour Push (push_samba)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents sont déposés sur un partage Windows ou Samba, sans le monter ([#680](https://github.com/dascritch/machincast/issues/680)).

- Guide d'utilisation : [doc/samba.md](doc/samba.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
Il demande la bibliothèque Python `smbprotocol`, dépendance de MachinCast : après une mise à jour, relancer `./install.sh`.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.nas]
label = "NAS de la rédaction"
transport = "samba"
url = "smb://nas.radio/partage/antenne"

[parameters.push_destination.nas.samba]
username = "radio"
domain = ""                       # vide sans domaine Windows

[parameters.push_destination.nas.secret.samba]
password = "…"
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ; le mode d'envoi se joue sur un partage en mémoire. Le client SMB s'essaie sur un vrai serveur Samba, `apt install samba`, lancé par root sur `127.0.0.1` ; sans lui, ces scénarios sont passés. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

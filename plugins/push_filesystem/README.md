# Répertoire pour Push (push_filesystem)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents sont publiés dans un répertoire du poste, ou d'un partage réseau que l'administrateur y a monté, NFS par exemple ([#681](https://github.com/dascritch/machincast/issues/681)).

- Guide d'utilisation : [doc/repertoire.md](doc/repertoire.md).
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
transport = "local"

[parameters.push_destination.site.local]
directory = "/mnt/partage/antenne"   # vide : un essai, dans /tmp
network = true                       # ne rien écrire si le partage n'est pas monté
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ; le mode d'envoi se joue sur des répertoires en mémoire, et l'écriture sur un répertoire temporaire. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

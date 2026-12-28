# SFTP pour Push (push_sftp)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents sont déposés sur un serveur, par SFTP ([#679](https://github.com/dascritch/machincast/issues/679)).

- Guide d'utilisation : [doc/sftp.md](doc/sftp.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
Il demande la bibliothèque Python `asyncssh`, dépendance de MachinCast : après une mise à jour, relancer `./install.sh`.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.rds]
label = "RDS"
transport = "sftp"
url = "sftp://sftp.partenaire.example:22/antenne"   # /~/antenne : dans le répertoire du compte

[parameters.push_destination.rds.sftp]
username = "radio"
fingerprint = "SHA256:…"          # ssh-keyscan sftp.partenaire.example | ssh-keygen -lf -

[parameters.push_destination.rds.secret.sftp]
password = "…"                    # ou private_key, une clé OpenSSH sans phrase de passe
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ; le mode d'envoi se joue sur un serveur en mémoire, et le client SFTP sur un serveur lancé dans le processus, sur `127.0.0.1`. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

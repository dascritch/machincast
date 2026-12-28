# E-mail pour Push (push_email)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : les documents d'une publication font un e-mail ([#683](https://github.com/dascritch/machincast/issues/683)).

- Guide d'utilisation : [doc/e-mail.md](doc/e-mail.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
La diffusion redémarre pour le charger ; l'interface le prend aussitôt.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push.

## Déployer par Ansible

Une destination peut venir de `machincast.toml`, comme celles de [Push](../push/README.md#déployer-par-ansible) :

```toml
[parameters.push_destination.presse]
label = "Presse"
transport = "email"

[parameters.push_destination.presse.email]
host = "smtp.radio.example"
port = 587
security = "starttls"             # starttls, tls, ou none
username = "antenne"
sender = "Radio <antenne@radio.example>"
recipients = "a@presse.example, b@presse.example"
contact = "Claire Martin, claire@radio.example"   # la personne qui désinscrit un destinataire ; obligatoire
subject = "À l'antenne"           # ou un document subject.txt

[parameters.push_destination.presse.secret.email]
password = "…"
```

## Ses tests

Les scénarios sont dans `tests/`, sans base ; le mode d'envoi se joue sur un serveur en mémoire, et le client SMTP sur un petit serveur lancé dans le processus, sur `127.0.0.1`. Ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`).

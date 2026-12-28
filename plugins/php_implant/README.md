# Implant PHP pour Push (php_implant)

Un mode d'envoi de plus pour le plugin [push](../push/README.md) : un petit script PHP, posé sur un site, y dépose les documents que MachinCast lui envoie, signés ([#665](https://github.com/dascritch/machincast/issues/665), [#1138](https://github.com/dascritch/machincast/issues/1138)).

- Guide d'utilisation : [doc/implant-php.md](doc/implant-php.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider : « Push » est coché avec lui.
Relancer ensuite la diffusion et l'interface, qui le chargent au démarrage.
Il n'a ni fenêtre, ni table, ni colonne : ses champs sont dans l'onglet « Destinations » de Push, et ce qu'il garde, dans les réglages et les secrets de chaque destination.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["push", "php_implant"]
```

## Ce qu'il garde

Une destination `transport = "implant"` dépose les documents à côté d'un script PHP que la fenêtre de Push génère, `implant_machincast_XXXX.php`, avec sa paire de clés Ed25519 et son jeton ([#665](https://github.com/dascritch/machincast/issues/665)) : sa clé privée et son jeton sont des secrets de la destination, `private_key` et `implant_token`, sa clé publique et le nom du script, `public_key` et `implant`, ses réglages en clair.
Tous les documents d'une publication partent dans un seul envoi ; un même implant reçoit les documents de toutes les publications qui le désignent.
Les signatures demandent la bibliothèque Python `cryptography`, dépendance de MachinCast.

## Ses tests

Les scénarios sont dans `tests/`, sans base ; ils reprennent les étapes de Push (`plugins/push/tests/push_steps.py`), et servent le script par PHP lui-même (`php-cli`).

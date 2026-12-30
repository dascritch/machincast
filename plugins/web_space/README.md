# Espace web (web_space)

Ouvrir un espace web privatif : les pages de l'intranet, accueil, calendrier et documentation ([#374](https://github.com/dascritch/machincast/issues/374)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur, et le plugin l'ouvre ou la ferme ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).
Il demande le plugin « api » : le cocher coche aussi « API ».

- Guide d'utilisation : [doc/web-space.md](doc/web-space.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… » : l'intranet, s'il est allumé, se relance de lui-même.
Il est désactivé par défaut.
Il n'a ni fenêtre de réglages, ni table, ni colonne : la base ne change pas.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["api", "web_space"]
```

## Ce qu'il ouvre

Désactivé, Machin webserver ne sert ni l'accueil, ni le calendrier, ni la documentation, ni les pages des plugins ; la connexion, ses fichiers statiques et l'API restent servis.
Rien d'autre n'ouvre ces pages, ni une connexion passée, ni une base qui ne répond pas ([#999](https://github.com/dascritch/machincast/issues/999)).

## Ses tests

Les scénarios sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.

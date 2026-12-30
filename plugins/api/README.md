# API (api)

Ouvrir une API et un espace web privatif : l'onglet « API » des comptes et la page « Intranet » des paramètres du service ([#374](https://github.com/dascritch/machincast/issues/374)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur, et le plugin l'ouvre ou la ferme ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).

- Guide d'utilisation : [doc/api.md](doc/api.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer l'interface ; l'intranet, s'il est allumé, se relance de lui-même.
Il est désactivé par défaut.
Il n'a ni fenêtre de réglages, ni table, ni colonne : la base ne change pas.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["api"]
```

## Ce qu'il ouvre

Désactivé, Machin webserver ne démarre pas, même l'intranet allumé : ni connexion, ni API, ni page ([#999](https://github.com/dascritch/machincast/issues/999)).
Activé seul, il ouvre la connexion et l'API ; les pages demandent aussi le plugin [« Espace web »](../web_space/README.md).

## Ce qu'il masque

Désactivé, sans compte ni intranet allumé, l'interface n'a ni l'entrée « Ouvrir l'onglet API » du menu « Affichage », ni la page « Intranet » des paramètres du service ; les valeurs de cette page restent celles de `machincast.toml`.
Un compte en base, ou `intranet.enabled` vrai dans `machincast.toml`, les gardent dans l'interface, pour gérer ces comptes ou éteindre l'intranet.

## Ses tests

Les scénarios sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.

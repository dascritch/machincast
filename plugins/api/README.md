# API (api)

Ouvrir une API et un espace web privatif : l'onglet « API » des comptes et la page « Intranet » des paramètres du service ([#374](https://github.com/dascritch/machincast/issues/374)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur et le plugin ne fait que l'offrir ou la masquer ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).

- Guide d'utilisation : [doc/api.md](doc/api.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer l'interface.
Il est désactivé par défaut, sauf si un compte API existe déjà en base, ou si `intranet.enabled` est déjà vrai dans `machincast.toml` : la fonction est alors offerte sans rien cocher.
Il n'a ni fenêtre de réglages, ni table, ni colonne : la base ne change pas.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["api"]
```

## Ce qu'il masque

Désactivé, sans compte ni intranet allumé, l'interface n'a ni l'entrée « Ouvrir l'onglet API » du menu « Affichage », ni la page « Intranet » des paramètres du service ; les valeurs de cette page restent celles de `machincast.toml`.
L'API et le serveur Machin webserver restent dans le cœur et ne changent pas.

## Ses tests

Les scénarios sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.

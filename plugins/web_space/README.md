# Espace web (web_space)

Ouvrir un espace web privatif : les pages de l'intranet, accueil, calendrier et documentation ([#374](https://github.com/dascritch/machincast/issues/374)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur et le plugin ne fait que l'offrir ou la masquer ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).
Il demande le plugin « api » : le cocher coche aussi « API ».

- Guide d'utilisation : [doc/web-space.md](doc/web-space.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer Machin webserver.
Il est désactivé par défaut, sauf si un navigateur s'est déjà connecté à l'intranet : les pages sont alors servies sans rien cocher.
Il n'a ni fenêtre de réglages, ni table, ni colonne : la base ne change pas.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["api", "web_space"]
```

## Ce qu'il masque

Désactivé, sans connexion de navigateur en base, Machin webserver ne sert plus l'accueil, le calendrier ni la documentation ; la connexion, ses fichiers statiques et l'API restent servis.

## Ses tests

Les scénarios sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.

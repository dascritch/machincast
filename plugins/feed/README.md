# Feeds (feed)

Utiliser un ou des flux externes (streams, entrées de cartes son) comme source sonore : l'onglet « Feeds » et leur fiche ([#374](https://github.com/dascritch/machincast/issues/374)).

C'est un plugin virtuel : il n'a pas de code, la fonction reste dans le cœur et le plugin ne fait que l'offrir ou la masquer ([Écrire un plugin](../../doc/fr/developpement/plugins.md#un-plugin-virtuel--une-fonction-du-cœur)).

- Guide d'utilisation : [doc/feed.md](doc/feed.md).

## Activer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis relancer l'interface.
Il est désactivé par défaut, sauf si un feed existe déjà en base : l'onglet « Feeds » est alors offert sans rien cocher.
Il n'a ni fenêtre de réglages, ni table, ni colonne : la base ne change pas.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["feed"]
```

## Ce qu'il masque

Désactivé, sans feed en base, l'interface n'a ni l'onglet « Feeds », ni l'entrée « Ouvrir l'onglet Feeds » du menu « Affichage » ; les boutons d'ajout de feed des fiches se masquent d'eux-mêmes sans feed.

## Ses tests

Les scénarios sont dans `tests/` ; ils reprennent les fixtures de MachinCast, sur la même base de test.

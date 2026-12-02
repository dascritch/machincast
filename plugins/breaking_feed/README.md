# Imprévu vers un feed (breaking_feed)

Couper aussitôt l'antenne vers un feed extérieur, pour démarrer au plus vite une émission imprévue ([#473](https://github.com/dascritch/machincast/issues/473)).

- Guide d'utilisation : [doc/imprevu.md](doc/imprevu.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et relancer l'interface, qui le charge au démarrage.
Il n'a ni table, ni colonne, ni réglage à lui : ses imprévus sont des événements du cœur, de priorité `breaking` ([#402](https://github.com/dascritch/machincast/issues/402)).

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface`. |
| `src/machincast_breaking_feed/__init__.py` | Son entrée « vers un feed… » dans le sous-menu « Couper », par le point « interface.cut_menu ». |
| `src/machincast_breaking_feed/window.py` | Sa fenêtre : le titre public, le feed, la durée, et la création de l'imprévu, nommé de son début. |
| `src/machincast_breaking_feed/probe.py` | L'écoute du feed, sans le jouer : son niveau et sa mémoire tampon, ou l'entrée audio d'un feed d'entrée. |
| `src/machincast_breaking_feed/queries.py` | Ses requêtes : les feeds, le stream qui suit l'un d'eux, créé au besoin, et l'imprévu créé. |
| `src/machincast_breaking_feed/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur. |

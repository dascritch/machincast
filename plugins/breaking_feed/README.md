# Imprévu vers un feed (breaking_feed)

Couper aussitôt l'antenne vers un feed extérieur, pour démarrer au plus vite une émission imprévue ([#473](https://github.com/dascritch/machincast/issues/473)).

- Guide d'utilisation : [doc/imprevu.md](doc/imprevu.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et relancer la diffusion et l'interface, qui le chargent au démarrage.
Il n'a ni table, ni colonne, ni réglage à lui : ses imprévus sont des événements du cœur, de priorité `breaking` ([#402](https://github.com/dascritch/machincast/issues/402)), marqués comme les siens dans leurs `properties`, `{"breaking_feed": {"feed": <feed>}}`.
Sa migration donne à `machincast_player` le seul droit d'écrire `deleted_at` des événements, pour marquer supprimé l'imprévu terminé ([#729](https://github.com/dascritch/machincast/issues/729)) ; la validation qui l'active, ou `./install.sh`, l'applique, et sa désinstallation le retire.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_player` et à `Machin_interface`. |
| `migrations/` | Le droit de `machincast_player` d'écrire `deleted_at` des événements. |
| `src/machincast_breaking_feed/__init__.py` | Son entrée « vers un feed… » dans le sous-menu « Couper », par le point « interface.cut_menu ». |
| `src/machincast_breaking_feed/window.py` | Sa fenêtre : le titre public, le feed, la durée, et la création de l'imprévu, nommé de son début. |
| `src/machincast_breaking_feed/cleanup.py` | Dans Machin player, l'imprévu du plugin terminé marqué supprimé. |
| `src/machincast_breaking_feed/probe.py` | L'écoute du feed, sans le jouer : son niveau et sa mémoire tampon, ou l'entrée audio d'un feed d'entrée. |
| `src/machincast_breaking_feed/breaking.py` | Ses règles, sans base ni Qt : le nom interne d'un imprévu, et la prochaine émission. |
| `src/machincast_breaking_feed/breakings_repository.py` | Son port ([#910](https://github.com/dascritch/machincast/issues/910)) : les feeds, le stream qui suit l'un d'eux, créé au besoin, l'imprévu créé, puis marqué supprimé. |
| `src/machincast_breaking_feed/breakings_postgres.py` | Son adaptateur PostgreSQL, seul à écrire du SQL. |
| `src/machincast_breaking_feed/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : ses règles et sa fenêtre en mémoire (`breaking_rules.feature`), le plugin dans MachinCast (`breaking_feed.feature`), et la suite de contrat de son port (`contrat/`). |

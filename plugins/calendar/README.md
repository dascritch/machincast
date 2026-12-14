# Calendrier (calendar)

Le planning des émissions et des spéciaux des semaines à venir, exporté depuis Machin interface pour l'imprimer, par semaine ou par jour, en PDF, HTML ou CSV ([#662](https://github.com/dascritch/machincast/issues/662)).
Il montre ce que joue la grille : l'émission d'un créneau en alternance, une rediffusion sous le nom de l'émission rediffusée, et les couleurs des émissions.

- Guide d'utilisation : [doc/calendrier.md](doc/calendrier.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et relancer l'interface, qui le charge au démarrage.
Il n'a ni table ni colonne : il lit la grille, au rôle de l'interface, et garde les réglages du dernier export dans la table `parameters` du cœur, portée `calendar`, nom `export`, sans secret.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["calendar"]
```

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface` seul. |
| `src/machincast_calendar/planning.py` | Les sessions du planning, lues dans la grille, avec les substitutions et les couleurs des plugins ; les dates possibles. |
| `src/machincast_calendar/rendering.py` | Le planning en HTML, par semaine ou par jour, en PDF, imprimé par Qt, et en CSV. |
| `src/machincast_calendar/settings.py` | Les réglages du dernier export, gardés pour les suivants. |
| `src/machincast_calendar/window.py` | La fenêtre du plugin, menu « Plugins », par le point « interface.plugin_window ». |
| `src/machincast_calendar/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur ; ils chargent aussi les plugins `alternation` et `rerun`. |

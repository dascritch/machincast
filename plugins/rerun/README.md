# Rediffusions (rerun)

Une rediffusion rejoue, quelques jours plus tard, la session précédente d'une émission ou d'un spécial : ses mêmes sonores, dans le même ordre, ou sa liste, tirée de nouveau ([#664](https://github.com/dascritch/machincast/issues/664)).
Elle se règle dans la fiche de l'émission rediffusée ; à l'antenne, dans le calendrier, l'intranet et l'affichage public, elle joue et se montre sous le nom de l'émission.

- Guide d'utilisation : [doc/rediffusion.md](doc/rediffusion.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider.
Il n'a ni table ni colonne : une rediffusion est un événement, ses réglages dans sa colonne `properties`, sous la clé `rerun`.
Relancer ensuite la diffusion, le serveur intranet et l'interface, qui le chargent au démarrage.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["rerun"]
```

`plugins/rerun/install.sh --remove` ne retire rien : désactivé, le plugin laisse les événements des rediffusions jouer leur propre liste, vide.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_player`, `Machin_cast`, `Machin_interface` et `Machin_webserver`, les binaires qui lisent la grille. |
| `src/machincast_rerun/replay.py` | La rediffusion d'un événement, lue dans `properties`, et la session qu'elle rejoue : sa réponse au point « grid.substitutions » ([#691](https://github.com/dascritch/machincast/issues/691), [#692](https://github.com/dascritch/machincast/issues/692)). |
| `src/machincast_rerun/section.py` | La section « Rediffusions » de la fiche d'un événement : les rediffusions d'une émission, ou ce que rediffuse une rediffusion, dont elle fixe les réglages ([#693](https://github.com/dascritch/machincast/issues/693)). |
| `src/machincast_rerun/checking.py` | Les chevauchements refusés, sur les douze semaines à venir. |
| `src/machincast_rerun/notes.py` | Ce que l'onglet Événements dit d'une rediffusion, par le point « interface.events_list ». |
| `src/machincast_rerun/reruns_repository.py` | Le port par lequel la fiche et l'onglet Événements lisent la grille, et lisent et écrivent les rediffusions. |
| `src/machincast_rerun/reruns_postgres.py` | Ses requêtes, et l'écriture de `properties`, sous la seule clé du plugin. |
| `src/machincast_rerun/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : ses règles en mémoire (`rerun_rules.feature`), le plugin dans MachinCast (`rerun.feature`), et la suite de contrat de son port (`contrat/`) ; ceux d'un créneau en alternance chargent aussi le plugin `alternation`. |

## Ses données

```json
{"rerun": {"source": 12, "offset": 1, "sounds": true}}
```

- `source` : l'émission ou le spécial rediffusé.
- `offset` : de `0`, le même jour, à `15`, les jours entre la session rejouée et la rediffusion.
- `sounds` : `true`, ses mêmes sonores, `false`, sa liste, tirée de nouveau.

Une rediffusion qui revient a les jours de sa source, décalés ; celle d'une seule session n'a pas de jour.
Un réglage invalide fait jouer l'événement lui-même.

# Banques colorées (color_the_banks)

Chaque banque a sa couleur dans les tableaux de Machin interface et, au choix, sur la frise de l'onglet Antenne ([#1312](https://github.com/dascritch/machincast/issues/1312)).

- Guide d'utilisation : [doc/couleurs-des-banques.md](doc/couleurs-des-banques.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider.
Il n'a ni table ni colonne à lui : la couleur d'une banque est dans sa colonne `properties`, et son réglage dans la table `parameters` du cœur.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface`. |
| `src/machincast_color_the_banks/palette.py` | Sa réponse au point « interface.bank_colour », de mémoire, relue au plus toutes les 30 secondes. |
| `src/machincast_color_the_banks/section.py` | La ligne « Couleur » de la fiche d'une banque, par le point « interface.bank_card ». |
| `src/machincast_color_the_banks/settings.py` | La fenêtre du plugin, menu « Plugins » : colorer aussi la frise. |
| `src/machincast_color_the_banks/banks_repository.py` | Le port par lequel le plugin lit et règle les couleurs. |
| `src/machincast_color_the_banks/banks_postgres.py` | Ses requêtes, et l'écriture de `properties`, sous la seule clé du plugin. |
| `src/machincast_color_the_banks/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, en mémoire, et la suite de contrat de son port. |

## Ses données

```json
{"color_the_banks": {"colour": "#5b8def"}}
```

La frise se règle aussi par `machincast.toml` :

```toml
[parameters.color_the_banks.timeline]
on = true
```

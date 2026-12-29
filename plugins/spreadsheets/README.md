# Tableurs LibreOffice et Excel (spreadsheets)

Les exports de tableau de Machin interface en classeurs LibreOffice (`.ods`) et Excel (`.xlsx`), à côté du CSV, avec les colonnes et les couleurs que donnent les autres plugins ([#391](https://github.com/dascritch/machincast/issues/391)).

- Guide d'utilisation : [doc/tableurs.md](doc/tableurs.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider.
Il n'a ni table, ni colonne, ni réglage, et n'installe aucune dépendance : il écrit les deux formats avec la seule bibliothèque standard de Python.
Relancer ensuite l'interface, qui le charge au démarrage.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["spreadsheets"]
```

Désactivé, les exports ne proposent plus que leurs formats d'origine ; les fichiers déjà exportés restent.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface`. |
| `src/machincast_spreadsheets/__init__.py` | Par le point « interface.table_formats » ([#391](https://github.com/dascritch/machincast/issues/391)), ses deux formats. |
| `src/machincast_spreadsheets/sheet.py` | Ce que les deux ont en commun : les styles, la largeur des colonnes, un texte sûr en XML, le nom de la feuille, l'archive ZIP. |
| `src/machincast_spreadsheets/ods.py` | Le classeur OpenDocument 1.3. |
| `src/machincast_spreadsheets/xlsx.py` | Le classeur Office Open XML. |
| `src/machincast_spreadsheets/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, sans base, lancés par `bin/Machin dev-test`, après ceux du cœur : chaque fichier s'y relit par son XML. |

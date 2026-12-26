# Un emoji pour une banque (bank_as_an_emoji)

Un emoji au début du nom interne d'une banque, « 🌟 Publicités », choisi dans sa fiche, pour la reconnaître d'un coup d'œil dans les tableaux d'airplay et des sonores à venir ([#505](https://github.com/dascritch/machincast/issues/505)).

- Guide d'utilisation : [doc/banque-emoji.md](doc/banque-emoji.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider.
Il n'a ni table ni colonne : l'emoji est dans les premiers caractères du nom interne de la banque, suivi d'une espace.
Relancer ensuite l'interface, qui le charge au démarrage.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["bank_as_an_emoji"]
```

`plugins/bank_as_an_emoji/install.sh --remove` ne retire rien : désactivé, le plugin laisse les noms internes tels qu'ils sont, emoji compris.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface`. |
| `src/machincast_bank_as_an_emoji/section.py` | Par le point « interface.bank_card » ([#591](https://github.com/dascritch/machincast/issues/591)), l'adaptateur de la fiche : il donne à `field.py` le champ du nom interne et le formulaire de la fiche. Seul fichier du plugin qui importe le cœur ([#909](https://github.com/dascritch/machincast/issues/909)). |
| `src/machincast_bank_as_an_emoji/field.py` | Le bouton de l'emoji, celui qui le retire, et le nom sans emoji, à la place du champ du nom interne, caché, qui garde le nom complet. Ne dépend que d'un champ de texte et d'un formulaire. |
| `src/machincast_bank_as_an_emoji/picker.py` | Le choix d'un emoji : le sélecteur d'emojis de KDE, `plasma-emojier`, et l'emoji qu'il copie dans le presse-papiers ; sans lui, une grille d'emojis. |
| `src/machincast_bank_as_an_emoji/names.py` | L'emoji au début d'un nom interne, et les emojis proposés. |
| `src/machincast_bank_as_an_emoji/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : le nom interne et le champ de l'emoji sans base (`emoji_field.feature`), la fiche de la banque sur la base de test (`bank_as_an_emoji.feature`). |

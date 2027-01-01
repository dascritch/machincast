# Étiquettes (tags)

Des étiquettes sur les sonores, avec ses propres mots, rangées par type : ambiance, genre, tempo ([#385](https://github.com/dascritch/machincast/issues/385)).

- Guide d'utilisation : [doc/etiquettes.md](doc/etiquettes.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider.
Il n'ajoute aucune table : celles des étiquettes sont dans le schéma général de MachinCast, pour que d'autres fonctions s'en servent ([#1095](https://github.com/dascritch/machincast/issues/1095)).
Relancer ensuite l'interface, qui le charge au démarrage.

À la main, dans `machincast.toml` :

```toml
[plugins]
enabled = ["tags"]
```

`plugins/tags/install.sh --remove` ne retire rien : désactivé, le plugin ne montre plus les étiquettes, qui restent en base.

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_interface` et à `Machin_indexer`. |
| `src/machincast_tags/section.py` | L'encart « Étiquettes » de la fiche d'un sonore, par le point « interface.sound_card » ([#1096](https://github.com/dascritch/machincast/issues/1096)). |
| `src/machincast_tags/pills.py` | Les étiquettes du sonore, chacune en pilule avec son type, que son × retire. |
| `src/machincast_tags/entry.py` | La saisie : elle propose les étiquettes qui existent, et demande son type à une nouvelle. |
| `src/machincast_tags/selection.py` | Les entrées du clic droit sur plusieurs sonores, et la fenêtre qui y ajoute une étiquette, par le point « interface.context_menu » ([#1097](https://github.com/dascritch/machincast/issues/1097)). |
| `src/machincast_tags/management.py` | La fenêtre du plugin, qui renomme, réunit et supprime les types et les étiquettes ([#1098](https://github.com/dascritch/machincast/issues/1098)). |
| `src/machincast_tags/criterion.py` | Le critère « Étiquette… » de l'entonnoir des tableaux qui montrent des sonores, par le point « interface.sound_criteria » ([#1099](https://github.com/dascritch/machincast/issues/1099), [#827](https://github.com/dascritch/machincast/issues/827)). |
| `src/machincast_tags/file_genres.py` | Dans `Machin_indexer`, le genre écrit dans un fichier, posé en étiquette, par le point « indexer.sound_detailed » ([#1100](https://github.com/dascritch/machincast/issues/1100)). |
| `src/machincast_tags/file_genres_repository.py` | Le port par lequel il pose et retient ce genre. |
| `src/machincast_tags/file_genres_postgres.py` | Ses requêtes, au rôle de `Machin_indexer`. |
| `src/machincast_tags/flow.py` | La disposition des pilules, à la suite, qui passe à la ligne. |
| `src/machincast_tags/tag.py` | Une étiquette, son type, et ce qu'une saisie en propose ; ni Qt, ni base. |
| `src/machincast_tags/sound_tags_repository.py` | Les ports par lesquels l'encart lit et écrit les étiquettes d'un sonore, et le clic droit, celles de plusieurs. |
| `src/machincast_tags/sound_tags_postgres.py` | Les requêtes des deux ports. |
| `src/machincast_tags/vocabulary_repository.py` | Le port par lequel la fenêtre lit et change les types et les étiquettes. |
| `src/machincast_tags/vocabulary_postgres.py` | Ses requêtes. |
| `src/machincast_tags/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, lancés par `bin/Machin dev-test`, après ceux du cœur : l'encart et sa saisie (`tag_rules.feature`), le clic droit (`selection_rules.feature`), l'entonnoir (`criterion_rules.feature`), le genre des fichiers (`genre_rules.feature`) et la fenêtre (`vocabulary_rules.feature`) en mémoire, la vraie fiche sur la base de test (`tags.feature`), et les suites de contrat des ports (`contrat/`). |

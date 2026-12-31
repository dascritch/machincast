# Tags (tags)

Tags on the sounds, in your own words, sorted by type: mood, genre, tempo ([#385](https://github.com/dascritch/machincast/issues/385)).

- User guide: [doc/etiquettes.en.md](doc/etiquettes.en.md).
- Writing a plugin: [doc/en/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It adds no table: those of the tags are in the general schema of MachinCast, so that other functions can use them ([#1095](https://github.com/dascritch/machincast/issues/1095)).
Then restart the interface, which loads it at startup.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["tags"]
```

`plugins/tags/install.sh --remove` removes nothing: once disabled, the plugin no longer shows the tags, which stay in the database.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface` and `Machin_indexer`. |
| `src/machincast_tags/section.py` | The « Tags » block of the card of a sound, through the « interface.sound_card » point ([#1096](https://github.com/dascritch/machincast/issues/1096)). |
| `src/machincast_tags/pills.py` | The tags of the sound, each in a pill with its type, which its × removes. |
| `src/machincast_tags/entry.py` | The entry: it proposes the existing tags, and asks a new one for its type. |
| `src/machincast_tags/selection.py` | The entries of the right click on several sounds, and the window that adds a tag to them, through the « interface.context_menu » point ([#1097](https://github.com/dascritch/machincast/issues/1097)). |
| `src/machincast_tags/management.py` | The window of the plugin, which renames, merges and deletes the types and the tags ([#1098](https://github.com/dascritch/machincast/issues/1098)). |
| `src/machincast_tags/search_field.py` | The list of tags of the Search tab, through the « interface.search_fields » point ([#1099](https://github.com/dascritch/machincast/issues/1099)). |
| `src/machincast_tags/file_genres.py` | In `Machin_indexer`, the genre written in a file, put as a tag, through the « indexer.sound_detailed » point ([#1100](https://github.com/dascritch/machincast/issues/1100)). |
| `src/machincast_tags/file_genres_repository.py` | The port through which it puts and remembers this genre. |
| `src/machincast_tags/file_genres_postgres.py` | Its queries, under the role of `Machin_indexer`. |
| `src/machincast_tags/flow.py` | The layout of the pills, one after the other, which wraps. |
| `src/machincast_tags/tag.py` | A tag, its type, and what an entry proposes; neither Qt nor database. |
| `src/machincast_tags/sound_tags_repository.py` | The ports through which the block reads and writes the tags of a sound, and the right click, those of several. |
| `src/machincast_tags/sound_tags_postgres.py` | The queries of both ports. |
| `src/machincast_tags/vocabulary_repository.py` | The port through which the window reads and changes the types and the tags. |
| `src/machincast_tags/vocabulary_postgres.py` | Its queries. |
| `src/machincast_tags/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core: the block and its entry (`tag_rules.feature`), the right click (`selection_rules.feature`), the search (`search_rules.feature`), the genre of the files (`genre_rules.feature`) and the window (`vocabulary_rules.feature`) in memory, the real card on the test database (`tags.feature`), and the contract suites of the ports (`contrat/`). |

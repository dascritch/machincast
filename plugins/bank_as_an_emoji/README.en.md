# Bank as an emoji (bank_as_an_emoji)

An emoji at the start of the internal name of a bank, « 🌟 Publicités », chosen in its card, to recognise it at a glance in the tables of the airplay and of the coming sounds ([#505](https://github.com/dascritch/machincast/issues/505)).

- User guide: [doc/banque-emoji.md](doc/banque-emoji.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It has neither table nor column: the emoji is in the first characters of the internal name of the bank, followed by a space.
Then restart the interface, which loads it at startup.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["bank_as_an_emoji"]
```

`plugins/bank_as_an_emoji/install.sh --remove` removes nothing: once disabled, the plugin leaves the internal names as they are, emoji included.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface`. |
| `src/machincast_bank_as_an_emoji/section.py` | Through the « interface.bank_card » point ([#591](https://github.com/dascritch/machincast/issues/591)), the adapter of the card: it gives `field.py` the internal name field and the form of the card. The only file of the plugin that imports the core ([#909](https://github.com/dascritch/machincast/issues/909)). |
| `src/machincast_bank_as_an_emoji/field.py` | The emoji button, the one that removes it, and the name without the emoji, in place of the internal name field, hidden, which keeps the full name. Depends only on a text field and a form. |
| `src/machincast_bank_as_an_emoji/picker.py` | The choice of an emoji: the emoji selector of KDE, `plasma-emojier`, and the emoji it copies to the clipboard; without it, a grid of emojis. |
| `src/machincast_bank_as_an_emoji/names.py` | The emoji at the start of an internal name, and the emojis offered. |
| `src/machincast_bank_as_an_emoji/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, run by `bin/Machin dev-test`, after those of the core. |

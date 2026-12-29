# LibreOffice and Excel spreadsheets (spreadsheets)

The table exports of Machin interface as LibreOffice (`.ods`) and Excel (`.xlsx`) workbooks, next to the CSV, with the columns and the colours that the other plugins give ([#391](https://github.com/dascritch/machincast/issues/391)).

- User guide: [doc/tableurs.md](doc/tableurs.en.md).
- Writing a plugin: [doc/fr/developpement/plugins.md](../../doc/en/developpement/plugins.md).

## Installing

Tick it in the « Plugins » tab of the « Broadcast service settings… », then validate.
It has neither table, column nor setting, and installs no dependency: it writes both formats with the Python standard library alone.
Then restart the interface, which loads it at startup.

By hand, in `machincast.toml`:

```toml
[plugins]
enabled = ["spreadsheets"]
```

Once disabled, the exports only offer their original formats again; the files already exported stay.

## What it contains

| Path | Role |
| --- | --- |
| `manifest.json` | Hooks into `Machin_interface`. |
| `src/machincast_spreadsheets/__init__.py` | Through the « interface.table_formats » point ([#391](https://github.com/dascritch/machincast/issues/391)), its two formats. |
| `src/machincast_spreadsheets/sheet.py` | What both have in common: the styles, the width of the columns, a text safe in XML, the name of the sheet, the ZIP archive. |
| `src/machincast_spreadsheets/ods.py` | The OpenDocument 1.3 workbook. |
| `src/machincast_spreadsheets/xlsx.py` | The Office Open XML workbook. |
| `src/machincast_spreadsheets/texts.py` | Its texts, and their translation. |
| `tests/` | Its scenarios, without a database, run by `bin/Machin dev-test`, after those of the core: each file is read back there through its XML. |

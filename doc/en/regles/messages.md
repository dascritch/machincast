# Rules — Messages and translations

To read before adding or changing a shown text, or a log message.

MachinCast speaks the language of the session ([#360](https://github.com/dascritch/machincast/issues/360)): that of `LANGUAGE`, `LC_ALL`, `LC_MESSAGES` then `LANG`, the first one filled in; English for a language without a catalogue.
The code writes its messages in English, the source language; each other language has its gettext catalogue, [`src/machincast/locale/<language>/LC_MESSAGES/machincast.po`](../../../src/machincast/locale/fr/LC_MESSAGES/machincast.po), versioned and read as is by [`machincast.i18n`](../../../src/machincast/i18n.py): there is neither `.mo` nor `.qm` to compile.

- **Python**: a shown message is written `_("…")`, imported from `machincast.i18n`.
	Its values are named fields, filled after the translation: `_("{count} files read in {directory}").format(count=count, directory=directory)`, never an f-string, which the catalogue would not know, nor a sentence assembled from pieces: a translation must be able to move the fields and agree the words.
	A number agrees through `counted("{count} file", "{count} files", count)` (or `ngettext`); the same English word with different translations is distinguished through `pgettext("context", "…")`; a date goes through `short_date` or `date_and_hour`.
- **Log**: `kind` and `message` of the `log` table are kept in English, marked `N_("…")` (and `N_counted`) for the catalogue; the interface, the journal and the exports translate them at display through `logged()`, which recognises the templates of the catalogue.
	A date is written there in ISO 8601 (`2026-10-20 20:00`), a decimal number with a point; `logged()` shows them the way of the language, `20/10/2026 à 20:00` and `10,5` in French.
	A name between quotes, `“{name}”`, is kept as is.
	A stored sentence is a single template, never two templates joined by a space.
- **Screens**: the texts of the `.ui` files are in English; `pyside6-uic` passes them to `QCoreApplication.translate`, which `ScreenCatalog` ([`application.py`](../../../src/machincast/interface/application.py)) translates through the same catalogue.
	A text that is not translated (a symbol, a format) carries `notr="true"`.
- **Bash**: the wrapper and `install.sh` write `t '…'` or `tf 'format %s' "${valeur}"`, and `etape`, `info`, `echec` of `install.sh` take a `printf` format followed by its values ([`bin/i18n.bash`](../../../bin/i18n.bash)).
	The message is between apostrophes, in a single piece, to be collected.
- **Not translated**: the names of the code, the keys and values of the exchanged formats (configuration, state socket, CSV of the airplay and of the simulation), the systemd units and the polkit rule, written in English.
- **Catalogue**: after any addition or change of message (its references only give the file, without line number: moving code does not change it), `python -m machincast.catalog` collects the messages of the code, of the screens and of the scripts, updates each `.po` and the bash catalogue that derives from it (`machincast.bash`), without losing the existing translations; the new messages, left empty, are then translated.
	The [`language.feature`](../../../tests/features/language.feature) scenario fails as long as a catalogue is not up to date, a message is not translated in it, or a translation loses a field of its message.
- **Tests**: the scenarios are played in French, the language of their expected texts, set by [`tests/__init__.py`](../../../tests/__init__.py) before any import of `machincast`, and by `tests/wrapper/aide_test.bash` for bats; `language.feature` checks English and the fallback.
	A message kept in English in the log is checked in English in the database.

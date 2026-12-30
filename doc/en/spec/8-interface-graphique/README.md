# 8. Graphical interface

Python, PySide6 (Qt 6.10.2, version of Kubuntu 26.04 LTS).

**Style of the desktop** ([#728](https://github.com/dascritch/machincast/issues/728), `machincast.interface.desktop_style`): under KDE (`XDG_CURRENT_DESKTOP`), the interface is drawn by the Qt plugins of the system, the style (Breeze, or the one that the account chooses) and the theme of Plasma, `plasma-integration`: menus, hovering, spacing, font, icons and file selector are those of the KDE applications.
The Qt of PySide6, installed by pip, does not look for them in the system: `desktop_style.install` adds their directory to its own (`/usr/lib/<architecture>-linux-gnu/qt6/plugins`), last, before the application is created.
They are linked to the internal ABI of Qt, which changes with each patch release: they are only used with the exact version of the Qt of PySide6, which `pyproject.toml` sets to that of Kubuntu: the system must have `libQt6Core.so.6.10.2`.
With another version, they would prevent the interface from opening: it then keeps Fusion, the style of Qt, and the journal says so (« KDE style not loaded: the system does not have Qt 6.10.2 »).
The other desktops keep Fusion; `QT_STYLE_OVERRIDE=Fusion` forces it under KDE.
**Hovering** (`machincast.interface.row_hover`): in a table chosen by rows, hovering tints the whole row, and not only the cell under the mouse; Fusion draws none.
**Titled blocks** (`machincast.interface.sections`, which `forms.align` calls), expandable or not, under any style: without a frame; their title, on the left, in the font of the other texts, then a line up to the edge, like the sections of the KDE applications; Breeze would centre this title, and enlarge it.
The one that has the focus is underlined, in the highlight colour of the theme.
An expandable block has the arrow of the style before its title, downwards expanded, to the right collapsed; a summary longer than the block is cut with « … », without widening the screen.
On the On air tab, vertical lines separate « Current sound », « On air » and « Next sound », and their titles have no line (`untraced` property of the .ui screen).
The other boxes keep the title of their style.
**Forms** (`machincast.interface.forms`): a heading is level with the text of its field, even one that is higher or followed by a button; checkboxes as headings are aligned on the left, one below the other.
The headings of the current sound and of the next sound are also aligned on the left; elsewhere, the style places them, on the right under KDE.
**Tabs** (`machincast.interface.tab_widget`): the title of the open tab is only underlined if the tab bar received the focus from the keyboard.

**Conformation of the texts** ([#108](https://github.com/dascritch/machincast/issues/108), `machincast.conformation.conform`): the names (internal and public) of the events, sequences, banks and feeds, the artist, the title and the music metadata of the sounds typed in a card are conformed at saving: every Unicode space (tab, line break, non-breaking space, thin space…) becomes a simple space, the leading and trailing spaces are removed and two never follow each other; the control characters, the variation selectors, the special characters (U+FFF0 to U+FFFF), the private-use characters, the unassigned characters and the zero-width spaces (U+200B, U+FEFF) are deleted.
Nothing else is changed: accents, non-Latin scripts and emoji stay as they are.
Paths and addresses never are.
A card compares conformed texts: a text read again as it is in the database, not conformed, is not a modification.

**Intent of the actions** ([#294](https://github.com/dascritch/machincast/issues/294), `machincast.interface.intents`): a button, a menu entry, general or contextual, or the answer of a question starts with ➕ when it adds rows to a table (« ➕ Add sounds… », « ➕ Add to banks… », « ➕ Add » of the choice), with ➖ when it removes some (« ➖ Remove the element », « ➖ Remove from banks… », « ➖ Remove anyway »), with ❌ when it deletes a card, or confirms it (« ❌ Delete… », « ❌ Delete »).
The emoji is in the text, followed by a space: its colour is that of the emoji font of the computer, without a tint of its own, Qt not colouring part of the text of a button.
The titles of the windows and of the questions have none (`Action.title`, `without_intent`).

## Pages of this chapter

- [8.1 Default screen](8.1-ecran-par-defaut.md)
- [8.2 Search and navigation](8.2-recherche-et-navigation.md)
- [8.3 Details screen of a sound](8.3-ecran-sonore.md)
- [8.4 Details screen of a bank](8.4-ecran-banque.md)
- [8.5 Details screen of an event](8.5-ecran-evenement.md)
- [8.6 Incidents screen](8.6-ecran-incidents.md)
- [8.7 Simulation screen](8.7-ecran-simulation.md)
- [8.8 Adding a sound](8.8-ajout-sonore.md)
- [8.9 Deletion](8.9-suppression.md)
- [8.10 Guaranteed background programming](8.10-fil-musical-garanti.md)
- [8.11 Menu](8.11-menu.md)
- [8.12 Details screen of a sequence](8.12-ecran-sequence.md)
- [8.13 Stream feeds](8.13-feeds.md)
- [8.14 Duplication](8.14-duplication.md)
- [8.15 API tab](8.15-onglet-api.md)
- [8.16 Transitions tab](8.16-onglet-enchainements.md)

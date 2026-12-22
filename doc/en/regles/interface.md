# Rules — Graphical interface

To read before touching `Machin_interface`.
Full screens: [spec.md § 8](../spec.md#8-graphical-interface).

- PySide6, version aligned on Qt 6.10 (Kubuntu 26.04 LTS).
- Vocabulary on screen: « banque », never « playlist ».
- A button, a menu entry or the answer of a question that adds rows to a table starts with ➕, that removes some with ➖, that deletes a card or confirms it with ❌, followed by a space ([#294](https://github.com/dascritch/machincast/issues/294)): in a `.ui`, the emoji is written in the text; in the code, through `machincast.interface.intents.label`.
	Never in a window or question title.
	A new button of this kind is added to the examples of `tests/features/intents.feature`.
- **A text is read whole** ([#978](https://github.com/dascritch/machincast/issues/978)), in 1024 × 700 as in 1280 × 800, in French and in English, with the font of the computer as enlarged by a third: `legibility.feature` opens each tab, each card, the preferences, the windows and each plugin, and fails on a text or a control larger than its place.
	A screen that may exceed its window scrolls through `machincast.interface.scrolling.Scrolling`, then `scrolling.prepare` once built: the pages of the preferences, the cards (`Card._scroll`), the window of a plugin; never a height, a width nor a font size hard-coded for a text.
	A new window is added to the tour of the screens, `tests/legibility.py`, and opens at `scrolling.wanted_size` if it may exceed the screen.
	A text drawn by a `paintEvent` ends with « … » or wraps; its contrast with what lies under it is at least 4.5 (`machincast.shared.colours.contrast`), in a light or a dark theme: the background colour comes from the palette, never from an assumed white.
	A `QDoubleSpinBox` takes `display.NUMBERS` as its locale: the decimal separator is that of the language of the interface.
- The interface speaks the language of the session, including the texts specific to Qt (buttons of the dialog windows) ([#360](https://github.com/dascritch/machincast/issues/360), [messages and translations](developpement.md#messages-and-translations)): the application is created through `machincast.interface.application.application`, which translates its screens through the MachinCast catalogue and loads the Qt translation of this language, `qtbase_<language>`, shipped with PySide6 (`application.translate`); without it, the texts of Qt stay in English.
- The short text fields (names, artist, title) are limited to `SHORT_TEXT_LENGTH` (255 characters), as in the database.
- The state of the playing binary is read through its Unix socket, never by querying `airplay` in a loop: `machincast.interface.state.StateClient` emits each state received (`received_state`), and `STOP` when the socket is missing or closes ([#23](https://github.com/dascritch/machincast/issues/23)).
	A screen only reads the airplay again at a change of sound announced by the socket.
- A kind without any element shows an invitation, never an empty table ([#882](https://github.com/dascritch/machincast/issues/882), `machincast.interface.empty_screen`): a new list adds its invitation to `INVITATIONS`, with ➕ buttons that emit a kind and a preset; the Calendar tab only exists through `TabManager.show_calendar`.
- The window (`machincast.interface.window.MainWindow`) has one tab per screen, the On air tab first, open at launch ([#26](https://github.com/dascritch/machincast/issues/26)), then one list per type, the feeds after them ([#34](https://github.com/dascritch/machincast/issues/34)), and the incidents screen last ([#35](https://github.com/dascritch/machincast/issues/35)).
	A list (`machincast.interface.lists.List`) is described by a `Source`: its kind, its columns, its read from the database and the words that count it; it is read again when its tab opens.
	Every screen that reads the database is read again when its tab comes to the foreground (`MainWindow._opened_tab`, [#241](https://github.com/dascritch/machincast/issues/241)); a card, through `Card.refresh`, only if it is not modified: never a question to the user on a mere change of tab.
	A card that has just opened has already read itself: its first coming to the foreground does not read it again (`MainWindow._fetched_just`, [#305](https://github.com/dascritch/machincast/issues/305)).
	A closed card must hold on to nothing: every signal towards it goes with it (`interface_stability.feature`).
	The database is read through the compiled implementation of psycopg (`psycopg[binary]`).
	A detail screen is requested through the `requested_detail(kind, identifier)` signal; the window opens the card of the element.
- A list filter ignores capitals and accents (`lists.without_accents`): « cafe » finds « Café ».
- Cards ([#31](https://github.com/dascritch/machincast/issues/31), [#28](https://github.com/dascritch/machincast/issues/28), [#112](https://github.com/dascritch/machincast/issues/112), [#32](https://github.com/dascritch/machincast/issues/32)): a card inherits from `machincast.interface.card.Card`, declares its `genre` and registers in `window.CARDS`.
	It opens in a tab that closes, a single one per element.
	It reads the element (`_read`) and writes it in the transaction of « Save » (`_write`, which raises `Refusal` for an invalid card); « Cancel » reads the database again.
	A card's business rule lives outside Qt, in a service testable in pure Python: the card calls it, reads its result (`Ok` or `Err` from `machincast.shared.result`) and turns a refusal into a `Refusal`, with the translated message and the widget of the field named.
	A Qt adapter emits the result as a signal; the sequence name rule is the example (`machincast.shared.sequence_rules`, `machincast.interface.sequence_name`, [#775](https://github.com/dascritch/machincast/issues/775)).
	The window calls `can_close()` before closing the tab or closing itself, then `shut_down()`, which stops what the card launched.
	The fixed tabs (On air, lists) have no close button.
	A card that cites another element (the element of a sequence, its events, a sound of a bank, [#115](https://github.com/dascritch/machincast/issues/115)) requests its opening through its `requested_opening(kind, identifier, name)` signal, which the window handles like an opened list row; the On air tab does the same through its `opened(kind, identifier, name)` signal ([#144](https://github.com/dascritch/machincast/issues/144)).
- A card only writes the fields it modified, when other programs also write the element (the indexer and the broadcasting, for a sound): it compares with what it showed at reading, not with the database.
- The dialog windows of a card (questions, directory selector, choice of sounds, banks or sequences, file browser) are functions of `machincast.interface.dialogs`, called through the module (`dialogs.confirm_closing(…)`): the scenarios replace them ([tests.md](tests.md#graphical-interface)).
	Their buttons have a Qt role, so that Enter and Escape answer them.
- A drop of files from the file browser goes through `machincast.interface.drop.FileDrop`: it is always accepted as a **copy**, never as a move, which the browser would complete by deleting the original ([#96](https://github.com/dascritch/machincast/issues/96)).
	A change of drag-and-drop mode of a list cuts its drops: call `accept()` again.
	The sound files of a drop are sorted through `card.sound_files`, and a file not yet in the database becomes a `preview` sound through `Card.save_file`, in the transaction of « Save » only.
- A list with an adjustable order (sequential bank, sequence) is reordered by drag and drop **and** by « ↥ Move up » and « ↧ Move down » buttons, for the keyboard.
	These buttons move all the chosen rows together, by one rank, keeping their order, through `machincast.interface.reorder` ([#527](https://github.com/dascritch/machincast/issues/527)); they are inactive when one of them is already at the edge.
	« Save » of a card has a green border when it is active (`card.SAVE_OUTLINE`), set on a frame around the button (`card.SaveOutline`): a style sheet on the button itself redraws it without recomputing its width, and its text gets eaten.
	Its rows are not dropped into each other.
	The buttons that act on a row only serve a chosen row.
- A text of the interface says what the code does, in each language ([#975](https://github.com/dascritch/machincast/issues/975)): changing a behaviour also means reading again the tooltips and the explanations that speak of it.
	A menu entry is quoted as the menu writes it, « Maintenance → Export the database… »: a scenario of [`language.feature`](../../../tests/features/language.feature) checks that it exists.
- The screens are drawn with Qt Widgets Designer and compiled by `pyside6-uic` ([CONTRIBUTING.md](../../../CONTRIBUTING.md)).
	The class of the screen receives the connection to the database, its paths and a `Clock` (`machincast.clock`): its scenarios open it with pytest-qt, off the screen of the computer, on the test database and a real state socket ([tests.md](tests.md#graphical-interface)).
- `Machin_interface` connects to the database before opening its screen, and only imports PySide6 afterwards: the help and the configuration errors require no graphical display.
	An unreachable database, or an account without privilege, opens the `UnreachableDatabaseWindow` error window, which refers to the installation document, in the language of the session ([PR #106](https://github.com/dascritch/machincast/pull/106)), only if `available_display()`: never on the `offscreen` platform of the tests, and never without a display, where Qt would stop short.
- The calendar (`machincast.interface.calendar`, [#36](https://github.com/dascritch/machincast/issues/36)) does not go back before the expiry duration of the preferences (`preferences.retention`, [#269](https://github.com/dascritch/machincast/issues/269)), and reads nothing from before.
	It computes no grid rule, not even for a deleted event, whose occurrences `grid.plan` bounds at its deletion, nor for a skipped session ([#273](https://github.com/dascritch/machincast/issues/273)), which `grid.plan` marks (`Planned.skipped`) and `grid.sessions` lists; skipping or restoring a session always asks Machin player to read the grid again (`modified_grid`): the occurrences and what plays of them come from `machincast.shared.grid.plan`, which shares with `active_event` the choice of the event on air (`_winning`).
	It is drawn through `paintEvent`; its blocks and its bands have their rectangle (`Grid.rectangle`, `Header.rectangle`), where the scenarios click, double-click and hover: never a position hard-coded in a test.
	The fallback has neither block nor box, but its airplay has its colour (`COLOURS[Priority.FALLBACK]`) and is always shown (`Calendar._shown`, [#413](https://github.com/dascritch/machincast/issues/413)).
- **A `QPainter` is always opened by `with QPainter(…) as painter:`** ([#413](https://github.com/dascritch/machincast/issues/413), checked by `base.feature`): an exception in a `paintEvent` left its painter open (« QBackingStore::endPaint() called with active painter »); under Wayland, the next drawing of the window crashed the interface with a SIGSEGV in Qt (`QWaylandShmBackingStore`).
	The `with` closes it even on an exception.
- Every table of the interface (QTableView, QTreeView and their variants) has its `Columns` ([#207](https://github.com/dascritch/machincast/issues/207)), under a view name of its own, added to `VIEWS` of `tests/interface/test_columns.py`: never the `ResizeToContents` mode, which ignores the content under a hidden vertical header and forbids widening a column.
	`Columns` only counts as manual a resize done with the mouse button held down on the titles: Qt also resizes by itself.
	The tests and `Machin dev-screenshots` keep the views in their own file (`columns.FILE`), never in that of the account.
- The global search (`machincast.interface.search`, [#27](https://github.com/dascritch/machincast/issues/27)) searches in a single query (`queries.search.FOUND_LIST`), its pattern bound only once through a `WITH`: the `%(name)s` notation is refused by the foundation.
	Accents are removed in the database by `translate()` before `lower()`, which cannot always lower an accented capital; any letter added to `ACCENTED` is also added, at the same rank, to `WITHOUT_ACCENT`.
	Its tab is unique and closes, like the calendar; it requests a card through its `opened(kind, identifier, name)` signal, like the On air tab.
- The simulation screen (`machincast.interface.simulation`, [#37](https://github.com/dascritch/machincast/issues/37)) simulates nothing itself: it launches `Machin_player --simulation` in a child process, with `--directory` on its temporary directory, and reads its CSV back.
	The scenarios replace `simulation_command` by `tests/simulation_fixtures.py`, which simulates on the test database: the production database of the test configuration does not exist, and must never be reached.
	A temporary directory that it erases carries the justification of `machincast.protection.MARK`.
- The interruptions of the « Broadcast » menu (`machincast.interface.interruption`, [#104](https://github.com/dascritch/machincast/issues/104)) follow `StateClient.received_state`: `proposer` decides, from the received state alone, what is active.
	The interface only writes on the state socket through `StateClient.send`, and only the lines of `machincast.player.state` (`interruption_request`, `insertion_request`…).
	The « Broadcast » menu and the right clicks of the On air tab gather these actions in the submenus of `interruption.OnAirMenu` ([#530](https://github.com/dascritch/machincast/issues/530)): a new action on the air takes its place there, with its icon, never an emoji.
- Every typed text that enters the database (names, artist, title, music metadata) goes through `machincast.conformation.conform` ([#108](https://github.com/dascritch/machincast/issues/108)), in `_write` as in what the card compares (`_inputs`); never a path nor an address.
- The service is controlled through systemd and polkit, never through sudo ([#25](https://github.com/dascritch/machincast/issues/25)): `systemctl start|stop machincast.service` in a `QProcess` (`machincast.interface.control.Control`), never awaited in the thread of the interface, since the polkit agent can ask for an authentication for a long time.
- The settings of the service, the service installed, only open to editing after `pkcheck` of the `org.machincast.service-settings` action, likewise in a `QProcess` (`machincast.interface.administrator`); without authorisation, read only ([#603](https://github.com/dascritch/machincast/issues/603)).
	The state is read through `machincast.service.read_state` (`systemctl show`, without privilege), at launch, at the opening of the « Broadcast » menu and after each command; never in a loop.
	The name of the unit comes from `machincast.service.UNIT`, which `machincast.installation` shares.
	Without the service, the menu controls a trial broadcast, never called « simulation » (a word reserved for `Machin player --simulation`): starting launches `bin/Machin player` in a detached terminal (`launch_in_terminal`); stopping sends `SIGTERM` to the pid that answers on the state socket (`StateClient.player_pid`, `SO_PEERCRED`), never to a pid noted at launch, that of the terminal.
	The scenarios replace systemctl and the terminal by scripts at the head of the PATH, and the trial broadcast by a separate process.
- The on-air and pre-listen sound cards, and the output type, are chosen through a single block, `machincast.interface.sound_cards.SoundCards`, in the preferences as at the first launch ([#339](https://github.com/dascritch/machincast/issues/339)): never another list of cards.
	It receives the state of the broadcast service (`service.read_state`, read by the window that opens it), never read again in a loop.
	Its test sound changes state through `states.Pilot`; the scenarios replace its output (`sound_cards.output_factory`) by a dummy output.
	Every button or menu entry that launches a pre-listen is set through `display.set_preview`, which greys it out when the pre-listen is on the dummy output; the main window itself refuses to open a disabled pre-listen.
- The pre-listen must use another output device than the playing binary: the configuration refuses it, and the output choice of the pre-listen window greys out that of the air, and refuses it if it is chosen otherwise than with the mouse ([#116](https://github.com/dascritch/machincast/issues/116), [#29](https://github.com/dascritch/machincast/issues/29)).
	A single pre-listen window (`MainWindow.preview`); its player (`machincast.interface.preview.Player`) is polled by a Qt timer, never awaited, except the end of a change of state before a seek (half a second at most).
	On the dummy output, the pre-listen plays at the pace of real time (`sync`), so that the scenarios see its position move forward; they replace the devices of the computer (`audio.devices`).
- Timeline of the pre-listen ([#224](https://github.com/dascritch/machincast/issues/224), `machincast.interface.timeline`): what the air will do with a file is computed by the functions of the broadcasting (`fades.put`, [#234](https://github.com/dascritch/machincast/issues/234), `crossfade`, `envelope`), never by a copy of their rules.
	The waveform is computed in its own GStreamer pipeline, polled by the timer of the window and never awaited, stopped at the change of sound and at closing.
	That of the live, in the on-air monitor ([#531](https://github.com/dascritch/machincast/issues/531)), is drawn on the fly from the levels that the playing collects (`LiveWave.add`), without another pipeline; its columns (`LiveWave.columns`) are checked without reading pixels.
	What is computed (`Plan.areas`, `Timeline.columns`, `Timeline.tooltip_to`) is computed apart from the drawing, so that the scenarios check it without reading pixels.
- Airplay ([#244](https://github.com/dascritch/machincast/issues/244)): the On air tab and the Airplay tab read the airplay through `read_airplay`, and make its cells through `play_cells` and `play_items`: a column added is added to both, and to the exports (`export_airplay`).
	The tab is read again on the `reread_airplay` signal of the On air tab, never in a loop; it disconnects from it when it closes.
	An export goes through `protection.check_writing`.
- Table of the sounds of the On air tab ([#228](https://github.com/dascritch/machincast/issues/228), [#617](https://github.com/dascritch/machincast/issues/617)): a single `sounds_table`, on `AIRPLAY_COLUMNS`, gathers the upcoming sounds and the airplay; the `ITEM` role of its cells and `LOCATION` of its first column make double-click and context menu go through the same paths for all its rows (`_open_cell`, `sounds_menu`), and `KIND` says the sort of each row; the cells of a sound on air carry their playing colours in their `BackgroundRole` and `ForegroundRole` roles (`_on_air_colours`, [#793](https://github.com/dascritch/machincast/issues/793)), not in a delegate.
- A time left or a countdown of the interface is written in a cartouche (`machincast.interface.cartouche`, [#793](https://github.com/dascritch/machincast/issues/793)): on a timeline, `cartouche.paint`; alone, the `Cartouche` widget.
	It only reads the state socket, never the database.
- Timelines of the On air tab ([#230](https://github.com/dascritch/machincast/issues/230)): the same `Timeline`, not interactive.
	The plan of a sound is read with the bank that provided it (`read_plan`), whose rules go through the functions of the broadcasting; it is read once per sound and per bank, never at each state of the socket.
	A waveform is computed once per sound and per file, and only those of the two sounds shown remain.
- A file added by hand is recorded in the `preview` state: the indexer will decode it; a stream is recorded `active` ([#69](https://github.com/dascritch/machincast/issues/69)).
	A file added from the list of sounds is checked at once by `machincast.interface.check.Checker`, in a separate thread, with the code and the role of the indexer ([#30](https://github.com/dascritch/machincast/issues/30)): a decoding never takes place in the thread of the interface.
	The thread touches no widget; it relays its end through a signal.
- The menu bar has the « File », « View », « Tabs », « Table », « Broadcast », « Plugins », « Maintenance » and « Help » menus (`MainWindow._fill_menus`, [#117](https://github.com/dascritch/machincast/issues/117)).
	« Help » starts with the help of the displayed tab ([#534](https://github.com/dascritch/machincast/issues/534), `machincast.interface.tab_help`): a new kind of tab has its entry in `tab_help.KINDS` and its page in `doc/fr/utilisateur/aide` and in `doc/en/utilisateur/aide`, and a new element of a screen its numbered line in the page of its tab, by its Qt object name or its attribute, as an HTML comment after the name, in both languages: the interface in English reads the English pages, which have the same elements under the same numbers ([#769](https://github.com/dascritch/machincast/issues/769)); their text is translated again at the release.
	A modified help page, or a screen whose elements move, is followed by `bin/Machin dev-screenshots`, which redoes the annotated image; `tests/features/tab_help.feature` checks that each named element is found in the tab.
	« Table » ([#528](https://github.com/dascritch/machincast/issues/528)) is `machincast.interface.table_menu.TableMenu`: it finds the actions of a list through `clipboard.handlers`, which `clipboard.shortcuts` registers, and the table of the tab through `columns.of_widget`; its shortcuts are only recalled as `WidgetShortcut`, to remain those of the list that has the focus.
	An upcoming function has its entry there, inactive, with a tooltip that gives its ticket (`_upcoming`): enabling it is part of its ticket.
	A shortcut held by a `QShortcut` of the window, rather than by the button it triggers, is attached to this button through `key_hints.attach`, to be shown as an overlay when Ctrl or Alt is held ([#529](https://github.com/dascritch/machincast/issues/529)).
	« Quit » goes through `close()`, never through `QApplication.quit()`, so that the modified cards are asked about.
	The web browser opens through `dialogs.open_page`.
	Refreshing (F5, [#148](https://github.com/dascritch/machincast/issues/148)) goes through `Card.refresh`: never a reread of a modified card without the question about its changes.
	The date of the version is read by git in the installation repository (`machincast.interface.version`), never in a file written at installation.
- The reindexing of the « Maintenance » menu launches `Machin_indexer --window` in a detached process (`machincast.interface.indexer.launch_detached`, [#38](https://github.com/dascritch/machincast/issues/38), [#120](https://github.com/dascritch/machincast/issues/120)): never in a thread of the interface, which would have to wait for it to close.
	The interface only follows the life of the process (`active_process`), one per mode (`MainWindow.launched_indexings`): a quick indexing and a full audit can run together, the entry of a mode stays greyed out as long as its own runs, and the database maintenance as long as one of the two runs ([#401](https://github.com/dascritch/machincast/issues/401)).
	In the process of the indexing, the log window (`machincast.interface.indexing_log.LogWindow`) runs the code of the indexer (`indexer`) in a separate thread; its lines (indexed sounds, anomalies, summary) are collected by a `logging.Handler` on the `machincast.indexer` log.
	Closing this window during the indexing asks whether to stop it.
	The window of the interface waits for the end of a check of added files before closing.
- Every field of a sound typed by hand is added to `sounds.edited_fields`: its column name, or `music_metadata.<key>` for a key of the music metadata.
	The state is never added: the indexer must be able to set a sound to `corrupt` and take it out of it ([#28](https://github.com/dascritch/machincast/issues/28)).
- Refuse at input the overlap of two events of the same priority: `machincast.shared.grid.overlap`, which follows the rules of the grid ([#32](https://github.com/dascritch/machincast/issues/32)), with the time of the clock as `depuis`: a past overlap blocks nothing ([#271](https://github.com/dascritch/machincast/issues/271)).
	The card checks it after the writing of the sections of the plugins (`Card._check_written`), on the grid read again in the transaction of the saving: what a plugin sets, like the rhythm of a spaced event, counts there ([#712](https://github.com/dascritch/machincast/issues/712)).
	An occurrence rule is written in `machincast.shared.grid`, never in the interface.
- When editing an event, warn when a « do not repeat » bank is called right after itself, including the last row before the first of an event that loops, and at the edges of a sequence: `machincast.shared.no_repeat.ignored_calls_to_edges` gives the rows that will be skipped.
	The warning does not prevent saving ([#63](https://github.com/dascritch/machincast/issues/63), [#32](https://github.com/dascritch/machincast/issues/32)).
- The ordered list of the elements of a sequence or of an event is `machincast.interface.items.ItemList`, common to both cards.
- Collapsible frames ([#190](https://github.com/dascritch/machincast/issues/190)): `machincast.interface.expandable.make_expandable` moves the layout of the frame into an inner container, the only one that hides; what the card itself hides is checked through `isHidden()`, not through `isVisible()`, which depends on the folding.
	A frame remembered for the account passes a `retain` function, called only when the user expands or collapses it, never at opening ([#223](https://github.com/dascritch/machincast/issues/223)).
	A background check is done in a thread, with the role of the indexing, and is announced by a signal relayed into the thread of the interface (`FullCheck`, like `Checker`).
- Actions on a selection ([#114](https://github.com/dascritch/machincast/issues/114)): `machincast.interface.groups` holds each action (text, question, execution in SQL); the list builds the menu and emits `requested_action`, the window has the banks chosen, confirms and executes, to avoid `lists` depending on `dialogs`.
	An action returns the sentence of the status bar according to what really changed (`RETURNING`), never according to the selection.
	In the card of a bank, a chosen state is only a change of the card, written at saving.
- Duplication ([#130](https://github.com/dascritch/machincast/issues/130)): a copy is a new card (`identifier` at `None`) that reads the copied element (`Card.model`, through `Card.lu`); it never writes the original.
	Its elements are loaded as new rows (`ItemList.load(…, copies=True)`), and `ItemList.write` only moves a row of the element it saves.
	What each card copies is said in its docstring and in [§ 8.14](../spec.md#814-duplication) of the spec.
- Every deletion of an element goes through a confirmation that lists the lists where it appears (`deletion.question`).
- A card saved, deleted or restored asks Machin player to read the grid again ([#266](https://github.com/dascritch/machincast/issues/266)): `BroadcastControl.modified_grid` (`window.broadcast`), connected to `Card.saved` and `Card.deleted` of each card; it is the broadcasting that decides, through its fingerprint of the grid, whether the air is changed by it.
	Every new write of the grid outside a card sends the same request, like the calendar for a skipped session.
- Sequences ([#99](https://github.com/dascritch/machincast/issues/99)): a sequence has an internal name, a public name and a hiding, and a list of sounds and banks, never another sequence.
	An empty sequence is saved, with a warning in its card, and its row is flagged as an anomaly in the list of sequences (`Line.anomaly`, [#138](https://github.com/dascritch/machincast/issues/138)); the broadcasting skips it.
	An empty event is saved likewise, with a warning according to its priority (`lists.EMPTY_EVENT`), and its row is flagged as an anomaly in the list of events ([#140](https://github.com/dascritch/machincast/issues/140)).
	It is placed as an element of an event (`event_items.sequence_id`).
	A bank also has a public name (`banks.public_name`), in its details screen ([#31](https://github.com/dascritch/machincast/issues/31)).
	The warning of the ignored calls of a « do not repeat » bank also holds for the list of a sequence, without loop (`ignored_calls`).
	At saving, a row that stayed in the list keeps its identifier in `sequence_items`: the broadcast history designates it to resume the sequence ([#112](https://github.com/dascritch/machincast/issues/112)).
- Deleting a sound, a bank, a sequence or an event deletes its row in the database, never a file nor a directory ([#96](https://github.com/dascritch/machincast/issues/96), [#33](https://github.com/dascritch/machincast/issues/33)): the interface neither deletes, renames, moves nor writes any sound file.
	See [developpement.md](developpement.md#sound-files).
	The deletion goes through `machincast.interface.deletion`, after a confirmation that says where the element appears; the foreign keys do the rest.
- The lists of a sequential bank, of a sequence and of an event are reordered by drag and drop.
- If no background programming exists, create one again, permanent and empty: `machincast.interface.background_programming.guarantee`, after the deletion and after the saving of an event ([#39](https://github.com/dascritch/machincast/issues/39)).
	At launch, it is recreated automatically (`MainWindow.offer_to_launching`); the first steps of a new installation are those of Machin prepare ([#372](https://github.com/dascritch/machincast/issues/372)), which replaced the suggestions window ([#119](https://github.com/dascritch/machincast/issues/119)).
	A modal window at launch goes through `dialogs`, so that the scenarios replace it, including when they launch `Machin_interface` in the process of the tests.
- Plan for the absence of VU meter (ALSA output) and the absence of duration (streams).
- On-air VU meter ([#24](https://github.com/dascritch/machincast/issues/24)): `machincast.interface.monitor` reads the monitoring port of the on-air device, never the socket nor Machin player; `monitor_source` is its only factory, shared with the on-air monitor.
	The `machincast.interface.vu_meter.VuMeter` widget is the only VU meter of the interface, vertical in the On air tab, horizontal in the pre-listen, the audio inputs and the plugins.
	Its levels are read by `vu_meter.reading`, the VU and the peak of each message of the `level` element, always given together to `VuMeter.display` ([#796](https://github.com/dascritch/machincast/issues/796)).
	Its layout (`VuMeter.arrangement`, `captions`) is computed apart from its painting, so that the scenarios check where the channels, the scale and its numbers are, without reading pixels.
	The thresholds of the lights are constants of `monitor`, which the scenarios shorten; on the dummy output, the port is `monitor.DUMMY_SIGNAL`, a test signal that the scenarios choose; on the « dummy output » entry of a PipeWire or PulseAudio output, it is the virtual card where Machin player plays the air (`Audio.monitored_on_air`, [#400](https://github.com/dascritch/machincast/issues/400)): the port and the link of the on-air monitor are always taken from `monitored_on_air`, never from `on_air`.
	Every capture pipeline stops when its screen closes.
	A single monitoring port waits at a time: as long as the stopped port has not released its device (`Pilot.released`), no other opens; an audio server that no longer answers otherwise held a thread, a pipeline and their descriptors at each attempt ([#346](https://github.com/dascritch/machincast/issues/346)).
	The sleep of the session (lock, screen saver) is read at the `ActiveChanged` signal of `org.freedesktop.ScreenSaver`, on the session bus, through `machincast.interface.screen_saver.ScreenSaver`, never by polling in a loop: it pauses the on-air monitor (`Monitor.pause`, `Monitor.resume`).
	The scenarios give a separate session bus (`screen_saver.bus`), a `dbus-daemon` launched for them.
	Under PipeWire, the air is listened to through a `pw-link` link (`machincast.interface.binding`), never by replaying its capture: every link made by the pre-listen is undone at its pause, at its stop and at its closing.
	The scenarios replace `pw-link` by a script that notes its calls (`binding.COMMAND`).
- A long work (test of a stream) never blocks the interface: GStreamer works in its threads, and a Qt timer polls its bus (`machincast.interface.stream_trial`).
- The state of a GStreamer pipeline is never changed in the thread of the interface: opening or closing a device can wait for the audio server, without limit.
	Only `machincast.interface.states.Pilot` calls `set_state`, in the thread of its own pipeline; a scenario of [`blocked_devices.feature`](../../../tests/features/blocked_devices.feature) checks it ([#259](https://github.com/dascritch/machincast/issues/259)).
	What must follow a change of state waits for it through `Pilot.wait`, never without a timeout.
- A stream offers its fallback event among the events of `fallback` priority only, or none (the background programming); a fallback event is entered neither with dates, nor with days, and does not appear in the calendar view ([#16](https://github.com/dascritch/machincast/issues/16)).
- The card of a sound reads its file (size, dates), without ever opening it for writing ([#125](https://github.com/dascritch/machincast/issues/125), [#96](https://github.com/dascritch/machincast/issues/96)): `stat`, and `stat --format=%W` for the creation date, which Python does not give under Linux.
- Preferences ([#145](https://github.com/dascritch/machincast/issues/145)): `machincast.interface.preferences` holds those of the session (`crossfades`, `define`), which the main window receives from the configuration and replaces at saving; a card reads them at its construction, before its first read, so that a change of step does not mark it modified.
	A crossfade field is set through `set_according_to_preferences`, and filled through `display`, which keeps a value longer than the maximum duration; in the card of a sound, it is a slider (`machincast.interface.slider.DurationSlider`, [#223](https://github.com/dascritch/machincast/issues/223)), which has the same methods and is read and written in seconds like the number field.
	The preferences are written with tomlkit, which keeps the comments of the configuration file; they are never written with `tomllib`, which only reads.
- Silence detection ([#146](https://github.com/dascritch/machincast/issues/146)): the card of a sound shows, in its « Transition » frame, the `detection_silences` box and the detected silences of a file only, to be checked like the crossfades (unchecked: `NULL`), and refuses typed silences that would leave nothing of the sound; they enter `edited_fields` like the other fields.
	The silence threshold is set in the preferences, « Audio » page, and written in the `[silences]` section of the configuration file; the main window receives it from the configuration (`silences`).
- A list can count thousands of rows: a pass over all its rows (marks, tooltips, icons) only touches the rows that change, and only notifies the view once, signals of the model blocked during the pass then a single `dataChanged`; a column in `ResizeToContents` otherwise recomputes its width over the whole list at each changed row, and the interface freezes ([#194](https://github.com/dascritch/machincast/issues/194)).
- A function connected to `rowsInserted` or `rowsRemoved` that reads all the rows again does not run at each row of a mass removal (emptying the list, removing a selection): `BankCard._in_bulk` suspends it and calls it once at the end.
	Emptying a list of 30,000 rows ran it 30,000 times, and the saving of a bank, which reads its card again, took 472 s ([#383](https://github.com/dascritch/machincast/issues/383)).
	Do not block the signals of the model for a removal or an emptying: the view would no longer know which rows exist.
- The icon of the application ([#111](https://github.com/dascritch/machincast/issues/111)) always goes through `machincast.interface.application.identify`, which falls back on the MachinCast icon for an unreadable or missing image.
	A changed icon rewrites the shortcuts already installed through `machincast.shortcut.rewrite`, which never creates any; the chosen image is neither copied nor modified.
	The tests isolate the applications menu and the desktop (`sample_shortcuts` fixture).
- A kind is always shown with its icon, `machincast.interface.icons.icon_of` ([#215](https://github.com/dascritch/machincast/issues/215)): tabs (`TabManager.add_tab`, `screen_category`), menus, tables that name a kind.
	A new icon is a monochrome SVG of `src/machincast/interface/icons/`, which only draws in `currentColor`, added to `icons.FILES` and to the scenario of `icons.feature`.
	Never an icon taken from the web: it is drawn for MachinCast.
	A `.ui` never sets a theme icon (`iconset theme`) for a kind: it is set in the code, and `icons.feature` lists the only theme icons allowed.
- A card refuses a saving through `Refusal(message, *fields)`, which names the fields at fault, in the order of the card: the error is shown at the top, on the red border, and their label is preceded by ⚠️ ([#270](https://github.com/dascritch/machincast/issues/270)).
	Every error of a card goes through `Card.flag_error`, never through `Card.message`, which only says what informs.
- Every table, tree or list has `alternatingRowColors` ([#412](https://github.com/dascritch/machincast/issues/412)): in the `.ui`, or through `setAlternatingRowColors(True)` for a view created in the code.
	`zebra.feature` checks the `.ui` files and the views of the window.
	The alternating background comes from `machincast.interface.zebra`: never a background colour set by hand on the rows.

- **Size of the classes** ([#440](https://github.com/dascritch/machincast/issues/440)): `MainWindow` is only the window.
	The tabs (opening, order, shortcuts, menu, remembered tabs) are in `TabManager` (`interface/tab_manager.py`, `window.tab_manager`), the control of the broadcast service in `BroadcastControl` (`interface/broadcast_control.py`, `window.broadcast`).
	A new responsibility of the window takes its own class, which holds a reference to the window, rather than growing `MainWindow`.
- **Queries** ([#442](https://github.com/dascritch/machincast/issues/442)): a Qt class writes no query.
	It calls a function of the module of the entity in `machincast.interface.queries` (see [base-de-donnees.md](base-de-donnees.md#where-to-write-a-query)).
	What the interface shares with the broadcasting is in `machincast.shared`, never imported from `machincast.player.broadcast` nor from `machincast.player.engine`.

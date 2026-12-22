# Rules — Development

To read before any change of code.

## Work cycle

1. Each feature starts from a GitHub Issues ticket, on a branch taken from `preprod` ([Branches](#branches)).
2. If no ticket exists, **do not create it alone**: propose a title and a description in the user story format, then wait for the ticket to be created together.

	```
	En tant que <rôle>,
	je veux que <comportement>,
	afin que <bénéfice>.
	```

3. Write the BDD scenario first (see [tests.md](tests.md)), see it fail, then implement (TDD).
4. One feature = one associated test + one commit linked to the ticket, then one commit per fix ([Fixes to an open PR](#fixes-to-an-open-pr)).
5. Update the Markdown documentation in `/doc` in the same commit.
6. Check the [definition of done](#definition-of-done) before asking for the review.

## Branches

Three protected branches, without direct commit ([#480](https://github.com/dascritch/machincast/issues/480)):

| Branch | What it carries | What enters it |
| --- | --- | --- |
| `preprod` | The finished tickets, waiting for the next release. | The PRs of the ticket branches. |
| `qualif` | The release candidate, which runs on air for a week. | One PR from `preprod` to `qualif`, per release; the PRs of the fixes of the qualification. |
| `main` | The last published version, tagged. | One PR from `qualif` to `main`, after the qualification week. |

- **A ticket** starts from `preprod`, on a `dev/<number>-<subject>` branch, and comes back to it through a PR.
	Its PR only runs the scenarios of the ticket, never the full suite ([Which tests to run](tests.md#which-tests-to-run)).
- **A release candidate** goes from `preprod` to `qualif` through a PR, which comes with the full suite, the documentation up to date, its English translation and its redone screenshots ([Publishing a version](../developpement/release.md)).
- **The qualification** lasts a week: the release candidate runs on air from `qualif`.
	A defect found during this week is fixed by a ticket whose branch starts from `qualif` and comes back to it: the release candidate takes on no new feature from `preprod`.
	Its branch is called `fix/<number>-<subject>`, and its PR, towards `qualif`, only runs the scenarios of the ticket, like that of a ticket towards `preprod` ([#491](https://github.com/dascritch/machincast/issues/491)).
	The release candidate being already translated, its documentation is updated in French **and** in English, `doc/en` and the first-level documents included, and the ticket is added to the section of the version in `RELEASE.fr.md` and `RELEASE.md`.
	The fix then comes back to `preprod` through a PR from `qualif` to `preprod`, and the week starts again.
	Then a PR from `qualif` to `main` delivers it, and it is tagged on `main`.
- **Between protected branches**, the PRs from `preprod` to `qualif`, from `qualif` to `main` and from `qualif` to `preprod` are merged with a merge commit, « Create a merge commit » on GitHub, never with « Rebase and merge »: the commits keep their identifiers from one branch to the next, and a fix of the qualification comes back to `preprod` without bringing back those of the release twice ([#491](https://github.com/dascritch/machincast/issues/491)).
	The PRs of a ticket, towards `preprod` or towards `qualif`, can be merged as before.

## Definition of done

A ticket is only finished if:

- its BDD scenarios were written first, seen failing, then passing;
- `bin/Machin dev-test --scenarios` passes, with the features of the ticket and those that use its modules, plus `wrapper` if the wrapper, `install.sh` or the configuration changes; the PR says which ran ([Which tests to run](tests.md#which-tests-to-run), [#408](https://github.com/dascritch/machincast/issues/408)).
	The full suite falls to the « Tests, code review and performance » ticket, every 10 closed tickets, and to the PR of each release candidate, from `preprod` to `qualif` ([Branches](#branches));
- its functions and its external actions are documented for humans ([#71](https://github.com/dascritch/machincast/issues/71)): everything a user or an administrator sees or triggers, that is the commands, options and return codes, the configuration keys, the files produced, the messages shown and the effects on the system (database, log, audio output, sound files); every added page is in the `README.md` index of its guide ([#74](https://github.com/dascritch/machincast/issues/74));
- the specification and the development rules are up to date.

The documentation for humans goes into the guide of its audience ([#128](https://github.com/dascritch/machincast/issues/128)), updated in the commit of the ticket, distinct from the specification and from these rules:

- **On-air team**: the [on-air guide](../utilisateur/README.md), `doc/fr/utilisateur`: the on-air trade and the graphical interface, in simple words, without a command to type, nor technical detail (configuration key, socket, path of a produced file), nor ticket or PR ([#975](https://github.com/dascritch/machincast/issues/975)).
	The guide of a plugin, `plugins/<name>/doc`, follows the same rule; its technical details go into its `README.md`.
	A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks it.
	A new or changed screen has its screenshot, redone by `Machin dev-screenshots` ([Development computer](../developpement/poste.md#screenshots-of-the-on-air-guide)) and reviewed before being delivered.
- **Administrator of the computer**: [`INSTALL.md`](../../../INSTALL.md) for the installation, and the [administration guide](../administration/README.md), `doc/fr/administration`, for the commands, their options and exit codes, the configuration, the files produced, the messages and the permissions.
- **Developer**: the [development guide](../developpement/README.md), `doc/fr/developpement`, the specification and these rules.

**Languages** ([#352](https://github.com/dascritch/machincast/issues/352), [#355](https://github.com/dascritch/machincast/issues/355)): the French documentation is the source, the one a ticket updates.
The first-level documents (`README.md`, `INSTALL.md`, `TROUBLESHOOTING.md`, `CONTRIBUTING.md`, `RELEASE.md`) are in English, each with its French source, `*.fr.md`; each leads to the other through a link at the top.
`doc/` has one directory per language: `doc/fr/`, the source, and `doc/en/`, its translation.
`doc/en/` translates all the pages of `doc/fr/`, under the same names ([#764](https://github.com/dascritch/machincast/issues/764)): the [on-air guide](../utilisateur/README.md), the [administration guide](../administration/README.md), the specification, the architecture, these rules and the development guide; their screenshots are those of `doc/en/captures`, in English ([#766](https://github.com/dascritch/machincast/issues/766)), and their other images remain those of `doc/fr/`.
A plugin likewise has its `README.en.md`, and a `<guide>.en.md` next to each guide of its `doc/` directory.
An English document leads to the English pages, never to the French pages.
A ticket only updates the French sources; the English translation, of the first-level documents, of `doc/en/` as of the plugins, is only redone when preparing a release ([Publishing a version](../developpement/release.md)).
A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks the two versions of each first-level document, of each page of `doc/` and of each page of a plugin, and their links.
`doc/` only has language directories; a file common to all languages, like the banner of the README (`doc/banner.jpg`), stays at its root ([#461](https://github.com/dascritch/machincast/issues/461)).

**Language of the code** ([#359](https://github.com/dascritch/machincast/issues/359)): the names of the code and of the tests are in English — packages, modules, classes, functions, variables, `.ui` files and their `objectName`, names of the test files and of the `.feature` files, keys and values of the formats exchanged between programs (state socket, `music_metadata`, configuration).
The vocabulary follows that of the schema ([#358](https://github.com/dascritch/machincast/issues/358)): sonore → `sound`, banque → `bank`, événement → `event`, élément → `item`, fil musical → `background_programming`, secours → `fallback`, pré-écoute → `preview`, antenne → `on_air`, fiche → `card`, frise → `timeline`, blanc → `dead_air`.
The comments and the docstrings remain in French, written like the source documentation, as does the text of the scenarios (`# language: fr`).
The texts shown to the user are written in English and translated ([messages and translations](#messages-and-translations)).
A name that starts with `test` is reserved for the tests, which pytest collects: a tool of the tests is called `sample_…`.

**One sentence per line** ([#445](https://github.com/dascritch/machincast/issues/445)): the specification, `doc/fr/spec.md`, and these rules, `doc/fr/regles/*.md`, are written one sentence per line, so that a diff only shows the changed sentence.
The continuation of a list item is indented by one more tab than its dash; a single line break does not change the rendering.
A title, a table row and a code block stay in one piece.
The files, their titles and their anchors do not change.
A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks it (`tests.markdown.sentence_ends`, which cuts neither in code, nor in a link, parentheses or quotes, nor after an abbreviation or a number), and that no line exceeds 2,000 characters.

The same function can appear in two guides, each for its audience: the Simulation tab in the on-air guide, `Machin player --simulation` in the administration guide.
The scenarios of [`guide.feature`](../../../tests/features/guide.feature) fail when an option of a program is missing from the administration guide, or a state of a sound, a check verdict or a metadata key from the on-air guide ([#74](https://github.com/dascritch/machincast/issues/74)); those of [`screenshots.feature`](../../../tests/features/screenshots.feature), when a screenshot is missing, or is not cited.

The PR description template ([`.github/pull_request_template.md`](../../../.github/pull_request_template.md)) takes these points up as checkboxes, among which « documentation humaine à jour », checked before the review request.
A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks that this section, the reference of `AGENTS.md` and the checkbox of the PR template exist.

## References to tickets and PRs

Every reference to a ticket or to a PR is a link, never a bare number:

- in Markdown: `[#51](https://github.com/dascritch/machincast/issues/51)` or `[PR #56](https://github.com/dascritch/machincast/pull/56)`;
- in a code comment, a docstring or a message: the full URL, for example `https://github.com/dascritch/machincast/issues/51`.

The [on-air guide](#definition-of-done) and the guides of the plugins cite none.
A scenario ([`tests/features/references.feature`](../../../tests/features/references.feature)) refuses bare references, everywhere, migrations included.

## Commit messages

Conventional Commits format.
Under the first line, after an empty line: the URL of the ticket, then on the next line the title of the ticket.

```
feat(lecture): bascule immédiate sur un événement prioritaire

https://github.com/dascritch/machincast/issues/123
Bascule sur un événement de priorité supérieure
```

Usual scopes: `lecture`, `indexation`, `interface`, `wrapper`, `db`, `install`, `doc`.

## Fixes to an open PR

A fix to an open PR, asked for in review or found afterwards, is a **new commit** ([#131](https://github.com/dascritch/machincast/issues/131)).
The reviewer thus sees what changed since their last review.

- Never `git commit --amend`: an already pushed commit is never modified.
- To bring the branch of a PR up to date with its base branch, `preprod` for a ticket, `qualif` for a fix of the qualification (for example after the merge of another PR that touches the same files), `git rebase` onto it, never a merge commit: each commit is replayed as is, and a conflict is resolved in the commit that causes it.
	The branch is then pushed with `git push --force-with-lease`, never `--force`, which would overwrite a commit pushed in the meantime.
- The message follows the format above, linked to the same ticket, with the fitting type: `fix` for a defect, `refactor`, `test` or `docs` for the rest.
	For example:

```
fix(interface): le dépôt d'un fichier sonore n'est accepté que comme une copie

https://github.com/dascritch/machincast/issues/31
Écran de détails d'une banque
```

## Code style

- Python for the whole project, strictly typed: `mypy --strict` must pass.
- Linter and formatter: ruff.
- Never `print`: messages go through `logging`, with one log per module (`logging.getLogger(__name__)`).
	An unexpected error caught is logged through `log.exception`, which keeps its traceback: the formatters of `machincast.log` write it under the line ([#574](https://github.com/dascritch/machincast/issues/574)).
	`machincast.log.configured` sends the information to the standard output, the anomalies (`warning`) and the errors (`error`) to the error output; each line starts with the time of its message, in ISO 8601 to the second, with the time offset of the computer ([#253](https://github.com/dascritch/machincast/issues/253)), instead of the name of the executable.
	A scenario of [`base.feature`](../../../tests/features/base.feature) refuses any `print` in `src/` (review of [PR #65](https://github.com/dascritch/machincast/pull/65)).
- Python strings: f-strings (or t-strings), never the `str % value` notation, even indirectly: a log message is an f-string (`log.error(f"base {nom} injoignable : {erreur}")`), a `logging` format is written with `style="{"` ([#73](https://github.com/dascritch/machincast/issues/73)).
	Only exception: the `%s` of the SQL queries, which are values bound by psycopg and not string formatting.
- Bash scripts (wrapper, completion, `install.sh`, bats tests): `set -euo pipefail` for an executable, and shellcheck must pass.
	A variable is always written with braces, `"${RACINE}"` and never `"$RACINE"` ([#73](https://github.com/dascritch/machincast/issues/73)).
- Two scenarios of [`base.feature`](../../../tests/features/base.feature) refuse the `%` notation in the Python of the repository and bash variables without braces.
- Conditions (review of [PR #100](https://github.com/dascritch/machincast/pull/100)): in a condition that chains `and` or `or`, each operand is in parentheses, for example `if (actif is not None) and (last.start is not None) and (self._has_started(actif, last.start)):`.
	A long condition is cut before each `and` or `or`, one parenthesis per line.
- Unrolled code ([#340](https://github.com/dascritch/machincast/issues/340)): the code reads from top to bottom, one statement at a time, without a compact form to unfold in one's head.
  - No conditional expression, `a if b else c`: a default value then an `if`, `evenement = None` then `if identifiant is not None: evenement = read_event(connexion, identifiant)`, or an unrolled `if`/`else`.
  	A value read from the database, which may be absent, is converted through `machincast.conversion`: `text_or_none`, `integer_or_none`, `boolean_or_none`, `duration_or_none`, `list_or_none` ([#187](https://github.com/dascritch/machincast/issues/187)), never through a `_text` function rewritten in the module.
  - No `elif`: a `match`/`case`, a `return` that leaves the function, or an `if` in the `else`.
  - Comprehensions ([#845](https://github.com/dascritch/machincast/issues/845)): a simple comprehension is allowed, with a single `for` and at most one `if`, for example `[s.title for s in sonores if s.active]`.
  	It does not nest in another one, and carries neither several `for`, nor several `if`.
  	An `any()` or an `all()` on a filtering generator, `any(v for v in w if v)`, stays forbidden: an unrolled `for` loop, which decides a boolean.
  	An `any()` without `if`, `any(v for v in w)`, is allowed.
  	A computation that a `lambda` or an `assert` did in one go becomes a named function, which says what it checks (`sound_shown()`, `_apart(cadre, autres)`), or a loop of `assert`s.
  - No `continue`: a subfunction, where a simple `return` says that we move on to the next element, or a condition unrolled around the rest of the loop.
  	A subfunction carries a name that says what it does (`_readable_directory`, `_starts_on`), never a generic name (`handle_x`).
  - A variable carries a name that says what it contains (`kept_lines`, `skipped_days`), never a placeholder name (`chosen_2`, `p_list`).
  - A failure reads from the return type: `Result[T, E]` (`machincast.shared.result`), that is `Ok[T] | Err[E]`, read by `match`, and a forgotten case is reported by `assert_never` ([#845](https://github.com/dascritch/machincast/issues/845)).
  	No chaining (`map`, `and_then`) before a first real use.
- Complexity ([#439](https://github.com/dascritch/machincast/issues/439)): ruff refuses a function of more than 15 paths (`C901`, `max-complexity` of `pyproject.toml`).
	Nested functions count in the one that contains them: a function that declares several is split into module functions or methods, each with a name that says what it does and its data as parameters.
	Do not raise the threshold to let a function pass: split it.
- Signatures ([#441](https://github.com/dascritch/machincast/issues/441)): a call reads without opening the definition.
	A boolean parameter is keyword-only (`*,` before it): `finish_play(connection, play, instant, cut=True)`, never `…, True`.
	Ruff refuses it in `src/` (`FBT001`, `FBT002`).
	Only exception, the parameter of a Qt signal, which Qt passes by its position (a connected slot): `# noqa: FBT001  # signal de Qt…`.
	A `threading.Thread` passes its arguments through `kwargs`, a signal is never connected to a function with a keyword boolean.
	A function that receives more than a handful of playing parameters receives an object: `PlayStart` for `begin_play`, `TrackOptions` for `Engine.play` and `Track`.
- Docstrings and small cleanups ([#443](https://github.com/dascritch/machincast/issues/443)): a public function or method (without a leading `_`) of more than 15 lines has a docstring in French that says what it does, outside the generated code of `interface/ui/`; a scenario of `base.feature` checks it.
	Ruff refuses an assignment to itself (`PLW0127`) and a `subprocess.run` without explicit `check` (`PLW1510`, `check=False` when the return code is read by hand).
	`G004` stays inactive: logs are written as f-strings, never with the `%` notation.
	Dead code, without a caller, is removed, not kept « just in case ».
- These rules hold for all the Python code of `src/` and `tests/`, except the screens compiled by `pyside6-uic`.
	Two scenarios of [`base.feature`](../../../tests/features/base.feature) check them, with examples of accepted and refused code (`tests/style.py`, [#103](https://github.com/dascritch/machincast/issues/103), [#340](https://github.com/dascritch/machincast/issues/340)); the SIM108 rule of ruff, which asks for a conditional expression instead of an `if`, is disabled; the SIM110 and C4 rules of ruff are active.
- **Indentation with tabs**, for accessibility reasons.
	Never convert into spaces.
	In the ruff configuration: `indent-style = "tab"` for the formatter, rule `W191` disabled.
- **No maximum line length** ([#384](https://github.com/dascritch/machincast/issues/384)): the `E501` rule of ruff is disabled, a constraint of editors that no longer applies.
	`ruff format` still cuts the code at 120 characters (`line-length`); a longer docstring, comment or string is no longer refused.
- Resources ([#187](https://github.com/dascritch/machincast/issues/187)): a socket, a file or a process is opened in a `with`, or closed in a `try` whose failure closes it again before raising the error; a GStreamer pipeline ends at `Gst.State.NULL`, and a signal handler that holds its object is disconnected ([#149](https://github.com/dascritch/machincast/issues/149)).
	A buffer filled by a socket has a maximum size.
	A loop that stops on an error first closes what it opened, like the state socket of `Machin player`.
- System commands (`subprocess.run`): always with a `timeout`, and an unexpected answer (empty output, unreadable value) caught as an absence, never by a crash of the screen that asked for it.
	A process launched without waiting for it (`Popen`) is collected afterwards, so as not to leave a zombie.
- HTML ([#736](https://github.com/dascritch/machincast/issues/736)): the Python code writes no HTML; it prepares the values, and a Jinja2 template writes the page, escaped automatically.
	The standalone documents (public page of the broadcasting, simulation, audit of the indexing, export of the Airplay tab) come from `src/machincast/templates/`, extend `document.html.jinja` and take their tables from the macro of `tables.html.jinja`; the pages of the intranet, the hour grid and the style sheets and scripts of the plugins (`assets.html.jinja`) included, come from `src/machincast/webserver/templates/`; a plugin renders its own, those of the `templates/` directory of its package, through `machincast.templating.Templates("<its package>", gettext=t)`, like the schedule by day of « calendar » and the section of « cartwall »; a document model that the user adapts, like those of « push », is a file of the plugin, not a string of the code.
	All these environments are set by `machincast.templating.environment`: automatic escaping, missing variable refused, texts through `_()` and `ngettext()`, which the catalogue collects in the templates.
	Only the rich text of the Qt screens remains HTML in the code.
	A scenario of [`document_templates.feature`](../../../tests/features/document_templates.feature) checks the modules of the documents.
- Vocabulary: « sonore », « banque », « événement ».
	« Playlist » only designates the list exported as .pls, .csv or .html, never an object in the database or on screen.
- The name of the project is always written « MachinCast ».

## Messages and translations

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

## Sound files

**Absolute rule** ([#96](https://github.com/dascritch/machincast/issues/96)): MachinCast never deletes a sound file, whatever the changes to its entry in the `sounds` table (`missing`, `disabled`, `expired` or `corrupt` state, location or tags modified, row erased).
It never renames, moves, replaces or writes into it either: sound files are only read.
Deleting a sound means deleting its row in the database, never its file; deleting a bank means deleting its row, never its directories nor what they contain ([#33](https://github.com/dascritch/machincast/issues/33)).

**Only exception** ([#381](https://github.com/dascritch/machincast/issues/381)): at `install.sh --service`, the bank directories and the added files that are in a home directory, which the broadcast service never reads, are moved to `/home/machincast` if the administrator explicitly accepts it, each time (`machincast.personal`).
Each line that moves them carries the comment `sonore déplacé avec accord :` (`protection.CONSENT_MARK`).
Nothing else ever moves a sound.

**Permissions** ([#381](https://github.com/dascritch/machincast/issues/381)): MachinCast never changes the permissions of a home directory, nor of a system tree (`machincast.access.sensitive_tree`); `install.sh` never runs `setfacl`, `chmod` nor `chown`.

**Uninstallation** ([#430](https://github.com/dascritch/machincast/issues/430)): `install.sh` only removes a directory through `retirer_repertoires`, which keeps the home directory of the sounds, `/home/machincast`, even empty, and any directory that contains a sound file (`EXTENSIONS_SONORES`, those of `protection.SOUND_EXTENSIONS`, whatever the case); it says which ones it keeps.

- No program deletes, renames or replaces a file, except the files that MachinCast creates itself (state socket, temporary files of the outputs, start file of `Machin dev`).
	Each of these lines carries, on the line or the one above, the comment `fichier de MachinCast :` followed by the file concerned.
- A scenario of [`protection.feature`](../../../tests/features/protection.feature) refuses, in `src/`, `bin/Machin` and `install.sh`, any deletion, renaming or replacement without this justification (`machincast.protection.unjustified`): in Python, `.unlink(`, `.rmdir(`, `.rename(`, `os.remove`, `os.unlink`, `os.rmdir`, `os.removedirs`, `os.rename`, `os.renames`, `os.replace`, `shutil.rmtree` and `shutil.move`; in bash, `rm`, `rmdir`, `mv`, `unlink` and `shred`.
	`Path.replace` cannot be told apart from `str.replace`: it is forbidden, `os.replace` is written with the justification.
- **Created files** ([#652](https://github.com/dascritch/machincast/issues/652)): MachinCast only modifies, replaces or erases the files of its list, `fichiers-machincast.txt`, next to the configuration (`machincast.created_files`).
	A configuration, settings or data file to back up is written through `created_files.write_text`, or through `created_files.check` before and `created_files.record` after; it is erased through `created_files.delete`.
	The logs and the run-time files (sockets, PIDs, crash reports, temporary files) do not go into it.
	The disk cache of the waveforms (`WaveformCache`, [#945](https://github.com/dascritch/machincast/issues/945)) is not in this list either: measurements that can be recomputed, under `$XDG_CACHE_HOME`, that its size limit bounds and that it trims itself.
	`install.sh` goes through `verifier_le_fichier`, `inscrire` and `desinscrire`.
	The tests put their list in their directory (`created_files_list` fixture, `MACHINCAST_CREATED_FILES` variable for the binaries they launch), never next to a configuration of the repository.
- Every file written by MachinCast first goes through `machincast.protection.check_writing`, which raises `ProtectedSoundFile` for a path with the extension of a sound file (`SOUND_EXTENSIONS`, those that the indexer records).
	The configuration also refuses these paths for `outputs.*` and `player.state_socket`.
- The protection scenarios check, byte by byte, size and modification date included, that the files of a bank stay intact after each change of their entry, the quick indexing, the full audit, the broadcasting and the simulation.

## Executables

- A new Python dependency is declared in `pyproject.toml`, never as an apt `python3-*` package: the venv does not use the Python packages of the system ([#51](https://github.com/dascritch/machincast/issues/51)).
	Its exact version is added to `constraints.txt`, which `install.sh` passes to pip for reproducible installations ([#438](https://github.com/dascritch/machincast/issues/438)).
- A `# noqa` must suppress something: the `RUF100` rule of ruff refuses one that targets a rule not applied.
	An explanation is kept in a comment next to it, never in the `# noqa` ([#438](https://github.com/dascritch/machincast/issues/438)).
- Every executable is called `Machin_<name>` and is declared in `pyproject.toml` (no compilation).
- The two service binaries, `Machin_player` and `Machin_webserver`, follow `service.language` of the configuration ([#855](https://github.com/dascritch/machincast/issues/855)): the translated texts of the modules are fixed at import, before the configuration is read, so `cli.launch` starts them again once with `LANGUAGE` (`machincast.service_language.relaunch`, which never starts again twice: the restarted service finds the language in `LANGUAGE`); `Machin_interface` keeps the language of its session.
- The binaries without interface are launched by convention through the `Machin` wrapper (see [wrapper.md](wrapper.md)).

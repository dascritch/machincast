# Rules — Code

To read before writing Python or bash, or adding a dependency.

## Language of the code

The names of the code and of the tests are in English ([#359](https://github.com/dascritch/machincast/issues/359)): packages, modules, classes, functions, variables, `.ui` files and their `objectName`, names of the test files and of the `.feature` files, keys and values of the formats exchanged between programs (state socket, `music_metadata`, configuration).
The vocabulary follows that of the schema ([#358](https://github.com/dascritch/machincast/issues/358)): sonore → `sound`, banque → `bank`, événement → `event`, élément → `item`, fil musical → `background_programming`, secours → `fallback`, pré-écoute → `preview`, antenne → `on_air`, fiche → `card`, frise → `timeline`, blanc → `dead_air`.
The comments and the docstrings remain in French, written like the source documentation, as does the text of the scenarios (`# language: fr`).
The texts shown to the user are written in English and translated ([messages and translations](messages.md)).
A name that starts with `test` is reserved for the tests, which pytest collects: a tool of the tests is called `sample_…`.

## Code style

- Python for the whole project, strictly typed: `mypy --strict` must pass.
- Linter and formatter: ruff.
- Never `print`: messages go through `logging`, with one log per module (`logging.getLogger(__name__)`).
	An unexpected error caught is logged through `log.exception`, which keeps its traceback: the formatters of `machincast.log` write it under the line ([#574](https://github.com/dascritch/machincast/issues/574)).
	`machincast.log.configured` sends the information to the standard output, the anomalies (`warning`) and the errors (`error`) to the error output; each line starts with the time of its message, in ISO 8601 to the second, with the time offset of the computer ([#253](https://github.com/dascritch/machincast/issues/253)), instead of the name of the executable.
	A scenario of [`base.feature`](../../../tests/features/base.feature) refuses any `print` in `src/` (review of [PR #65](https://github.com/dascritch/machincast/pull/65)).
- Python strings: f-strings (or t-strings), never the `str % value` notation, even indirectly: a `logging` format is written with `style="{"` ([#73](https://github.com/dascritch/machincast/issues/73)).
	Only exception: the `%s` of the SQL queries, which are values bound by psycopg and not string formatting.
	A shown text, log message included, is translated instead of being an f-string, which the catalogue would not collect: `log.error(_("database error: {error}").format(error=error))` ([messages and translations](messages.md)).
- Bash scripts (wrapper, completion, `install.sh`, bats tests): `set -euo pipefail` for an executable, and shellcheck must pass.
	A variable is always written with braces, `"${RACINE}"` and never `"$RACINE"` ([#73](https://github.com/dascritch/machincast/issues/73)).
- Two scenarios of [`base.feature`](../../../tests/features/base.feature) refuse the `%` notation in the Python of the repository and bash variables without braces.
- Conditions (review of [PR #100](https://github.com/dascritch/machincast/pull/100)): in a condition that chains `and` or `or`, each operand is in parentheses, for example `if (active is not None) and (last.start is not None) and (self._has_started(active, last.start)):`.
	A long condition is cut before each `and` or `or`, one parenthesis per line.
- Unrolled code ([#340](https://github.com/dascritch/machincast/issues/340)): the code reads from top to bottom, one statement at a time, without a compact form to unfold in one's head.
  - No conditional expression, `a if b else c`: a default value then an `if`, `feature = None` then `if factory is not None: feature = factory.load()`, or an unrolled `if`/`else`.
  	A value read from the database, which may be absent, is converted through `machincast.conversion`: `text_or_none`, `integer_or_none`, `boolean_or_none`, `duration_or_none`, `list_or_none` ([#187](https://github.com/dascritch/machincast/issues/187)), never through a `_text` function rewritten in the module.
  - No `elif`: a `match`/`case`, a `return` that leaves the function, or an `if` in the `else`.
  - Comprehensions ([#845](https://github.com/dascritch/machincast/issues/845)): a simple comprehension is allowed, with a single `for` and at most one `if`, for example `[name for name in plugin_names if name not in enabled]`.
  	It does not nest in another one, and carries neither several `for`, nor several `if`.
  	An `any()` or an `all()` on a filtering generator, `any(v for v in w if v)`, stays forbidden: an unrolled `for` loop, which decides a boolean.
  	An `any()` without `if`, `any(v for v in w)`, is allowed.
  	A computation that a `lambda` or an `assert` did in one go becomes a named function, which says what it checks (`sound_shown()`, `_apart(frame, others)`), or a loop of `assert`s.
  - No `continue`: a subfunction, where a simple `return` says that we move on to the next element, or a condition unrolled around the rest of the loop.
  	A subfunction carries a name that says what it does (`_readable_directory`, `_starts_on`), never a generic name (`handle_x`).
  - A variable carries a name that says what it contains (`kept_lines`, `skipped_days`), never a placeholder name (`chosen_2`, `p_list`).
  - A failure reads from the return type: `Result[T, E]` (`machincast.shared.result`), that is `Ok[T] | Err[E]`, read by `match`, and a forgotten case is reported by `assert_never` ([#845](https://github.com/dascritch/machincast/issues/845)).
  	No chaining (`map`, `and_then`) before a first real use.
- Complexity ([#439](https://github.com/dascritch/machincast/issues/439)): ruff refuses a function of more than 15 paths (`C901`, `max-complexity` of `pyproject.toml`).
	Nested functions count in the one that contains them: a function that declares several is split into module functions or methods, each with a name that says what it does and its data as parameters.
	Do not raise the threshold to let a function pass: split it.
- Signatures ([#441](https://github.com/dascritch/machincast/issues/441)): a call reads without opening the definition.
	A boolean parameter is keyword-only (`*,` before it): `finish_play(play, instant, cut=True)`, never `…, True`.
	Ruff refuses it in `src/` (`FBT001`, `FBT002`).
	Only exception, the parameter of a Qt signal, which Qt passes by its position (a connected slot): `# noqa: FBT001  # signal de Qt…`.
	A `threading.Thread` passes its arguments through `kwargs`, a signal is never connected to a function with a keyword boolean.
	A function that receives more than a handful of playing parameters receives an object: `PlayStart` for `begin_play`, `TrackOptions` for `Engine.play` and `Track`.
- Docstrings and small cleanups ([#443](https://github.com/dascritch/machincast/issues/443)): a public function or method (without a leading `_`) of more than 15 lines has a docstring in French that says what it does, outside the generated code of `interface/ui/`; a scenario of `base.feature` checks it.
	Ruff refuses an assignment to itself (`PLW0127`) and a `subprocess.run` without explicit `check` (`PLW1510`, `check=False` when the return code is read by hand).
	The `G` rules of ruff stay inactive: they ask for logs in `%s`, which the project does not write.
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

## Dependencies and executables

- A new Python dependency is declared in `pyproject.toml`, never as an apt `python3-*` package: the venv does not use the Python packages of the system ([#51](https://github.com/dascritch/machincast/issues/51)).
	Its exact version is added to `constraints.txt`, which `install.sh` passes to pip for reproducible installations ([#438](https://github.com/dascritch/machincast/issues/438)).
- A `# noqa` must suppress something: the `RUF100` rule of ruff refuses one that targets a rule not applied.
	An explanation is kept in a comment next to it, never in the `# noqa` ([#438](https://github.com/dascritch/machincast/issues/438)).
- Every executable is called `Machin_<name>` and is declared in `pyproject.toml` (no compilation).
- The two service binaries, `Machin_player` and `Machin_webserver`, follow `service.language` of the configuration ([#855](https://github.com/dascritch/machincast/issues/855)): the translated texts of the modules are fixed at import, before the configuration is read, so `cli.launch` starts them again once with `LANGUAGE` (`machincast.service_language.relaunch`, which never starts again twice: the restarted service finds the language in `LANGUAGE`); `Machin_interface` keeps the language of its session.
- The binaries without interface are launched by convention through the `Machin` wrapper (see [wrapper.md](wrapper.md)).

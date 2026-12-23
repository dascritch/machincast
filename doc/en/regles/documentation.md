# Rules — Documentation

To read before writing or changing a page of documentation.

## Which guide, for which audience

The documentation for humans goes into the guide of its audience ([#128](https://github.com/dascritch/machincast/issues/128)), updated in the commit of the ticket, distinct from the specification and from these rules:

- **On-air team**: the [on-air guide](../utilisateur/README.md), `doc/fr/utilisateur`: the on-air trade and the graphical interface, in simple words, without a command to type, nor technical detail (configuration key, socket, path of a produced file), nor ticket or PR ([#975](https://github.com/dascritch/machincast/issues/975)).
	The guide of a plugin, `plugins/<name>/doc`, follows the same rule; its technical details go into its `README.md`.
	A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks it.
	A new or changed screen has its screenshot, redone by `Machin dev-screenshots` ([Development computer](../developpement/poste.md#screenshots-of-the-on-air-guide)) and reviewed before being delivered.
- **Administrator of the computer**: [`INSTALL.md`](../../../INSTALL.md) for the installation, and the [administration guide](../administration/README.md), `doc/fr/administration`, for the commands, their options and exit codes, the configuration, the files produced, the messages and the permissions.
- **Developer**: the [development guide](../developpement/README.md), `doc/fr/developpement`, the specification and these rules.

The same function can appear in two guides, each for its audience: the Simulation tab in the on-air guide, `Machin player --simulation` in the administration guide.
The scenarios of [`guide.feature`](../../../tests/features/guide.feature) fail when an option of a program is missing from the administration guide, or a state of a sound, a check verdict or a metadata key from the on-air guide ([#74](https://github.com/dascritch/machincast/issues/74)); those of [`screenshots.feature`](../../../tests/features/screenshots.feature), when a screenshot is missing, or is not cited.

## Languages

The French documentation is the source, the one a ticket updates ([#352](https://github.com/dascritch/machincast/issues/352), [#355](https://github.com/dascritch/machincast/issues/355)).
The first-level documents (`README.md`, `INSTALL.md`, `TROUBLESHOOTING.md`, `CONTRIBUTING.md`, `RELEASE.md`) are in English, each with its French source, `*.fr.md`; each leads to the other through a link at the top.
`doc/` has one directory per language: `doc/fr/`, the source, and `doc/en/`, its translation.
`doc/en/` translates all the pages of `doc/fr/`, under the same names ([#764](https://github.com/dascritch/machincast/issues/764)): the [on-air guide](../utilisateur/README.md), the [administration guide](../administration/README.md), the specification, the architecture, these rules and the development guide; their screenshots are those of `doc/en/captures`, in English ([#766](https://github.com/dascritch/machincast/issues/766)), and their other images remain those of `doc/fr/`.
A plugin likewise has its `README.en.md`, and a `<guide>.en.md` next to each guide of its `doc/` directory.
An English document leads to the English pages, never to the French pages.
A ticket only updates the French sources; the English translation, of the first-level documents, of `doc/en/` as of the plugins, is only redone when preparing a release ([Publishing a version](../developpement/release.md)).
A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks the two versions of each first-level document, of each page of `doc/` and of each page of a plugin, and their links.
`doc/` only has language directories; a file common to all languages, like the banner of the README (`doc/banner.jpg`), stays at its root ([#461](https://github.com/dascritch/machincast/issues/461)).

## One sentence per line

The specification, `doc/fr/spec.md`, and these rules, `doc/fr/regles/*.md`, are written one sentence per line, so that a diff only shows the changed sentence ([#445](https://github.com/dascritch/machincast/issues/445)).
The continuation of a list item is indented by one more tab than its dash; a single line break does not change the rendering.
A title, a table row and a code block stay in one piece.
The files, their titles and their anchors do not change.
A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks it (`tests.markdown.sentence_ends`, which cuts neither in code, nor in a link, parentheses or quotes, nor after an abbreviation or a number), and that no line exceeds 2,000 characters.

# Rules — Development

To read before any modification, of code as of documentation.
The other rules each have their page, to open only for the work concerned ([#994](https://github.com/dascritch/machincast/issues/994)): [the code](code.md), [the messages and their translations](messages.md), [the files](fichiers.md), [the documentation](documentation.md), then those of each part of the program, which [`AGENTS.md`](../../../AGENTS.md) lists.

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
- its functions and its external actions are documented for humans ([#71](https://github.com/dascritch/machincast/issues/71)): everything a user or an administrator sees or triggers, that is the commands, options and return codes, the configuration keys, the files produced, the messages shown and the effects on the system (database, log, audio output, sound files); every added page is in the `README.md` index of its guide ([#74](https://github.com/dascritch/machincast/issues/74)), and [documentation.md](documentation.md) says in which guide;
- the specification and the development rules are up to date.

The PR description template ([`.github/pull_request_template.md`](../../../.github/pull_request_template.md)) takes these points up as checkboxes, among which « documentation humaine à jour », checked before the review request.
A scenario of [`documentation.feature`](../../../tests/features/documentation.feature) checks that this section, the reference of `AGENTS.md` and the checkbox of the PR template exist.

## References to tickets and PRs

Every reference to a ticket or to a PR is a link, never a bare number:

- in Markdown: `[#51](https://github.com/dascritch/machincast/issues/51)` or `[PR #56](https://github.com/dascritch/machincast/pull/56)`;
- in a code comment, a docstring or a message: the full URL, for example `https://github.com/dascritch/machincast/issues/51`.

The [on-air guide](documentation.md#which-guide-for-which-audience) and the guides of the plugins cite none.
A scenario ([`tests/features/references.feature`](../../../tests/features/references.feature)) refuses bare references, everywhere, migrations included.

## Commit messages

Conventional Commits format.
Under the first line, after an empty line: the URL of the ticket, then on the next line the title of the ticket.

```
feat(lecture): bascule immédiate sur un événement prioritaire

https://github.com/dascritch/machincast/issues/123
Bascule sur un événement de priorité supérieure
```

Usual scopes: `interface`, `lecture`, `indexation`, `intranet`, `prepare`, `plugins` or the name of the plugin, `wrapper`, `install`, `db`, `doc`, `tests`.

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

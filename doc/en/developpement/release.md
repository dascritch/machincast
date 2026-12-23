# Publishing a version

Each published version of MachinCast has its git tag, `v<version>`, its GitHub release, with its `.tar.gz` archive, and its information up to date for the on-air team and the administrator of the computer ([#208](https://github.com/dascritch/machincast/issues/208), [#41](https://github.com/dascritch/machincast/issues/41)). The versions before 1.0 are published as pre-releases (`prerelease`).

## What the on-air team sees

- **Help → Version** tells the installed version, and its release date (`MachinCast 0.9.0, released on 2026-10-28, commit 1a2b3c4.`). Installed from the git repository, after the commit of the release, it also counts the changes that followed (`…, plus 3 changes, the last one on 2026-10-30 at 15:00, commit 5d6e7f8.`). Under this text, the news of the version.
- **Help → Documentation** opens the on-air guide of the tag of the release, when the installed code is that of the release; that of `main` otherwise.
- **The news** of the installed version opens once, at the first launch of the interface that discovers it, for each account (the version seen is kept in `~/.config/machincast/vues.ini`).

Everything comes from the `v<version>` tag and from the news files, one per language ([#369](https://github.com/dascritch/machincast/issues/369)): `src/machincast/interface/news.fr.md` in French, `src/machincast/interface/news.md` in English (`machincast.interface.version`). The interface shows the one of the language of the session, `news.<language>.md`, and `news.md` for a language that does not have its own.

## The path of a version

A version goes through three protected branches ([Branches](../regles/developpement.md#branches), [#480](https://github.com/dascritch/machincast/issues/480)):

1. **`preprod`** receives the tickets, then the « Version <version> » commit ([Preparing the version](#preparing-the-version)).
2. **`qualif`** receives the release candidate, through a PR from `preprod` to `qualif`. This PR comes with the full suite, the documentation up to date, its English translation and its redone screenshots: steps 6 to 9 below. The release candidate then runs for a week on air. A defect found during this week is fixed by a ticket whose branch, `fix/<number>-<subject>`, starts from `qualif` and comes back to it through a PR: the release candidate thus takes no new feature from `preprod`. The fix updates the documentation in both languages, since the translation is already done, and adds its ticket to the notes of the version ([Branches](../regles/developpement.md#branches)). The fix then comes back to `preprod` through a PR from `qualif` to `preprod`, and the week starts again.
3. **`main`** receives the qualified version, through a PR from `qualif` to `main`, then it is tagged and published ([Publishing](#publishing)).

The PRs between these branches are merged with a merge commit, « Create a merge commit », never with « Rebase and merge », so that the commits keep their identifiers from one branch to the next ([Branches](../regles/developpement.md#branches)).

## Preparing the version

On a `release/<version>` branch, taken from `preprod`, in a single commit, « Version <version> », linked to the tickets of the release, then a PR to `preprod`:

1. **The number**, in `pyproject.toml`. Before 1.0: `0.<minor>.<patch>`. And **`constraints.txt`**, the exact versions of the dependencies ([#438](https://github.com/dascritch/machincast/issues/438)): in a fresh venv, `pip install --editable ".[dev]"` without constraints, the full suite, then `pip freeze --exclude-editable | sort -f` keeping the header of the file. PySide6 stays at the version of the Qt of Kubuntu, which `pyproject.toml` sets ([#728](https://github.com/dascritch/machincast/issues/728)): compare it with `apt-cache policy libqt6core6t64`. The « Each declared dependency has its exact version in constraints.txt » scenario refuses a dependency of `pyproject.toml` that would not be in it.
2. **The tickets resolved** since the previous release (or since the start of the repository, for the first one):

   ```bash
   gh api --paginate "repos/dascritch/machincast/issues?state=closed&since=<date of the previous release>T00:00:00Z" \
   	--jq '.[] | select(.pull_request == null) | "\(.number)\t\(.closed_at)\t\(.user.login)\t\(.title)"'
   ```

   Keep those closed since the previous release as resolved, not those closed as duplicates or abandoned (`state_reason`: `not_planned`). The people who opened a ticket or commented on it are read through `.user.login` and through the comments of each ticket.
3. **`RELEASE.fr.md`**, at the root, then its English translation, `RELEASE.md`: a new section at the top, before that of the previous version, titled `## <version> — <YYYY-MM-DD>`. The resolved tickets are sorted there by subject (on air, programming, sounds and indexing, interface, installation and administration…), each with its link. It ends with the thanks to all those who reported a problem, asked for an improvement or gave feedback. **For the first release, before 1.0**, only speak of the features created: neither the design, nor the improvements of the code or of the documentation.
4. **The news of the interface**, `src/machincast/interface/news.fr.md`, then its English translation, `src/machincast/interface/news.md`, like `RELEASE.fr.md` and `RELEASE.md`: the same section, `## <version> — <YYYY-MM-DD>`, at the top, in a few lines for the on-air team: what changes for them, without ticket numbers or technical vocabulary. A language that has its translation catalogue can have its news, `news.<language>.md`; without them, its session shows those in English.
5. **`README.fr.md`**: the `**Version <version>**, publiée le <YYYY-MM-DD>` line, with the link to `RELEASE.fr.md`; and `README.md`, the `**Version <version>**, released on <YYYY-MM-DD>` line, with the link to `RELEASE.md`.
6. **The on-air guide**, `doc/fr/utilisateur`, read again from one end to the other ([#128](https://github.com/dascritch/machincast/issues/128)): each feature of the version is in it, without anything technical.
7. **Its screenshots**, redone in French and in English by `Machin dev-screenshots`, in the KDE style ([Screenshots of the on-air guide](poste.md#screenshots-of-the-on-air-guide)), then reviewed. They are only redone when preparing a release, unless the project lead expressly asks for it.
8. **The English translation** ([#352](https://github.com/dascritch/machincast/issues/352)): the first-level documents (`README.md`, `INSTALL.md`, `TROUBLESHOOTING.md`, `CONTRIBUTING.md`, `RELEASE.md`) take up what has changed in their French source, `*.fr.md`, since the previous release; `doc/en/` is translated again from `doc/fr/`, all its pages ([#764](https://github.com/dascritch/machincast/issues/764), [Languages](../regles/developpement.md#definition-of-done)), page for page, and each plugin, its README and its guides, from their French version to their `*.en.md`: a scenario of `documentation.feature` checks it. It is the only moment when the documentation is translated again.
9. **The checks**, in the « Tests, code review and performance » ticket opened for this release request ([Which tests to run](../regles/tests.md#which-tests-to-run)): the full `Machin dev-test`, then the `@release` scenarios, which do not run with `pytest`: `.venv/bin/pytest -m release` ([Scenarios to run before a version](../../../TROUBLESHOOTING.md#scenarios-to-run-before-a-release)). Run them again too after any update of GStreamer or of libsoup.

The « The information of the published versions agrees » scenario, in `tests/features/documentation.feature`, checks that the news, in English and in French, `RELEASE.md`, `README.md` and `pyproject.toml` give the same version, on the same date.

## Publishing

Once the qualification week is over, and the PR from `qualif` to `main` merged:

```bash
git checkout main && git pull
git tag -a v<version> -m "MachinCast <version>"
git push origin v<version>
git archive --format=tar.gz --prefix=machincast-<version>/ --output=machincast-<version>.tar.gz v<version>
```

Then create the GitHub release of the tag, titled `MachinCast <version>`, as a pre-release before 1.0, with the section of `RELEASE.md` as notes and the archive attached.

## Public site

The tag also publishes the public site, on GitHub Pages ([#969](https://github.com/dascritch/machincast/issues/969)): the `.github/workflows/pages.yml` workflow builds `doc/` with [Zensical](https://zensical.org/) (`zensical.toml`, [#977](https://github.com/dascritch/machincast/issues/977)), adds it to the `gh-pages` branch under the version number with `mike`, and makes it the default version (`latest`).
Previous versions stay published, in the version selector of the site.
Before the build, `python -m harness.site_links` prepares in `_doc/` a copy of `doc/` and of the dressing of the site (`pages/assets/`), and in `_zensical.toml` the configuration with its menu.
The links of the documentation that leave `doc/` point there to the repository, at the tag of the version, and the menu is deduced from the pages: an added page enters it by itself, at the place the contents of its guide give it.
The site shows in a light theme, a dark one, or that of the reader's system; its colours are in `pages/assets/site.css`.

- Before the first publication, a repository administrator chooses the `gh-pages` branch in « Settings », « Pages », « Deploy from a branch »: the branch is created by the first tag, or by the first manual run.
- To add a version published before the site, for example `v0.9.3`, run the « Site public » workflow by hand with this tag: it publishes its documentation, without changing the current version.
- To remove a version: `mike delete --config-file _zensical.toml --push <version>` from a clone, once the documentation is prepared.
- Diagrams are written as ```` ```mermaid ```` blocks: `zensical.toml` declares them to `pymdownx.superfences`, and the site draws them ([#973](https://github.com/dascritch/machincast/issues/973)).
- Local build: `pip install -r pages/requirements.txt`, then `python -m harness.site_links && zensical serve --config-file _zensical.toml`, to run again after a change in `doc/`.
- The CI builds the site at each PR, with `--strict`: a link or an anchor that leads nowhere makes it fail.

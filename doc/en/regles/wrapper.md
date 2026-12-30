# Rules — Wrapper and deployment

To read before touching the `Machin` wrapper, `install.sh` or the packaging.
Details: [spec.md § 7](../spec.md#7-machin-wrapper) and [§ 10](../spec.md#10-installation-and-deployment).

## `Machin` wrapper

- Bash script [`bin/Machin`](../../../bin/Machin): `Machin <binary> [options]` calls `Machin_<binary>`, options and exit code passed on intact.
	Not through `exec` ([#413](https://github.com/dascritch/machincast/issues/413)): the wrapper waits for the end of the binary, with `INT`, `TERM` and `HUP` neutralised for itself alone (the binary receives them through the group of the terminal or the cgroup of the service), and, if the binary dies of a signal (code 129 to 159), has its ongoing crash reports completed by `python -m machincast.crash` (`achever_rapports`), with the Python of the venv of the binary, otherwise that of its `#!` line.
- Generic options: minimal help (`-h`), full help (`--help`), choice of the configuration file (`--config`), live following of the logs of the playing binary (`Machin logs`), list of the binaries (`--binaries`).
- Regular tasks ([#455](https://github.com/dascritch/machincast/issues/455)): `Machin tasks` (`lancer_taches`) runs each due task, one after the other; it is the only command of the `machincast-tasks.timer` timer, every quarter of an hour.
	A new task is a function called by `lancer_taches`, which does nothing as long as it is not due: neither the unit nor the timer change.
	The binaries are launched there through `lancer_binaire`, which returns their code instead of exiting.
- Development ([#77](https://github.com/dascritch/machincast/issues/77)): `Machin dev` (subshell, venv activated) and `Machin dev-test` (all the checks, with a summary).
	`Machin dev-test --coverage`, before `--scenarios` if there are any ([#438](https://github.com/dascritch/machincast/issues/438)), runs `pytest` through `coverage run -m pytest` then adds `coverage combine` and `coverage report` to the summary.
	The list of the tools of `dev-test` is that of the « Qualité » section and of the tests of `AGENTS.md`: changing it on one side means changing it on the other.
	They remain visible without `--dev`, and then name what is missing.
	`Machin dev-screenshots` ([#128](https://github.com/dascritch/machincast/issues/128)) redoes the screenshots of the on-air guide with the Python of the venv, from the MachinCast directory (`python -m tests.screenshots`): never with `--config`, since it only writes into the test database.
- A new `Machin_<name>` binary is also added to the `BINAIRES` array of the wrapper and to its full help: a bats test checks that `BINAIRES` matches `[project.scripts]` of `pyproject.toml`.
	A name can contain a hyphen, like `Machin_maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127)).
- `Machin status` ([#518](https://github.com/dascritch/machincast/issues/518)) is a binary like the others, `Machin_status`: the wrapper only calls it.
- `Machin webserver` ([#538](https://github.com/dascritch/machincast/issues/538)) too, `Machin_webserver`; `install.sh --service` installs and enables its unit, `machincast-webserver.service`, which stops at once, code 4, as long as the intranet is off or the « api » plugin is not enabled ([#999](https://github.com/dascritch/machincast/issues/999)).
	It runs under the `machincast-webserver` account, outside the group of the service, which `install.sh --service` creates with its PostgreSQL role, and which `--remove-service` removes ([#549](https://github.com/dascritch/machincast/issues/549)).
	Its answers go to the standard output, one line each, so that a script reads them: any other message goes through the log.
	A new answer is added to `machincast.status`, with its scenarios (`status.feature`), without touching the wrapper.
- `Machin banner` ([#517](https://github.com/dascritch/machincast/issues/517)) is written in bash in the wrapper: it is launched at each new shell of the service and must remain fast.
	A single call to `Machin_status summary` gives it the right-hand column; the events are only looked up in the database if Machin player is broadcasting, and without this binary, or without an answer, the banner only has its version.
	The session script `/etc/profile.d/machincast.sh` is static (`machincast.installation.profile`): the version number comes from `pyproject.toml` at run time, so that `install.sh` does not have to rewrite it at each version.
	It also puts the state of Machin player at the head of the bash prompt ([#707](https://github.com/dascritch/machincast/issues/707)), through `PROMPT_COMMAND` and not in `PS1`, which the `~/.bashrc` of the account sets after it: a single call to `systemctl show`, fast, since it runs before each prompt.
- The binary is looked for first in the venv of the project (`<project>/.venv/bin`, the project being the parent of the `bin/` of the wrapper, symbolic links resolved), then in the `PATH`.
	The venv does not need to be activated.
- The wrapper is not installed in the venv: in development, `bin/Machin`; in production, `install.sh` makes it reachable from the whole system.
- Exit codes specific to the wrapper: 2 for an incorrect call, 127 for a binary or `journalctl` not found.
- The name of the systemd unit, `machincast.service`, is fixed in the wrapper: changing it requires changing the installed unit too.
- Bash completion [`bash-completion/Machin`](../../../bash-completion/Machin): the binaries come from `Machin --binaries` and their options from their help, with no list to copy.
- Tested with bats ([`tests/wrapper`](../../../tests/wrapper)), checked by shellcheck.
	Messages and help written in English and translated by the catalogue ([#360](https://github.com/dascritch/machincast/issues/360), [messages and translations](developpement.md#messages-and-translations)); the tests read them in French.

## Configuration

- `machincast.toml` (TOML) in the directory of the project, **ignored by git**.
	Without `--config`, the binaries read it there, whatever the current directory: `machincast.configuration.default_file()`, deduced from the location of the package, installed in editable mode.
	The wrapper adds no `--config`: it calls the binaries of the `.venv` of this same directory, and its help shows this path ([#76](https://github.com/dascritch/machincast/issues/76)).
- A configuration file is always in the directory of the repository: the documentation, the help and the examples never designate one elsewhere (review of [PR #65](https://github.com/dascritch/machincast/pull/65)).
- The versioned model is `machincast.exemple.toml`.
	Every new key is added and commented there, in `src/machincast/configuration.py` (known keys and validation) and in the table of [spec.md § 9](../spec.md#9-configuration).
- Unknown keys are refused: never relax this rule.

## Deployment

- Target: Ubuntu 26.04 LTS, only LTS versions.
- `.tar.gz` releases on the git repository, with an `install.sh` ([#40](https://github.com/dascritch/machincast/issues/40)) that installs apt dependencies, venv, configuration, databases and roles, `systemd-journal` group, links to `/opt/machincast`, wrapper and completion, then checks the GStreamer plugins.
	The systemd service and the polkit rule are optional ([#22](https://github.com/dascritch/machincast/issues/22)).
- `install.sh` first checks the access to the network ([#376](https://github.com/dascritch/machincast/issues/376), `verifier_reseau`, before stopping anything): without it, a first installation stops, an update continues without apt nor pip (`RESEAU`).
- `install.sh` is run with its own account, never with sudo, and must remain runnable again: each step first checks whether it is already done.
	Every command that modifies the system goes through `executer`, so that `--simulation` shows it without running it.
- `install.sh` only calls system commands: shellcheck checks it, and `installation.feature` reads its text again (what it installs and removes for the service, its questions, the absence of `setfacl`, `chmod` and `chown`).
	What is tested by running it goes through `machincast.installation` (reading of the configuration, schema, GStreamer plugins), and through `machincast.programs` for the running programs ([#254](https://github.com/dascritch/machincast/issues/254)): the latter only uses the standard library, since `install.sh` runs it with the `python3` of the system, before touching the venv.
- The messages of `install.sh` have four levels ([#517](https://github.com/dascritch/machincast/issues/517)): `info`, hidden without `--verbose` nor `--simulation`, for what is technical or already done; `annonce`, always shown, for what the technician must read; `avertissement`, in yellow; `echec`, in bright yellow on a dark red background, on the error output.
	A new line is an `info`, unless a technician must read it: forgetting it warns of nothing, showing it wrongly drowns the essential.
	Colours go through `choisir_couleurs` (terminal only, `NO_COLOR` turns them off, `FORCE_COLOR` forces them for the tests).
	A question goes through `interroger`: in white and bold, or in a `kdialog` window on a local graphical computer (`graphique`), never through a `read -p`.
- The list of the apt packages of `install.sh` is that of the prerequisites of `AGENTS.md`, without the development tools, which `--dev` adds (`PAQUETS_DEV`).
- [`INSTALL.md`](../../../INSTALL.md) documents `install.sh` for the administrator, step by step, with the equivalent commands by hand ([#71](https://github.com/dascritch/machincast/issues/71)).
	Every change of `install.sh`, of the wrapper or of `machincast.installation` updates it in the same commit.
	[`documentation.feature`](../../../tests/features/documentation.feature) checks that its apt packages, its `GRANT`, the options, binaries and steps it cites and its links stay consistent with `install.sh`, `AGENTS.md` and the code.
- The account that installs receives no particular privilege on the PostgreSQL server (neither `CREATEDB`, nor `CREATEROLE`): everything that requires one goes through `sudo -u postgres` (review of [PR #72](https://github.com/dascritch/machincast/pull/72)).
- Isolated virtual environment: never `--system-site-packages`.
	Every Python dependency is declared in `pyproject.toml` and installed by pip; apt only provides the system libraries ([#51](https://github.com/dascritch/machincast/issues/51)).
- `Machin prepare` ([#372](https://github.com/dascritch/machincast/issues/372)) is a binary like the others, `Machin_prepare`: a graphical application, independent of the interface, which writes into `machincast.toml` and, for the scenarios that have banks, into the production database.
	Its usage scenarios are described in `machincast.prepare.scenarios`, a Python file that the installer edits by hand: one more scenario or preselected plugin is one more line.
- The polkit rule only allows starting, stopping and restarting the playing service, to the MachinCast account, with the authentication of an administrator ([#22](https://github.com/dascritch/machincast/issues/22)), and, likewise, the `org.machincast.service-settings` action, which opens the settings of the service to editing in the interface ([#603](https://github.com/dascritch/machincast/issues/603)).
	Its policy, `/usr/share/polkit-1/actions/org.machincast.service-settings.policy`, is the only file that `install.sh --service` installs under `/usr`, without changing the permissions of the tree.
	It also declares the `org.machincast.reveal-secret` action, which reveals a secret with the password of the session (`auth_self`), without a rule ([#797](https://github.com/dascritch/machincast/issues/797)).
	The scenarios of `installation.feature` run it with Duktape, the JavaScript engine of polkitd, through the `dukpy` test dependency (below 0.6, which then moved to QuickJS): a rule written in ES5, as polkitd expects it, without `node` nor apt package ([#470](https://github.com/dascritch/machincast/issues/470)).
- Shortcut of the interface ([#62](https://github.com/dascritch/machincast/issues/62)): written by `machincast.shortcut.write`, which `machincast.installation shortcut` writes with the icon of `interface.icon` ([#111](https://github.com/dascritch/machincast/issues/111)) and which the preferences of the interface rewrite (`rewrite`); the tests replace `MENU_FOLDER` and `DESKTOP_FOLDER` (`sample_shortcuts` fixture), never the shortcuts of the account.
	It is tested (`desktop-file-validate` included); `install.sh` installs it for the account, without sudo, in `$XDG_DATA_HOME/applications`, and on the desktop (`xdg-user-dir DESKTOP`, executable) if the question asked accepts it, or with `--desktop`.
	With the one about stopping the running programs ([#254](https://github.com/dascritch/machincast/issues/254)), these are the only two questions of `install.sh` without `--service`; an already installed service is updated without question, as with `--service` (`reprendre_le_service_installe`, [#557](https://github.com/dascritch/machincast/issues/557)), which also asks those of the dedicated computer, of the location of MachinCast and of the sounds of a home directory ([#381](https://github.com/dascritch/machincast/issues/381)): none is asked in simulation nor without a terminal, and that of the desktop is not when the shortcut is already there.
	Its name, `machincast.desktop`, is the one the interface gives to `setDesktopFileName` (`machincast.interface.application.SHORTCUT`).
	The icon is `src/machincast/interface/machincast.png`, the logo of the technical teams of the radio ([#213](https://github.com/dascritch/machincast/issues/213)), package data.
- A function of `install.sh` called by `if` or `||` does not stop by itself on an error (`set -e` is suspended there): each command whose failure would leave a wrong or empty file ends there with `|| echec "…"`.
- The playing service runs under its own system account, `machincast`, with its PipeWire and its WirePlumber, outside any session ([#381](https://github.com/dascritch/machincast/issues/381)); the MachinCast account joins its group, which reads its logs and pre-listens to the air.
	The service never reads a home directory: MachinCast goes into `/opt/machincast`, the sounds into `/home/machincast`; `install.sh` never changes any permission (neither `setfacl`, nor `chmod`, nor `chown`).
	The units, the rule and the configurations are written by `machincast.installation` (`unit`, `pipewire-unit`, `wireplumber-unit`, `wireplumber-service`, `wireplumber-desktop`, `tmpfiles`, `logrotate`, `rule`), where they are tested; `install.sh --service` only installs them, and only if they changed; `--remove-service` removes everything, except the logs and any directory that contains a sound file ([#430](https://github.com/dascritch/machincast/issues/430)).
- The installation is single-user: a single Unix account uses MachinCast, the one that installs it, in its home directory, from which only the installation of the service moves it to `/opt/machincast` ([#381](https://github.com/dascritch/machincast/issues/381)).
	This account reads the journal of the service: `install.sh` adds it to the `systemd-journal` group, never to `adm`, which gives other administration privileges.

#!/usr/bin/env bats
# Autocomplétion bash du wrapper Machin (https://github.com/dascritch/machincast/issues/6).

bats_require_minimum_version 1.5.0

setup() {
	load aide_test
	preparer_projet
	PATH="${PROJET}/bin:${PATH}"
	# shellcheck source=bash-completion/Machin
	source "${COMPLETION}"
}

# Simule une ligne de commande en cours de saisie : chaque argument est un mot, le dernier est complété. Les
# propositions sont triées en locale C, quelle que soit celle du terminal : en français ou en anglais, « -h » se
# rangerait sinon parmi les options longues (https://github.com/dascritch/machincast/issues/79).
completer() {
	COMP_WORDS=("$@")
	COMP_CWORD=$((${#COMP_WORDS[@]} - 1))
	COMP_LINE="$*"
	COMP_POINT=${#COMP_LINE}
	COMPREPLY=()
	_Machin Machin "${COMP_WORDS[COMP_CWORD]}" "${COMP_WORDS[COMP_CWORD - 1]}"
	printf '%s\n' "${COMPREPLY[@]}" | LC_ALL=C sort
}

@test "la complétion est enregistrée pour la commande Machin" {
	run complete -p Machin
	[ "${status}" -eq 0 ]
	[[ "${output}" == *"-F _Machin"* ]]
}

@test "Machin <TAB> propose les binaires, cast, maintenance-db, backup-db, restore-db, purge, grant-read, status, webserver et prepare compris, logs, tasks, banner, demo, trial, dev, dev-test et dev-screenshots" {
	run completer Machin ""
	[ "${output}" = "$(printf '%s\n' backup-db banner cast demo dev dev-screenshots dev-test grant-read indexer interface logs maintenance-db player prepare purge restore-db status tasks trial webserver)" ]
}

@test "Machin dev-test <TAB> propose --coverage, --failed et --scenarios, puis --scenarios après --coverage" {
	run completer Machin dev-test ""
	[ "${output}" = "$(printf '%s\n' --coverage --failed --scenarios)" ]
	run completer Machin dev-test --coverage ""
	[ "${output}" = "--scenarios" ]
}

@test "Machin dev-test --scenarios <TAB> propose les fonctionnalités, et wrapper" {
	mkdir -p "${PROJET}/tests/features"
	touch "${PROJET}/tests/features/streams.feature" "${PROJET}/tests/features/feed_card.feature"
	run completer Machin dev-test --scenarios ""
	[ "${output}" = "$(printf '%s\n' feed_card streams wrapper)" ]
	run completer Machin dev-test --scenarios streams st
	[ "${output}" = "streams" ]
}

@test "Machin dev-test --coverage --scenarios <TAB> propose les fonctionnalités" {
	mkdir -p "${PROJET}/tests/features"
	touch "${PROJET}/tests/features/streams.feature"
	run completer Machin dev-test --coverage --scenarios ""
	[ "${output}" = "$(printf '%s\n' streams wrapper)" ]
}

@test "Machin dev <TAB> ne propose rien" {
	run completer Machin dev ""
	[ "${output}" = "" ]
}

@test "Machin in<TAB> propose les binaires qui commencent par in" {
	run completer Machin in
	[ "${output}" = "$(printf '%s\n' indexer interface)" ]
}

@test "Machin -<TAB> propose les options du wrapper" {
	run completer Machin -
	[ "${output}" = "$(printf '%s\n' --binaries --config --help -h)" ]
}

@test "Machin dev-screenshots <TAB> propose des répertoires, pas des fichiers" {
	cd "${BATS_TEST_TMPDIR}"
	mkdir captures-essai
	touch captures.txt
	run completer Machin dev-screenshots cap
	[ "${output}" = "captures-essai" ]
}

@test "Machin restore-db <TAB> propose les sauvegardes .sql et les répertoires, pas les autres fichiers" {
	cd "${BATS_TEST_TMPDIR}"
	mkdir sauvegardes
	touch sauvegarde.sql sauvegarde.txt
	run completer Machin restore-db sauve
	[ "${output}" = "$(printf '%s\n' sauvegarde.sql sauvegardes)" ]
}

@test "Machin --config <TAB> propose des fichiers" {
	cd "${BATS_TEST_TMPDIR}"
	touch essai.toml autre.toml
	run completer Machin --config es
	[ "${output}" = "essai.toml" ]
}

@test "Machin --config=<TAB> propose des fichiers" {
	cd "${BATS_TEST_TMPDIR}"
	touch essai.toml
	run completer Machin --config = es
	[ "${output}" = "essai.toml" ]
}

@test "après --config FICHIER, Machin p<TAB> propose encore les binaires" {
	run completer Machin --config essai.toml p
	[ "${output}" = "$(printf '%s\n' player prepare purge)" ]
}

@test "Machin player -<TAB> propose les options lues dans l'aide du binaire" {
	run completer Machin player -
	[ "${output}" = "$(printf '%s\n' --config --help --version -h)" ]
}

@test "Machin player --config <TAB> propose des fichiers" {
	cd "${BATS_TEST_TMPDIR}"
	touch essai.toml
	run completer Machin player --config es
	[ "${output}" = "essai.toml" ]
}

@test "Machin logs --<TAB> propose les options courantes de journalctl" {
	run completer Machin logs --
	[[ "${output}" == *"--since"* ]]
	[[ "${output}" == *"--priority"* ]]
	[[ "${output}" != *"--config"* ]]
}

@test "avec le venv du dépôt, Machin indexer --<TAB> propose les vraies options du binaire" {
	[ -x "${RACINE}/.venv/bin/Machin_indexer" ] || skip "venv du dépôt absent"
	PATH="${RACINE}/bin:/usr/bin:/bin"
	run completer Machin indexer --
	[[ "${output}" == *"--config"* ]]
	[[ "${output}" == *"--version"* ]]
}

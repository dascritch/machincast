#!/usr/bin/env bats
# Outils du poste de développement : Machin dev et Machin dev-test (https://github.com/dascritch/machincast/issues/77).
# Les outils sont remplacés par des bouchons qui notent leur appel dans ${APPELS}.

# ${stderr} est rempli par « run --separate-stderr » de bats.
# shellcheck disable=SC2154
bats_require_minimum_version 1.5.0

setup() {
	load aide_test
	preparer_projet
	APPELS="${BATS_TEST_TMPDIR}/appels"
	ECHECS="${BATS_TEST_TMPDIR}/echecs"
	export APPELS ECHECS
	touch "${ECHECS}"
	local outil
	for outil in ruff mypy pytest; do
		ecrire_outil "${VENV}" "${outil}"
	done
	for outil in shellcheck bats; do
		ecrire_outil "${BOUCHONS}" "${outil}"
	done
	# Venv factice : activate le signale par VIRTUAL_ENV, comme le vrai.
	# shellcheck disable=SC2016
	printf 'VIRTUAL_ENV=%q\nexport VIRTUAL_ENV\nPATH="${VIRTUAL_ENV}/bin:${PATH}"\n' "${PROJET}/.venv" \
		>"${VENV}/activate"
}

# Bouchon d'outil : note son nom, ses arguments, son répertoire courant et VIRTUAL_ENV ; échoue si son nom figure
# dans ${ECHECS}.
ecrire_outil() {
	cat >"$1/$2" <<-'FIN'
		#!/bin/bash
		nom="${0##*/}"
		printf '%s' "${nom}" >>"${APPELS}"
		(($# > 0)) && printf ' [%s]' "$@" >>"${APPELS}"
		printf ' dans %s, venv %s\n' "${PWD}" "${VIRTUAL_ENV-aucun}" >>"${APPELS}"
		! grep -qx "${nom}" "${ECHECS}"
	FIN
	chmod +x "$1/$2"
}

# ─── Machin dev-test ───────────────────────────────────────

@test "Machin dev-test lance chaque outil, dans l'ordre, depuis le répertoire de MachinCast" {
	cd "${BATS_TEST_TMPDIR}"
	run "${MACHIN}" dev-test
	[ "${status}" -eq 0 ]
	run cut -d ' ' -f 1 "${APPELS}"
	[ "${output}" = "$(printf '%s\n' ruff ruff mypy shellcheck pytest bats)" ]
	run grep -c " dans ${PROJET}, " "${APPELS}"
	[ "${output}" -eq 6 ]
}

@test "Machin dev-test donne à chaque outil ses arguments" {
	run "${MACHIN}" dev-test
	grep -qF "ruff [check] [--no-cache] [.] " "${APPELS}"
	grep -qF "ruff [format] [--no-cache] [--check] [.] " "${APPELS}"
	grep -qF "mypy [--strict] [src/] " "${APPELS}"
	grep -qF "shellcheck [-x] [install.sh] [bin/Machin] [bin/i18n.bash] [bash-completion/Machin] " "${APPELS}"
	grep -qF "bats [tests/wrapper] " "${APPELS}"
}

@test "les outils de Machin dev-test voient le venv du projet, sans qu'il soit activé" {
	PATH="${BOUCHONS}:/usr/bin:/bin" run "${MACHIN}" dev-test
	[ "${status}" -eq 0 ]
	run grep -c "venv ${PROJET}/.venv$" "${APPELS}"
	[ "${output}" -eq 6 ]
}

@test "Machin dev-test affiche un bilan par outil" {
	run "${MACHIN}" dev-test
	[[ "${output}" == *"ruff check"*"réussi"* ]]
	[[ "${output}" == *"ruff format --check"*"réussi"* ]]
	[[ "${output}" == *"mypy --strict"*"réussi"* ]]
	[[ "${output}" == *"shellcheck"*"réussi"* ]]
	[[ "${output}" == *"pytest"*"réussi"* ]]
	[[ "${output}" == *"bats"*"réussi"* ]]
	[[ "${output}" == *"tous les outils ont réussi"* ]]
}

@test "après un échec, Machin dev-test lance quand même les outils suivants et se termine en échec" {
	printf 'mypy\n' >"${ECHECS}"
	run "${MACHIN}" dev-test
	[ "${status}" -eq 1 ]
	run cut -d ' ' -f 1 "${APPELS}"
	[ "${output}" = "$(printf '%s\n' ruff ruff mypy shellcheck pytest bats)" ]
	run "${MACHIN}" dev-test
	[[ "${output}" == *"mypy --strict"*"échec"* ]]
	[[ "${output}" == *"1 outil en échec : mypy --strict"* ]]
}

@test "un outil absent est signalé par Machin dev-test, avec ./install.sh --dev" {
	rm "${VENV}/ruff"
	run "${MACHIN}" dev-test
	[ "${status}" -eq 1 ]
	[[ "${output}" == *"ruff introuvable"*"./install.sh --dev"* ]]
	run cut -d ' ' -f 1 "${APPELS}"
	[ "${output}" = "$(printf '%s\n' mypy shellcheck pytest bats)" ]
}

@test "sans venv, Machin dev-test le signale avec ./install.sh --dev et le code 127" {
	rm -r "${PROJET}/.venv"
	run -127 --separate-stderr "${MACHIN}" dev-test
	[ "${status}" -eq 127 ]
	[[ "${stderr}" == *"${PROJET}/.venv"*"./install.sh --dev"* ]]
}

# ─── Machin dev-test --scenarios (https://github.com/dascritch/machincast/issues/408) ───

# Modules de test factices : un par fonctionnalité, comme dans tests/, plus ceux toujours lancés.
# Chaque module factice est au dossier qu'il a dans tests/ (tests/socle, tests/long…), comme l'arborescence réelle.
ecrire_modules() {
	mkdir -p "${PROJET}/tests/features" "${PROJET}/tests/socle" "${PROJET}/tests/long" "${PROJET}/tests/interface"
	local nom dossier
	for nom in base:socle language:socle documentation:socle guide:socle streams:long feed_card:interface; do
		dossier="${nom#*:}"
		nom="${nom%%:*}"
		printf 'scenarios("%s.feature")\n' "${nom}" >"${PROJET}/tests/${dossier}/test_${nom}.py"
		touch "${PROJET}/tests/features/${nom}.feature"
	done
}

@test "Machin dev-test --scenarios ne lance que les scénarios de ces fonctionnalités, avec ceux toujours lancés" {
	ecrire_modules
	run "${MACHIN}" dev-test --scenarios streams tests/features/feed_card.feature
	[ "${status}" -eq 0 ]
	grep -qxF "pytest [tests/socle/test_code_rules.py] [tests/socle/test_architecture.py] [tests/socle/test_language.py] [tests/socle/test_documentation.py] [tests/socle/test_guide.py] [tests/long/test_streams.py] [tests/interface/test_feed_card.py] dans ${PROJET}, venv ${PROJET}/.venv" "${APPELS}"
}

@test "Machin dev-test --scenarios garde les vérifications rapides, mais pas bats" {
	ecrire_modules
	run "${MACHIN}" dev-test --scenarios streams.feature
	[ "${status}" -eq 0 ]
	run cut -d ' ' -f 1 "${APPELS}"
	[ "${output}" = "$(printf '%s\n' ruff ruff mypy shellcheck pytest)" ]
	run "${MACHIN}" dev-test --scenarios streams.feature
	[[ "${output}" == *"bats"*"non lancé"* ]]
}

@test "Machin dev-test --scenarios wrapper lance bats" {
	ecrire_modules
	run "${MACHIN}" dev-test --scenarios wrapper
	[ "${status}" -eq 0 ]
	grep -qF "bats [tests/wrapper] " "${APPELS}"
	grep -qF "pytest [tests/socle/test_code_rules.py] [tests/socle/test_architecture.py] [tests/socle/test_language.py] [tests/socle/test_documentation.py] [tests/socle/test_guide.py] dans" "${APPELS}"
}

@test "Machin dev-test --scenarios ne lance qu'une fois un module donné deux fois" {
	ecrire_modules
	run "${MACHIN}" dev-test --scenarios guide streams streams.feature
	[ "${status}" -eq 0 ]
	grep -qF "[tests/socle/test_guide.py] [tests/long/test_streams.py] dans" "${APPELS}"
}

@test "Machin dev-test --scenarios trouve le module qui charge plusieurs fonctionnalités" {
	# https://github.com/dascritch/machincast/issues/715 : tests/test_intranet_api.py charge aussi
	# intranet_calendar.feature et intranet_home.feature ; un nom qui n'en est qu'une partie ne le trouve pas.
	ecrire_modules
	mkdir -p "${PROJET}/tests/intranet"
	printf 'scenarios("intranet_api.feature", "intranet_home.feature", "intranet_calendar.feature")\n' \
		>"${PROJET}/tests/intranet/test_intranet_api.py"
	run "${MACHIN}" dev-test --scenarios intranet_calendar
	[ "${status}" -eq 0 ]
	grep -qF "[tests/socle/test_guide.py] [tests/intranet/test_intranet_api.py] dans" "${APPELS}"
	run --separate-stderr "${MACHIN}" dev-test --scenarios calendar
	[ "${status}" -eq 2 ]
}

@test "Machin dev-test --scenarios refuse une fonctionnalité inconnue, sans rien lancer" {
	ecrire_modules
	run --separate-stderr "${MACHIN}" dev-test --scenarios inconnue
	[ "${status}" -eq 2 ]
	[[ "${stderr}" == *"fonctionnalité inconnue : inconnue"* ]]
	[ ! -e "${APPELS}" ]
}

@test "Machin dev-test --scenarios sans fonctionnalité est refusé" {
	run --separate-stderr "${MACHIN}" dev-test --scenarios
	[ "${status}" -eq 2 ]
	[[ "${stderr}" == *"--scenarios demande au moins une fonctionnalité"* ]]
}

# ─── Machin dev-test --coverage (https://github.com/dascritch/machincast/issues/438) ───

@test "Machin dev-test --coverage lance pytest sous coverage, puis réunit et résume les mesures" {
	ecrire_outil "${VENV}" coverage
	run "${MACHIN}" dev-test --coverage
	[ "${status}" -eq 0 ]
	run cut -d ' ' -f 1 "${APPELS}"
	[ "${output}" = "$(printf '%s\n' ruff ruff mypy shellcheck coverage coverage coverage coverage bats)" ]
	grep -qF "coverage [erase] dans" "${APPELS}"
	grep -qF "coverage [run] [-m] [pytest] dans" "${APPELS}"
	grep -qF "coverage [combine] [--quiet] dans" "${APPELS}"
	grep -qF "coverage [report] dans" "${APPELS}"
	[[ "${output}" != *"pytest ["* ]]
}

@test "Machin dev-test --coverage affiche la couverture dans le bilan" {
	ecrire_outil "${VENV}" coverage
	run "${MACHIN}" dev-test --coverage
	[[ "${output}" == *"pytest"*"réussi"* ]]
	[[ "${output}" == *"coverage combine"*"réussi"* ]]
	[[ "${output}" == *"coverage report"*"réussi"* ]]
}

@test "Machin dev-test --coverage --scenarios ne mesure que les scénarios demandés" {
	ecrire_modules
	ecrire_outil "${VENV}" coverage
	run "${MACHIN}" dev-test --coverage --scenarios streams
	[ "${status}" -eq 0 ]
	grep -qF "coverage [run] [-m] [pytest] [tests/socle/test_code_rules.py] [tests/socle/test_architecture.py] [tests/socle/test_language.py] [tests/socle/test_documentation.py] [tests/socle/test_guide.py] [tests/long/test_streams.py] dans" "${APPELS}"
}

@test "sans coverage, Machin dev-test --coverage le signale avec ./install.sh --dev" {
	run "${MACHIN}" dev-test --coverage
	[ "${status}" -eq 1 ]
	[[ "${output}" == *"coverage introuvable"*"./install.sh --dev"* ]]
}

# ─── La liste des tests échoués, et --failed (https://github.com/dascritch/machincast/issues/1024) ───

# Les tests qui échouent, un par ligne, dans ${CASSES} : le bouchon de pytest inscrit ceux des chemins qu'on lui donne,
# tous sans chemin, comme tests/conftest.py ; celui de bats fait son rapport TAP, dans le répertoire de --output.
ecrire_tests_casses() {
	CASSES="${BATS_TEST_TMPDIR}/casses"
	LISTE="${PROJET}/tests-echoues.txt"
	export CASSES
	printf '%s\n' "$@" >"${CASSES}"
	ecrire_plugin horloge
	cat >"${VENV}/pytest" <<-'FIN'
		#!/bin/bash
		printf 'pytest' >>"${APPELS}"
		(($# > 0)) && printf ' [%s]' "$@" >>"${APPELS}"
		printf '\n' >>"${APPELS}"
		(($# > 0)) || set -- tests/
		code=0
		while IFS= read -r casse; do
			for chemin in "$@"; do
				if [[ "${casse}" == "${chemin}"* ]]; then
					printf '%s\n' "${casse}" >>"${MACHINCAST_FAILED_TESTS}"
					code=1
				fi
			done
		done <"${CASSES}"
		exit "${code}"
	FIN
	cat >"${BOUCHONS}/bats" <<-'FIN'
		#!/bin/bash
		printf 'bats' >>"${APPELS}"
		printf ' [%s]' "$@" >>"${APPELS}"
		printf '\n' >>"${APPELS}"
		filtre='.*' sortie="" code=0 numero=0
		while (($# > 0)); do
			case "$1" in
				--output) sortie="$2" ;;
				--filter) filtre="$2" ;;
			esac
			shift
		done
		while IFS= read -r casse; do
			nom="${casse#bats: }"
			if [[ "${casse}" == "bats: "* && "${nom}" =~ ${filtre} ]]; then
				numero=$((numero + 1))
				code=1
				printf 'not ok %s %s\n' "${numero}" "${nom}" >>"${sortie}/report.tap"
			fi
		done <"${CASSES}"
		exit "${code}"
	FIN
	chmod +x "${VENV}/pytest" "${BOUCHONS}/bats"
}

@test "Machin dev-test finit par la liste des tests échoués, de MachinCast, des plugins et de bats, et la garde" {
	ecrire_tests_casses "tests/a/test_a.py::test_un[non d\\xe9pli\\xe9]" "plugins/horloge/tests/test_h.py::test_heure" "bats: après p<TAB> (un)"
	run "${MACHIN}" dev-test
	[ "${status}" -eq 1 ]
	[ "$(cat "${LISTE}")" = "$(cat "${CASSES}")" ]
	[[ "${output}" == *"Bilan"*"Tests échoués : 3"*"Machin dev-test --failed"*"$(cat "${CASSES}")"* ]]
}

@test "sans test échoué, Machin dev-test ne donne pas de liste, et vide celle d'avant" {
	ecrire_tests_casses ""
	printf 'tests/a/test_a.py::test_vieux\n' >"${LISTE}"
	run "${MACHIN}" dev-test
	[ "${status}" -eq 0 ]
	[[ "${output}" != *"Tests échoués"* ]]
	[ ! -s "${LISTE}" ]
}

@test "Machin dev-test --failed ne relance que les tests échoués, et garde ceux qui échouent encore" {
	ecrire_tests_casses "tests/a/test_a.py::test_un" "tests/a/test_a.py::test_deux" "plugins/horloge/tests/test_h.py::test_heure" "bats: après p<TAB> (un)" "bats: deux + un"
	run "${MACHIN}" dev-test
	: >"${APPELS}"
	printf '%s\n' "tests/a/test_a.py::test_deux" "bats: après p<TAB> (un)" >"${CASSES}"
	run "${MACHIN}" dev-test --failed
	[ "${status}" -eq 1 ]
	[ "$(cat "${LISTE}")" = "$(cat "${CASSES}")" ]
	[ "$(cut -d ' ' -f 1,2,3 "${APPELS}")" = "$(printf '%s\n' "pytest [tests/a/test_a.py::test_un] [tests/a/test_a.py::test_deux]" "pytest [plugins/horloge/tests/test_h.py::test_heure]" "bats [tests/wrapper] [--report-formatter]")" ]
	[[ "${output}" == *"Tests échoués : 2"* ]]
	: >"${CASSES}"
	run "${MACHIN}" dev-test --failed
	[ "${status}" -eq 0 ]
	[ ! -s "${LISTE}" ]
}

@test "Machin dev-test --failed sans test échoué le dit, sans rien lancer" {
	ecrire_tests_casses ""
	run "${MACHIN}" dev-test --failed
	[ "${status}" -eq 0 ]
	[[ "${output}" == *"Aucun test échoué à relancer"* ]]
	[ ! -e "${APPELS}" ]
}

@test "Machin dev-test --failed interrompu garde la liste d'avant" {
	ecrire_tests_casses "tests/a/test_a.py::test_un" "tests/a/test_a.py::test_deux"
	cp "${CASSES}" "${LISTE}"
	# shellcheck disable=SC2016
	printf '#!/bin/bash\nkill -TERM "${PPID}"\n' >"${VENV}/pytest"
	run "${MACHIN}" dev-test --failed
	[ "${status}" -ne 0 ]
	[ "$(cat "${LISTE}")" = "$(cat "${CASSES}")" ]
}

@test "Machin dev-test --failed garde les tests que pytest refuse de lancer, comme un test renommé" {
	ecrire_tests_casses "tests/a/test_a.py::test_renomme" "plugins/horloge/tests/test_h.py::test_heure"
	cp "${CASSES}" "${LISTE}"
	printf '#!/bin/bash\nexit 4\n' >"${VENV}/pytest"
	run "${MACHIN}" dev-test --failed
	[ "${status}" -eq 1 ]
	[ "$(cat "${LISTE}")" = "$(cat "${CASSES}")" ]
}

@test "Machin dev-test --failed ne prend pas d'autre argument" {
	run --separate-stderr "${MACHIN}" dev-test --failed --scenarios streams
	[ "${status}" -eq 2 ]
	[[ "${stderr}" == *"--failed ne prend pas d'argument"* ]]
}

@test "Machin dev-test refuse une autre option" {
	run --separate-stderr "${MACHIN}" dev-test --vite
	[ "${status}" -eq 2 ]
	[[ "${stderr}" == *"option inconnue de dev-test : --vite"* ]]
}

@test "Machin dev ne prend toujours aucun argument" {
	run --separate-stderr "${MACHIN}" dev --scenarios streams
	[ "${status}" -eq 2 ]
	[[ "${stderr}" == *"dev ne prend pas d'argument"* ]]
}

# ─── Machin dev ────────────────────────────────────────────

# Lance Machin dev depuis un autre répertoire, avec les commandes données sur l'entrée standard.
machin_dev() {
	cd "${BATS_TEST_TMPDIR}" || return
	HOME="${BATS_TEST_TMPDIR}" run "${2:--0}" --separate-stderr "${MACHIN}" dev <<<"$1"
}

@test "Machin dev ouvre un sous-shell dans le répertoire de MachinCast, venv activé" {
	# shellcheck disable=SC2016
	machin_dev 'printf "%s|%s|%s\n" "${PWD}" "${VIRTUAL_ENV}" "${MACHINCAST_DEV}"'
	[ "${status}" -eq 0 ]
	[[ "${output}" == *"${PROJET}|${PROJET}/.venv|1"* ]]
}

@test "l'invite du sous-shell de Machin dev le signale" {
	# shellcheck disable=SC2016
	machin_dev 'printf "%s\n" "${PS1}"'
	[[ "${output}" == *"(MachinCast dev)"* ]]
}

@test "exit sort du sous-shell de Machin dev, avec son code" {
	machin_dev 'exit 4' -4
	[ "${status}" -eq 4 ]
}

@test "le sous-shell de Machin dev lit encore le .bashrc du compte" {
	printf 'MARQUE_BASHRC=lu\n' >"${BATS_TEST_TMPDIR}/.bashrc"
	# shellcheck disable=SC2016
	machin_dev 'printf "%s\n" "${MARQUE_BASHRC-}"'
	[[ "${output}" == *"lu"* ]]
}

@test "sans venv, Machin dev le signale avec ./install.sh --dev et le code 127" {
	rm -r "${PROJET}/.venv"
	machin_dev 'exit 0' -127
	[ "${status}" -eq 127 ]
	[[ "${stderr}" == *"${PROJET}/.venv"*"./install.sh --dev"* ]]
}

# ─── Aide ──────────────────────────────────────────────────

@test "l'aide complète de Machin a une section Développement" {
	run "${MACHIN}" --help
	[[ "${output}" == *"Développement"*"dev "*"dev-test"*"./install.sh --dev"* ]]
}

# ─── Machin dev-screenshots ───────────────────────────────────

@test "Machin dev-screenshots produit les captures du guide avec le Python du venv, depuis le répertoire de MachinCast" {
	ecrire_outil "${VENV}" python
	cd "${BATS_TEST_TMPDIR}"
	run "${MACHIN}" dev-screenshots
	[ "${status}" -eq 0 ]
	grep -qF "python [-m] [tests.screenshots] dans ${PROJET}, venv ${PROJET}/.venv" "${APPELS}"
}

@test "Machin dev-screenshots transmet le répertoire où écrire les captures" {
	ecrire_outil "${VENV}" python
	run "${MACHIN}" dev-screenshots /tmp/essai
	[ "${status}" -eq 0 ]
	grep -qF "python [-m] [tests.screenshots] [/tmp/essai] dans ${PROJET}" "${APPELS}"
}

@test "Machin dev-screenshots refuse --config : il n'écrit que dans la base de test" {
	run --separate-stderr "${MACHIN}" --config autre.toml dev-screenshots
	[ "${status}" -eq 2 ]
	[[ "${stderr}" == *"--config ne s'applique pas à dev-screenshots"* ]]
}

@test "Machin dev-screenshots refuse plus d'un répertoire" {
	run --separate-stderr "${MACHIN}" dev-screenshots un deux
	[ "${status}" -eq 2 ]
	[[ "${stderr}" == *"dev-screenshots prend au plus un répertoire"* ]]
}

# ─── Les plugins (https://github.com/dascritch/machincast/issues/585) ───

# Un plugin factice, avec son src/ et ses tests/.
ecrire_plugin() {
	mkdir -p "${PROJET}/plugins/$1/src" "${PROJET}/plugins/$1/tests"
}

@test "Machin dev-test vérifie chaque plugin qui a des tests, à part, après MachinCast" {
	ecrire_plugin horloge
	mkdir -p "${PROJET}/plugins/sans-tests/src"
	run "${MACHIN}" dev-test
	[ "${status}" -eq 0 ]
	run cut -d ' ' -f 1,2,3 "${APPELS}"
	[ "${output}" = "$(printf '%s\n' "ruff [check] [--no-cache]" "ruff [format] [--no-cache]" "mypy [--strict] [src/]" "shellcheck [-x] [install.sh]" "pytest dans ${PROJET}," "mypy [--strict] [plugins/horloge/src]" "pytest [plugins/horloge/tests] dans" "bats [tests/wrapper] [--report-formatter]")" ]
	run "${MACHIN}" dev-test
	[[ "${output}" == *"mypy horloge"*"réussi"* ]]
	[[ "${output}" == *"pytest horloge"*"réussi"* ]]
}

@test "Machin dev-test --scenarios ne vérifie les plugins que pour le nom plugins" {
	ecrire_modules
	ecrire_plugin horloge
	mkdir -p "${PROJET}/tests/plugins"
	printf 'scenarios("plugins.feature")\n' >"${PROJET}/tests/plugins/test_plugins.py"
	touch "${PROJET}/tests/features/plugins.feature"
	run "${MACHIN}" dev-test --scenarios streams
	run grep -c "plugins/horloge" "${APPELS}"
	[ "${output}" -eq 0 ]
	run "${MACHIN}" dev-test --scenarios plugins
	grep -qF "pytest [tests/socle/test_code_rules.py] [tests/socle/test_architecture.py] [tests/socle/test_language.py] [tests/socle/test_documentation.py] [tests/socle/test_guide.py] [tests/plugins/test_plugins.py] " "${APPELS}"
	grep -qF "pytest [plugins/horloge/tests] " "${APPELS}"
}

#!/usr/bin/env bash
# Joue un groupe de tests en CI (https://github.com/dascritch/machincast/issues/738) et écrit les durées dans
# durees.md. Chaque module tourne dans son processus : un plantage de Qt ou de GStreamer reste limité à son module.
# Usage : lancer.sh 1|2|3|4|plugins|wrapper
set -uo pipefail

GROUPES=4
groupe="${1:?groupe manquant}"
echecs=()
# shellcheck disable=SC1091
. .venv/bin/activate

printf '| Module | Durée (s) | Résultat |\n| --- | ---: | --- |\n' >durees.md

jouer() {
	local nom="$1" debut="${SECONDS}" code=0 resultat="ok"
	shift
	echo "::group::${nom}"
	timeout 900 "$@" || code=$?
	echo "::endgroup::"
	# 5 : aucun test retenu, un module dont tous les scénarios sont « release ».
	if [[ "${code}" != 0 && "${code}" != 5 ]]; then
		resultat="échec (${code})"
		echecs+=("${nom}")
		echo "::error::${nom} : échec (${code})"
	fi
	printf '| %s | %s | %s |\n' "${nom}" "$((SECONDS - debut))" "${resultat}" >>durees.md
}

# Exclus du check : les tests réservés au poste de développement et les tests longs.
exclus=()
while IFS= read -r test; do
	[[ -z "${test}" || "${test}" == \#* ]] || exclus+=("--deselect=${test}")
done < <(cat tests/integration_ci/hors_ci.txt tests/integration_ci/long_running.txt)

pytest_module() {
	jouer "$1" python -m pytest "$1" "${exclus[@]}" --timeout=120 -q -rfE -p no:cacheprovider
}

case "${groupe}" in
	plugins)
		for dossier in plugins/*/tests; do
			pytest_module "${dossier}"
		done
		;;
	wrapper)
		jouer tests/wrapper bats tests/wrapper
		;;
	*)
		rang=0
		while IFS= read -r module; do
			rang=$((rang + 1))
			if ((rang % GROUPES == groupe % GROUPES)); then
				pytest_module "${module}"
			fi
		done < <(find tests -name 'test_*.py' -not -path 'tests/integration_ci/*' | sort)
		;;
esac

if ((${#echecs[@]})); then
	printf 'En échec : %s\n' "${echecs[*]}"
	exit 1
fi

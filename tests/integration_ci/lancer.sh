#!/usr/bin/env bash
# Joue un groupe de tests en CI (https://github.com/dascritch/machincast/issues/738) et écrit les durées dans
# durees.md. Chaque module tourne dans son processus : un plantage de Qt ou de GStreamer reste limité à son module.
# Chaque module écrit son rapport JUnit XML dans rapports/, que le workflow publie
# (https://github.com/dascritch/machincast/issues/846).
# Usage : lancer.sh 1|2|3|4|wrapper
#         lancer.sh plugins [<nom>…]   sans nom, tous les plugins
set -uo pipefail

GROUPES=4
groupe="${1:?groupe manquant}"
echecs=()
# shellcheck disable=SC1091
. .venv/bin/activate

printf '| Module | Durée (s) | Résultat |\n| --- | ---: | --- |\n' >durees.md
mkdir -p rapports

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

pytest_module() {
	# tests/socle/test_base.py → rapports/tests-socle-test_base.py.xml
	local rapport="rapports/${1//\//-}.xml"
	jouer "$1" python -m pytest "$1" --timeout=120 -q -rfE -p no:cacheprovider --junitxml="${rapport}" -o junit_family=xunit1
}

case "${groupe}" in
	plugins)
		dossiers=(plugins/*/tests)
		if (($# > 1)); then
			dossiers=("${@:2}")
			dossiers=("${dossiers[@]/#/plugins/}")
			dossiers=("${dossiers[@]/%//tests}")
		fi
		for dossier in "${dossiers[@]}"; do
			pytest_module "${dossier}"
		done
		;;
	wrapper)
		jouer tests/wrapper bats --report-formatter junit --output rapports tests/wrapper
		;;
	*)
		rang=0
		while IFS= read -r module; do
			rang=$((rang + 1))
			if ((rang % GROUPES == groupe % GROUPES)); then
				pytest_module "${module}"
			fi
		# integration_ci et contrat ont leur job ; poste, long et release ne se jouent pas ici (tests/README.md).
		done < <(find tests -name 'test_*.py' -not -path 'tests/integration_ci/*' -not -path 'tests/contrat/*' \
			-not -path 'tests/poste/*' -not -path 'tests/long/*' -not -path 'tests/release/*' | sort)
		;;
esac

if ((${#echecs[@]})); then
	printf 'En échec : %s\n' "${echecs[*]}"
	exit 1
fi

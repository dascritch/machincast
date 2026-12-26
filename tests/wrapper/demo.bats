#!/usr/bin/env bats
# Machin demo : le player, le webserver et l'interface, dans un seul terminal
# (https://github.com/dascritch/machincast/issues/1117).

# ${stderr} est rempli par « run --separate-stderr » de bats.
# shellcheck disable=SC2154
bats_require_minimum_version 1.5.0

setup() {
	load aide_test
	preparer_projet
	JOURNAL="${BATS_TEST_TMPDIR}/journal"
	export JOURNAL
	: >"${JOURNAL}"
	ecrire_programme Machin_player
	ecrire_programme Machin_webserver
	ecrire_programme Machin_interface
	ecrire_systemctl not-found
}

# Un programme qui dit ses arguments, tourne DUREE_<nom> secondes, ou jusqu'à SIGTERM, qu'il note, et rend CODE_<nom>.
ecrire_programme() {
	cat >"${VENV}/$1" <<-FIN
		#!/bin/bash
		trap 'printf "%s arrêté\n" "$1" >>"\${JOURNAL}"; exit 0' TERM
		printf 'lancé'
		if ((\$# > 0)); then printf ' [%s]' "\$@"; fi
		printf '\n'
		printf '%s lancé\n' "$1" >>"\${JOURNAL}"
		for ((i = 0; i < \${DUREE_$1:-100} * 10; i++)); do sleep 0.1; done
		printf '%s terminé\n' "$1" >>"\${JOURNAL}"
		exit "\${CODE_$1:-0}"
	FIN
	chmod +x "${VENV}/$1"
}

# Un systemctl qui dit l'unité du service chargée (loaded) ou inconnue (not-found).
ecrire_systemctl() {
	printf '#!/bin/bash\necho "%s"\n' "$1" >"${BOUCHONS}/systemctl"
	chmod +x "${BOUCHONS}/systemctl"
}

@test "Machin demo lance les trois programmes avec la même configuration, et nomme leurs messages" {
	DUREE_Machin_interface=1 run "${MACHIN}" --config essai.toml demo
	[ "${status}" -eq 0 ]
	for programme in player webserver interface; do
		[[ "${output}" == *"${programme}"*" │ lancé [--config] [essai.toml]"* ]]
	done
}

@test "Machin demo : fermer l'interface arrête proprement les deux autres" {
	DUREE_Machin_interface=1 run "${MACHIN}" demo
	[ "${status}" -eq 0 ]
	grep -q "Machin_interface terminé" "${JOURNAL}"
	grep -q "Machin_player arrêté" "${JOURNAL}"
	grep -q "Machin_webserver arrêté" "${JOURNAL}"
}

@test "Machin demo : le code de sortie est celui de l'interface" {
	DUREE_Machin_interface=1 CODE_Machin_interface=1 run "${MACHIN}" demo
	[ "${status}" -eq 1 ]
}

@test "Machin demo : un programme qui s'arrête seul est annoncé, et les autres continuent" {
	DUREE_Machin_webserver=0 CODE_Machin_webserver=4 DUREE_Machin_interface=2 run "${MACHIN}" demo
	[ "${status}" -eq 0 ]
	[[ "${output}" == *"webserver │ arrêté, code 4"* ]]
	[ "$(grep -c "Machin_player arrêté" "${JOURNAL}")" -eq 1 ]
	grep -q "Machin_interface terminé" "${JOURNAL}"
}

# Lance Machin demo dans son propre groupe, comme un terminal, et attend ses trois programmes ; son pid est dans ${DEMO}.
lancer_dans_un_terminal() {
	setsid "${MACHIN}" demo >"${BATS_TEST_TMPDIR}/sortie" 2>&1 3>&- &
	DEMO=$!
	attendre_lignes lancé 3
}

# Attend que le journal ait $2 lignes qui contiennent $1.
attendre_lignes() {
	local _essai
	for _essai in {1..100}; do
		[ "$(grep -c "$1" "${JOURNAL}")" -ge "$2" ] && return 0
		sleep 0.1
	done
	return 1
}

@test "Machin demo : Ctrl-C ferme l'interface d'abord, puis arrête les deux autres" {
	lancer_dans_un_terminal
	kill -TERM -- "-${DEMO}"
	wait "${DEMO}"
	[ "$(grep -c arrêté "${JOURNAL}")" -eq 3 ]
	[ "$(grep arrêté "${JOURNAL}" | head -1)" = "Machin_interface arrêté" ]
}

@test "Machin demo : une interface qui refuse de se fermer garde tout en marche, jusqu'à sa fermeture" {
	sed -i "s/^trap .*/trap 'printf \"question\\\\n\" >>\"\${JOURNAL}\"' TERM/" "${VENV}/Machin_interface"
	export DUREE_Machin_interface=3
	lancer_dans_un_terminal
	kill -TERM -- "-${DEMO}"
	attendre_lignes question 1
	sleep 0.5
	run grep -c arrêté "${JOURNAL}"
	[ "${output}" -eq 0 ]
	wait "${DEMO}"
	[ "$(grep -c arrêté "${JOURNAL}")" -eq 2 ]
}

@test "Machin demo : le service de diffusion installé, il refuse et ne lance rien" {
	ecrire_systemctl loaded
	run --separate-stderr "${MACHIN}" demo
	[ "${status}" -eq 1 ]
	[[ "${stderr}" == *"le service de diffusion est installé"* ]]
	[ ! -s "${JOURNAL}" ]
}

@test "Machin demo : un binaire absent est signalé avec le code 127, sans rien lancer" {
	rm "${VENV}/Machin_interface"
	run --separate-stderr "${MACHIN}" demo
	[ "${status}" -eq 127 ]
	[[ "${stderr}" == *"Machin_interface"* ]]
	[ ! -s "${JOURNAL}" ]
}

@test "Machin demo ne prend aucun argument" {
	run --separate-stderr "${MACHIN}" demo player
	[ "${status}" -eq 2 ]
}

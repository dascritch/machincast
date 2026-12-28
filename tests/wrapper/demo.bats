#!/usr/bin/env bats
# Machin demo : le player, ses envois, le webserver et l'interface, dans un seul terminal
# (https://github.com/dascritch/machincast/issues/1117) ; Machin trial : le player et ses envois
# (https://github.com/dascritch/machincast/issues/1122).

# ${stderr} est rempli par « run --separate-stderr » de bats.
# shellcheck disable=SC2154
bats_require_minimum_version 1.5.0

setup() {
	load aide_test
	preparer_projet
	JOURNAL="${BATS_TEST_TMPDIR}/journal"
	export JOURNAL
	: >"${JOURNAL}"
	OPTIONS=()
	ecrire_programme Machin_player
	ecrire_programme Machin_cast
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

@test "Machin demo lance les quatre programmes avec la même configuration, et nomme leurs messages" {
	DUREE_Machin_interface=1 run "${MACHIN}" --config essai.toml demo
	[ "${status}" -eq 0 ]
	for programme in player cast webserver interface; do
		[[ "${output}" == *"${programme}"*" │ lancé [--config] [essai.toml]"* ]]
	done
}

@test "Machin demo : fermer l'interface arrête proprement les autres" {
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

# Lance Machin demo dans son propre groupe, comme un terminal, ou Machin $1, et attend ses $2 programmes ; son pid est dans
# ${DEMO}. Ses options sont dans OPTIONS.
lancer_dans_un_terminal() {
	setsid "${MACHIN}" "${OPTIONS[@]}" "${1:-demo}" >"${BATS_TEST_TMPDIR}/sortie" 2>&1 3>&- &
	DEMO=$!
	attendre_lignes lancé "${2:-4}"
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

@test "Machin demo : Ctrl-C ferme l'interface d'abord, puis arrête les autres" {
	lancer_dans_un_terminal
	kill -TERM -- "-${DEMO}"
	wait "${DEMO}"
	[ "$(grep -c arrêté "${JOURNAL}")" -eq 4 ]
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
	[ "$(grep -c arrêté "${JOURNAL}")" -eq 3 ]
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
	# Sans le venv du dépôt, que Machin dev-test met dans le PATH : la vraie interface y serait trouvée.
	PATH="${BOUCHONS}:/usr/bin:/bin" run -127 --separate-stderr "${MACHIN}" demo
	[[ "${stderr}" == *"Machin_interface"* ]]
	[ ! -s "${JOURNAL}" ]
}

@test "Machin demo ne prend aucun argument" {
	run --separate-stderr "${MACHIN}" demo player
	[ "${status}" -eq 2 ]
}

# ─── Les paramètres du service changés (https://github.com/dascritch/machincast/issues/1171) ───

# Ce que fait l'interface à la validation des paramètres du service : elle prévient le Machin demo qui l'a lancée.
prevenir_la_demo() {
	kill -USR1 "$(cat "${BATS_TEST_TMPDIR}/demo")"
}

noter_la_demo() {
	sed -i "2i printf '%s' \"\${MACHINCAST_DEMO}\" >'${BATS_TEST_TMPDIR}/demo'" "${VENV}/Machin_interface"
}

@test "Machin demo : prévenu par l'interface, il relance le player et ses envois, et laisse les autres" {
	noter_la_demo
	OPTIONS=(--config essai.toml)
	lancer_dans_un_terminal
	prevenir_la_demo
	attendre_lignes lancé 6
	[ "$(grep -c "Machin_player lancé" "${JOURNAL}")" -eq 2 ]
	[ "$(grep -c "Machin_cast lancé" "${JOURNAL}")" -eq 2 ]
	[ "$(grep -c arrêté "${JOURNAL}")" -eq 2 ]
	[ "$(grep -c "player    │ lancé \[--config\] \[essai.toml\]" "${BATS_TEST_TMPDIR}/sortie")" -eq 2 ]
	grep -q "Paramètres du service changés" "${BATS_TEST_TMPDIR}/sortie"
	kill -TERM -- "-${DEMO}"
	wait "${DEMO}"
	[ "$(grep -c arrêté "${JOURNAL}")" -eq 6 ]
}

@test "Machin demo : prévenu, il relance un player en échec, mais pas une diffusion arrêtée exprès" {
	noter_la_demo
	export DUREE_Machin_player=0 CODE_Machin_player=2
	lancer_dans_un_terminal
	attendre_lignes "Machin_player terminé" 1
	sleep 0.3
	prevenir_la_demo
	attendre_lignes "Machin_player lancé" 2
	attendre_lignes "Machin_cast lancé" 2
	kill -TERM -- "-${DEMO}"
	wait "${DEMO}"

	: >"${JOURNAL}"
	export CODE_Machin_player=0
	lancer_dans_un_terminal
	attendre_lignes "Machin_player terminé" 1
	sleep 0.3
	prevenir_la_demo
	attendre_lignes "Machin_cast lancé" 2
	prevenir_la_demo
	attendre_lignes "Machin_cast lancé" 3
	[ "$(grep -c "Machin_player lancé" "${JOURNAL}")" -eq 1 ]
	kill -TERM -- "-${DEMO}"
	wait "${DEMO}"
}

# ─── Machin trial ──────────────────────────────────────────

@test "Machin trial lance le player et ses envois, avec la configuration, avant ou après son nom" {
	DUREE_Machin_player=1 run "${MACHIN}" trial --config essai.toml
	[ "${status}" -eq 0 ]
	[[ "${output}" == *"player"*" │ lancé [--config] [essai.toml]"* ]]
	[[ "${output}" == *"cast"*" │ lancé [--config] [essai.toml]"* ]]
	[ "$(grep -c lancé "${JOURNAL}")" -eq 2 ]
	DUREE_Machin_player=1 run "${MACHIN}" --config essai.toml trial
	[[ "${output}" == *"cast"*" │ lancé [--config] [essai.toml]"* ]]
}

@test "Machin trial : la fin du player, que l'interface arrête, arrête aussi ses envois, et donne son code" {
	DUREE_Machin_player=1 CODE_Machin_player=2 run "${MACHIN}" trial
	[ "${status}" -eq 2 ]
	grep -q "Machin_cast arrêté" "${JOURNAL}"
}

@test "Machin trial : Ctrl-C arrête le player d'abord, puis ses envois" {
	lancer_dans_un_terminal trial 2
	kill -TERM -- "-${DEMO}"
	wait "${DEMO}"
	[ "$(grep arrêté "${JOURNAL}" | tr '\n' ' ')" = "Machin_player arrêté Machin_cast arrêté " ]
}

@test "Machin trial : le service de diffusion installé, il refuse et ne lance rien" {
	ecrire_systemctl loaded
	run --separate-stderr "${MACHIN}" trial
	[ "${status}" -eq 1 ]
	[ ! -s "${JOURNAL}" ]
}

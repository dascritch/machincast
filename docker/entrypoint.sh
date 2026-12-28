#!/usr/bin/env bash
# Prépare le conteneur Ubuntu 26.04 pour MachinCast : le PostgreSQL de test et ses rôles, puis le venv
# /work/.venv, monté dans un volume nommé par docker-compose.yml. Les tests et les binaires se lancent ensuite
# comme sur le poste de développement (bin/Machin dev-test --scenarios …).
set -euo pipefail

cd /work
git config --global --add safe.directory /work

# PostgreSQL de test : le cluster de l'installation démarre sans systemd dans le conteneur.
read -r version cluster _status <<<"$(pg_lsclusters --no-header | head -n 1)"
if [[ "$(pg_lsclusters --no-header | awk '{print $4}' | head -n 1)" != "online" ]]; then
	pg_ctlcluster "${version}" "${cluster}" start
fi

os_user="$(id -un)"
if ! su postgres -c "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname = '${os_user}'\"" | grep -qx 1; then
	su postgres -c "createuser '${os_user}'"
fi
for role in machincast_player machincast_cast machincast_indexer machincast_interface machincast_webserver; do
	if ! su postgres -c "psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname = '${role}'\"" | grep -qx 1; then
		su postgres -c "psql -qc 'CREATE ROLE ${role} NOLOGIN'"
	fi
done
if ! su postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname = 'machincast_test'\"" | grep -qx 1; then
	su postgres -c "createdb --owner='${os_user}' machincast_test"
fi
su postgres -c "psql -qc 'GRANT machincast_player, machincast_cast, machincast_indexer, machincast_interface, machincast_webserver TO \"${os_user}\" WITH INHERIT FALSE, SET TRUE'"

# Le venv Linux vit dans un volume nommé, à /work/.venv (chemin attendu par bin/Machin).
# Il se réinstalle quand pyproject.toml ou constraints.txt change.
stamp="$(sha256sum /work/pyproject.toml /work/constraints.txt | sha256sum | awk '{print $1}')"
marker="/work/.venv/.machincast-dependencies"
if [[ ! -x /work/.venv/bin/pytest ]] || [[ ! -f "${marker}" ]] || [[ "$(cat "${marker}")" != "${stamp}" ]]; then
	python3 -m venv /work/.venv
	/work/.venv/bin/pip install --disable-pip-version-check -c /work/constraints.txt -e '.[dev]' pytest-timeout
	printf '%s\n' "${stamp}" >"${marker}"
fi

exec "$@"

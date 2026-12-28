#!/usr/bin/env bash
# Prépare un conteneur Ubuntu jetable pour la suite de tests (https://github.com/dascritch/machincast/issues/738) :
# un compte sans privilège, la base de test sur socket Unix (authentification peer) et le venv.
# Se lance en root, à la racine du dépôt. Jamais sur un poste : il crée un compte et des rôles.
set -euo pipefail

useradd --create-home dev
read -r version grappe _ < <(pg_lsclusters --no-header)
pg_ctlcluster "${version}" "${grappe}" start
su postgres -c "createuser dev && createdb --owner=dev machincast_test"
roles=()
for binaire in player cast indexer interface webserver; do
	su postgres -c "psql -qc 'CREATE ROLE machincast_${binaire} NOLOGIN'"
	roles+=("machincast_${binaire}")
done
liste="$(IFS=,; printf '%s' "${roles[*]}")"
su postgres -c "psql -qc 'GRANT ${liste} TO dev WITH INHERIT FALSE, SET TRUE'"

chown -R dev:dev .
su dev -c "python3 -m venv .venv && .venv/bin/pip install -q -c constraints.txt -e '.[dev]' pytest-timeout"

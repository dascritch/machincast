#!/usr/bin/env bash
# Installe ou met à jour l'imprévu vers un feed (sans option), le désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/473. Il n'a ni table ni colonne à lui : ses imprévus
# sont des événements du cœur.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

#!/usr/bin/env bash
# Installe ou met à jour l'audit des rotations (sans option), le désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/433. Il n'a ni table ni colonne à lui : les
# rotations visées et l'événement estimé sont des paramètres de la table parameters du cœur.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

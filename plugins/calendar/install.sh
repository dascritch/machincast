#!/usr/bin/env bash
# Installe ou met à jour le calendrier (sans option), le désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/662. Le plugin n'a ni table ni colonne : il lit la
# grille.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

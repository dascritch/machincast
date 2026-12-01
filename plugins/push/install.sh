#!/usr/bin/env bash
# Installe ou met à jour le plugin « push » (sans option), le désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/123. Le plugin n'a ni table ni colonne : ses canaux sont
# des paramètres de la table parameters du cœur, leurs secrets chiffrés.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

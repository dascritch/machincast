#!/usr/bin/env bash
# Installe ou met à jour les étiquettes (sans option), les désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/1096. Leurs tables sont celles du cœur : le plugin n'en
# crée aucune, et les laisse telles quelles quand il part.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

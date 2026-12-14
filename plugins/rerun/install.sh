#!/usr/bin/env bash
# Installe ou met à jour les rediffusions (sans option), les désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/664. Le plugin n'a ni table ni colonne : une
# rediffusion est un événement, ses réglages dans sa colonne properties, sous la clé « rerun ».
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

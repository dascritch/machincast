#!/usr/bin/env bash
# Installe ou met à jour les formes d'onde arc-en-ciel (sans option), les désinstalle (--remove), ou dit ce qui serait
# fait (--simulation) : https://github.com/dascritch/machincast/issues/807. Le plugin n'a ni table, ni colonne, ni
# réglage : désactivé, la forme d'onde redevient grise.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

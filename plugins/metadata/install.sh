#!/usr/bin/env bash
# Installe ou met à jour les métadonnées (sans option), les désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/649. Il n'a ni table ni colonne à lui : ses champs
# et son répertoire sont des paramètres de la table parameters du cœur, et les valeurs d'une émission sont dans sa
# colonne properties.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

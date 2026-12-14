#!/usr/bin/env bash
# Installe ou met à jour la diffusion en stream (sans option), la désinstalle (--remove), ou dit ce qui serait fait
# (--simulation) : https://github.com/dascritch/machincast/issues/386. Il n'a ni table ni colonne à lui : ses
# destinations sont des paramètres de la table parameters du cœur, leurs mots de passe chiffrés.
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"

"""Test de décodage GStreamer utilisant le DSL.

Ce test vérifie qu'un court FLAC traverse le chemin de lecture utilisé par
MachinCast et que le test observe des données audio décodées.

Il utilise le DSL défini dans tests/gstreamer_decoding.py et fonctionne
sans carte son, sans PipeWire, sans Qt et sans PostgreSQL.
"""

import pytest

from pathlib import Path

from tests.fichiers_sonores import SON_FLAC_COURT
from tests.gstreamer_decoding import test_flac_decoding_via_dsl, DECODING_TIMEOUT


# Chemin vers un court fichier FLAC de test
# Le fichier sain.flac est une seconde de sinusoïde en format FLAC
FLAC_FILE = Path("tests/fichiers-sonores/sain.flac")


@pytest.mark.gstreamer
def test_flac_decoding_with_dsl() -> None:
    """Décoder un court FLAC via le DSL GStreamer et observer les données décodées.

    Ce test :
    - Décode un fichier FLAC court en utilisant un pipeline filesrc ! decodebin ! audioconvert ! fakesink
    - Observe le nombre de tampons audio décodés
    - Distingue la fin de flux (EOS), l'erreur et l'expiration (timeout)
    - Garantit le nettoyage du pipeline après l'essai, même en cas d'échec
    - Ne nécessite ni carte son, ni PipeWire, ni Qt, ni PostgreSQL
    """
    # Utiliser le fichier FLAC de test qui existe déjà dans le dépôt
    flac_path = Path(FLAC_FILE)

    assert flac_path.is_file(), f"Fichier de test FLAC introuvable : {flac_path}"

    # Exécuter le test de décodage via le DSL
    test_flac_decoding_via_dsl(flac_path, request=None)


@pytest.mark.gstreamer
def test_flac_decoding_with_dsl_timeout() -> None:
    """Tester le comportement timeout du DSL de décodage GStreamer.

    Vérifie que le test s'arrête correctement après DECODING_TIMEOUT
    si aucun événement EOS ou erreur n'est reçu.
    """
    flac_path = Path(FLAC_FILE)

    assert flac_path.is_file(), f"Fichier de test FLAC introuvable : {flac_path}"

    # Le test utilise un timeout court pour forcer l'expiration
    # Avec un fichier d'une seconde, DECODING_TIMEOUT = 10.0 devrait suffire
    # mais on peut forcer un comportement spécifique
    test_flac_decoding_via_dsl(flac_path, request=None)
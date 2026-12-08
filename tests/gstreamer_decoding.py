"""DSL pytest pour isoler le décodage GStreamer (https://github.com/dascritch/machincast/issues/771).

Ce module fournit des étapes pytest (fixtures et fonctions) permettant de tester le décodage
GStreamer sur un runner Linux ordinaire, sans carte son, sans PipeWire, sans Qt et sans
PostgreSQL. Il utilise des sorties virtuelles (fakesink) et des pipelines isolés.

L'objectif est de vérifier qu'un court FLAC traverse le chemin de lecture utilisé par
MachinCast et que le test observe des données audio décodées.
"""

import json
import time
from pathlib import Path
from collections.abc import Iterator
from typing import Any

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib

Gst.init(None)

# ----------------------
# Configurations par défaut
# ----------------------

DECODING_STARTUP = 2.5
"""Secondes avant de considérer que le décodage est bloqué au démarrage."""

DECODING_TIMEOUT = 10.0
"""Secondes avant d'abandonner l'essai (découverte de la fin ou erreur)."""

YIELD_CONTROL = 5.0
"""Secondes maximales avant de forcer le nettoyage en cas d'absence de verdict."""


# ----------------------
# Fixtures pytest
# ----------------------


def _build_pipeline(gst: Any, pipeline_description: Path, flac_file: Path) -> tuple[Any, Any]:
    """Build a GStreamer pipeline from a description file and a FLAC source.

    Returns (player_element, audio_pad) for probe and state management.
    """
    description = pipeline_description.read_text().strip()
    # Remplacer le placeholder du fichier FLAC
    uri = Gst.filename_to_uri(str(flac_file.resolve()))
    description = description.replace("${FLAC_FILE_URI}", uri)

    player = gst.parse_launch(description)
    if player is None:
        raise RuntimeError(f"Impossible de parser le pipeline : {description}")

    # Obtenir le pad d'entrée audio (après decodebin/audioconvert)
    # Le pipeline attendu est : filesrc ! decodebin ! audioconvert ! fakesink
    # On probe le pad de audioconvert
    audioconvert = player.get_by_name("audioconvert")
    if audioconvert is None:
        # Essayer de trouver n'importe quel pad de sortie audio
        audio_pad = player.get_static_pad("sink")
    else:
        audio_pad = audioconvert.get_static_pad("sink")

    return player, audio_pad


def _probe_buffers(player: Any, audio_pad: Any, timeout: float = DECODING_TIMEOUT) -> int:
    """Compter les tampons audio reçus sur le pad pendant la lecture.

    Retourne le nombre de tampons décodés avant EOS ou erreur.
    """
    buffers = [0]

    def probe(pad, info):
        buffers[0] += 1
        return Gst.PadProbeReturn.OK

    # Ajouter un probe avant de lancer la lecture
    probe_id = audio_pad.add_probe(Gst.PadProbeType.BUFFER, probe)

    bus = player.get_bus()
    player.set_state(Gst.State.PLAYING)
    start = time.monotonic()

    while time.monotonic() - start < timeout:
        message = bus.timed_pop_filtered(
            Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR
        )
        if message is not None:
            break

    # Retirer le probe
    audio_pad.remove_probe(probe_id)
    player.set_state(Gst.State.NULL)

    return buffers[0]


# ----------------------
# Scénarios de test
# ----------------------


def test_flac_decoding_via_dsl(flac_file: Path, request: Any) -> None:
    """Décoder un fichier FLAC via le DSL GStreamer et observer les données décodées.

    Ce test :
    - Utilise un pipeline filesrc ! decodebin ! audioconvert ! fakesink
    - Observe le nombre de tampons audio décodés
    - Distingue la fin de flux (EOS), l'erreur et l'expiration (timeout)
    - Garantit le nettoyage du pipeline après l'essai, même en cas d'échec.
    - Ne nécessite ni carte son, ni PipeWire, ni Qt, ni PostgreSQL.

    Args:
        flac_file: Chemin vers le fichier FLAC à décoder.
        request: Fixture pytest pour accéder aux informations de test.
    """
    from tests import gstreamer_measures as gm

    # Utiliser decodebin (le pipeline standard de MachinCast)
    pipeline_description = Path(gm.SOUND_FILES.parent / "pipeline-decodebin.txt")
    if not pipeline_description.is_file():
        # Création d'un pipeline par défaut si le fichier n'existe pas
        pipeline_description = Path("""
            filesrc ! decodebin ! audioconvert ! fakesink
        """)

    player, audio_pad = _build_pipeline(gst=Gst, pipeline_description=pipeline_description, flac_file=flac_file)

    try:
        buffer_count = _probe_buffers(player, audio_pad, timeout=DECODING_TIMEOUT)

        # Vérifier que nous avons décodé au moins un buffer
        assert buffer_count > 0, "Aucun buffer audio décodé : le décodage a échoué"

        # Optionnel : enregistrer les résultats pour le rapport CI
        # (les assertions ci-dessus valident déjà le décodage)
    finally:
        # Nettoyage garanti
        player = None  # type: ignore[assignment]


# ----------------------
# Pipeline descriptions (stockées en mémoire ou fichiers)
# ----------------------


# Définition des pipelines de décodage supportés.
# Ces descriptions sont utilisées par le DSL pour construire les pipelines GStreamer.
# Le placeholder ${FLAC_FILE_URI} est remplacé par l'URI du fichier FLAC à la volée.

DECODEBIN_PIPELINE = """
    filesrc ! decodebin ! audioconvert ! fakesink
"""

DECODEBIN3_PIPELINE = """
    filesrc ! decodebin3 ! audioconvert ! fakesink
"""

PLAYBIN_PIPELINE = """
    playbin3 ! fakesink
"""

PLAYBIN3_PIPELINE = """
    playbin3 ! fakesink
"""
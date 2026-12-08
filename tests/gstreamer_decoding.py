"""DSL pytest pour isoler le décodage GStreamer (https://github.com/dascritch/machincast/issues/771).

Ce module fournit des fixtures et fonctions pytest pour tester le décodage
GStreamer sur un runner Linux ordinaire, sans carte son, sans PipeWire, sans
Qt et sans PostgreSQL. Il utilise des sorties virtuelles (fakesink) et des
pipelines isolés.

Objectif : vérifier qu'un court FLAC traverse le chemin de lecture utilisé par
MachinCast et que le test observe des données audio décodées.

Le DSL distingue trois issues : fin de flux (EOS), erreur, expiration
(timeout), et garantit le nettoyage du pipeline après l'essai, même en cas
d'échec.
"""

import time
from pathlib import Path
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

# ----------------------
# Verdicts possibles
# ----------------------


class Verdict:
    """Issue d'un essai de décodage."""

    SAIN = "sain"
    """Décodage réussi, fin de flux (EOS) reçue."""

    ERREUR = "erreur"
    """Erreur GStreamer reçue pendant le décodage."""

    EXPIRE = "expire"
    """Aucune issue avant le timeout."""


# ----------------------
# Construction du pipeline
# ----------------------


def build_pipeline(
    pipeline_description: str, flac_file: Path
) -> tuple[Any, Any, Any]:
    """Construire un pipeline GStreamer à partir d'une description et d'un fichier FLAC.

    Remplace le placeholder ${FLAC_FILE_URI} par l'URI du fichier FLAC.

    Returns (player, bus, audio_pad) pour la gestion du state et le probe.
    """
    description = pipeline_description.strip()
    uri = Gst.filename_to_uri(str(flac_file.resolve()))
    description = description.replace("${FLAC_FILE_URI}", uri)

    player = Gst.parse_launch(description)
    if player is None:
        raise RuntimeError(f"Impossible de parser le pipeline : {description}")

    bus = player.get_bus()
    if bus is None:
        raise RuntimeError("Le pipeline n'a pas de bus")

    # Obtenir le pad d'entrée de l'élément fakesink (où les tampons arrivent)
    fakesink = player.get_by_name("fakesink")
    if fakesink is None:
        raise RuntimeError("Le pipeline ne contient pas d'élément fakesink nommé")
    audio_pad = fakesink.get_static_pad("sink")
    if audio_pad is None:
        raise RuntimeError("Le pad sink de fakesink est introuvable")

    return player, bus, audio_pad


# ----------------------
# Décodage et observation
# ----------------------


def decode_and_observe(
    player: Any,
    bus: Any,
    audio_pad: Any,
    timeout: float = DECODING_TIMEOUT,
) -> tuple[str, int, float, str | None]:
    """Lancer le décodage et observer les tampons audio.

    Retourne (verdict, buffer_count, duration, error_message) :
    - verdict : Verdict.SAIN, Verdict.ERREUR ou Verdict.EXPIRE
    - buffer_count : nombre de tampons audio décodés observés
    - duration : durée de l'essai en secondes
    - error_message : message d'erreur GStreamer si verdict == ERREUR, None sinon

    Le pipeline est toujours remis à l'état NULL à la sortie, même en cas
    d'erreur ou d'exception.
    """
    buffers = [0]
    start = time.monotonic()
    verdict = Verdict.EXPIRE
    error_message: str | None = None

    def probe(_pad: Any, _info: Any) -> Any:
        buffers[0] += 1
        return Gst.PadProbeReturn.OK

    probe_id = audio_pad.add_probe(Gst.PadProbeType.BUFFER, probe)

    try:
        player.set_state(Gst.State.PLAYING)

        while time.monotonic() - start < timeout:
            message = bus.timed_pop_filtered(
                Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR
            )
            if message is not None:
                if message.type == Gst.MessageType.EOS:
                    verdict = Verdict.SAIN
                else:
                    verdict = Verdict.ERREUR
                    err, debug = message.parse_error()
                    error_message = f"{err.message} (debug: {debug})" if debug else err.message
                break

    finally:
        # Nettoyage garanti : retirer le probe et remettre le pipeline à NULL
        audio_pad.remove_probe(probe_id)
        player.set_state(Gst.State.NULL)

    duration = time.monotonic() - start
    return verdict, buffers[0], duration, error_message


# ----------------------
# Pipelines supportés
# ----------------------


DECODEBIN_PIPELINE = """
    filesrc location=${FLAC_FILE_URI} ! decodebin ! audioconvert ! fakesink name=fakesink
"""

DECODEBIN3_PIPELINE = """
    filesrc location=${FLAC_FILE_URI} ! decodebin3 ! audioconvert ! fakesink name=fakesink
"""
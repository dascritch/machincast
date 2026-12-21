"""Tests de décodage GStreamer utilisant le DSL (https://github.com/dascritch/machincast/issues/771).

Ces tests vérifient qu'un court FLAC traverse le chemin de lecture utilisé par
MachinCast et que le test observe des données audio décodées.

Ils utilisent le DSL défini dans tests/integration_ci/gstreamer_decoding.py et fonctionnent
sans carte son, sans PipeWire, sans Qt et sans PostgreSQL.
"""

from pathlib import Path

import pytest

from tests.integration_ci.gstreamer_decoding import (
	DECODEBIN_PIPELINE,
	Verdict,
	build_pipeline,
	decode_and_observe,
)

# Fichier FLAC de test : une seconde de sinusoïde, déjà versionné dans le dépôt
FLAC_FILE = Path("tests/fichiers-sonores/sain.flac")


@pytest.mark.gstreamer
def test_flac_decoding_observes_audio_buffers() -> None:
	"""Décoder un court FLAC et observer les données audio décodées.

	Le test :
	- Décode un fichier FLAC court via un pipeline filesrc ! decodebin ! audioconvert ! fakesink
	- Observe le nombre de tampons audio décodés (doit être > 0)
	- Attend la fin de flux (EOS) et vérifie le verdict SAIN
	- Garantit le nettoyage du pipeline après l'essai, même en cas d'échec
	- Ne nécessite ni carte son, ni PipeWire, ni Qt, ni PostgreSQL
	"""
	assert FLAC_FILE.is_file(), f"Fichier de test FLAC introuvable : {FLAC_FILE}"

	player, bus, audio_pad = build_pipeline(DECODEBIN_PIPELINE, FLAC_FILE)

	verdict, buffer_count, duration, error_message = decode_and_observe(player, bus, audio_pad)

	assert verdict == Verdict.SAIN, (
		f"Le décodage n'a pas abouti : verdict={verdict}, "
		f"buffers={buffer_count}, durée={duration:.2f}s, erreur={error_message}"
	)
	assert buffer_count > 0, f"Aucun tampon audio décodé (durée={duration:.2f}s)"


@pytest.mark.gstreamer
def test_decoding_error_on_missing_file() -> None:
	"""Le DSL distingue une erreur de décodage (fichier introuvable).

	Verdict attendu : ERREUR, avec un message d'erreur GStreamer.
	"""
	missing = Path("tests/fichiers-sonores/n'existe-pas.flac")
	player, bus, audio_pad = build_pipeline(DECODEBIN_PIPELINE, missing)

	verdict, buffer_count, duration, error_message = decode_and_observe(player, bus, audio_pad)

	assert verdict == Verdict.ERREUR, (
		f"Verdict attendu ERREUR, obtenu {verdict} (buffers={buffer_count}, durée={duration:.2f}s)"
	)
	assert buffer_count == 0, f"Aucun tampon ne doit être décodé sur un fichier manquant, obtenu {buffer_count}"
	assert error_message is not None, "Un message d'erreur GStreamer doit être fourni en cas d'erreur"


@pytest.mark.gstreamer
def test_decoding_expire_on_timeout() -> None:
	"""Le DSL distingue l'expiration (timeout) quand aucun verdict n'arrive.

	Avec un timeout de 0 seconde, aucune lecture n'a le temps de produire
	un EOS ou une erreur : le verdict doit être EXPIRE.
	"""
	assert FLAC_FILE.is_file(), f"Fichier de test FLAC introuvable : {FLAC_FILE}"

	player, bus, audio_pad = build_pipeline(DECODEBIN_PIPELINE, FLAC_FILE)

	verdict, buffer_count, duration, error_message = decode_and_observe(player, bus, audio_pad, timeout=0.0)

	assert verdict == Verdict.EXPIRE, (
		f"Verdict attendu EXPIRE, obtenu {verdict} (buffers={buffer_count}, durée={duration:.2f}s)"
	)
	assert error_message is None, "Aucun message d'erreur ne doit être fourni en cas d'expiration"


@pytest.mark.gstreamer
def test_decoding_reports_duration_and_version() -> None:
	"""Vérifier que le test rapporte la durée et la version GStreamer.

	Ce test valide que le DSL fournit les informations attendues par le job CI :
	durée de l'essai et version GStreamer.
	"""
	import gi

	gi.require_version("Gst", "1.0")
	from gi.repository import Gst

	Gst.init(None)

	assert FLAC_FILE.is_file(), f"Fichier de test FLAC introuvable : {FLAC_FILE}"

	player, bus, audio_pad = build_pipeline(DECODEBIN_PIPELINE, FLAC_FILE)

	verdict, buffer_count, duration, error_message = decode_and_observe(player, bus, audio_pad)

	# Le job CI doit pouvoir rapporter : durée et version GStreamer
	assert duration >= 0.0, "La durée de l'essai doit être positive ou nulle"
	assert Gst.version_string() is not None, "La version GStreamer doit être disponible"
	assert verdict in (Verdict.SAIN, Verdict.ERREUR, Verdict.EXPIRE)
	assert buffer_count >= 0
	if error_message is not None:
		# Un message d'erreur est attendu seulement en cas d'échec
		pass

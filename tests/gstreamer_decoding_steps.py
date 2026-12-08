"""Étapes des scénarios de décodage GStreamer (https://github.com/dascritch/machincast/issues/771).

Chargé comme greffon pytest par tests/conftest.py.
"""

from pathlib import Path

import pytest
from pytest_bdd import given, then, when

from tests.gstreamer_decoding import (
	DECODEBIN_PIPELINE,
	Verdict,
	build_pipeline,
	decode_and_observe,
)

FLAC_FILE = Path("tests/fichiers-sonores/sain.flac")


@given("un pipeline de décodage decodebin")
def pipeline_decodebin() -> str:
	"""Retourne la description du pipeline decodebin."""
	return DECODEBIN_PIPELINE


@given("le fichier de test « sain.flac »")
def flac_file() -> Path:
	"""Retourne le chemin du fichier FLAC de test."""
	return FLAC_FILE


@when("on décode le fichier de test « sain.flac »")
def decode_flac(pipeline_decodebin: str, flac_file: Path) -> None:
	"""Décode le fichier FLAC et stocke le résultat pour les étapes suivantes."""
	player, bus, audio_pad = build_pipeline(pipeline_decodebin, flac_file)
	verdict, buffer_count, duration, error_message = decode_and_observe(
		player, bus, audio_pad
	)
	# Stocke le résultat dans les attributs de la fonction pour les étapes « alors »
	decode_flac.verdict = verdict  # type: ignore[attr-defined]
	decode_flac.buffer_count = buffer_count  # type: ignore[attr-defined]
	decode_flac.duration = duration  # type: ignore[attr-defined]
	decode_flac.error_message = error_message  # type: ignore[attr-defined]


@when("on décode un fichier inexistant")
def decode_missing_file(pipeline_decodebin: str) -> None:
	"""Tente de décoder un fichier qui n'existe pas pour vérifier la gestion d'erreur."""
	missing = Path("tests/fichiers-sonores/n'existe-pas.flac")
	player, bus, audio_pad = build_pipeline(pipeline_decodebin, missing)
	verdict, buffer_count, duration, error_message = decode_and_observe(
		player, bus, audio_pad
	)
	decode_missing_file.verdict = verdict  # type: ignore[attr-defined]
	decode_missing_file.buffer_count = buffer_count  # type: ignore[attr-defined]
	decode_missing_file.duration = duration  # type: ignore[attr-defined]
	decode_missing_file.error_message = error_message  # type: ignore[attr-defined]


@then("le verdict est sain")
def verdict_sain() -> None:
	"""Vérifie que le décodage a abouti avec un verdict sain."""
	assert decode_flac.verdict == Verdict.SAIN, (
		f"Verdict attendu sain, obtenu {decode_flac.verdict} "
		f"(erreur: {decode_flac.error_message})"
	)


@then("au moins un tampon audio est décodé")
def au_moins_un_tampon() -> None:
	"""Vérifie qu'au moins un tampon audio a été décodé."""
	assert decode_flac.buffer_count > 0, (
		f"Aucun tampon audio décodé (durée={decode_flac.duration:.2f}s)"
	)


@then("le verdict est erreur")
def verdict_erreur() -> None:
	"""Vérifie que le décodage a produit une erreur."""
	assert decode_missing_file.verdict == Verdict.ERREUR, (
		f"Verdict attendu erreur, obtenu {decode_missing_file.verdict}"
	)


@then("la durée de l'essai est rapportée")
def duree_rapportée() -> None:
	"""Vérifie que la durée de l'essai est positive (rapportée au job CI)."""
	assert decode_flac.duration >= 0.0, (
		f"La durée de l'essai doit être positive ou nulle, obtenu {decode_flac.duration:.2f}s"
	)


@then("la version de GStreamer est disponible")
def version_gstreamer_disponible() -> None:
	"""Vérifie que la version GStreamer est accessible (pour le rapport CI)."""
	import gi

	gi.require_version("Gst", "1.0")
	from gi.repository import Gst

	assert Gst.version_string() is not None, "La version GStreamer doit être disponible"
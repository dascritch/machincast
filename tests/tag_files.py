"""Fichiers sonores aux tags écrits octet par octet, dans le jeu de caractères voulu
(https://github.com/dascritch/machincast/issues/826).

GStreamer n'écrit que de l'UTF-8 : pour essayer des tags en ISO-8859-15, comme ceux de vieux logiciels, ce module
ajoute le bloc de tags à un fichier de tests/fichiers-sonores, dans une copie du répertoire demandé.
"""

import struct
from pathlib import Path

from tests.sounds import SOUND_FILES

FORMS = ("ID3v2", "ID3v1", "INFO de WAV", "commentaires Vorbis")
"""Où les tags sont écrits : le bloc ID3v2 d'un MP3 (déclaré en Latin-1, comme le font les logiciels qui ne
disent pas leur jeu de caractères), l'ID3v1 de fin de MP3, la liste INFO d'un WAV, les commentaires d'un FLAC."""
LATIN_1 = 0
"""L'octet qui, dans un cadre ID3v2, déclare du Latin-1 : le jeu de caractères que GStreamer doit deviner."""


def _id3v2(artist: bytes, title: bytes) -> bytes:
	def frame(name: bytes, text: bytes) -> bytes:
		body = bytes([LATIN_1]) + text
		return name + struct.pack(">I", len(body)) + b"\x00\x00" + body

	body = frame(b"TPE1", artist) + frame(b"TIT2", title)
	size = bytes([(len(body) >> shift) & 127 for shift in (21, 14, 7, 0)])
	return b"ID3\x03\x00\x00" + size + body


def _id3v1(artist: bytes, title: bytes) -> bytes:
	def field(text: bytes, length: int) -> bytes:
		return text[:length].ljust(length, b"\0")

	return b"TAG" + field(title, 30) + field(artist, 30) + field(b"", 30) + b"2020" + field(b"", 30) + b"\xff"


def _wav_info(wav: bytes, artist: bytes, title: bytes) -> bytes:
	def chunk(identifier: bytes, data: bytes) -> bytes:
		if len(data) % 2:
			data += b"\0"
		return identifier + struct.pack("<I", len(data)) + data

	extra = chunk(b"LIST", b"INFO" + chunk(b"IART", artist + b"\0") + chunk(b"INAM", title + b"\0"))
	data = wav + extra
	return data[:4] + struct.pack("<I", len(data) - 8) + data[8:]


def _flac_comments(flac: bytes, artist: bytes, title: bytes) -> bytes:
	"""Le FLAC avec ses commentaires Vorbis remplacés : les blocs de métadonnées se suivent, le dernier porte le
	bit de fin."""
	position, blocks = 4, []
	while True:
		header = flac[position]
		length = int.from_bytes(flac[position + 1 : position + 4], "big")
		blocks.append((header & 0x7F, flac[position + 4 : position + 4 + length]))
		position += 4 + length
		if header & 0x80:
			break
	entries = [b"ARTIST=" + artist, b"TITLE=" + title]
	comments = struct.pack("<I", 4) + b"test" + struct.pack("<I", len(entries))
	for entry in entries:
		comments += struct.pack("<I", len(entry)) + entry
	kept = [block for block in blocks if block[0] != 4] + [(4, comments)]
	out = b"fLaC"
	for index, (kind, body) in enumerate(kept):
		last = 0x80 * (index == len(kept) - 1)
		out += bytes([last | kind]) + len(body).to_bytes(3, "big") + body
	return out + flac[position:]


def written_file(directory: Path, form: str, charset: str, artist: str, title: str) -> Path:
	"""Un fichier sain dont les tags sont écrits dans la forme et le jeu de caractères demandés."""
	artist_bytes, title_bytes = artist.encode(charset), title.encode(charset)
	if form == "ID3v2":
		path = directory / "latin1.mp3"
		path.write_bytes(_id3v2(artist_bytes, title_bytes) + (SOUND_FILES / "sain.mp3").read_bytes())
	if form == "ID3v1":
		path = directory / "v1.mp3"
		path.write_bytes((SOUND_FILES / "sain.mp3").read_bytes() + _id3v1(artist_bytes, title_bytes))
	if form == "INFO de WAV":
		path = directory / "info.wav"
		path.write_bytes(_wav_info((SOUND_FILES / "sain.wav").read_bytes(), artist_bytes, title_bytes))
	if form == "commentaires Vorbis":
		path = directory / "comments.flac"
		path.write_bytes(_flac_comments((SOUND_FILES / "sain.flac").read_bytes(), artist_bytes, title_bytes))
	return path

"""Les jeux de caractères d'un document, du texte rendu aux octets envoyés
(https://github.com/dascritch/machincast/issues/826).

Un caractère que le jeu ne contient pas devient « ? » ; en UCS-2, qui sait écrire « � » (U+FFFD, le caractère de remplacement
d'Unicode), un caractère au-delà du plan de base devient « � ». Les jeux Unicode à deux octets s'écrivent en gros-boutiste,
l'ordre des octets du réseau : « utf-16 » est l'UTF-16 sans marque d'ordre des octets (BOM), « utf-16-bom » le même
avec la marque U+FEFF au début. « ucs-2 » est l'UTF-16 restreint au plan de base (U+0000 à U+FFFF) : un caractère
au-delà y devient « � » au lieu d'une paire de substitution.
"""

import re

UTF_8, UTF_8_BOM = "utf-8", "utf-8-bom"
UCS_2, UCS_2_BOM = "ucs-2", "ucs-2-bom"
UTF_16, UTF_16_BOM = "utf-16", "utf-16-bom"
ENCODINGS = (
	UTF_8,
	UTF_8_BOM,
	UCS_2,
	UCS_2_BOM,
	UTF_16,
	UTF_16_BOM,
	"iso-8859-15",
	"iso-8859-1",
	"windows-1252",
	"ascii",
	"cp437",
)
"""Les jeux proposés, UTF-8 d'abord, qui est le défaut ; ISO-8859-1 et Windows-1252 y restent pour les publications
déjà réglées avec eux."""
LABELS = {
	UTF_8: "UTF-8",
	UTF_8_BOM: "UTF-8 with BOM",
	UCS_2: "UCS-2",
	UCS_2_BOM: "UCS-2 with BOM",
	UTF_16: "UTF-16",
	UTF_16_BOM: "UTF-16 with BOM",
	"iso-8859-15": "ISO-8859-15 (Latin-9)",
	"iso-8859-1": "ISO-8859-1 (Latin-1)",
	"windows-1252": "Windows-1252",
	"ascii": "US-ASCII (7 bits)",
	"cp437": "MS-DOS CP437",
}
"""Le nom de chaque jeu, tel que le formulaire le montre."""
BOM = {UTF_8_BOM: b"\xef\xbb\xbf", UCS_2_BOM: b"\xfe\xff", UTF_16_BOM: b"\xfe\xff"}
CODEC = {
	UTF_8_BOM: "utf-8",
	UCS_2: "utf-16-be",
	UCS_2_BOM: "utf-16-be",
	UTF_16: "utf-16-be",
	UTF_16_BOM: "utf-16-be",
}
"""Le codec de Python de chaque jeu qui n'a pas le sien ; les autres jeux sont des codecs de Python sous leur nom."""
REPLACEMENT = "\ufffd"
"""Le caractère de remplacement d'Unicode, qui marque un caractère invalide : l'UCS-2 l'écrit pour un caractère qu'il ne sait pas écrire."""
OUTSIDE_BASIC_PLANE = re.compile("[^\u0000-\uffff]")
"""Un caractère au-delà du plan de base, que l'UCS-2 ne sait pas écrire."""


def encode(text: str, encoding: str) -> bytes:
	"""Le texte en octets, dans le jeu de caractères."""
	if encoding in (UCS_2, UCS_2_BOM):
		text = OUTSIDE_BASIC_PLANE.sub(REPLACEMENT, text)
	return BOM.get(encoding, b"") + text.encode(CODEC.get(encoding, encoding), errors="replace")


def decode(content: bytes, encoding: str) -> str:
	"""Les octets en texte, dans le jeu de caractères, la marque d'ordre des octets retirée ; un octet qui n'en fait
	pas partie devient « � »."""
	mark = BOM.get(encoding, b"")
	return content.removeprefix(mark).decode(CODEC.get(encoding, encoding), errors="replace")

"""Un message de Bluesky, tel que son protocole l'écrit : un enregistrement « app.bsky.feed.post »
(https://docs.bsky.app/docs/advanced-guides/posts).

Un lien ou un mot-dièse n'est actif que si le message dit où il est, en octets d'UTF-8 : c'est une « facette ».
"""

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

COLLECTION = "app.bsky.feed.post"
LONGEST = 300
"""Caractères d'un message, au plus."""
MOST_IMAGES = 4
HEAVIEST_IMAGE = 2_000_000
"""Octets d'une image, au plus."""
LINK = re.compile(r"https?://[^\s<>\"«»]+")
HASHTAG = re.compile(r"(?<![\w/#&])#(\w*[^\W\d]\w*)")
"""Un mot-dièse, « #radio » ; un nombre seul n'en est pas un."""


def facets(text: str) -> list[dict[str, Any]]:
	found = []
	for link in LINK.finditer(text):
		address = link[0].rstrip(".,;:!?)…")
		found.append(_facet(text, link.start(), address, {"$type": "app.bsky.richtext.facet#link", "uri": address}))
	for hashtag in HASHTAG.finditer(text):
		feature = {"$type": "app.bsky.richtext.facet#tag", "tag": hashtag[1]}
		found.append(_facet(text, hashtag.start(), hashtag[0], feature))
	return found


def _facet(text: str, start: int, part: str, feature: dict[str, str]) -> dict[str, Any]:
	first = len(text[:start].encode())
	return {"index": {"byteStart": first, "byteEnd": first + len(part.encode())}, "features": [feature]}


def record(text: str, images: Sequence[tuple[dict[str, Any], str]], now: datetime) -> dict[str, Any]:
	"""Le message ; images : chacune telle que Bluesky l'a rendue une fois déposée, et sa description."""
	found: dict[str, Any] = {
		"$type": COLLECTION,
		"text": text,
		"createdAt": f"{now.astimezone(UTC):%Y-%m-%dT%H:%M:%SZ}",
	}
	if (where := facets(text)) != []:
		found["facets"] = where
	if images != []:
		shown = [{"alt": description, "image": blob} for blob, description in images]
		found["embed"] = {"$type": "app.bsky.embed.images", "images": shown}
	return found

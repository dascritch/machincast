"""Les messages, que composent les documents d'une publication (https://github.com/dascritch/machincast/issues/1152).

Un document en .txt est du texte, une image une image, tout autre document une pièce jointe, si le mode d'envoi en prend.
Plusieurs textes se suivent, séparés d'une ligne vide. Un texte du même nom qu'une image, « affiche.txt » pour
« affiche.jpg », n'est pas dans le message : c'est la description de l'image, pour qui ne la voit pas.

Social est la base des réseaux sociaux, Bluesky et Mastodon : au plus un message par intervalle, et un essai qui ne publie
rien.
"""

import dataclasses
import math
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import PurePath

from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import Outcome, Transport

TEXT = ".txt"
IMAGES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
"""Les images qu'un message montre, et leur type."""
GAP = "gap"
"""Le réglage de l'intervalle, en minutes, sous le nom du mode ; 0, sans limite."""


@dataclass(frozen=True)
class Image:
	filename: str
	content_type: str
	content: bytes
	description: str = ""


@dataclass(frozen=True)
class Message:
	text: str
	images: tuple[Image, ...] = ()
	attachments: tuple[Rendered, ...] = ()
	"""Les documents qui ne sont ni du texte, ni une image."""

	def empty(self) -> bool:
		return self == Message("")


def suffix(filename: str) -> str:
	return PurePath(filename).suffix.lower()


def _stem(filename: str) -> str:
	return PurePath(filename).stem


def compose(documents: Sequence[Rendered]) -> Message:
	"""Le message que font ces documents, dans leur ordre."""
	texts = {_stem(one.filename): _text(one) for one in documents if suffix(one.filename) == TEXT}
	images = [
		Image(one.filename, IMAGES[suffix(one.filename)], one.content, texts.get(_stem(one.filename), ""))
		for one in documents
		if suffix(one.filename) in IMAGES
	]
	for image in images:
		texts.pop(_stem(image.filename), None)
	attachments = [one for one in documents if suffix(one.filename) not in (TEXT, *IMAGES)]
	return Message("\n\n".join(filter(None, texts.values())), tuple(images), tuple(attachments))


def _text(document: Rendered) -> str:
	return document.content.decode("utf-8-sig", errors="replace").strip()


def shortened(text: str, longest: int) -> str:
	"""Le texte, coupé après un mot s'il dépasse, avec « … »."""
	if len(text) <= longest:
		return text
	kept = text[: longest - 1]
	if (not text[longest - 1].isspace()) and (len(kept.split()) > 1):
		kept = kept.rsplit(maxsplit=1)[0]
	return kept.rstrip() + "…"


class Social(Transport):
	"""Un réseau social : un message public, de texte et d'images. Un mode qui en hérite dit comment publier (publish) et
	vérifier le compte (check)."""

	message = True

	def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
		self.clock = clock
		self.last: dict[str, float] = {}
		"""Quand chaque destination a publié, à cette horloge, en secondes."""

	def publish(self, destination: Destination, message: Message) -> Outcome:
		raise NotImplementedError

	def check(self, destination: Destination) -> Outcome:
		"""Le compte répond-il ? Sa raison nomme le compte."""
		raise NotImplementedError

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		"""Publie, sauf un message vide, ou trop tôt après le dernier : il ne part pas, et n'est pas un échec."""
		message = compose(documents)
		if message.empty():
			return Outcome(success=True, reason=t("nothing to publish, the documents are empty"))
		minutes = destination.option(GAP, 0)
		if self.clock() - self.last.get(destination.name, -math.inf) < minutes * 60:
			return Outcome(
				success=True,
				reason=t("not published, less than {minutes} minutes after the last").format(minutes=minutes),
			)
		outcome = self.publish(destination, message)
		if outcome.success:
			self.last[destination.name] = self.clock()
		return outcome

	def trial(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		outcome = self.check(destination)
		if not outcome.success:
			return outcome
		return dataclasses.replace(
			outcome, reason=t("{account}; a trial publishes nothing").format(account=outcome.reason)
		)

	def refusal(self, destination: Destination, filename: str) -> str:
		if suffix(filename) in (TEXT, *IMAGES):
			return ""
		return t("“{destination}” publishes texts, in .txt, and images, in .jpg, .jpeg, .png or .webp: {name}").format(
			destination=destination.display(), name=filename
		)

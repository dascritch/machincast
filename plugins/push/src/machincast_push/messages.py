"""Les messages, que composent les documents d'une publication (https://github.com/dascritch/machincast/issues/1152).

Un document en .txt est du texte, une image une image, tout autre document une pièce jointe, si le mode d'envoi en prend.
Plusieurs textes se suivent, séparés d'une ligne vide. Un texte du même nom qu'une image, « affiche.txt » pour
« affiche.jpg », n'est pas dans le message : c'est la description de l'image, pour qui ne la voit pas.

« subject.txt » donne l'objet, à un mode qui en a un.

Messenger est la base d'un mode qui envoie des messages, et Social celle des réseaux sociaux, Bluesky et Mastodon : au plus
un message par intervalle, et un essai qui ne publie rien.
"""

import math
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePath

from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import Outcome, Refused, Transport, outcome_of

TEXT = ".txt"
IMAGES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
"""Les images qu'un message montre, et leur type."""
GAP = "gap"
"""Le réglage de l'intervalle, en minutes, sous le nom du mode ; 0, sans limite."""
CONTACT = "contact"
"""Le réglage de la personne qui désinscrit un destinataire, sous le nom du mode."""


@dataclass(frozen=True)
class File:
	"""Une image, ou une pièce jointe."""

	filename: str
	content_type: str
	"""Sans ses paramètres, comme « charset »."""
	content: bytes
	description: str = ""


@dataclass(frozen=True)
class Message:
	text: str
	images: tuple[File, ...] = ()
	attachments: tuple[File, ...] = ()
	"""Les documents qui ne sont ni du texte, ni une image."""
	subject: str = field(default="", compare=False)

	def empty(self) -> bool:
		return self == Message("")


def suffix(filename: str) -> str:
	return PurePath(filename).suffix.lower()


def _stem(filename: str) -> str:
	return PurePath(filename).stem


def compose(documents: Sequence[Rendered]) -> Message:
	"""Le message que font ces documents, dans leur ordre."""
	texts = {_stem(one.filename): _text(one) for one in documents if suffix(one.filename) == TEXT}
	subject = texts.pop("subject", "")
	images = [
		File(one.filename, IMAGES[suffix(one.filename)], one.content, texts.get(_stem(one.filename), ""))
		for one in documents
		if suffix(one.filename) in IMAGES
	]
	for image in images:
		texts.pop(_stem(image.filename), None)
	attachments = [_attached(one) for one in documents if suffix(one.filename) not in (TEXT, *IMAGES)]
	return Message("\n\n".join(filter(None, texts.values())), tuple(images), tuple(attachments), subject)


def _text(document: Rendered) -> str:
	return document.content.decode("utf-8-sig", errors="replace").strip()


def _attached(document: Rendered) -> File:
	kind = re.match(r"[\w.+-]+/[\w.+-]+", document.content_type)
	if kind is None:
		return File(document.filename, "application/octet-stream", document.content)
	return File(document.filename, kind[0], document.content)


def recipients_of(text: str) -> list[str]:
	"""Des destinataires, séparés de virgules ou de points-virgules ; lève Refused s'il n'y en a pas."""
	found = [one.strip() for one in re.split("[,;]", text) if one.strip() != ""]
	if found == []:
		raise Refused(t("no recipient"))
	return found


def farewell(destination: Destination) -> str:
	"""La phrase qui finit un message à des personnes : à qui demander de ne plus le recevoir, droit que leur donne le RGPD
	(https://github.com/dascritch/machincast/issues/1192). Lève Refused sans ce contact, ou s'il ne dit pas comment le joindre."""
	contact = " ".join(destination.option(CONTACT, "").split())
	if re.search(r"@|\d\d", contact) is None:
		raise Refused(t("give the contact who removes a person, with an address or a number"))
	return t("To stop receiving these messages, ask {contact}.").format(contact=contact)


def delivered(recipients: Sequence[str], refused: Mapping[str, str]) -> str:
	"""À combien un message est parti, et qui ne l'a pas eu, avec la raison. Ce n'est un refus que si personne ne l'a eu :
	une nouvelle tentative le renverrait à ceux qui l'ont reçu."""
	reasons = [f"{recipient}: {reason}" for recipient, reason in refused.items()]
	if len(refused) == len(recipients):
		raise Refused("; ".join(reasons))
	return "; ".join([t("sent to {count} recipient(s)").format(count=len(recipients) - len(refused)), *reasons])


def shortened(text: str, longest: int) -> str:
	"""Le texte, coupé après un mot s'il dépasse, avec « … »."""
	if len(text) <= longest:
		return text
	kept = text[: longest - 1]
	if (not text[longest - 1].isspace()) and (len(kept.split()) > 1):
		kept = kept.rsplit(maxsplit=1)[0]
	return kept.rstrip() + "…"


class Messenger(Transport):
	"""Un mode qui envoie des messages : celui qui en hérite dit comment (send). Un message vide ne part pas, et n'est pas
	un échec."""

	message = True

	def send(self, destination: Destination, message: Message) -> str:
		"""Envoie ce message, et dit ce qu'il en est ; lève Refused."""
		raise NotImplementedError

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		message = compose(documents)
		if message.empty():
			return Outcome(success=True, reason=t("nothing to send, the documents are empty"))
		return outcome_of(lambda: self.send(destination, message))


class Social(Messenger):
	"""Un réseau social : un message public, de texte et d'images. Un mode qui en hérite dit comment publier (publish) et
	vérifier le compte (check)."""

	def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
		self.clock = clock
		self.last: dict[str, float] = {}
		"""Quand chaque destination a publié, à cette horloge, en secondes."""

	def publish(self, destination: Destination, message: Message) -> None:
		"""Publie ce message ; lève Refused."""
		raise NotImplementedError

	def check(self, destination: Destination) -> str:
		"""Le nom du compte, s'il répond ; lève Refused."""
		raise NotImplementedError

	def send(self, destination: Destination, message: Message) -> str:
		"""Publie, sauf trop tôt après le dernier : il ne part pas, et n'est pas un échec."""
		minutes = destination.option(GAP, 0)
		if self.clock() - self.last.get(destination.name, -math.inf) < minutes * 60:
			return t("not published, less than {minutes} minutes after the last").format(minutes=minutes)
		self.publish(destination, message)
		self.last[destination.name] = self.clock()
		return t("published")

	def trial(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		return outcome_of(lambda: t("{account}; a trial publishes nothing").format(account=self.check(destination)))

	def refusal(self, destination: Destination, filename: str) -> str:
		if suffix(filename) in (TEXT, *IMAGES):
			return ""
		return t("“{destination}” publishes texts, in .txt, and images, in .jpg, .jpeg, .png or .webp: {name}").format(
			destination=destination.display(), name=filename
		)

"""Les étiquettes d'un sonore, à la suite, chacune en pilule avec son type, « Ambiance : festif × », que son × retire
(https://github.com/dascritch/machincast/issues/1096)."""

from collections.abc import Sequence

from machincast.interface import pills
from machincast.interface.pills import Carried
from machincast_tags.tag import Tag, Vocabulary
from machincast_tags.texts import reserved, t


def described(tag: Tag) -> str:
	return t("{kind}: {name}").format(kind=tag.kind, name=tag.name)


class Pills(pills.Pills):
	def show_tags(self, tags: Sequence[Tag], vocabulary: Vocabulary) -> None:
		self.carry([_carried(tag, vocabulary) for tag in tags])


def _carried(tag: Tag, vocabulary: Vocabulary) -> Carried:
	"""Une étiquette d'un type réservé à un plugin se lit, sans ×, et son infobulle dit lequel."""
	text, kind = described(tag), vocabulary.kind(tag.kind)
	removal = {"": t("Remove the tag “{tag}”").format(tag=text)}.get(kind.owner, "")
	return Carried(tag, text, removal, "\n".join([text, reserved(kind)]).strip())

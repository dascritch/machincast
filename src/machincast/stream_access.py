"""L'authentification d'un flux, donnée à GStreamer (https://github.com/dascritch/machincast/issues/804).

playbin3 crée la source HTTP d'un stream, souphttpsrc, et la signale par « source-setup » : le compte et le mot de
passe vont dans ses propriétés user-id et user-pw (HTTP Basic ou Digest, selon ce que demande le serveur), un en-tête
dans extra-headers. Machin player (machincast.player.engine) et la pré-écoute (machincast.interface.playback_gstreamer) s'en
servent de même.

Une réponse HTTP en erreur, souphttpsrc la dit dans le détail de son message d'erreur : « Not Found (404), URL: … ».
http_status en tire le code et son message, « HTTP 404 Not Found » (https://github.com/dascritch/machincast/issues/803).
"""

import re

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.i18n import _  # noqa: E402
from machincast.shared.feed_access import BASIC, HEADER, Authentication  # noqa: E402

HTTP_DETAIL = re.compile(r"^(?P<reason>[^\n(]*?) \((?P<code>\d{3})\), URL:", re.MULTILINE)
"""Le détail d'une réponse HTTP en erreur, dans le message de souphttpsrc."""


def http_status(debug: str | None) -> str | None:
	"""« HTTP 404 Not Found », d'après le détail d'une erreur de souphttpsrc ; None sans réponse HTTP en erreur."""
	if debug is None:
		return None
	found = HTTP_DETAIL.search(debug)
	if found is None:
		return None
	return _("HTTP {code} {reason}").format(code=found.group("code"), reason=found.group("reason").strip())


def authenticate(source: Gst.Element, authentication: Authentication | None) -> None:
	"""Règle la source HTTP du flux ; rien sans authentification, ou pour une source qui n'est pas en HTTP."""
	if authentication is None:
		return
	if (authentication.kind == BASIC) and (hasattr(source.props, "user_id")):
		source.set_property("user-id", authentication.user)
		source.set_property("user-pw", authentication.secret)
	if (authentication.kind == HEADER) and (hasattr(source.props, "extra_headers")):
		headers = Gst.Structure.new_empty("extra-headers")
		headers.set_value(authentication.header, authentication.secret)
		source.set_property("extra-headers", headers)

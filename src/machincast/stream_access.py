"""L'authentification d'un flux, donnée à GStreamer (https://github.com/dascritch/machincast/issues/804).

playbin3 crée la source HTTP d'un stream, souphttpsrc, et la signale par « source-setup » : le compte et le mot de
passe vont dans ses propriétés user-id et user-pw (HTTP Basic ou Digest, selon ce que demande le serveur), un en-tête
dans extra-headers. Machin player (machincast.player.engine) et la pré-écoute (machincast.interface.preview) s'en
servent de même.
"""

import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

from machincast.shared.feed_access import BASIC, HEADER, Authentication  # noqa: E402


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

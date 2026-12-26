"""Le cartouchier dans Machin webserver (https://github.com/dascritch/machincast/issues/512), par le point
« intranet.extensions » (https://github.com/dascritch/machincast/issues/588).

- Les boutons du compte, sous l'antenne en direct de l'accueil, sans page à part ni entrée au bandeau
  (HomeSection) ; pour un compte « consulter », grisés, et la section le dit ; sans bouton, rien.
- GET /api/v1/plugins/cartwall/buttons : les boutons du compte, et pourquoi chacun ne peut pas servir maintenant, une
  banque « ne pas répéter » qui a donné le sonore à l'antenne, une cible supprimée ; le script de la page les relit pour
  les griser.
- POST /api/v1/plugins/cartwall/press, {"button": <identifiant>}, pour un compte « actions API » : la demande du bouton
  à Machin player, au nom du compte, qui la consigne avec lui ; la réponse dit si elle est faite, ou pourquoi elle est
  refusée. Un compte n'appuie que sur ses propres boutons.
"""

import json
from pathlib import Path
from typing import Any

from machincast import templating
from machincast.plugins.repository import Opener
from machincast.webserver.app import Request
from machincast.webserver.extensions import ACTIONS, Endpoint, Extension, HomeSection, Tools
from machincast_cartwall.buttons import Button, as_json, request
from machincast_cartwall.buttons_repository import ButtonsRepository
from machincast_cartwall.texts import t

STATIC = Path(__file__).resolve().parents[2] / "static"


TEMPLATES = templating.Templates("machincast_cartwall", gettext=t)
"""Les gabarits du plugin, dans machincast_cartwall/templates/, traduits par t
(https://github.com/dascritch/machincast/issues/736)."""


def _buttons(buttons: list[Button], *, active: bool) -> str:
	"""La section des boutons du compte, du gabarit section.html.jinja ; active : le compte peut agir sur l'antenne."""
	return TEMPLATES.render("section.html.jinja", buttons=buttons, active=active).rstrip("\n")


def _asked(body: bytes) -> int | None:
	"""L'identifiant du bouton demandé ; None si le corps ne le donne pas."""
	try:
		value = json.loads(body.decode())
	except (UnicodeDecodeError, json.JSONDecodeError):
		return None
	if not isinstance(value, dict):
		return None
	button = value.get("button")
	if (not isinstance(button, int)) or (isinstance(button, bool)):
		return None
	return button


class Cartwall:
	"""La section et les routes du plugin, sur les boutons du compte de la session."""

	def __init__(self, open_buttons: Opener[ButtonsRepository]) -> None:
		self.open_buttons = open_buttons

	async def _own(self, tools: Tools) -> list[Button]:
		return await tools.repository(self.open_buttons, lambda repository: repository.buttons_of(tools.session.user))

	async def section(self, tools: Tools, request_: Request) -> str:
		"""Les boutons du compte, sous l'accueil."""
		buttons = await self._own(tools)
		if buttons == []:
			# Un compte sans bouton garde l'accueil tel quel.
			return ""
		return _buttons(buttons, active=tools.session.role == ACTIONS)

	async def listed(self, tools: Tools, request_: Request) -> tuple[int, Any]:
		return 200, {"buttons": [as_json(button) for button in await self._own(tools)]}

	async def press(self, tools: Tools, request_: Request) -> tuple[int, Any]:
		"""Appuie sur un bouton du compte : 200 si Machin player l'a fait, 409 s'il l'a refusé, avec sa raison."""
		asked = _asked(request_.body)
		if asked is None:
			return 400, {"error": t('A button is asked: {"button": <identifier>}.')}
		# Un compte ne demande que ses propres actions.
		button = {own.id: own for own in await self._own(tools)}.get(asked)
		if button is None:
			return 404, {"error": t("Unknown button.")}
		if button.unusable is not None:
			return 409, {"done": False, "reason": button.unusable}
		sent = request(button, await tools.state())
		if sent is None:
			return 409, {"done": False, "reason": t("no next event")}
		answer = await tools.ask(sent)
		if not answer.done:
			return 409, {"done": False, "reason": answer.reason}
		return 200, {"done": True}


def extension(open_buttons: Opener[ButtonsRepository]) -> Extension:
	"""Ce que le cartouchier ajoute à l'intranet."""
	cartwall = Cartwall(open_buttons)
	return Extension(
		home=(HomeSection(cartwall.section, assets=("cartwall.css", "cartwall.js")),),
		endpoints=(
			Endpoint("GET", "buttons", cartwall.listed),
			Endpoint("POST", "press", cartwall.press, role=ACTIONS),
		),
		static=STATIC,
	)

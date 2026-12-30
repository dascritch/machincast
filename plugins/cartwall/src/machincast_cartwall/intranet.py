"""Le cartouchier dans Machin webserver (https://github.com/dascritch/machincast/issues/512), par le point
« intranet.extensions » (https://github.com/dascritch/machincast/issues/588).

- Les boutons du compte, sous l'antenne en direct de l'accueil, sans page à part ni entrée au bandeau
  (HomeSection) ; pour un compte « consulter », grisés, et la section le dit ; sans bouton, rien.
- GET /api/v1/plugins/cartwall/buttons : les boutons du compte, et pourquoi chacun ne peut pas servir maintenant, une
  banque « ne pas répéter » qui a donné le sonore à l'antenne, une cible supprimée ; le script de la page les relit pour
  les griser.
- POST /api/v1/plugins/cartwall/press, {"button": <identifiant>, "request_id": "<identifiant>"}, pour un compte
  « actions API » : la demande du bouton à Machin player, au nom du compte, avec l'identifiant fourni par l'appelant
  (https://github.com/dascritch/machincast/issues/1174), qui la consigne avec lui ; la réponse donne son issue :
  200 faite, 409 refusée avec sa raison, 504 d'issue inconnue, quand Machin player n'a pas répondu
  (https://github.com/dascritch/machincast/issues/1173). Un compte n'appuie que sur ses propres boutons.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from machincast import templating
from machincast.plugins.repository import Opener
from machincast.webserver import live
from machincast.webserver.app import Request
from machincast.webserver.extensions import ACTIONS, Endpoint, Extension, HomeSection, Tools, dto_schema
from machincast_cartwall.buttons import Button, as_json, request
from machincast_cartwall.buttons_repository import ButtonsRepository
from machincast_cartwall.texts import t

STATIC = Path(__file__).resolve().parents[2] / "static"
REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
"""L'identifiant d'une demande, celui qu'accepte le contrat de Machin player (Request.id)."""


TEMPLATES = templating.Templates("machincast_cartwall", gettext=t)
"""Les gabarits du plugin, dans machincast_cartwall/templates/, traduits par t
(https://github.com/dascritch/machincast/issues/736)."""


@dataclass(frozen=True)
class ButtonDTO:
	"""Un bouton dans `GET /api/v1/plugins/cartwall/buttons`, tel que `buttons.as_json` le rend."""

	id: int
	label: str
	colour: str
	action: str
	target: str | None
	blank: str | None
	usable: bool
	reason: str | None


@dataclass(frozen=True)
class ButtonsDTO:
	"""La réponse de `GET /api/v1/plugins/cartwall/buttons`."""

	buttons: list[ButtonDTO]


@dataclass(frozen=True)
class PressedDTO:
	"""La réponse 200 de `POST /api/v1/plugins/cartwall/press`."""

	outcome: str


@dataclass(frozen=True)
class OutcomeDTO:
	"""Les réponses 409 et 504 de `POST /api/v1/plugins/cartwall/press`."""

	outcome: str
	reason: str | None


@dataclass(frozen=True)
class PressErrorDTO:
	"""Les réponses 400 et 404 de `POST /api/v1/plugins/cartwall/press`."""

	error: str


def _buttons(buttons: list[Button], *, active: bool) -> str:
	"""La section des boutons du compte, du gabarit section.html.jinja ; active : le compte peut agir sur l'antenne."""
	return TEMPLATES.render("section.html.jinja", buttons=buttons, active=active).rstrip("\n")


def _asked(body: bytes) -> tuple[int, str] | None:
	"""L'identifiant du bouton demandé et celui de la demande ; None si le corps ne les donne pas."""
	try:
		value = json.loads(body.decode())
	except (UnicodeDecodeError, json.JSONDecodeError):
		return None
	if not isinstance(value, dict):
		return None
	button = value.get("button")
	if (not isinstance(button, int)) or (isinstance(button, bool)):
		return None
	identifier = value.get("request_id")
	if identifier is None:
		identifier = value.get("id")
	if (not isinstance(identifier, str)) or (REQUEST_ID.fullmatch(identifier) is None):
		return None
	return button, identifier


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
		"""Appuie sur un bouton du compte : 200 si Machin player l'a fait, 409 s'il l'a refusé, avec sa raison, 504
		s'il n'a pas répondu (issue inconnue, inviter à vérifier l'antenne)."""
		asked = _asked(request_.body)
		if asked is None:
			return 400, {
				"error": t(
					'A button and its request identifier are asked: {"button": <identifier>, "request_id": "<identifier>"}.'
				)
			}
		button_id, identifier = asked
		# Un compte ne demande que ses propres actions.
		button = {own.id: own for own in await self._own(tools)}.get(button_id)
		if button is None:
			return 404, {"error": t("Unknown button.")}
		if button.unusable is not None:
			return 409, {"outcome": "refused", "reason": button.unusable}
		sent = request(button, await tools.state())
		if sent is None:
			return 409, {"outcome": "refused", "reason": t("no next event")}
		sent.id = identifier
		answer = await tools.ask(sent)
		if answer.outcome is live.Outcome.DONE:
			return 200, {"outcome": "done"}
		if answer.outcome is live.Outcome.REFUSED:
			return 409, {"outcome": "refused", "reason": answer.reason}
		return 504, {
			"outcome": "unknown",
			"reason": t("Machin player did not answer: check the antenna before pressing again."),
		}


def extension(open_buttons: Opener[ButtonsRepository]) -> Extension:
	"""Ce que le cartouchier ajoute à l'intranet."""
	cartwall = Cartwall(open_buttons)
	return Extension(
		home=(HomeSection(cartwall.section, assets=("cartwall.css", "cartwall.js")),),
		endpoints=(
			Endpoint("GET", "buttons", cartwall.listed, responses={"200": dto_schema(ButtonsDTO)}),
			Endpoint(
				"POST",
				"press",
				cartwall.press,
				role=ACTIONS,
				responses={
					"200": dto_schema(PressedDTO),
					"400": dto_schema(PressErrorDTO),
					"404": dto_schema(PressErrorDTO),
					"409": dto_schema(OutcomeDTO),
					"504": dto_schema(OutcomeDTO),
				},
			),
		),
		static=STATIC,
	)

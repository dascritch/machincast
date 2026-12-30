"""L'API REST de l'intranet, version 1, en lecture seulement (https://github.com/dascritch/machincast/issues/540).

Sous /api/v1, en GET seulement, pour une session valide, quel que soit le rôle du compte : son jeton en cookie, ou en
« Authorization: Bearer » (machincast.webserver.portal). Sans session valide, 401 ; une autre méthode, 405 ; un
élément inconnu, 404. Les réponses sont en JSON, en UTF-8 : dates en ISO 8601, durées en secondes.

- /api/v1/live : l'antenne en direct (machincast.webserver.live) ;
- /api/v1/calendar : les occurrences des événements des jours [from, to[, ?from=<date>&to=<date>, la semaine en
  cours par défaut, en JSON, ou en HTML hCalendar avec ?format=html (machincast.webserver.calendar) ;
- /api/v1/incidents : les incidents seulement, les plus récents en tête ;
- /api/v1/openapi.json : le schéma OpenAPI 3.1 de l'API, routes des plugins comprises (machincast.webserver.openapi,
  https://github.com/dascritch/machincast/issues/602) ;
- /api/v1/events, /sequences, /banks, /sounds : une page de la liste, ?after=<id>&limit=<n> ; la réponse donne
  `next`, l'identifiant à passer en after pour la page suivante, ou null ;
- /api/v1/events/<id>, et de même pour les autres : la fiche d'un élément, ses éléments ou ses sonores compris.

Un nouveau chemin d'une version publiée garde les autres tels quels ; un changement de sens ou de forme ouvre
/api/v2.

Le catalogue et l'antenne passée se lisent par leurs ports (machincast.webserver.catalogue_repository,
machincast.webserver.antenna_repository), que leurs adaptateurs PostgreSQL réalisent
(https://github.com/dascritch/machincast/issues/1177). Les réponses passent par les DTO de l'API
(machincast.webserver.api_dto, https://github.com/dascritch/machincast/issues/1176).
"""

import asyncio
import json
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from ipaddress import IPv4Address, IPv6Address
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

from machincast.clock import Clock, SystemClock
from machincast.i18n import _
from machincast.webserver import api_dto, calendar, live, openapi
from machincast.webserver.antenna_repository import AntennaRepository
from machincast.webserver.app import JSON, Request, Response, Route, page
from machincast.webserver.catalogue_repository import (
	DEFAULT_LIMIT,
	MAXIMUM_LIMIT,
	Card,
	CatalogueRepository,
	SoundCard,
	SoundSummary,
	Summary,
)
from machincast.webserver.portal import GridOf, Portal

PREFIX = "/api/v1/"
CARD = re.compile(r"(?P<kind>events|sequences|banks|sounds)(?:/(?P<identifier>\d{1,18}))?")


def _plain(value: Any) -> Any:
	"""Ce que JSON ne sait pas écrire : dates en ISO 8601, durées en secondes, adresses et chemins en texte."""
	if isinstance(value, (datetime, date)):
		return value.isoformat()
	if isinstance(value, timedelta):
		return value.total_seconds()
	if isinstance(value, Decimal):
		return float(value)
	if isinstance(value, (IPv4Address, IPv6Address, Path)):
		return str(value)
	raise TypeError(type(value).__name__)


def dumps(value: Any) -> bytes:
	return json.dumps(value, ensure_ascii=False, default=_plain, sort_keys=True).encode("utf-8")


def answer(status: int, value: Any, headers: list[tuple[str, str]] | None = None) -> Response:
	return Response(status, dumps(value), JSON, (headers) or ([]))


def error(status: int, message: str) -> Response:
	headers = []
	if status == 401:
		headers.append(("www-authenticate", 'Bearer realm="MachinCast"'))
	return answer(status, {"error": message}, headers)


def _number(given: dict[str, list[str]], name: str, default: int, maximum: int) -> int | None:
	"""Un paramètre entier, de 0 à maximum ; None, illisible."""
	values = given.get(name)
	if values is None:
		return default
	# isdigit accepte « ² », que int refuse (https://github.com/dascritch/machincast/issues/553).
	if (not values[0].isascii()) or (not values[0].isdecimal()):
		return None
	number = int(values[0])
	if number > maximum:
		return None
	return number


class ApiV1:
	"""Les routes de /api/v1."""

	def __init__(
		self,
		portal: Portal,
		catalogue: CatalogueRepository,
		antenna: AntennaRepository,
		state_socket: Path,
		clock: Clock | None = None,
		*,
		grid_of: GridOf,
	) -> None:
		self.portal = portal
		self.catalogue = catalogue
		self.antenna = antenna
		self.grid_of = grid_of
		self.state_socket = state_socket
		self.clock = (clock) or (SystemClock())
		self.plugin_operations: Callable[[], dict[str, Any]] = dict
		"""Les routes d'API des plugins, pour le schéma OpenAPI (https://github.com/dascritch/machincast/issues/602)."""

	def routes(self) -> dict[tuple[str, str], Route]:
		return {("GET", f"{PREFIX}*"): self.respond}

	async def _live_answer(self, instant: datetime) -> dict[str, Any]:
		def read() -> dict[str, Any]:
			with self.grid_of() as grid:
				return live.live(self.antenna, grid, self.state_socket, instant)

		return await asyncio.to_thread(read)

	async def respond(self, request: Request) -> Response:
		"""Une session valide d'abord, puis le chemin demandé."""
		if await self.portal.valid(request) is None:
			return error(401, _("A valid session is required."))
		path = request.path[len(PREFIX) :].rstrip("/")
		if path == "live":
			instant = self.clock.now()
			return answer(200, await self._live_answer(instant))
		if path == "calendar":
			return await self._calendar(request)
		if path == "openapi.json":
			return answer(200, openapi.document(self.plugin_operations()))
		if path == "incidents":
			found = await asyncio.to_thread(self.antenna.incidents)
			return answer(200, {"incidents": [asdict(entry) for entry in found]})
		matched = CARD.fullmatch(path)
		if matched is None:
			return error(404, _("Unknown path of the API."))
		kind = matched["kind"]
		if matched["identifier"] is not None:
			return await self._card(kind, int(matched["identifier"]))
		return await self._page(kind, request)

	async def _calendar(self, request: Request) -> Response:
		"""Le calendrier des jours [from, to[, en JSON, ou en HTML hCalendar avec ?format=html."""
		chosen = calendar.period(request.query, self.clock.now().astimezone().date())
		if chosen is None:
			return error(
				400,
				_("from and to are dates, from before to, at most {maximum} days apart.").format(
					maximum=calendar.MAXIMUM_DAYS
				),
			)
		first, last = chosen

		def read() -> list[dict[str, Any]]:
			with self.grid_of() as grid:
				return calendar.entries(grid, first, last)

		found = await asyncio.to_thread(read)
		if parse_qs(request.query).get("format") == ["html"]:
			return page(_("Calendar"), calendar.hcalendar(found))
		return answer(200, {"from": first, "to": last, "events": found})

	def _card_of(self, kind: str, identifier: int) -> Card | None:
		match kind:
			case "sounds":
				return self.catalogue.sound(identifier)
			case "banks":
				return self.catalogue.bank(identifier)
			case "sequences":
				return self.catalogue.sequence(identifier)
			case "events":
				return self.catalogue.event(identifier)
			case _:
				raise KeyError(kind)

	async def _card(self, kind: str, identifier: int) -> Response:
		found = await asyncio.to_thread(self._card_of, kind, identifier)
		if found is None:
			return error(404, _("No such element."))
		if isinstance(found, SoundCard):
			return answer(200, asdict(api_dto.sound_card(found)))
		return answer(200, asdict(found))

	def _page_of(self, kind: str, after: int, limit: int) -> Sequence[Summary]:
		match kind:
			case "sounds":
				return self.catalogue.sounds(after, limit)
			case "banks":
				return self.catalogue.banks(after, limit)
			case "sequences":
				return self.catalogue.sequences(after, limit)
			case "events":
				return self.catalogue.events(after, limit)
			case _:
				raise KeyError(kind)

	async def _page(self, kind: str, request: Request) -> Response:
		given = parse_qs(request.query)
		after = _number(given, "after", 0, 2**62)
		limit = _number(given, "limit", DEFAULT_LIMIT, MAXIMUM_LIMIT)
		if (after is None) or (limit is None) or (limit == 0):
			return error(
				400,
				_("after is an identifier, and limit a number from 1 to {maximum}.").format(maximum=MAXIMUM_LIMIT),
			)
		# Une ligne de plus que demandé dit s'il y a une page suivante.
		rows = await asyncio.to_thread(self._page_of, kind, after, limit + 1)
		following = None
		if len(rows) > limit:
			rows = rows[:limit]
			following = rows[-1].id
		listed = []
		for row in rows:
			if isinstance(row, SoundSummary):
				listed.append(asdict(api_dto.sound_summary(row)))
			else:
				listed.append(asdict(row))
		return answer(200, {kind: listed, "next": following})

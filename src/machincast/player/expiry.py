"""Expiration automatique des sonores (https://github.com/dascritch/machincast/issues/18, spec § 4.5).

Le binaire lecture passe d'abord à l'état actif les sonores programmés dont la date de début de diffusion est venue
(https://github.com/dascritch/machincast/issues/962), puis un sonore de l'état actif à l'état expire :

- quand il atteint son maximum de lectures, toutes ses diffusions comptées, quels que soient l'événement et la banque :
  la base les compte dans la colonne plays, que la purge ne change pas (https://github.com/dascritch/machincast/issues/1301) ;
- quand sa période de diffusion est terminée : broadcast_end atteinte, fin comprise (la période s'entend fin exclue).

Seule la colonne etat change, et seulement de programmé à actif, ou d'actif à expire : les droits PostgreSQL du
binaire lecture ne lui permettent pas d'en modifier d'autres. Chaque changement est consigné dans le log, en info :
« sonore activé », avec la date de début, ou « sonore expiré », avec sa cause. Un sonore expiré ne revient à l'état
actif que par l'interface.
"""

from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

from machincast.conversion import integer_or_none
from machincast.i18n import N_, N_counted
from machincast.player import queries
from machincast.player.airplay_repository import Expiry as Expiry
from machincast.player.saving import record

KIND = N_("expired sound")
ACTIVATED = N_("activated sound")


def _cause(maximum: int | None, plays: int, end: datetime | None, instant: datetime) -> str:
	causes = []
	if (maximum is not None) and (plays >= maximum):
		causes.append(N_counted("maximum of {count} play reached", "maximum of {count} plays reached", maximum))
	if (end is not None) and (end <= instant):
		causes.append(N_("broadcast period ended on {end:%Y-%m-%d %H:%M:%S}").format(end=end.astimezone()))
	return "; ".join(causes)


def _name(sound: int, name: str | None) -> str:
	"""Le nom d'un sonore dans le log, ou son numéro : le stream d'un feed peut n'avoir ni titre ni adresse."""
	return (name) or (N_("sound {sound}").format(sound=sound))


def expire(connection: psycopg.Connection[TupleRow], instant: datetime, sound: int | None = None) -> list[Expiry]:
	"""Passe d'abord à l'état actif les sonores programmés dont la date de début est venue
	(https://github.com/dascritch/machincast/issues/962), puis à l'état expire les sonores actifs arrivés au bout, et le
	consigne ; sonore limite la vérification à un seul sonore, par exemple celui dont un passage vient de commencer.

	La connexion a endossé le rôle de la lecture (machincast.database.open_connection).
	"""
	with connection.transaction():
		for started, name, start in queries.activate_scheduled(connection, instant, sound):
			message = N_("{name}: broadcast started on {start:%Y-%m-%d %H:%M:%S}").format(
				name=_name(started, name), start=start.astimezone()
			)
			record(connection, "info", ACTIVATED, message, instant, sound=started)
		lines = queries.expire_sounds(connection, instant, sound)
		expiries = []
		for identifier, name, maximum, plays, end in lines:
			if isinstance(end, datetime):
				known_end = end
			else:
				known_end = None
			expiry = Expiry(
				int(str(identifier)),
				_cause(
					integer_or_none(maximum),
					int(str(plays)),
					known_end,
					instant,
				),
			)
			record(
				connection,
				"info",
				KIND,
				N_("{name}: {cause}").format(name=_name(expiry.sound, name), cause=expiry.cause),
				instant,
				sound=expiry.sound,
			)
			expiries.append(expiry)
	return expiries

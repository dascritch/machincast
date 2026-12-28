"""Le contrat de « push » avec les plugins qui ajoutent un mode d'envoi (https://github.com/dascritch/machincast/issues/1138).

Un autre plugin n'importe que ce module, sans Qt, que charge aussi Machin cast, et machincast_push.api_panel, pour ses champs
dans la fenêtre. Le reste de « push », ses écrans, ses dépôts et ses adaptateurs, change sans prévenir.

- POINT : le point auquel répondre un Transport, « push.transports » ;
- Transport : le mode d'envoi à écrire ; Outcome : le résultat de sa tentative ;
- Destination : où et comment envoyer, ses réglages (setting) et ses secrets (secret) ; Rendered : un document à envoyer ;
- post : une demande HTTP, sans suivre de redirection, avec le délai de « push ».

Le tableau de tests/features/contract.feature en donne la forme exacte. Une addition demande une version mineure de
« push » ; une rupture, une version majeure, que le manifest de l'autre plugin refuse : "push": ">=0.3,<1".
"""

from machincast_push.http_transport import post
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome, Transport

__all__ = ["POINT", "Destination", "Outcome", "Rendered", "Transport", "post"]

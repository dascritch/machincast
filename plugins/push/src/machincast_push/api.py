"""Le contrat de « push » avec les plugins qui ajoutent un mode d'envoi (https://github.com/dascritch/machincast/issues/1138).

Un autre plugin n'importe que ce module, sans Qt, que charge aussi Machin cast, et machincast_push.api_panel, pour ses champs
dans la fenêtre. Le reste de « push », ses écrans, ses dépôts et ses adaptateurs, change sans prévenir.

- POINT : le point auquel répondre un Transport, « push.transports » ;
- Transport : le mode d'envoi à écrire ; Outcome : le résultat de sa tentative ;
- Destination : où et comment envoyer, ses réglages (setting) et ses secrets (secret) ; Rendered : un document à envoyer ;
- Deposit : la base d'un mode qui dépose des fichiers ; Refused : pourquoi un dépôt n'a pas eu lieu ;
- post : une demande HTTP, sans suivre de redirection, avec le délai de « push » ; Web, ce port, qu'une doublure remplace
  dans les tests ; ask, answered et explained, une demande à un service qui répond en JSON ;
- compose : le Message que font des documents, son texte, ses images (Image) et ses pièces jointes ; Social, la base d'un réseau
  social ; shortened, un texte coupé à une longueur ; suffix, l'extension d'un nom de fichier.

Le tableau de tests/features/contract.feature en donne la forme exacte. Une addition demande une version mineure de
« push » ; une rupture, une version majeure, que le manifest de l'autre plugin refuse : "push": ">=0.4,<1".
"""

from machincast_push.deposits import Deposit, Refused
from machincast_push.http_transport import post
from machincast_push.messages import Image, Message, Social, compose, shortened, suffix
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome, Transport
from machincast_push.web import Web, answered, ask, explained

__all__ = [
	"POINT",
	"Deposit",
	"Destination",
	"Image",
	"Message",
	"Outcome",
	"Refused",
	"Rendered",
	"Social",
	"Transport",
	"Web",
	"answered",
	"ask",
	"compose",
	"explained",
	"post",
	"shortened",
	"suffix",
]

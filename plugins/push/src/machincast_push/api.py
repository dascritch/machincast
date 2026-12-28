"""Le contrat de « push » avec les plugins qui ajoutent un mode d'envoi (https://github.com/dascritch/machincast/issues/1138).

Un autre plugin n'importe que ce module, sans Qt, que charge aussi Machin cast, et machincast_push.api_panel, pour ses champs
dans la fenêtre. Le reste de « push », ses écrans, ses dépôts et ses adaptateurs, change sans prévenir.

- POINT : le point auquel répondre un Transport, « push.transports » ;
- Transport : le mode d'envoi à écrire ; Outcome : le résultat de sa tentative ; Refused : ce que lève un envoi qui n'a pas eu
  lieu ;
- Destination : où et comment envoyer, ses réglages (setting) et ses secrets (secret) ; Rendered : un document à envoyer ;
- Deposit : la base d'un mode qui dépose des fichiers ; address_of : le serveur et le chemin (Address) d'une destination ;
- Messenger : la base d'un mode qui envoie des messages, et Social, celle d'un réseau social ; Message : son texte, son objet,
  ses images et ses pièces jointes (File) ; recipients_of et delivered, à qui il part, et qui l'a eu ;
  farewell, sa dernière phrase, à qui demander de ne plus le recevoir ; shortened, un texte
  coupé à une longueur ; suffix, l'extension d'un nom de fichier ;
- post : une demande HTTP, sans suivre de redirection, avec le délai de « push » ; Web, ce port, qu'une doublure remplace
  dans les tests ; ask et accepted, une demande à un service qui répond en JSON, et sa réponse.

Le tableau de tests/features/contract.feature en donne la forme exacte. Une addition demande une version mineure de
« push » ; une rupture, une version majeure, que le manifest de l'autre plugin refuse : "push": ">=0.4,<1".
"""

from machincast_push.deposits import Address, Deposit, address_of
from machincast_push.http_transport import post
from machincast_push.messages import (
	File,
	Message,
	Messenger,
	Social,
	delivered,
	farewell,
	recipients_of,
	shortened,
	suffix,
)
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.transport import POINT, Outcome, Refused, Transport
from machincast_push.web import Web, accepted, ask

__all__ = [
	"POINT",
	"Address",
	"Deposit",
	"Destination",
	"File",
	"Message",
	"Messenger",
	"Outcome",
	"Refused",
	"Rendered",
	"Social",
	"Transport",
	"Web",
	"accepted",
	"address_of",
	"ask",
	"delivered",
	"farewell",
	"post",
	"recipients_of",
	"shortened",
	"suffix",
]

# Contrat des échanges avec Machin player

Les messages échangés avec `Machin player` sont décrits en [protobuf](https://protobuf.dev/), dans un seul fichier : [`player.proto`](../../../src/machincast/shared/protocol/player.proto) ([#1087](https://github.com/dascritch/machincast/issues/1087)).
Chaque champ y porte son commentaire : c'est lui qui fait foi, cette page ne le recopie pas.

Les règles que les champs ne disent pas d'eux-mêmes sont au [§ 5.4](../spec/5-binaire-lecture.md#54-socket-détat) de la spécification.

## Les messages

- **`Request`** : ce qu'un client demande à `Machin player`. Une demande porte une seule commande : interrompre, insérer, avancer, couper, relire la grille, refaire le tirage ou changer les crossfades par défaut.
- **`Publication`** : ce que `Machin player` envoie, un état de l'antenne (`State`) ou la réponse à une demande (`Reply`).

Trois conventions valent partout :

- un instant est un `Timestamp` ; une heure murale de la grille est un texte ISO 8601 sans fuseau, et son nom commence par `wall_` ;
- une durée est en secondes, et son nom finit par `_seconds` ;
- un champ `optional` absent dit que la valeur n'existe pas ou n'est pas connue. `HasField("artist")` distingue un artiste inconnu d'un artiste vide.

## S'en servir

```python
from machincast.shared.protocol import player_pb2 as contract

request = contract.Request(advance=contract.Advance(event_id=12))
sent = request.SerializeToString()
received = contract.Request.FromString(sent)
received.WhichOneof("command")  # "advance"
```

`mypy --strict` refuse un champ inconnu ou un texte à la place d'un nombre. À l'exécution, protobuf les refuse aussi, à la construction du message.

Il ne vérifie pas tout : un message sans commande, ou dont un champ ordinaire n'est pas rempli, reste lisible, et ce champ vaut zéro ou un texte vide. Le code qui reçoit un message vérifie donc ce que la valeur doit être : pour une demande, c'est `machincast.player.state.read_request`.

## Sur la socket

Chaque message est précédé de sa longueur, le cadrage standard de protobuf. `machincast.shared.protocol.framing` s'en charge : `framed(message)` donne les octets à envoyer, et `Frames` redécoupe ceux qui arrivent.

La suite [`tests/contrat/test_player_requests.py`](../../../tests/contrat/test_player_requests.py) envoie chaque commande par une vraie socket, comme l'interface puis comme l'intranet, et vérifie ce que `Machin player` en lit. Une nouvelle commande sans son cas y échoue.

L'état a la sienne, [`tests/contrat/test_player_state.py`](../../../tests/contrat/test_player_state.py) : un champ du contrat que la diffusion ne remplit pas y échoue, comme un champ de la diffusion que le contrat ne connaît pas.

- **Écrire l'état** : la diffusion le décrit par un dictionnaire, que `machincast.player.publication.state_message` traduit. Un nouveau champ s'ajoute au contrat et à cette fonction.
- **Lire l'état** : l'interface, l'intranet et les plugins passent par `machincast.shared.protocol.reading`. `last_state(chemin, délai)` lit le dernier état ; `given(message, "artist")` rend la valeur d'un champ `optional`, ou `None` ; `word(contract.Status, state.status)` rend « dead_air » pour `STATUS_DEAD_AIR` ; `local` rend un instant à l'heure du poste.

## Les ordres à Machin cast

L'interface commande aussi `Machin cast`, sur une autre socket, `cast.sock` ([#1153](https://github.com/dascritch/machincast/issues/1153)).
Son contrat est [`cast.proto`](../../../src/machincast/shared/protocol/cast.proto) : un `Order`, pour un plugin, et sa réponse, un `Answer`.
Tous deux portent un objet JSON que seul le plugin connaît : un plugin ajoute ses ordres sans toucher au contrat.

```python
from machincast.shared import cast_orders

answer = cast_orders.ask(state_socket, "push", {"order": "trial"})
```

Dans `Machin cast`, le plugin répond au point « cast.order » ([§ 14.25](../spec/14-plugins/14.25-points-extension-cast.md)).

## Les demandes identifiées

- L'appelant HTTP qui veut pouvoir renvoyer sa demande sans qu'elle soit rejouée lui donne un identifiant, `Request.id` ; le serveur intranet le transmet tel quel à `Machin player` ([#1174](https://github.com/dascritch/machincast/issues/1174)).
	`machincast.webserver.live.ask` en donne un à une demande qui n'en a pas, pour reconnaître sa réponse.
- `Machin player` retient la réponse par `(user, id)` pendant une minute : la même demande, renvoyée d'ici là, reçoit la même réponse, sans être rejouée.
	Passé ce délai, ou après un redémarrage, elle est une nouvelle demande.
- Un même `id`, donné par le même compte à une autre demande dans la minute, est refusé : un appelant donne un nouvel identifiant à chaque demande.
- `live.ask` rend un `Answer` dont `outcome` est `done`, `refused` (avec sa `reason`, traduite) ou `unknown` ([#1173](https://github.com/dascritch/machincast/issues/1173)).
	Une connexion refusée avant tout envoi est un échec certain, `refused` ; une demande envoyée sans réponse à temps est `unknown`.
- Chaque demande identifiée écrit une ligne d'audit dans le journal, avec le compte, l'identifiant, la commande et l'issue, sans donnée sensible.

## Le changer

1. Modifier `player.proto`, ou `cast.proto`, avec un commentaire au-dessus de chaque champ et de chaque valeur.
2. Régénérer le code Python :

   ```bash
   python -m harness.player_contract
   ```

3. Mettre dans le même commit le fichier `.proto`, son `_pb2.py` et son `_pb2.pyi`.

La commande demande `grpcio-tools`, que `./install.sh --dev` installe. Installer MachinCast ne demande que `protobuf` : le code généré est dans le dépôt. La CI refuse une PR où il ne correspond plus au contrat.

Tous les programmes d'un poste sont de la même version de MachinCast : un changement n'a pas à rester lisible par une autre version. Un champ peut donc changer de nom, de type ou de numéro, ou disparaître, avec le code qui s'en sert, dans la même PR.

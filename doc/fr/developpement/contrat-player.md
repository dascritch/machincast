# Contrat des échanges avec Machin player

Les messages échangés avec `Machin player` sont décrits en [protobuf](https://protobuf.dev/), dans un seul fichier : [`player.proto`](../../../src/machincast/shared/protocol/player.proto) ([#1087](https://github.com/dascritch/machincast/issues/1087)).
Chaque champ y porte son commentaire : c'est lui qui fait foi, cette page ne le recopie pas.

**Les demandes suivent ce contrat ; l'état et les réponses, pas encore.** `Machin player` les envoie en lignes JSON, décrites au [§ 5.4](../spec/5-binaire-lecture.md#54-socket-détat), jusqu'à [#1090](https://github.com/dascritch/machincast/issues/1090).

## Les messages

- **`Request`** : ce qu'un client demande à `Machin player`. Une demande porte une seule commande : interrompre, insérer, avancer, couper, relire la grille ou refaire le tirage.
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

## Le changer

1. Modifier `player.proto`, avec un commentaire au-dessus de chaque champ et de chaque valeur.
2. Régénérer le code Python :

   ```bash
   python -m harness.player_contract
   ```

3. Mettre dans le même commit `player.proto`, `player_pb2.py` et `player_pb2.pyi`.

La commande demande `grpcio-tools`, que `./install.sh --dev` installe. Installer MachinCast ne demande que `protobuf` : le code généré est dans le dépôt. La CI refuse une PR où il ne correspond plus au contrat.

Pendant une mise à jour, une interface neuve peut parler à un `Machin player` pas encore redémarré. Un changement doit donc rester lisible des deux côtés :

| Changement | Compatible |
| --- | --- |
| Ajouter un champ, avec un numéro jamais utilisé | Oui |
| Ajouter une valeur à une énumération | Oui, si l'autre côté sait ignorer une valeur inconnue |
| Retirer un champ | Oui, si son numéro et son nom sont réservés : `reserved 4; reserved "progress";` |
| Changer le numéro ou le type d'un champ | Non |
| Donner un autre sens à un champ | Non : ajouter un champ |

Un changement incompatible demande un nouveau paquet, `machincast.player.v2`.

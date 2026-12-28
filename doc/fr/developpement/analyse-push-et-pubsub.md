# Module Push et bibliothèques Pub/Sub

[Guide du développement](README.md) › Module Push et bibliothèques Pub/Sub

Ce document analyse l'architecture du plugin [`push`](../../../plugins/push/README.md) après son passage dans `Machin_cast` ([#936](https://github.com/dascritch/machincast/issues/936), [#1124](https://github.com/dascritch/machincast/issues/1124)) et l'extraction du port des modes d'envoi ([#1138](https://github.com/dascritch/machincast/issues/1138)).
Il compare ensuite ce fonctionnement à celui des bibliothèques et courtiers open-source de type publication/abonnement (*Pub/Sub*).

## 1. Positionnement architectural dans MachinCast

La diffusion d'informations d'antenne repose sur deux étages distincts :

1. **Un bus d'événements interne en amont.**
	`Machin_player` émet son état Protobuf sur sa socket Unix.
	`Machin_cast` ([#1120](https://github.com/dascritch/machincast/issues/1120), [§ 14.25](../spec/14-plugins/14.25-points-extension-cast.md)) lit ce flux continu, détecte les transitions (`cast.air_start`, `cast.event_start`, `cast.sound_start`, `cast.grid_reread`, `cast.air_stop`) et prévient les abonnés via `machincast.plugins.points.Points.notify` sur un fil dédié.
2. **Un exportateur d'état matérialisé en aval (`machincast_push`).**
	Abonné aux points `cast.*`, le plugin calcule une photographie complète de l'antenne ou de la grille, génère des fichiers formatés par Jinja2 et les dépose chez des partenaires passifs ([§ 14.14](../spec/14-plugins/14.14-push.md)).

```mermaid
flowchart LR
	player["Machin_player"] -- "socket Unix (Protobuf)" --> cast["Machin_cast"]
	cast -- "Points.notify (cast.*)" --> pusher["Pusher (anti-rebond 2 s)"]
	pusher -- "AirRepository" --> antenna["Antenna + Jinja2 sablé"]
	antenna -- "diff d'octets (Pusher.sent)" --> worker["Worker par destination (last-value)"]
	worker -- "port Transport" --> http["Http / Local / php_implant…"]
```

## 2. Fonctionnement interne de `machincast_push`

### Modèle et stockage (`model.py`, `push_repository.py`, `push_postgres.py`)

Deux entités immuables persistent en JSON dans la table générique `parameters`, derrière le port `PushRepository` ([#916](https://github.com/dascritch/machincast/issues/916)) :

- **`Publication`** : associe un déclencheur (`on_air` ou `grid`), une liste de documents (`template` Jinja2 ou chemin de fichier `file` jusqu'à 10 Mio, type MIME, encodage cible, niveau d'échappement XML) et une liste statique de clés de destinations.
- **`Destination`** : définit le mode d'envoi (`transport`), l'adresse, le nombre d'essais (`1` à `10`, `3` par défaut), l'attente fixe entre essais (`0` à `300` s, `10` s par défaut), un dictionnaire ouvert `settings` propre au mode et des `secrets` chiffrés par `pgcrypto` avec la clé `parameters.key` de `machincast.toml`.

### Ordonnancement, déduplication et files (`pushing.py`, `sending.py`)

- **Anti-rebond temporel (*debounce*).**
	`Pusher._schedule` arme un `threading.Timer` de 2 secondes (`SETTLE`) par déclencheur.
	Un début d'événement suivi aussitôt de son premier sonore produit une seule lecture en base et un seul rendu.
	Un fil d'horloge relance aussi le déclencheur `grid` toutes les heures (`GRID_REFRESH = 3600` s) ([#303](https://github.com/dascritch/machincast/issues/303)).
- **Filtrage par empreinte d'état.**
	`Pusher.sent` garde en mémoire vive le couple `(content, destination)` pour chaque triplet `(publication, destination, filename)`.
	Seuls les documents dont les octets rendus ou les réglages de destination ont changé entrent en file d'envoi.
- **Un fil par destination et écrasement des états intermédiaires (*last-value queue*).**
	Chaque destination dispose de son propre fil démon `Worker`.
	Sa file `waiting` est indexée par nom de publication (`dict[str, Work]`).
	Lorsqu'un nouvel envoi arrive pour une publication déjà en attente, `merged()` remplace chaque fichier en attente par sa version la plus récente ([#788](https://github.com/dascritch/machincast/issues/788)).
	La taille de la file reste bornée au nombre de publications actives.
- **Relecture à chaud et tentatives.**
	`sending.deliver` répète l'envoi à délai fixe jusqu'au premier succès.
	Avant chaque tentative, `deliver_queued` relit la destination en base via `current()` : une correction d'adresse ou de secret dans l'interface s'applique dès l'essai suivant, et la suppression de la destination interrompt l'envoi proprement (`Withdrawn`).
	En cas d'abandon final, `deliver` retire les fichiers de `Pusher.sent` afin de forcer leur renvoi au déclenchement suivant, et `Incidents` consigne au plus un incident `push failed` par heure et par sujet.

### Rendu métier et port `Transport` (`rendering.py`, `charsets.py`, `transport.py`)

- **Rendu sablé et formats radio.**
	`rendering.py` exécute Jinja2 dans `SandboxedEnvironment` avec `StrictUndefined` sur l'agrégat `Antenna`.
	Il applique les règles de masquage public, plie les calendriers `text/calendar` à 75 octets UTF-8 selon la RFC 5545 et encode les sorties vers des jeux de caractères matériels (`iso-8859-15`, `ucs-2`, `utf-16`, `windows-1252`, `cp437`, avec ou sans BOM, [#826](https://github.com/dascritch/machincast/issues/826)).
- **Port `Transport` extensible.**
	`machincast_push.transport.Transport` expose l'envoi (`attempt`), le formulaire Qt (`panel`), la validation des noms de fichiers (`refusal`), le diagnostic d'essai (`advice`) et l'alerte de menu (`notice`).
	Le plugin fournit `Http` (`urllib.request`, délai de 10 s, refus des redirections 3xx [#1143](https://github.com/dascritch/machincast/issues/1143), authentification Basic, Bearer ou en-têtes) et `Local` (écriture atomique par `os.replace` dans `/tmp`).
	D'autres plugins ajoutent leur mode au point `push.transports`, à l'image de [`php_implant`](../../../plugins/php_implant/README.md) ([§ 14.26](../spec/14-plugins/14.26-implant-php.md)) qui expédie tous les fichiers d'une publication en une requête signée Ed25519.

## 3. Comparaison avec une bibliothèque open-source de Pub/Sub

Deux familles open-source servent de point de repère dans l'écosystème Python :

- **Bus d'événements en mémoire** (`blinker`, `PyPubSub`) : couvrent le même périmètre que `machincast.plugins.points.Points` à l'intérieur d'un processus.
- **Courtiers et moteurs de messagerie réseau** (`pyzmq` / ZeroMQ, `nats-py`, Redis Pub/Sub et Streams, `aio-pika` / RabbitMQ, ou moteurs de webhooks sortants comme Svix).

| Critère | `machincast_push` | Bibliothèque ou courtier Pub/Sub open-source |
| --- | --- | --- |
| **Déclaration des abonnements** | Centrale : l'équipe configure les couples publication-destination dans PostgreSQL. | Décentralisée : chaque consommateur ouvre une connexion et souscrit à ses sujets (`SUBSCRIBE`). |
| **Sémantique des messages** | État complet matérialisé à l'instant T (fichiers XML, HTML, JSON, ICS, JPEG prêts à servir). | Événement discret horodaté transportant une charge brute (JSON, Protobuf, octets). |
| **Rattrapage après coupure réseau** | Compaction d'état (*last-value*) : les versions intermédiaires s'écrasent dans `Worker.waiting` ; seul le direct courant part au retour. | Journal FIFO (Streams, JetStream, AMQP) rejouant toute la séquence manquée, ou perte sèche (Redis Pub/Sub sans persistance). |
| **Routage et déduplication** | Liste statique de destinations par publication et comparaison stricte des octets rendus (`Pusher.sent`). | Sujets hiérarchiques à jokers (`cast.sound.*`), diffusion multiple (*fan-out*) et groupes de répartition de charge. |
| **Persistance des files** | Mémoire vive du processus `Machin_cast` uniquement. | Journal sur disque optionnel (WAL), survivant au redémarrage de l'émetteur. |
| **Politique de réessai** | Nombre d'essais borné à période constante (`delay`), plafonnement des logs d'incident à 1 par heure. | *Exponential backoff* avec *jitter*, acquittements `ACK`/`NACK`, file de lettres mortes (*Dead Letter Queue*) et rejeu. |
| **Modèle d'entrées-sorties** | Sortant pur vers serveurs passifs, un fil par destination, requêtes `urllib` synchrones sans pool TCP/TLS. | Connexions TCP ou WebSocket persistantes, multiplexage asynchrone (`asyncio`), haut débit. |
| **Transformation métier** | Intégrée : templates Jinja2 sablés, masquage antenne, encodages RDS/DAB+, pliage RFC 5545, secrets chiffrés et fenêtre Qt. | Hors périmètre : acheminement d'octets opaques. |

## 4. Adéquation au métier radio et limites techniques

### Points résolus directement par `machincast_push`

- **Récepteurs passifs et équipements matériels.**
	Un codeur RDS, un multiplexeur DAB+ ou un hébergement mutualisé attendent le dépôt actif d'un fichier encodé dans leur jeu de caractères (`iso-8859-15`, `ucs-2`), sans démon client capable de s'abonner à un courtier.
- **Fraîcheur de l'affichage antenne.**
	Après vingt minutes de coupure réseau, envoyer uniquement le titre en cours évite d'afficher successivement à l'auditeur les morceaux déjà terminés.
- **Isolation du temps réel audio.**
	La séparation entre `Machin_player` et `Machin_cast`, combinée à un fil `Worker` par destination, garantit qu'un partenaire lent ou injoignable laisse la diffusion sonore intacte.

### Limites face à une brique Pub/Sub dédiée

1. **État volatile au redémarrage de `Machin_cast`.**
	`Pusher.sent` et `Worker.waiting` résident en mémoire vive.
	Relancer `Machin_cast` renvoie une fois les publications actives déjà reçues par les partenaires et abandonne les essais en attente.
2. **Tête de file partagée entre publications d'une même destination.**
	Un unique `Worker` sert toutes les publications visant une destination donnée.
	Une publication `grid` bloquée dans un cycle long de réessais retarde l'envoi d'une publication `on_air` vers cette même destination jusqu'à l'épuisement de ses tentatives.
3. **Réessais à délai constant et connexions HTTP éphémères.**
	Chaque document envoyé en HTTP ouvre une nouvelle connexion TCP/TLS via `urllib.request`, et les tentatives successives s'espacent d'une durée fixe sans *backoff* exponentiel ni *jitter*.
4. **Envoi multi-documents séquentiel en HTTP.**
	`Http.attempt` expédie les documents d'une publication l'un après l'autre et s'arrête au premier échec ; la tentative suivante renvoie la série complète depuis le premier fichier (alors que `php_implant` groupe le lot en une seule requête).
5. **Absence de journal d'événements exhaustif.**
	La fenêtre d'anti-rebond de 2 secondes et la fusion `merged()` écartent les transitions intermédiaires rapides ou survenues pendant une panne.
	Un besoin d'archivage exhaustif titre par titre vers un système tiers relèverait d'une file persistante à livraison garantie (*at-least-once*).

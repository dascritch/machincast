# Motif : port, adaptateurs et suite de contrat

Ce motif décrit comment un morceau du code se découple de sa source de données, comme l'ordonnanceur le fait avec ses banques « ne pas répéter » ([#773](https://github.com/dascritch/machincast/issues/773)). Les tranches suivantes de [#738](https://github.com/dascritch/machincast/issues/738) le reprennent tel quel.

## Les quatre pièces

| Pièce | Où | Rôle |
| --- | --- | --- |
| **Port** | `src/machincast/player/schedule_repository.py` (`ScheduleRepository`) | Un `Protocol` typé. Il ne contient que les opérations dont le code a besoin, une par une. |
| **Fake** | `tests/doubles/schedule.py` (`InMemoryRepository`) | L'adaptateur en mémoire, hors de `src/` : les tests de contrat et d'intégration l'utilisent. Il n'importe ni psycopg ni la base. |
| **Adaptateur PostgreSQL** | `src/machincast/player/schedule_postgres.py` (`PostgresRepository`) | Une façade : il délègue aux fonctions existantes, sans changer le SQL. C'est le défaut en production. |
| **Suite de contrat** | `tests/contrat/` | Une seule suite, paramétrée par adaptateur. Elle passe sur le fake et sur PostgreSQL. |

Le code métier reçoit des valeurs, jamais une ligne de base : une lecture renvoie un nom, un entier ou un objet gelé.

## Règles

- **Un port par besoin.** Il s'étend opération par opération, sans CRUD générique par table.
- **Le défaut reste la base.** Le constructeur prend le dépôt en paramètre optionnel ; sans lui, il utilise l'adaptateur PostgreSQL, et le binaire ne change pas de comportement.
- **Une règle métier se teste sur le fake.** Une fonction pure, comme `repetition_of`, reçoit le dépôt et le dernier passage ; elle se teste sans serveur, dans le job `decodage`.
- **Une lecture se vérifie sur les deux adaptateurs.** Chaque cas de la suite de contrat tourne sur le fake et sur PostgreSQL. Il comprend au moins un cas nominal et un cas limite.
- **PostgreSQL se teste contre un vrai serveur.** Testcontainers lance un `postgres:18` jetable, avec les migrations yoyo et la lecture sous le rôle `machincast_player`, comme en production.
- **Sans Docker, la partie PostgreSQL est ignorée** avec un message, jamais en échec.

## Comment ajouter une opération

1. Écrire le cas dans `tests/contrat/` (il échoue sur le fake et sur PostgreSQL).
2. Ajouter la méthode au protocole, puis l'implémenter dans le fake.
3. Ajouter la méthode à `PostgresRepository`, en déléguant à la fonction existante.
4. Faire passer le code métier par le port, et tester la règle sur le fake.

## Où en sont les autres lectures

[#772](https://github.com/dascritch/machincast/issues/772) étend `ScheduleRepository` et ajoute `SoundRepository` et `AirplayRepository`, de même forme.

[#1014](https://github.com/dascritch/machincast/issues/1014) ajoute `GridRepository` (`src/machincast/shared/grid_repository.py`), la grille, que tous les binaires partagent : `ScheduleRepository` en hérite, comme son adaptateur et sa doublure héritent des siens.
[#1177](https://github.com/dascritch/machincast/issues/1177) donne au serveur web trois ports : `SessionRepository` (`webserver/sessions_repository.py`), `CatalogueRepository` (`webserver/catalogue_repository.py`), qui rend des objets métier typés (`SoundCard`, `EventCard`…) pour les DTO de l'API, et `AntennaRepository` (`webserver/antenna_repository.py`), les passages et incidents de l'antenne passée, proche de l'`AirplayRepository` du player.
Leurs adaptateurs sont `webserver/*_postgres.py`, leurs doublures dans `tests/doubles/` et leurs suites de contrat dans `tests/contrat/` ; `GridRepository` et les dépôts des plugins restent distincts.
Le port catalogue est venu en premier, pour servir le chantier des DTO ([#1176](https://github.com/dascritch/machincast/issues/1176)).
Le point d'entrée de l'interface donne l'adaptateur à la fenêtre principale, qui le passe au calendrier, aux fiches et à la vérification de la grille.

[#1005](https://github.com/dascritch/machincast/issues/1005) ajoute le premier port de l'interface, `SearchRepository` (`src/machincast/interface/search_repository.py`), pour l'onglet Recherche et la liste des sonores ; [#1009](https://github.com/dascritch/machincast/issues/1009) l'étend aux autres listes. Il diffère des autres sur deux points :

- son adaptateur reçoit de quoi **ouvrir** une connexion, pas une connexion : chaque recherche court dans son fil, et a la sienne ;
- sa suite de contrat (`tests/contrat/test_search_repository.py`) lit la base de test du poste, et ne lance Testcontainers que sans elle, en CI : ses deux moitiés passent aussi sur un poste sans Docker.

[#1159](https://github.com/dascritch/machincast/issues/1159) passe les écrans de l'interface de la connexion à un port, un à un ; le ticket dit lesquels restent.
Leurs suites de contrat partagent `tests/contrat/databases.py` : une base vide, celle du poste ou un seul PostgreSQL de Testcontainers pour toutes, et une connexion sous le rôle de l'interface.
Les scénarios d'un écran se partagent en deux fonctionnalités : ce qu'il fait de lui-même se joue sur la doublure (`incident_screen.feature`), et ce qui passe par la fenêtre principale sur la base de test (`incidents.feature`).
`SoundChecks` (`sound_checks_repository.py`) cache aussi GStreamer, dont le job « Contrat » se passe : la moitié PostgreSQL de sa suite n'y est pas jouée, seulement sur un poste.

[#1015](https://github.com/dascritch/machincast/issues/1015) donne à l'interface ses ports du son, un par PR, `LevelPort` pour les niveaux des VU-mètres, `StreamPort` pour le test d'un flux, `WavePort` pour la forme d'onde, `SoundCardsPort` pour les cartes son et `PlaybackPort` pour la pré-écoute (`src/machincast/interface/*_port.py`).
`LevelPort` est dans `src/machincast/listening/`, avec son adaptateur : Machin cast s'en sert aussi, pour guetter un blanc à l'antenne ([#1133](https://github.com/dascritch/machincast/issues/1133)).
Leurs adaptateurs sont GStreamer, pas PostgreSQL ; leurs suites de contrat (`tests/contrat/son/`) les jouent sur la sortie factice, un serveur de flux local et les fichiers de test, sans carte son ni réseau.

Voir aussi le [mémo de découplage](memo-decouplage-ports-adaptateurs.md) et la [stratégie de tests](refactoring-evenements-et-tests.md), et les règles de [base de données](../regles/base-de-donnees.md) et de [tests](../regles/tests.md).

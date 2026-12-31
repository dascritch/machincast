# Règles — Base de données

À lire avant de toucher au schéma, aux requêtes ou aux droits.
Modèle complet : [spec § 3](../spec/3-base-de-donnees.md).
Où le code touche la base : seulement dans les adaptateurs (`queries.py`, `queries/`, `*_postgres.py`) et les points d'entrée, derrière un port ([règles d'architecture](architecture.md#base-de-données)).

## Dépôts et ports

Les dépôts existants, `ScheduleRepository`, `SoundRepository` et `AirplayRepository` (`player/*_repository.py`), couvrent les besoins des tickets qui les ont créés ([#772](https://github.com/dascritch/machincast/issues/772), [#773](https://github.com/dascritch/machincast/issues/773)).
Ils sont incomplets, et peuvent manquer d'une opération pour un nouveau besoin.
Le port `GridRepository` (`shared/grid_repository.py`, [#1014](https://github.com/dascritch/machincast/issues/1014)) donne la grille à tous les binaires ; `ScheduleRepository` en hérite.
	Son adaptateur, `PostgresGrid`, reçoit les points des plugins à sa construction, sans valeur par défaut : oubliés, une alternance jouerait la mauvaise émission.
	Il leur demande leurs substitutions à chaque lecture : un plugin chargé en cours de route compte donc aussitôt.
	Le point d'entrée le construit et le donne ; l'intranet, qui ouvre une connexion par demande, reçoit de quoi le construire (`portal.GridOf`).
	Les plugins l'obtiennent encore de leur connexion, par `grid_postgres.current_grid`, à ne pas appeler ailleurs ([#925](https://github.com/dascritch/machincast/issues/925)).
Le port `PrepareRepository` (`prepare/prepare_repository.py`, [#372](https://github.com/dascritch/machincast/issues/372)) donne à Machin prepare la base de production : le plan de ce que le scénario crée, la reprise d'activité et la remise à neuf.
Le serveur web lit la base par trois ports ([#1177](https://github.com/dascritch/machincast/issues/1177)) : `SessionRepository` (`webserver/sessions_repository.py`) pour les sessions et les navigateurs connus, `CatalogueRepository` (`webserver/catalogue_repository.py`) pour les listes et fiches typées (`SoundCard`, `EventCard`…), et `AntennaRepository` (`webserver/antenna_repository.py`) pour les passages et incidents de l'antenne passée, proche de l'`AirplayRepository` du player.
Leurs adaptateurs sont `webserver/*_postgres.py` ; `GridRepository` et le dépôt de chaque plugin restent distincts.
Le port `SearchRepository` (`interface/search_repository.py`, [#1005](https://github.com/dascritch/machincast/issues/1005), [#1009](https://github.com/dascritch/machincast/issues/1009)) donne à l'onglet Recherche et aux listes une page de ce qui répond à leurs critères ; un critère de plus est un champ de `Criteria`, pas une opération.
Chaque écran de l'interface a son port ([#1159](https://github.com/dascritch/machincast/issues/1159)) : `interface/<sujet>_repository.py`, son adaptateur `<sujet>_postgres.py` à côté, comme `incidents_repository.py` ou `preview_repository.py`.
	`interface/main_ports_postgres.py` construit tous leurs adaptateurs, sur la connexion de l'interface : la fenêtre principale les reçoit, sans voir ni cette connexion, ni la clé des secrets.
	Cette connexion se remplace quand elle est perdue (`database_link_postgres.PostgresDatabaseLink`, [#1229](https://github.com/dascritch/machincast/issues/1229)) : un adaptateur garde l'objet reçu, jamais un curseur ni une transaction d'une opération à l'autre.
	Ils lisent et écrivent sous `transaction_postgres.transaction` : une base qui ne répond pas, ou qui refuse, lève `Unreachable` (`machincast.plugins.repository`), et l'écran ne connaît pas psycopg.
	Celui des vérifications d'un sonore (`sound_checks_postgres.py`) ouvre sa propre connexion, au rôle de l'indexeur, dans le fil qui l'appelle.
	Un écran qui interroge les plugins reçoit une fonction, `plugin_questions.AskPlugins` : `plugin_questions_postgres.asking` la construit sur la connexion de l'interface, et chaque plugin a toujours son dépôt.

- Un besoin qu'aucun port ne couvre autorise à étendre un port existant ou à en créer un.
	Il ne justifie jamais un contournement par une `connection` ou une requête directe hors d'un adaptateur.
- **Avant de coder, on en discute avec l'auteur du ticket**, dans le ticket ou dans la PR, avant d'écrire l'adaptateur.
	La proposition donne le nom du port, ses opérations et leurs signatures, l'appelant qui s'en sert, et les réponses aux questions ci-dessous.
	Un agent fait la proposition, puis attend la réponse.
- Les questions à se poser :
  - **Découplage.** Le port n'expose rien de PostgreSQL : ni connexion, ni curseur, ni ligne brute, seulement des valeurs typées.
	Il ne contient que les opérations dont son appelant a besoin.
  - **Cohérence.** L'opération a-t-elle sa place dans un port existant, du même domaine et du même appelant ?
	Elle reprend le nommage, les types de retour et la façon de signaler une absence (`None`, `Result`) des ports voisins.
	Un port répond au besoin d'un appelant ; il ne recopie pas une table.
  - **SOLID.**
    - Responsabilité unique : un port par rôle.
    - Ouvert-fermé : un nouvel adaptateur s'ajoute sans toucher à l'appelant.
    - Substitution : le fake et l'adaptateur PostgreSQL passent la même suite de contrat.
    - Ségrégation des interfaces : plusieurs petits ports valent mieux qu'un gros dépôt, et un appelant ne dépend d'aucune opération qu'il n'utilise pas, comme `SequenceNames` que `ScheduleRepository` hérite.
    - Inversion des dépendances : le port est déclaré à côté de son appelant, et l'adaptateur en dépend.
  - **Clean Code.** Une opération porte un nom du métier (`last_play_of_banks`, `played_via_bank`) et fait une seule chose.
	Elle ne prend pas d'argument booléen qui change son comportement.
	Le SQL et la règle métier restent dans des modules séparés.
- Une extension ou un nouveau port vient avec ses trois pièces : son adaptateur PostgreSQL, son fake dans `tests/doubles/` et sa suite de contrat dans `tests/contrat/` ([motif](../developpement/motif-port-adaptateur.md)).

## Principes

- PostgreSQL, accès par socket Unix locale avec psycopg 3.
- Authentification **peer** : chaque rôle correspond à un utilisateur système.
- Deux bases au schéma strictement identique : production et test.
- **Propriétés** ([#607](https://github.com/dascritch/machincast/issues/607)) : une propriété propre à un élément, sans requête qui la cherche ni la trie à grande échelle, va dans sa colonne `properties` (`jsonb`, toujours un objet) plutôt que dans une nouvelle colonne.
  Une référence à un autre élément qui y est rangée garde, par déclencheur, la garantie d'une clé étrangère, et a son index (`events.properties` → `end_fallback_event`).
  Un plugin y range ses propriétés sous la clé de son nom ; créer une table ou une colonne pour un plugin se demande d'abord au mainteneur.
- **Volume** ([#390](https://github.com/dascritch/machincast/issues/390)) : un traitement qui parcourt des sonores, des passages ou des lignes du log ne doit coûter ni une requête par ligne, ni la mémoire de toutes les lignes à la fois, pour 100 000 sonores comme pour 10.
  - Une requête par ligne dans une boucle se remplace par une seule requête : `DELETE … USING … RETURNING`, `INSERT … SELECT`, un compte calculé par la base (`count(DISTINCT …)`) plutôt que des lignes ramenées pour être comptées.
  	Ce qu'une boucle doit savoir de la base se lit une fois avant elle (`directories._attached_files`).
  - `fetchall()` rend une liste de toutes les lignes ; itérer le curseur côté client n'y change rien, psycopg ayant déjà reçu tout le résultat à l'`execute`.
  	Un résultat qui grossit avec la base se lit par lots, triés par identifiant, chacun dans sa transaction (`check._sounds`, `check.BATCH`, `WHERE id > %s ORDER BY id LIMIT %s`).
  	Un curseur nommé, côté serveur, ne convient pas quand chaque ligne a sa propre transaction sur la même connexion : il se ferme au premier `COMMIT`.
  - Un scénario le vérifie en comptant les requêtes (`directories.feature`, « en comptant ses requêtes »).

## Où écrire une requête

([#442](https://github.com/dascritch/machincast/issues/442), [#583](https://github.com/dascritch/machincast/issues/583))

Toutes les requêtes d'un binaire sont dans son module de requêtes : ce que chaque rôle lit et écrit se relit d'un coup, à comparer à la matrice de [`roles.feature`](../../../tests/features/roles.feature).

| Binaire | Module |
| --- | --- |
| `Machin_player` | `src/machincast/player/queries.py` |
| `Machin_indexer` | `src/machincast/indexer/queries.py` |
| `Machin_webserver` | `src/machincast/webserver/queries.py` : le catalogue, l'antenne passée et les sessions |
| `Machin_interface` | le paquet `src/machincast/interface/queries/`, un module par entité |
| Administration : `Machin purge`, `Machin maintenance-db`, `Machin restore-db`, `Machin grant-read`, les sonores personnels d'`install.sh --service` | `src/machincast/admin_queries.py` |
| Commun à plusieurs binaires : la grille, le démarrage précédent d'un binaire | `src/machincast/shared/queries.py` |

- Ailleurs, ni `execute`, ni chaîne SQL ; seul `database.open_connection` endosse le rôle (`SET ROLE`).
	Un scénario de `code_rules.feature` le vérifie : il cherche chaque appel à `execute` ou `executemany`, et chaque chaîne qui commence par un mot-clé SQL en majuscules (`SELECT`, `UPDATE`…) ; une docstring ne commence donc pas par l'un d'eux.
	Les migrations sont des fichiers `.sql`, hors de cette règle.
- Ces modules n'importent ni Qt ni GStreamer : une fonction prend la connexion et ses paramètres, exécute une requête, et rend des valeurs typées, ou ce qu'elle a changé.
	Une valeur typée est un type simple, un `NamedTuple` ou une `dataclass` figée, jamais une ligne brute de psycopg (`TupleRow`) : un port ne rend donc que des valeurs typées, et l'appelant n'a rien à deviner ([#1016](https://github.com/dascritch/machincast/issues/1016), [règle 5](architecture.md#base-de-données)).
	Les fonctions qui rendent encore des lignes sont un écart de l'existant, à ne pas reproduire.
	Ces fonctions s'essaient sans ouvrir de fenêtre ni de pipeline.
- Les transactions restent à l'appelant, qui enchaîne dans une même transaction ce qui doit l'être (une relecture `FOR UPDATE` puis son écriture, un verrou consultatif puis ce qu'il protège) ; seules les lectures de l'API (`webserver/queries.py`, `_rows`) ouvrent la leur.
- **Interface** : toujours dans un bloc `with connection.transaction()`, même pour une simple lecture ([#560](https://github.com/dascritch/machincast/issues/560)) : la connexion de l'interface n'est pas en autocommit, et une requête hors d'un bloc ouvre une transaction que rien ne valide ; chaque bloc qui suit n'y est plus qu'un savepoint, et ce que l'interface écrit n'est validé qu'à sa fermeture.
	Les scénarios de l'interface le vérifient en fermant sa connexion (`database_fixtures.close_checked`).
	Les modules de l'interface (`deletion`, `groups`, `adding`, `airplay`, `background_programming`, `sessions`…) gardent leur logique, et appellent `interface/queries/`.
- **Diffusion** : `broadcast` n'exécute rien lui-même, comme les autres modules du binaire.
- **Partagé** : ce que l'interface et la diffusion calculent de la même façon, sans Qt ni GStreamer (`grid`, `fades`, `no_repeat`), et ce que l'interface et l'intranet dessinent de la même façon (`side_by_side`, [#580](https://github.com/dascritch/machincast/issues/580)), est dans `src/machincast/shared/`.
	L'interface n'importe ni `broadcast`, ni `engine`, ni `rundown` (`code_rules.feature`).
- **Ordonnanceur** : il lit ses données par son port `ScheduleRepository` (`src/machincast/player/schedule_repository.py`), limité à l'opération qu'il appelle.
	`PostgresRepository` (`schedule_postgres.py`), l'adaptateur par défaut, délègue aux fonctions existantes sans changer le SQL.
	Une nouvelle lecture de l'ordonnanceur passe par le port, et la suite `tests/contrat/` la vérifie sur chaque adaptateur.
- Un nom de table ou de colonne qui entre dans une requête est une constante du code, jamais une saisie ; une valeur passe toujours en paramètre.

## Jointures, vues et index

([#780](https://github.com/dascritch/machincast/issues/780))

- Une jointure est explicite : sa condition s'écrit toujours, dans un `ON`, et une jointure sans condition est un `CROSS JOIN`, jamais une virgule dans `FROM`.
	Ni `NATURAL JOIN`, ni `JOIN … USING` : la jointure dépend alors du nom des colonnes, et une colonne ajoutée ou renommée plus tard peut la changer sans que la requête ait été touchée.
	Un scénario de `code_rules.feature` le vérifie dans tout le dépôt, tests et migrations compris.
- Une jointure qui revient dans trois requêtes ou plus devient une vue, créée par une migration.
	Les [vues de la spécification](../spec/3-base-de-donnees.md#vues) se consultent avant d'écrire une jointure.
	Ce qui revient est une règle : où est l'adresse d'un sonore, ce que joue la liste d'un événement, qui prête son nom à un passage.
	Suivre une clé étrangère pour quelques colonnes (`JOIN sounds s ON s.id = x.sound_id`) n'en est pas une, même souvent écrit : la vue serait aussi longue à appeler.
- Une vue s'écrit `WITH (security_invoker = true)`, pour lire ses tables avec les droits de qui l'interroge, et sa migration l'ouvre aux rôles qui lisent toutes ses tables.
	Une migration qui supprime ou change de type une colonne que lit une vue supprime d'abord la vue, puis la recrée, avec ses droits.
- Un index répond à une mesure : la PR donne le plan de la requête (`EXPLAIN (ANALYZE, BUFFERS)`) avant et après lui, sur une base aux volumes d'une radio, 100 000 sonores et un an d'airplay.
	La condition d'un index partiel ne nomme pas `sounds.state`, qui change souvent : chaque changement d'état réécrirait tous les index du sonore.
- Des milliers de lignes se comparent à une longue liste d'identifiants par `= ANY(%s::bigint[])`.
	Sans ce type, psycopg envoie des entiers plus courts, que PostgreSQL compare un par un à chaque ligne au lieu de les hacher : enregistrer une banque de 50 000 sonores prenait 5 secondes au lieu d'un quart de seconde.

## Projections

([#1176](https://github.com/dascritch/machincast/issues/1176))

- Une requête liste ses colonnes, toujours.
- `SELECT *` est interdit, sous toutes ses formes : sur une table, sur une vue, sur une relation dérivée (`VALUES`, `jsonb_to_recordset`), sur un alias (`elements.*`, `found.*`), dans une migration comme dans un test.
- La raison est le contrat de l'API : une colonne ajoutée par une migration n'entre dans aucune réponse sans que personne le décide.
- Une colonne lue sans servir coûte aussi des octets transférés, et une colonne lourde (`properties`, `jsonb`) est lue même quand elle ne sert pas.
- `count(*)` reste permis, car c'est une fonction et non une projection.
- Un sondage qui doit couvrir toutes les colonnes d'une table, comme la matrice des droits de [`roles.feature`](../../../tests/features/roles.feature), liste ces colonnes depuis le catalogue (`pg_attribute`) au moment du test.
- Le sens du sondage reste le même, sans `*`.
- Un scénario de [`code_rules.feature`](../../../tests/features/code_rules.feature) le vérifie : il parcourt chaque chaîne littérale de `src/`, `plugins/` et `tests/`, ainsi que les migrations `.sql`, et échoue sur une projection `*`.

## Migrations

- Tout changement de schéma passe par une migration **yoyo-migrations** versionnée dans `src/machincast/migrations/` (`NNNN.nom.sql` et son annulation `NNNN.nom.rollback.sql`).
	Jamais de modification manuelle, jamais de modification d'une migration déjà fusionnée : on en ajoute une nouvelle.
- Seule exception, avant toute mise en production : les migrations ont été fusionnées en une seule, les quatre premières ([PR #70](https://github.com/dascritch/machincast/pull/70)), puis les trois suivantes, dont la priorité `fallback` ([PR #90](https://github.com/dascritch/machincast/pull/90)), puis les deux suivantes, banque « ne pas répéter » et séquences ([PR #100](https://github.com/dascritch/machincast/pull/100)), puis les quatorze suivantes, de `0002` à `0015`, avant que le projet serve réellement ([#314](https://github.com/dascritch/machincast/issues/314)).
	Cette migration unique a ensuite été réécrite avec des noms anglais, sous le nom `0001.initial-schema` ([#358](https://github.com/dascritch/machincast/issues/358)).
	Une base de l'ancien schéma, aux noms français, n'est plus reconnue ([#384](https://github.com/dascritch/machincast/issues/384)) : aucune ne sera mise à jour avant la 1.0.0, elle se recrée.
	Les migrations `0002` à `0007` l'ont ensuite rejointe, MachinCast étant encore en alpha ([#381](https://github.com/dascritch/machincast/issues/381)) : une base où elles étaient appliquées garde le même schéma, et elles ne s'annulent plus.
	Jusqu'à la sortie de l'alpha, une telle fusion reste possible, sur demande ; ensuite, chaque changement est une nouvelle migration.
- Les valeurs énumérées sont des types `ENUM` PostgreSQL.
	Ajouter une valeur se fait par `ALTER TYPE … ADD VALUE` dans une nouvelle migration ; une valeur ne peut pas être retirée sans recréer le type.
- Les métadonnées non critiques d'un sonore vont dans l'objet JSON `music_metadata`, sans migration ; seules les données utilisées par la diffusion ou les filtres deviennent des colonnes.
- Texte saisi à la main : `varchar(255)` (constante `SHORT_TEXT_LENGTH` de `machincast.database`).
	Chemin, URL ou message libre : `text`.
- Toute nouvelle contrainte s'accompagne d'un scénario qui vérifie qu'elle refuse ce qu'elle doit refuser.
- Une migration qui transforme des données existantes s'accompagne d'un scénario qui applique les migrations antérieures, insère des données, applique la migration et vérifie la conversion.
- Annuler une migration annule aussi toutes celles qui la suivent, qui peuvent en dépendre.
- Une migration doit pouvoir s'appliquer aux deux bases sans modification.

## Droits

Le tableau des droits par binaire est dans [spec § 3.2](../spec/3-base-de-donnees.md#32-rôles-et-droits).
Il est appliqué deux fois :

1. en base, par les `GRANT` des migrations, `0001.initial-schema` d'abord, aux rôles `machincast_player`, `machincast_indexer` et `machincast_interface`, puis `0005.api-users` à `machincast_webserver`, le serveur intranet ([#537](https://github.com/dascritch/machincast/issues/537)) ;
2. dans le code : chaque binaire n'exécute que les requêtes autorisées à son rôle.

Règles :

- Un binaire ouvre toujours sa connexion avec `machincast.database.open_connection(socket, base, Role.…)`, jamais avec `psycopg.connect` directement : sans `SET ROLE`, l'utilisateur n'a aucun droit.
	Seules exceptions, les opérations de propriétaire de la base : les migrations (`machincast.installation`) et `Machin_maintenance-db` ([#127](https://github.com/dascritch/machincast/issues/127)), dont `VACUUM` et la vérification des rôles demandent le compte lui-même, et qui ne lisent ni n'écrivent aucune donnée des tables, sauf leurs démarrages et leurs fins au log ([#341](https://github.com/dascritch/machincast/issues/341)) ; `Machin_backup-db` et `Machin_restore-db` ([#347](https://github.com/dascritch/machincast/issues/347)), qui sauvegardent et réimportent la base entière, par `pg_dump` en SQL texte, que `psql` rejoue ([#922](https://github.com/dascritch/machincast/issues/922)), dans une base vide seulement ; et `Machin_purge` ([#268](https://github.com/dascritch/machincast/issues/268)), seul programme qui efface des lignes de `airplay` et de `log`, ce qu'aucun rôle ne peut faire.
- Toute opération qui modifie la base hors des binaires de l'antenne (schéma, optimisation) est précédée d'une sauvegarde, et s'arrête si elle échoue ; une sauvegarde n'est jamais effacée par MachinCast.
- Toute connexion se ferme explicitement, par un `with`, y compris celle d'un backend yoyo : laissée au ramasse-miettes, elle peut épuiser les connexions du serveur ([#78](https://github.com/dascritch/machincast/issues/78)).
	Deux scénarios de `schema.feature` le vérifient pour les migrations, ramasse-miettes suspendu.
- Tout changement de droits passe par une nouvelle migration et par la matrice de [`tests/features/roles.feature`](../../../tests/features/roles.feature), qui vérifie chaque opération de chaque rôle sur chaque table.
- Une nouvelle table n'est accessible à aucun rôle tant qu'une migration ne lui accorde pas de droits.

Points sensibles :

- `Machin_player` n'écrit dans `sounds` que le champ `state`, pour le passer de `scheduled` à `active` ([#962](https://github.com/dascritch/machincast/issues/962)), ou de `active` à `expired`.
	Dans `airplay` et `log`, il ne fait que des insertions.
	Chacune de celles d'`airplay` compte une diffusion dans `sounds.plays`, par un déclencheur qui agit avec les droits du propriétaire de la base ([#1301](https://github.com/dascritch/machincast/issues/1301)).
	Dans `parameters`, il n'écrit qu'à son démarrage, les paramètres de `machincast.toml` plus récents que la base, sans en supprimer ([#123](https://github.com/dascritch/machincast/issues/123)).
- `Machin_indexer` n'écrit que dans `sounds` et `bank_sounds`, la seule colonne `scanned_at` de `bank_directories` ([#392](https://github.com/dascritch/machincast/issues/392)), et dans `log` ses seuls démarrages, fins et plantages probables, sans le lire : `machincast_previous_start`, `SECURITY DEFINER`, lui rend le démarrage précédent ([#341](https://github.com/dascritch/machincast/issues/341)) ; `Machin_player` aussi, pour les siens ([#342](https://github.com/dascritch/machincast/issues/342)).
	Une fonction `SECURITY DEFINER` fixe son `search_path`, ne rend que ce dont le rôle a besoin, et n'est exécutable que par les rôles qui s'en servent (`REVOKE ALL … FROM PUBLIC`).
	Il ne supprime que des lignes de `bank_sounds`, pour retirer d'une banque les sonores hors de ses durées ([#195](https://github.com/dascritch/machincast/issues/195)).
- En mode simulation, `Machin_player` n'écrit **rien** en base : toute la simulation tient dans une transaction en lecture seule (`machincast.player.simulation.read_only`), où PostgreSQL refuse toute écriture ([#21](https://github.com/dascritch/machincast/issues/21)).

## Intégrité

- Les lignes `airplay` ne sont supprimées que par `Machin_purge`, passé la durée de péremption ([#268](https://github.com/dascritch/machincast/issues/268)), et toujours par passage entier (début et fin).
	Elles recopient emplacement, artiste et titre au moment du passage : un passage récent d'un sonore effacé se lit encore.
- Les contraintes « exactement un des deux » (stream : URL ou feed ; élément d'événement : banque ou sonore) sont posées en base par des `CHECK`.
- Une contrainte qui porte sur une autre table passe par un déclencheur qui lève une `check_violation`, comme le secours d'un stream, toujours un événement de priorité `fallback` ([#16](https://github.com/dascritch/machincast/issues/16)).
	La requête du déclencheur est imbriquée sous la condition qui la rend nécessaire, pour qu'un rôle qui n'a pas le droit de lire l'autre table puisse continuer à écrire.
- Une valeur ajoutée par `ALTER TYPE … ADD VALUE` ne peut pas servir dans la transaction qui l'ajoute, donc pas dans la même migration yoyo : les contraintes qui l'utilisent vont dans la migration suivante.
- Les champs listés dans `sounds.edited_fields` ne sont jamais modifiés par l'indexeur.
- **Éléments supprimés** ([#267](https://github.com/dascritch/machincast/issues/267)) : un sonore, une banque, une séquence ou un événement supprimé depuis l'interface reste en base, `deleted_at` renseigné, jusqu'à sa péremption.
	Toute requête qui **propose** des éléments (listes, recherche, choix, suggestions), qui les **joue** (grille), qui les **indexe**, ou qui cherche un élément par son nom ou son fichier, les écarte : `deleted_at IS NULL`.
	Une requête par identifiant, elle, les lit : la fiche, l'airplay et les incidents les nomment.
	Le nom interne et l'emplacement ne sont uniques que parmi les éléments qui ne sont pas supprimés (index uniques partiels).

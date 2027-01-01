# language: fr
Fonctionnalité: Rôles PostgreSQL et droits par binaire
	En tant que développeur de MachinCast,
	je veux que chaque binaire se connecte avec son propre rôle, aux droits limités au strict nécessaire,
	afin qu'un bug dans un binaire ne puisse pas corrompre les données qu'il n'a pas à toucher.

	Contexte:
		Étant donné une base de test migrée avec les éléments de référence

	Scénario: Droits du binaire lecture
		Alors le rôle "machincast_player" a exactement ces droits :
			| table            | lire | inserer | modifier | supprimer |
			| sounds           | oui  | non     | non      | non       |
			| feeds            | oui  | non     | non      | non       |
			| banks            | oui  | non     | non      | non       |
			| bank_directories | non  | non     | non      | non       |
			| bank_sounds      | oui  | non     | non      | non       |
			| events           | oui  | non     | non      | non       |
			| event_items      | oui  | non     | non      | non       |
			| event_skips      | oui  | non     | non      | non       |
			| sequences        | oui  | non     | non      | non       |
			| sequence_items   | oui  | non     | non      | non       |
			| airplay          | oui  | oui     | non      | non       |
			| log              | non  | oui     | non      | non       |
			| api_users        | non  | non     | non      | non       |
			| api_sessions     | non  | non     | non      | non       |
			| api_browsers     | non  | non     | non      | non       |
			| parameters       | oui  | oui     | oui      | non       |
			| tag_types        | oui  | non     | non      | non       |
			| tags             | oui  | non     | non      | non       |
			| sound_tags       | oui  | non     | non      | non       |

	Scénario: Droits du binaire indexation
		https://github.com/dascritch/machincast/issues/195 : l'indexation retire d'une banque les sonores hors de ses durées.
		https://github.com/dascritch/machincast/issues/341 : elle note ses démarrages et ses fins au log, sans le lire.

		Alors le rôle "machincast_indexer" a exactement ces droits :
			| table            | lire | inserer | modifier | supprimer |
			| sounds           | oui  | oui     | oui      | non       |
			| feeds            | non  | non     | non      | non       |
			| banks            | oui  | non     | non      | non       |
			| bank_directories | oui  | non     | non      | non       |
			| bank_sounds      | oui  | oui     | non      | oui       |
			| events           | non  | non     | non      | non       |
			| event_items      | non  | non     | non      | non       |
			| event_skips      | non  | non     | non      | non       |
			| sequences        | non  | non     | non      | non       |
			| sequence_items   | non  | non     | non      | non       |
			| airplay          | non  | non     | non      | non       |
			| log              | non  | oui     | non      | non       |
			| api_users        | non  | non     | non      | non       |
			| api_sessions     | non  | non     | non      | non       |
			| api_browsers     | non  | non     | non      | non       |
			| parameters       | non  | non     | non      | non       |
			| tag_types        | oui  | non     | non      | non       |
			| tags             | oui  | oui     | non      | non       |
			| sound_tags       | oui  | oui     | non      | oui       |

	Scénario: Droits du serveur intranet
		https://github.com/dascritch/machincast/issues/537 : il ne fait que lire les comptes.
		https://github.com/dascritch/machincast/issues/539 : il ouvre, valide et ferme leurs sessions, sans en supprimer.
		https://github.com/dascritch/machincast/issues/540 : son API lit la programmation, l'airplay et le log, sans rien en écrire.

		Alors le rôle "machincast_webserver" a exactement ces droits :
			| table            | lire | inserer | modifier | supprimer |
			| sounds           | oui  | non     | non      | non       |
			| feeds            | oui  | non     | non      | non       |
			| banks            | oui  | non     | non      | non       |
			| bank_directories | oui  | non     | non      | non       |
			| bank_sounds      | oui  | non     | non      | non       |
			| events           | oui  | non     | non      | non       |
			| event_items      | oui  | non     | non      | non       |
			| event_skips      | oui  | non     | non      | non       |
			| sequences        | oui  | non     | non      | non       |
			| sequence_items   | oui  | non     | non      | non       |
			| airplay          | oui  | non     | non      | non       |
			| log              | oui  | non     | non      | non       |
			| api_users        | oui  | non     | non      | non       |
			| api_sessions     | oui  | oui     | oui      | non       |
			| api_browsers     | oui  | oui     | oui      | non       |
			| parameters       | non  | non     | non      | non       |
			| tag_types        | oui  | non     | non      | non       |
			| tags             | oui  | non     | non      | non       |
			| sound_tags       | oui  | non     | non      | non       |

	Scénario: Droits de Machin cast
		https://github.com/dascritch/machincast/issues/1120 : il raconte l'antenne à ceux qui l'envoient ailleurs, sans pouvoir
		y toucher : ni l'airplay, ni l'état d'un sonore. Il note au log, et tient l'état de ses envois dans parameters.
		Alors le rôle "machincast_cast" a exactement ces droits :
			| table            | lire | inserer | modifier | supprimer |
			| sounds           | oui  | non     | non      | non       |
			| feeds            | non  | non     | non      | non       |
			| banks            | oui  | non     | non      | non       |
			| bank_directories | non  | non     | non      | non       |
			| bank_sounds      | non  | non     | non      | non       |
			| events           | oui  | non     | non      | non       |
			| event_items      | non  | non     | non      | non       |
			| event_skips      | oui  | non     | non      | non       |
			| sequences        | oui  | non     | non      | non       |
			| sequence_items   | non  | non     | non      | non       |
			| airplay          | oui  | non     | non      | non       |
			| log              | non  | oui     | non      | non       |
			| api_users        | non  | non     | non      | non       |
			| api_sessions     | non  | non     | non      | non       |
			| api_browsers     | non  | non     | non      | non       |
			| parameters       | oui  | oui     | oui      | non       |
			| tag_types        | non  | non     | non      | non       |
			| tags             | non  | non     | non      | non       |
			| sound_tags       | non  | non     | non      | non       |

	Plan du scénario: Seule l'interface accepte une connexion à distance, au pupitre
		https://github.com/dascritch/machincast/issues/547 : le serveur intranet, exposé au réseau, ne modifie que les
		colonnes de la validation d'une session, jamais son acceptation.
		Alors le rôle "<rôle>" <verdict> modifier la colonne "<colonne>" des sessions

		Exemples:
			| rôle                 | colonne     | verdict     |
			| machincast_webserver  | accepted_at | ne peut pas |
			| machincast_webserver  | state       | peut        |
			| machincast_webserver  | attempts    | peut        |
			| machincast_interface | accepted_at | peut        |

	Scénario: Droits de l'interface
		Alors le rôle "machincast_interface" a exactement ces droits :
			| table            | lire | inserer | modifier | supprimer |
			| sounds           | oui  | oui     | oui      | oui       |
			| feeds            | oui  | oui     | oui      | oui       |
			| banks            | oui  | oui     | oui      | oui       |
			| bank_directories | oui  | oui     | oui      | oui       |
			| bank_sounds      | oui  | oui     | oui      | oui       |
			| events           | oui  | oui     | oui      | oui       |
			| event_items      | oui  | oui     | oui      | oui       |
			| event_skips      | oui  | oui     | non      | oui       |
			| sequences        | oui  | oui     | oui      | oui       |
			| sequence_items   | oui  | oui     | oui      | oui       |
			| airplay          | oui  | non     | non      | non       |
			| log              | oui  | non     | non      | non       |
			| api_users        | oui  | oui     | oui      | oui       |
			| api_sessions     | oui  | oui     | oui      | non       |
			| api_browsers     | oui  | non     | non      | oui       |
			| parameters       | oui  | oui     | oui      | oui       |
			| tag_types        | oui  | oui     | oui      | oui       |
			| tags             | oui  | oui     | oui      | oui       |
			| sound_tags       | oui  | oui     | non      | oui       |

	Scénario: Une vue se lit par les rôles qui lisent toutes ses tables, et ne s'écrit par aucun
		https://github.com/dascritch/machincast/issues/780
		Alors les vues se lisent par ces rôles seulement, et aucun n'y écrit :
			| vue                 | machincast_player | machincast_cast | machincast_indexer | machincast_interface | machincast_webserver |
			| targets             | oui               | non             | non                | oui                  | oui                  |
			| located_sounds      | oui               | non             | non                | oui                  | oui                  |
			| indexed_directories | non               | non             | oui                | oui                  | oui                  |
			| unfolded_items      | oui               | non             | non                | oui                  | oui                  |
			| named_plays         | oui               | oui             | non                | oui                  | oui                  |

	Plan du scénario: Le binaire lecture ne modifie que le champ « etat » des sonores
		Alors le rôle "machincast_player" <verdict> modifier la colonne "<colonne>" des sonores

		Exemples:
			| colonne | verdict  |
			| state    | peut     |
			| title   | ne peut pas |
			| duration   | ne peut pas |

	Plan du scénario: Le binaire lecture ne modifie de l'airplay que la fin d'un passage
		https://github.com/dascritch/machincast/issues/674 : une ligne par passage, que la lecture finit.

		Alors le rôle "<rôle>" <verdict> modifier la colonne "<colonne>" de l'airplay

		Exemples:
			| rôle                 | colonne          | verdict     |
			| machincast_player    | ended_at         | peut        |
			| machincast_player    | played_duration  | peut        |
			| machincast_player    | without_incident | peut        |
			| machincast_player    | started_at       | ne peut pas |
			| machincast_player    | title            | ne peut pas |
			| machincast_cast      | ended_at         | ne peut pas |
			| machincast_interface | ended_at         | ne peut pas |

	Plan du scénario: Machin cast ne lit du log que ce qu'il envoie d'un incident
		https://github.com/dascritch/machincast/issues/687 : ni le compte de l'API qui a demandé une action, ni d'où.
		Alors le rôle "<rôle>" <verdict> lire la colonne "<colonne>" du log

		Exemples:
			| rôle                 | colonne   | verdict     |
			| machincast_cast      | id        | peut        |
			| machincast_cast      | logged_at | peut        |
			| machincast_cast      | level     | peut        |
			| machincast_cast      | kind      | peut        |
			| machincast_cast      | message   | peut        |
			| machincast_cast      | origin    | ne peut pas |
			| machincast_cast      | api_user  | ne peut pas |
			| machincast_player    | message   | ne peut pas |

	Plan du scénario: Machin cast ne lit d'un feed que de quoi ouvrir son flux
		https://github.com/dascritch/machincast/issues/733 : il enregistre les feeds protégés par un mot de passe, chiffré dans
		leurs propriétés. Leur adresse lui vient de l'état de l'antenne.
		Alors le rôle "<rôle>" <verdict> lire la colonne "<colonne>" des feeds

		Exemples:
			| rôle                 | colonne    | verdict     |
			| machincast_cast      | id         | peut        |
			| machincast_cast      | properties | peut        |
			| machincast_cast      | name       | ne peut pas |
			| machincast_cast      | url        | ne peut pas |
			| machincast_indexer   | properties | ne peut pas |

	Plan du scénario: L'indexation et la lecture, parmi les rôles, retrouvent le démarrage précédent d'un binaire
		https://github.com/dascritch/machincast/issues/341 : la fonction machincast_previous_start ne rend que l'heure, le
		pid et la fin du dernier démarrage noté ; elle lit le log avec les droits du propriétaire de la base.
		https://github.com/dascritch/machincast/issues/342 : la lecture aussi, sans lire le log.
		Alors le rôle "<role>" <verdict> retrouver le démarrage précédent d'un binaire

		Exemples:
			| role                 | verdict     |
			| machincast_indexer   | peut        |
			| machincast_player    | peut        |
			| machincast_cast      | peut        |
			| machincast_interface | ne peut pas |
			| machincast_webserver  | ne peut pas |

	Plan du scénario: Chaque binaire lit les migrations appliquées, sans pouvoir les modifier
		https://github.com/dascritch/machincast/issues/759 : pour vérifier qu'un plugin est installé, sous son seul rôle.
		Alors le rôle « <role> » peut lire les migrations appliquées, sans pouvoir les modifier

		Exemples:
			| role                 |
			| machincast_player    |
			| machincast_cast      |
			| machincast_indexer   |
			| machincast_interface |
			| machincast_webserver |

	Scénario: Le binaire lecture enregistre un passage complet
		Quand le rôle "machincast_player" enregistre le début et la fin d'un passage, puis une entrée de log
		Alors le passage, fini, et l'entrée de log sont en base

	Scénario: Supprimer un sonore depuis l'interface conserve l'airplay
		Étant donné un passage du sonore de référence dans l'airplay
		Quand le rôle "machincast_interface" supprime le sonore de référence
		Alors la ligne d'airplay existe toujours, sans référence au sonore

	Scénario: Le compte qui lance les tests endosse les rôles, sans en hériter les droits
		Alors le compte courant peut endosser chacun des rôles, sans en hériter les droits

	Plan du scénario: Chaque binaire se connecte avec son propre rôle
		Quand je me connecte à la base de test avec le rôle "<role>"
		Alors la connexion agit en tant que "<role>"

		Exemples:
			| role                  |
			| machincast_player    |
			| machincast_cast      |
			| machincast_indexer |
			| machincast_interface  |
			| machincast_webserver   |

	Scénario: L'annulation des migrations ne supprime pas les rôles
		Quand j'annule toutes les migrations
		Alors les rôles existent toujours

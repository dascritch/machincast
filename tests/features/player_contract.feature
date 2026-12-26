# language: fr
Fonctionnalité: Le contrat des échanges avec Machin player
	En tant que contributeur,
	je veux un contrat écrit des messages échangés avec Machin player,
	afin de savoir ce qu'un message peut contenir sans lire le code qui le produit.

	https://github.com/dascritch/machincast/issues/1088. Le contrat est src/machincast/shared/protocol/player.proto. Que
	son code généré lui corresponde se vérifie dans harness/tests/test_player_contract.py, à chaque PR.

	Scénario: Le contrat nomme chaque priorité d'un événement
		Alors le contrat a une valeur pour chaque priorité d'un événement, et aucune autre

	Plan du scénario: Le contrat nomme chaque valeur des demandes de la socket d'état
		Alors le contrat a une valeur pour chaque <valeur>, et aucune autre

		Exemples:
			| valeur                   |
			| élément à interrompre    |
			| place d'un blanc inséré  |

	Scénario: Un message s'écrit et se relit à l'identique
		Étant donné un état publié, avec un sonore à l'antenne, le suivant, et un artiste inconnu
		Quand je l'écris puis le relis
		Alors le message relu est le même
		Et l'artiste inconnu est absent, et non vide

	Plan du scénario: Un message mal formé ne se construit pas
		Quand je construis une demande <défaut>
		Alors elle est refusée

		Exemples:
			| défaut                                   |
			| avec un champ que le contrat ignore      |
			| avec un texte à la place d'un identifiant |

	Scénario: Une demande n'a qu'une commande
		Étant donné une demande d'interruption
		Quand j'y ajoute une insertion
		Alors elle ne demande plus que l'insertion

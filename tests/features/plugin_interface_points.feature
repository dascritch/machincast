# language: fr
Fonctionnalité: Les points d'extension des fiches et des menus de l'interface
	En tant que développeur d'un plugin,
	je veux m'accrocher aux fiches et aux menus de l'interface,
	afin d'y ajouter des champs, des vérifications et des actions
	(https://github.com/dascritch/machincast/issues/591, ticket enfant de https://github.com/dascritch/machincast/issues/348).

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-19 15:30:42 »
		Et les sonores :
			| type | location   | artist | title  | state  | duration |
			| file | jingle.mp3 | Radio  | Jingle | active | 5        |
		Et la banque « Habillage », séquentielle, sans nom public, avec « Jingle »

	Scénario: Un plugin ajoute sa section à la fiche d'une banque, au-dessus de ses boutons, enregistrée avec elle
		Étant donné le plugin « remarque », qui ajoute sa section à la fiche d'une banque
		Et la banque « Habillage » a pour propriétés « {"remarque": "à trier"} »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillage »
		Alors la fiche a la section du plugin « remarque », au-dessus de ses boutons, qui montre « à trier »
		Et la fiche n'est pas modifiée
		Quand je saisis « triée » dans la section du plugin « remarque »
		Alors la fiche est modifiée
		Quand j'enregistre la fiche
		Alors la banque « Habillage » a pour propriétés « {"remarque": "triée"} »

	Scénario: Un plugin avertit en haut de la fiche, sous l'avertissement de la fiche, sans rien refuser
		https://github.com/dascritch/machincast/issues/433 : la section d'un plugin donne son avertissement, warning() ;
		elle le change en émettant warned. La fiche montre le sien, puis celui de chaque section.

		Étant donné le plugin « remarque », qui ajoute sa section à la fiche d'une banque
		Et la banque « Habillage » a pour propriétés « {"remarque": "à trier"} »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillage »
		Alors la fiche avertit en haut « La banque est à trier. »
		Quand je retire le sonore « Jingle » de la fiche
		Alors la fiche avertit en haut « Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. », puis « La banque est à trier. »
		Quand je saisis « triée » dans la section du plugin « remarque »
		Alors la fiche avertit en haut « Banque sans sonore actif : elle ne fournit rien, et l'élément qui l'appelle passe à son élément suivant. »
		Quand j'enregistre la fiche
		Alors la banque « Habillage » a pour propriétés « {"remarque": "triée"} »

	Scénario: Un plugin est prévenu de la lecture et de l'enregistrement d'une fiche, sans être attendu
		Étant donné un plugin abonné à « interface.load_bank » et à « interface.save_bank »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillage »
		Alors le plugin a été prévenu de « interface.load_bank » pour la banque « Habillage »
		Quand je saisis le nom interne « Habillage du soir »
		Et j'enregistre la fiche
		Alors le plugin a été prévenu de « interface.save_bank » pour la banque « Habillage du soir », avec sa ligne

	Scénario: Un plugin vérifie une fiche avant son enregistrement, et la refuse avec sa raison
		Étant donné un plugin qui refuse, à « interface.presave_bank », un nom interne sans majuscule : « Le nom commence par une majuscule. »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillage »
		Et je saisis le nom interne « habillage »
		Et j'enregistre la fiche
		Alors la fiche signale « Le nom commence par une majuscule. »
		Et la banque « Habillage » est toujours en base sous ce nom
		Quand je saisis le nom interne « Habillage bis »
		Et j'enregistre la fiche
		Alors la banque « Habillage bis » est en base

	Scénario: Un plugin vérifie une fiche par son dépôt, dans la transaction de l'enregistrement
		https://github.com/dascritch/machincast/issues/925 : son dépôt lit ce que la fiche vient d'écrire, pas encore validé.

		Étant donné un plugin qui refuse, à « interface.presave_bank », le nom que son dépôt lit en base : « Nom refusé : {nom} »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Habillage »
		Et je saisis le nom interne « Habillage bis »
		Et j'enregistre la fiche
		Alors la fiche signale « Nom refusé : Habillage bis »
		Et la banque « Habillage » est toujours en base sous ce nom

	Scénario: Un plugin ajoute son menu à la barre de menus, avant « Aide »
		Étant donné un plugin qui ajoute le menu « Outils de la radio » à la barre de menus
		Quand la fenêtre de l'interface s'ouvre
		Alors la barre de menus a les menus « Fichier », « Affichage », « Onglets », « Tableau », « Diffusion », « Plugins », « Maintenance », « Outils de la radio », « Aide »

	Scénario: Un plugin ajoute son entrée au clic droit sur une ligne d'une liste
		Étant donné un plugin qui ajoute l'entrée « Exporter » au clic droit sur une ligne
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Exporter » au clic droit sur la ligne « Habillage » de l'onglet « Banques »
		Alors le plugin a exporté la banque « Habillage »
		Et la barre d'état annonce « Exporté : 1 »

	Scénario: Un plugin ajoute son entrée au clic droit sur les sonores choisis d'une banque
		https://github.com/dascritch/machincast/issues/1097 : les sonores choisis si la ligne cliquée en fait partie, d'elle
		seule sinon.

		Étant donné un plugin qui ajoute l'entrée « Exporter » au clic droit sur une ligne
		Et les sonores :
			| type | location    | artist | title   | state  | duration |
			| file | virgule.mp3 | Radio  | Virgule | active | 5        |
		Et la banque « Virgules », séquentielle, sans nom public, avec « Jingle », « Virgule »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la banque « Virgules »
		Et je choisis tous les sonores de la banque
		Et je choisis « Exporter » au clic droit sur le sonore « Virgule » de la banque
		Alors le plugin a exporté les sonores « Jingle », « Virgule »
		Et la barre d'état annonce « Exporté : 2 »
		Quand je ne choisis que le sonore « Jingle » de la banque
		Et je choisis « Exporter » au clic droit sur le sonore « Virgule » de la banque
		Alors le plugin a aussi exporté le sonore « Virgule »

	Scénario: Un plugin ajoute son entrée au clic droit sur les résultats choisis d'une recherche
		https://github.com/dascritch/machincast/issues/1097 : des résultats choisis, ceux du genre de la ligne cliquée.

		Étant donné un plugin qui ajoute l'entrée « Exporter » au clic droit sur une ligne
		Et les sonores :
			| type | location     | artist | title      | state  | duration |
			| file | jingle-2.mp3 | Radio  | Jingle bis | active | 5        |
		Et la banque « Jingles », séquentielle, sans nom public, avec « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et je cherche « jingle » et choisis tous les résultats
		Et je choisis « Exporter » au clic droit sur le résultat « Radio – Jingle bis »
		Alors le plugin a exporté les sonores « Jingle », « Jingle bis »
		Et la barre d'état annonce « Exporté : 2 »

	Scénario: Un plugin ajoute son critère à l'entonnoir des tableaux qui montrent des sonores
		https://github.com/dascritch/machincast/issues/827 : le point « interface.sound_criteria ». Réglé, le critère suffit
		à chercher, même sans texte.

		Étant donné un plugin qui ajoute à l'entonnoir le critère « Étiquette… »
		Et les sonores :
			| type | location    | artist | title   | state  | duration |
			| file | virgule.mp3 | Radio  | Virgule | active | 5        |
		Et le sonore « Virgule » porte une étiquette
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre une recherche
		Alors la recherche demande au moins 2 caractères
		Et l'entonnoir du tableau propose « Étiquette… », « Nombre de diffusions… », « Date de création… », « Seulement les sonores sans titre », « Enregistrer cette vue… », « Renommer ou supprimer une vue… », « Retirer tous les filtres »
		Quand je choisis « Étiquette… » dans l'entonnoir du tableau
		Et je règle le critère sur « Seulement », « sans étiquette »
		Alors la recherche trouve « Radio – Jingle »
		Et l'onglet s'appelle « Recherche : Sans étiquette »
		Quand je tape « virg » dans la recherche
		Alors la recherche ne trouve rien
		Et l'onglet s'appelle « Recherche : virg, Sans étiquette »
		Quand je retire du tableau le filtre « Sans étiquette »
		Alors la recherche trouve « Radio – Virgule »
		Et l'onglet s'appelle « Recherche : virg »

	Scénario: Une réponse qui n'est pas un critère est laissée
		Étant donné un plugin qui répond « rien » à « interface.sound_criteria »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre une recherche
		Alors l'entonnoir du tableau propose « Nombre de diffusions… », « Date de création… », « Seulement les sonores sans titre », « Enregistrer cette vue… », « Renommer ou supprimer une vue… », « Retirer tous les filtres »

	Scénario: Une recherche qui n'a qu'un filtre n'est pas vide
		https://github.com/dascritch/machincast/issues/502 : Ctrl+F ouvre une autre recherche, sauf sur une recherche vide.

		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre une recherche
		Et j'ouvre une recherche
		Alors 1 onglet de recherche est ouvert
		Quand je choisis « Seulement les sonores sans titre » dans l'entonnoir du tableau
		Et j'ouvre une recherche
		Alors 2 onglets de recherche sont ouverts

	Scénario: Un plugin ajoute sa colonne à une liste, à la fin, ses valeurs relues à chaque lecture
		https://github.com/dascritch/machincast/issues/711 : le point « interface.list_columns », demandé à la construction
		d'une liste, avec son genre ; une liste d'un autre genre n'a pas la colonne.

		Étant donné un plugin qui ajoute la colonne « Couleur » à la liste des banques, « rouge » pour « Habillage »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Alors la colonne « Couleur » de la liste montre « rouge »
		Quand le plugin donne « bleu » à « Habillage »
		Et j'appuie sur « F5 »
		Alors la colonne « Couleur » de la liste montre « bleu »
		Quand j'ouvre l'onglet « Séquences »
		Alors la liste n'a pas de colonne « Couleur »

	Scénario: La colonne d'un plugin qui échoue reste vide, sans empêcher la liste de se lire
		Étant donné un plugin dont la colonne « Couleur » de la liste des banques échoue dans la base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Alors la liste montre :
			| ⚠️ | Nom       | Nom public | Mode                                    | Ne pas répéter | Répertoire | Couleur |
			|    | Habillage |            | ordre descendant du tableau des sonores | non            |            |         |
		Et le journal dit « colonne « Couleur » d'un plugin : valeurs illisibles »

	Plan du scénario: Une réponse d'un autre type est laissée au point « <point> », et le journal le dit
		Étant donné le plugin « bavard » qui répond « bonjour » au point « <point> »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Alors la colonne « Nom » de la liste montre « Fil musical »
		Et le journal dit « plugin « bavard » : <message> »

		Exemples:
			| point                  | message                                     |
			| interface.list_columns | des colonnes de liste sont attendues        |
			| interface.events_list  | des notes sur les événements sont attendues |

	Scénario: Ce qu'un plugin dit de la récurrence d'un événement se cherche, et se trie après les jours
		https://github.com/dascritch/machincast/issues/661, https://github.com/dascritch/machincast/issues/1009 : un
		événement qui revient garde la place de ses jours, quoi qu'en dise le plugin.

		Étant donné les événements :
			| name      | public_name | priority | starts_at        | ends_at          | days      |
			| Magazine  |             | show     | 2026-10-14 20:00 | 2026-10-14 21:00 | wednesday |
			| Matinale  |             | show     | 2026-10-12 07:00 | 2026-10-12 09:00 | monday    |
			| Quinzaine |             | show     | 2026-10-13 20:00 | 2026-10-13 21:00 | tuesday   |
			| Reprise   |             | show     | 2026-10-20 22:00 | 2026-10-20 23:00 |           |
			| Unique    |             | show     | 2026-10-21 12:00 | 2026-10-21 12:30 |           |
		Et un plugin qui dit la récurrence « semaine paire » de « Quinzaine », « 1er mardi du mois » de « Reprise »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur le titre de la colonne « Récurrence »
		Alors la colonne « Nom » de la liste montre « Matinale », « Quinzaine », « Magazine », « Reprise », « Unique », « Fil musical »
		Quand je tape « paire » dans le filtre de la liste
		Alors la colonne « Récurrence » de la liste montre « semaine paire »

	Plan du scénario: La colonne d'un plugin se filtre et se trie comme les autres, dans la liste des <éléments>
		https://github.com/dascritch/machincast/issues/1009 : ce que le plugin répond passe dans la recherche de la liste ;
		une cellule vide reste à la fin, dans les deux sens.

		Étant donné 3 <éléments>, de « Élément 001 » à « Élément 003 »
		Et un plugin qui ajoute la colonne « Genre » à la liste des <éléments>, « Rock » pour « Élément 001 », « chanson » pour « Élément 003 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « <onglet> »
		Et je tape « élément » dans le filtre de la liste
		Et je clique sur le titre de la colonne « Genre »
		Alors la colonne « <nom> » de la liste montre « Élément 003 », « Élément 001 », « Élément 002 »
		Quand je clique sur le titre de la colonne « Genre »
		Alors la colonne « <nom> » de la liste montre « Élément 001 », « Élément 003 », « Élément 002 »
		Quand je tape « CHANSON » dans le filtre de la liste
		Alors la colonne « Genre » de la liste montre « chanson »

		Exemples:
			| onglet     | éléments   | nom   |
			| Événements | événements | Nom   |
			| Séquences  | séquences  | Nom   |
			| Banques    | banques    | Nom   |
			| Sonores    | sonores    | Titre |
			| Feeds      | feeds      | Nom   |

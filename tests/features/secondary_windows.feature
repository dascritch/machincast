# language: fr
Fonctionnalité: Les fenêtres secondaires de l'interface
	En tant que technicien radio,
	je veux fermer une fenêtre secondaire par Ctrl+W, et la voir s'ouvrir assez grande pour être lue,
	afin de travailler au clavier et sans redimensionner chaque fenêtre.

	https://github.com/dascritch/machincast/issues/854. Une fenêtre secondaire non modale, ouverte depuis la fenêtre
	principale, a la taille de celle-ci moins 60 points en largeur et 40 en hauteur. Ctrl+W la ferme : la fenêtre
	principale reste ouverte, et garde son propre Ctrl+W, qui ferme l'onglet ouvert.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-12-14 09:00:00 »
		Et les événements :
			| name        | public_name | priority               | starts_at | ends_at | days |
			| Fil de jour |             | background_programming |           |         |      |
		Et la séquence « Un », sans nom public, avec rien

	Plan du scénario: Ctrl+W ferme la fenêtre « <fenêtre> », sans fermer la fenêtre de l'interface
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « <entrée> » dans le menu « Maintenance »
		Alors une fenêtre secondaire est ouverte
		Quand j'appuie sur « Ctrl+W » dans la fenêtre secondaire
		Alors aucune fenêtre secondaire n'est ouverte
		Et la fenêtre de l'interface est ouverte

		Exemples:
			| fenêtre              | entrée                 |
			| Espace disque        | Espace disque…         |
			| Éléments supprimés   | Éléments supprimés…    |
			| Vérifier la grille   | Vérifier la grille…    |
			| Statut des indexations | Statut des indexations… |

	Plan du scénario: La fenêtre « <fenêtre> » s'ouvre à la taille de la fenêtre de l'interface, moins 60 points de large et 40 de haut
		Quand la fenêtre de l'interface s'ouvre
		Et la fenêtre de l'interface mesure 1300 points de large sur 850 de haut
		Et je choisis « <entrée> » dans le menu « Maintenance »
		Alors la fenêtre secondaire mesure 1240 points de large sur 810 de haut

		Exemples:
			| fenêtre              | entrée                 |
			| Espace disque        | Espace disque…         |
			| Éléments supprimés   | Éléments supprimés…    |
			| Vérifier la grille   | Vérifier la grille…    |
			| Statut des indexations | Statut des indexations… |

	Scénario: Ctrl+W dans la fenêtre de l'interface ferme toujours l'onglet ouvert, pas la fenêtre
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la séquence « Un »
		Et j'appuie sur « Ctrl+W »
		Alors la fenêtre de l'interface est ouverte
		Et l'onglet ouvert est « Séquences »

# language: fr
Fonctionnalité: Fenêtres « Éléments supprimés » et « Espace disque », sans base de données
	En tant que mainteneur,
	je veux essayer ces fenêtres sur une doublure de la base,
	afin de vérifier ce qu'elles montrent sans lancer PostgreSQL.

	https://github.com/dascritch/machincast/issues/1159, règles 1, 2 et 7 : doc/fr/regles/architecture.md. Ces fenêtres du
	menu « Maintenance » lisent la base par un port, machincast.interface.maintenance_repository. Le chemin entier, du menu à
	la base, est dans deletion.feature et disk_space.feature.

	Scénario: Chaque élément supprimé dit son genre, son nom, le jour de sa suppression et celui de son effacement
		Étant donné les éléments supprimés :
			| genre    | nom       | supprimé         |
			| event    | Matinale  | 2026-10-19 15:30 |
			| sound    | Neige     | 2026-10-18 09:00 |
			| sequence | Générique | 2026-10-17 09:00 |
			| bank     | Pubs      | 2026-10-16 09:00 |
		Quand la fenêtre « Éléments supprimés » s'ouvre
		Alors elle montre les éléments :
			| Nature    | Nom       | Supprimé le        | Effacé après le |
			| Événement | Matinale  | 19/10/2026 à 15:30 | 18/12/2026      |
			| Sonore    | Neige     | 18/10/2026 à 09:00 | 17/12/2026      |
			| Séquence  | Générique | 17/10/2026 à 09:00 | 16/12/2026      |
			| Banque    | Pubs      | 16/10/2026 à 09:00 | 15/12/2026      |

	Scénario: Un élément restauré quitte la liste à la relecture, et une liste vide le dit
		Étant donné les éléments supprimés :
			| genre | nom   | supprimé         |
			| sound | Neige | 2026-10-18 09:00 |
		Quand la fenêtre « Éléments supprimés » s'ouvre
		Et tous les éléments sont restaurés
		Et la fenêtre se relit
		Alors elle dit « Aucun élément supprimé : la base les garde jusqu'à leur péremption. »

	Scénario: Sans réponse de la base, « Éléments supprimés » garde sa liste, et le journal le dit
		https://github.com/dascritch/machincast/issues/1243
		Étant donné les éléments supprimés :
			| genre | nom   | supprimé         |
			| sound | Neige | 2026-10-18 09:00 |
		Quand la fenêtre « Éléments supprimés » s'ouvre
		Et la base ne répond plus
		Et la fenêtre se relit
		Alors elle montre les éléments :
			| Nature | Nom   | Supprimé le        | Effacé après le |
			| Sonore | Neige | 18/10/2026 à 09:00 | 17/12/2026      |
		Et le journal dit « liste des éléments supprimés illisible : connexion perdue »

	Scénario: Ouverte sans réponse de la base, « Éléments supprimés » ne dit pas qu'il n'y en a aucun, et se remplit à son retour
		https://github.com/dascritch/machincast/issues/1243
		Étant donné les éléments supprimés :
			| genre | nom   | supprimé         |
			| sound | Neige | 2026-10-18 09:00 |
		Et une base qui ne répond pas
		Quand la fenêtre « Éléments supprimés » s'ouvre
		Alors elle ne montre aucun élément, sans dire qu'il n'y en a pas
		Quand la base répond de nouveau
		Et la fenêtre se relit
		Alors elle montre les éléments :
			| Nature | Nom   | Supprimé le        | Effacé après le |
			| Sonore | Neige | 18/10/2026 à 09:00 | 17/12/2026      |

	Scénario: Un double-clic sur un élément demande sa fiche
		Étant donné les éléments supprimés :
			| genre | nom   | supprimé         |
			| sound | Neige | 2026-10-18 09:00 |
			| bank  | Pubs  | 2026-10-16 09:00 |
		Quand la fenêtre « Éléments supprimés » s'ouvre
		Et je double-clique sur l'élément « Pubs »
		Alors la fiche demandée est celle de « Pubs », du genre « bank »

	Scénario: Sans réponse de la base, « Espace disque » montre les points de montage, sans aucun répertoire
		Étant donné une base qui ne répond pas
		Quand la fenêtre « Espace disque » s'ouvre
		Alors elle montre au moins un point de montage, et aucun répertoire

# language: fr
Fonctionnalité: Les formats de fichier que les plugins ajoutent aux exports de tableau
	En tant que responsable de la programmation,
	je veux exporter un tableau dans le format de mon tableur,
	afin de le reprendre sans régler l'import d'un CSV.

	https://github.com/dascritch/machincast/issues/391. À chaque export, Machin interface demande aux plugins leurs
	formats, par le point « interface.table_formats », et les propose après le CSV. Un plugin reçoit un tableau figé :
	les titres, les cellules, et la couleur que l'interface leur donne. Le plugin de ces scénarios écrit une ligne de
	texte par ligne du tableau.

	Contexte:
		Étant donné un tableau « Émissions » d'une fenêtre, avec :
			| Nom      | Événement |
			| Matinale | Direct    |
			| Nuit     | Fil       |
		Et la couleur « #aa3366 » pour l'événement « Direct »

	Scénario: Sans plugin, un tableau ne s'exporte qu'en CSV
		Quand j'exporte ce tableau sous « grille », dans le premier format
		Alors les formats proposés sont « Tableur CSV (*.csv) »
		Et la fenêtre annonce « Tableau exporté dans » et le chemin de « grille.csv »
		Et le fichier « grille.csv » contient :
			"""
			Nom;Événement
			Matinale;Direct
			Nuit;Fil
			"""

	Plan du scénario: Le format d'un plugin se propose après le CSV, dans un onglet comme dans une fenêtre
		Étant donné un plugin qui offre le format « Essai », d'extension « .essai »
		Et <place>
		Quand j'exporte ce tableau sous « grille », dans le format « Essai (*.essai) »
		Alors les formats proposés sont « Tableur CSV (*.csv) », « Essai (*.essai) »
		Et le fichier « grille.essai » contient :
			"""
			Nom | Événement
			Matinale | Direct #aa3366
			Nuit | Fil
			"""

		Exemples:
			| place                                                    |
			| le tableau est dans un onglet de la fenêtre               |
			| le tableau est dans une fenêtre ouverte par-dessus elle   |

	Scénario: Un plugin qui échoue n'écrit rien, et l'export le dit
		Étant donné un plugin qui offre le format « Essai », d'extension « .essai », et échoue sur « trop de lignes »
		Quand j'exporte ce tableau sous « grille », dans le format « Essai (*.essai) »
		Alors la fenêtre annonce « Export impossible : trop de lignes »
		Et le fichier « grille.essai » n'existe pas
		Et le journal dit « plugin « essai » : trop de lignes »

	Scénario: Une réponse qui n'est pas un format est laissée, et le journal le dit
		Étant donné un plugin qui répond « ods » à la place d'un format
		Quand j'exporte ce tableau sous « grille », dans le premier format
		Alors les formats proposés sont « Tableur CSV (*.csv) »
		Et le journal dit « plugin « essai » : un format de tableau est attendu »

	Scénario: Un export ne remplace jamais un fichier que MachinCast n'a pas créé
		Étant donné un plugin qui offre le format « Essai », d'extension « .essai »
		Et un fichier « grille.essai » qui n'est pas de MachinCast
		Quand j'exporte ce tableau sous « grille », dans le format « Essai (*.essai) »
		Alors la fenêtre annonce un export impossible
		Et le fichier « grille.essai » n'a pas changé

	Scénario: L'historique de diffusion donne au plugin de vraies dates, de vraies durées et la couleur des événements
		Étant donné un plugin qui offre le format « Essai », d'extension « .essai »
		Et l'historique, avec « Café à minuit » dans « Direct » le 2026-10-16 à 20:00:00, pendant 214 secondes
		Quand j'exporte l'historique sous « antenne », dans le format « Essai (*.essai) »
		Alors les formats proposés sont « Tableur CSV (*.csv) », « Page HTML (*.html) », « Liste de lecture M3U (*.m3u) », « Essai (*.essai) »
		Et le plugin a reçu le tableau « airplay », de 11 colonnes, dont :
			| colonne   | valeur                    |
			| Début     | 2026-10-16 20:00:00       |
			| Durée     | 0:03:34                   |
			| Titre     | Café à minuit             |
			| Événement | Direct, couleur #aa3366   |

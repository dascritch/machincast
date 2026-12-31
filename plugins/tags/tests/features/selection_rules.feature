# language: fr
Fonctionnalité: Une étiquette pour plusieurs sonores à la fois, sans base
	En tant que programmateur musical,
	je veux poser une étiquette à tous les sonores choisis dans une banque ou une recherche,
	afin d'étiqueter une discothèque sans ouvrir chaque fiche.

	https://github.com/dascritch/machincast/issues/1097 : les entrées du plugin au clic droit, sur des étiquettes en mémoire.
	Les menus où elles se montrent sont dans plugin_interface_points.feature, du cœur.

	Contexte:
		Étant donné les étiquettes en mémoire :
			| type     | nom    |
			| Ambiance | calme  |
			| Ambiance | festif |
			| Genre    | polka  |
		Et les sonores en mémoire :
			| sonore   | étiquettes                             |
			| Valse    | « Ambiance : festif »                  |
			| Marche   | « Ambiance : festif », « Genre : polka » |
			| Berceuse |                                        |

	Scénario: Le clic droit sur autre chose qu'un sonore ne propose rien
		Quand je clique droit sur une banque
		Alors le menu est vide

	Scénario: Ajouter une étiquette qui existe
		Quand je clique droit sur « Valse », « Marche », « Berceuse »
		Et je choisis « Ajouter une étiquette… »
		Alors la fenêtre dit « À 3 sonores »
		Quand je tape « festif » puis Entrée dans la fenêtre
		Alors la fenêtre est fermée
		Et « Ambiance : festif » est sur « Valse », « Marche », « Berceuse »
		Et la barre d'état dit « « Ambiance : festif » ajoutée à 1 sonore ; 2 l'avaient déjà »

	Scénario: Ajouter une étiquette et un type nouveaux
		Quand je clique droit sur « Valse », « Berceuse »
		Et je choisis « Ajouter une étiquette… »
		Et je tape « années 80 » puis le type « Époque » dans la fenêtre
		Alors la fenêtre est fermée
		Et « Époque : années 80 » est sur « Valse », « Berceuse »
		Et la barre d'état dit « « Époque : années 80 » ajoutée à 2 sonores »

	Scénario: Une étiquette que tous portent ne change rien
		Quand je clique droit sur « Valse »
		Et je choisis « Ajouter une étiquette… »
		Alors la fenêtre dit « À 1 sonore »
		Quand je tape « festif » puis Entrée dans la fenêtre
		Alors la barre d'état dit « « Ambiance : festif » : aucun sonore changé, tous l'avaient déjà »

	Scénario: Abandonner l'ajout ne change rien
		Quand je clique droit sur « Valse », « Berceuse »
		Et je choisis « Ajouter une étiquette… »
		Et je clique sur « Ne pas ajouter d'étiquette »
		Alors la fenêtre est fermée
		Et la barre d'état ne dit rien

	Scénario: Retirer une étiquette, parmi celles que portent les sonores choisis
		Quand je clique droit sur « Valse », « Marche », « Berceuse »
		Alors « Retirer une étiquette » propose « Ambiance : festif (2) », « Genre : polka (1) »
		Quand j'y choisis « Ambiance : festif (2) », et confirme
		Alors la question est « Retirer « Ambiance : festif » de 2 sonores ? »
		Et « Ambiance : festif » n'est sur aucun sonore
		Et « Genre : polka » est sur « Marche »
		Et la barre d'état dit « « Ambiance : festif » retirée de 2 sonores »

	Scénario: Ne pas confirmer laisse l'étiquette
		Quand je clique droit sur « Valse », « Marche »
		Et j'y choisis « Ambiance : festif (2) », sans confirmer
		Alors « Ambiance : festif » est sur « Valse », « Marche »
		Et la barre d'état ne dit rien

	Scénario: D'un seul sonore, une étiquette se retire sans question
		Quand je clique droit sur « Marche »
		Et j'y choisis « Genre : polka (1) »
		Alors « Genre : polka » n'est sur aucun sonore
		Et la barre d'état dit « « Genre : polka » retirée de 1 sonore »

	Scénario: Des sonores sans étiquette n'en ont aucune à retirer
		Quand je clique droit sur « Berceuse »
		Alors « Retirer une étiquette » dit « aucune étiquette », grisé

	Scénario: Une base injoignable se dit dans la barre d'état
		Étant donné une base injoignable
		Quand je clique droit sur « Valse »
		Et je choisis « Ajouter une étiquette… »
		Alors aucune fenêtre ne s'ouvre
		Et la barre d'état dit « Étiquettes : connexion refusée »
		Et « Retirer une étiquette » dit « aucune étiquette », grisé

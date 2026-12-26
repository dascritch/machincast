# language: fr
Fonctionnalité: Le calendrier : le planning des semaines à venir, exporté pour l'imprimer
	En tant que coordinateur d'antenne,
	je veux pouvoir exporter le planning des programmes des prochaines semaines depuis l'interface graphique,
	afin de l'imprimer.

	https://github.com/dascritch/machincast/issues/662. La fenêtre du plugin demande la présentation, par semaine ou
	par jour, les noms, publics ou internes, s'il faut inclure les sessions annulées, indiquer les rediffusions et
	montrer les couleurs des émissions, les dates et le format : PDF, HTML ou CSV. Le planning est celui de la grille,
	émissions et spéciaux, avec les plugins « alternation » et « rerun ». Nous sommes le mardi 1er décembre 2026 ; la
	base garde 30 jours. Les autres règles se jouent sans base dans calendar_rules.feature
	(https://github.com/dascritch/machincast/issues/911).

	Contexte:
		Étant donné la base de test
		Et les événements :
			| nom           | nom public     | priorité               | début            | fin              | jours     |
			| Matinale      | La matinale    | show                   | 2026-11-30 07:00 | 2026-11-30 09:00 | monday    |
			| Mercredi soir |                | show                   | 2026-12-02 20:00 | 2026-12-02 21:00 | wednesday |
			| Sonia         | Sonia, la voix | show                   | 2026-11-30 10:00 | 2026-11-30 11:00 |           |
			| Les ahuris    |                | show                   | 2026-12-01 10:00 | 2026-12-01 11:00 |           |
			| Concert       |                | special                | 2026-12-05 21:00 | 2026-12-05 22:00 |           |
			| Nuit          |                | background_programming |                  |                  |           |
		Et l'alternance de « Mercredi soir » : « Sonia », « Les ahuris », « Sonia », « Les ahuris », « Sonia »
		Et la rediffusion « Matinale bis » de « Matinale », J+1, le mardi de 20:00 à 22:00
		Et la session du « 2026-12-07 » de « Matinale » est annulée
		Et les plugins des émissions en alternance et des rediffusions, chargés
		Et la fenêtre du calendrier, ouverte le « 2026-12-01 10:00 »

	Scénario: En CSV, une session par ligne, émissions et spéciaux, sous leurs noms publics, l'alternance et la rediffusion comprises
		Quand je choisis le format « CSV, pour un tableur », du « 30/11/2026 » au « 06/12/2026 »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » est :
			"""
			Jour;Début;Fin;Émission;Priorité;Rediffusion du;Annulée;Couleur
			2026-11-30;07:00;09:00;La matinale;Émission;;;
			2026-12-01;20:00;22:00;La matinale;Émission;2026-11-30;;
			2026-12-02;20:00;21:00;Sonia, la voix;Émission;;;
			2026-12-05;21:00;22:00;Concert;Spécial;;;
			"""
		Et la fenêtre dit « 4 sessions exportées dans »

	Scénario: En HTML, la semaine type : toute la grille, sans dates, chaque émission à ses jours
		https://github.com/dascritch/machincast/issues/817 : la vue « Semaine type » de l'interface
		(https://github.com/dascritch/machincast/issues/757) s'exporte aussi, en HTML et en PDF. Elle n'a pas de dates :
		celles de la fenêtre ne se choisissent pas, et ne montre ni session datée, comme un spécial, ni session annulée.

		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 13/12/2026 »
		Et je choisis « Semaine type »
		Alors les dates ne se choisissent pas
		Quand j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « <section class="semaine"><h2>Semaine type</h2> »
		Et le fichier « planning.html » contient « aria-label="lundi" »
		Et le fichier « planning.html » ne contient pas « Semaine du »
		Et le fichier « planning.html » ne contient pas « aria-label="lundi 30/11" »
		Et le fichier « planning.html » contient « <span class="summary p-name">La matinale</span> »
		Et le fichier « planning.html » contient « Sonia, la voix »
		Et le fichier « planning.html » contient « Les ahuris »
		Et le fichier « planning.html » ne contient pas « Concert »

	Scénario: Les réglages d'un export sont gardés pour le suivant, la période repartant du lundi de la semaine
		Quand je choisis le format « CSV, pour un tableur », du « 07/12/2026 » au « 20/12/2026 »
		Et je choisis « Noms internes »
		Et je choisis « Par jour »
		Et je coche « Inclure les sessions annulées, marquées « (annulée) » »
		Et je décoche « Indiquer les rediffusions : « (rediffusion du 02/12/2026) » »
		Et je décoche « Couleurs des émissions, quand un plugin les donne »
		Et j'exporte le planning dans « planning.csv »
		Et la fenêtre du calendrier se rouvre, le « 2026-12-03 10:00 »
		Alors elle propose « CSV, pour un tableur », « Noms internes », « Par jour », les sessions annulées, sans les rediffusions ni les couleurs
		Et les dates proposées vont du « 30/11/2026 » au « 13/12/2026 »
		Et « Garder ces réglages pour les prochains exports » est cochée

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin du calendrier s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                         |
			| Machin_interface | « interface.plugin_window »    |
			| Machin_player    | aucun point                    |

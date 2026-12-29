# language: fr
Fonctionnalité: Les règles du calendrier, sans base
	En tant que coordinateur d'antenne,
	je veux pouvoir exporter le planning des programmes des prochaines semaines depuis l'interface graphique,
	afin de l'imprimer.

	https://github.com/dascritch/machincast/issues/911 : la fenêtre du plugin et ses exports, sur une grille en mémoire, avec
	les plugins « alternation » et « rerun ». calendar.feature les décrit, et les montre sur la base de test. Nous sommes le
	mardi 1er décembre 2026 ; la base garde 30 jours.

	Contexte:
		Étant donné les événements :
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

	Scénario: La fenêtre propose les quatre semaines à venir, depuis lundi, entre le jour le plus ancien que garde la base et autant de jours après aujourd'hui
		Alors les dates proposées vont du « 30/11/2026 » au « 27/12/2026 »
		Et les dates possibles vont du « 02/11/2026 » au « 31/12/2026 »

	Scénario: Les noms internes, les sessions annulées incluses, sans indiquer les rediffusions
		Quand je choisis le format « CSV, pour un tableur », du « 07/12/2026 » au « 09/12/2026 »
		Et je choisis « Noms internes »
		Et je coche « Inclure les sessions annulées, marquées « (annulée) » »
		Et je décoche « Indiquer les rediffusions : « (rediffusion du 02/12/2026) » »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » est :
			"""
			Jour;Début;Fin;Émission;Priorité;Rediffusion du;Annulée;Couleur
			2026-12-07;07:00;09:00;Matinale;Émission;;oui;
			2026-12-09;20:00;21:00;Les ahuris;Émission;;;
			"""

	Scénario: En HTML, par jour, chaque session a la couleur de son émission et indique sa rediffusion
		Étant donné un plugin qui colore « Matinale » en « #3d3d3d »
		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 01/12/2026 »
		Et je choisis « Par jour »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « <h2>Lundi 30/11/2026</h2> »
		Et le fichier « planning.html » contient « bgcolor="#3d3d3d" style="background-color: #3d3d3d; color: #ffffff">La matinale</td> »
		Et le fichier « planning.html » contient « La matinale (rediffusion du 30/11/2026) »

	Scénario: Sans les couleurs, aucune session n'est colorée
		Étant donné un plugin qui colore « Matinale » en « #3d3d3d »
		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 01/12/2026 »
		Et je décoche « Couleurs des émissions, quand un plugin les donne »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » ne contient pas « bgcolor »

	Scénario: En CSV, une colonne par champ de métadonnées choisi
		https://github.com/dascritch/machincast/issues/649 : un plugin, comme celui des métadonnées, les donne au point
		« grid.event_metadata » ; la fenêtre propose chaque champ, à cocher.

		Étant donné un plugin qui donne les métadonnées « podcast », « sponsor », avec « podcast » à « https://radio.example/matinale » pour « Matinale »
		Quand la fenêtre du calendrier se rouvre, le « 2026-12-01 10:00 »
		Et je choisis le format « CSV, pour un tableur », du « 30/11/2026 » au « 01/12/2026 »
		Et je coche « podcast »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » est :
			"""
			Jour;Début;Fin;Émission;Priorité;Rediffusion du;Annulée;Couleur;podcast
			2026-11-30;07:00;09:00;La matinale;Émission;;;;https://radio.example/matinale
			2026-12-01;20:00;22:00;La matinale;Émission;2026-11-30;;;https://radio.example/matinale
			"""
		Quand la fenêtre du calendrier se rouvre, le « 2026-12-01 10:00 »
		Alors « podcast » est cochée
		Et « sponsor » n'est pas cochée

	Scénario: En HTML, sous le nom, un lien cliquable, une adresse e-mail, une image du poste, ou un texte
		Étant donné un plugin qui donne les métadonnées « podcast », « contact », « logo », « sponsor », avec « podcast » à « https://radio.example/matinale », « contact » à « matinale@radio.example », « logo » à « /srv/images/logo.png », « sponsor » à « Boulangerie & fils » pour « Matinale »
		Quand la fenêtre du calendrier se rouvre, le « 2026-12-01 10:00 »
		Et je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 30/11/2026 »
		Et je choisis « Par jour »
		Et je coche « podcast »
		Et je coche « contact »
		Et je coche « logo »
		Et je coche « sponsor »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « La matinale<br><a href="https://radio.example/matinale">https://radio.example/matinale</a><br><a href="mailto:matinale@radio.example">matinale@radio.example</a><br><img src="file:///srv/images/logo.png" height="32"><br>Boulangerie &amp; fils</td> »

	Scénario: En HTML, par semaine, la grille horaire de l'agenda de l'intranet, une semaine après l'autre, autonome
		https://github.com/dascritch/machincast/issues/715 : la vue de /calendar (machincast.webserver.hour_grid), sa
		feuille de style incluse, sans script ; une semaine par page à l'impression.

		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 13/12/2026 »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « <section class="semaine"><h2>Semaine du 30/11/2026</h2> »
		Et le fichier « planning.html » contient « <section class="semaine"><h2>Semaine du 07/12/2026</h2> »
		Et le fichier « planning.html » contient « <div class="calendrier" id="s1-semaine" data-premiere-heure="7"> »
		Et le fichier « planning.html » contient « <meta name="viewport" content="width=device-width, initial-scale=1"> »
		Et le fichier « planning.html » contient « aria-label="dimanche 13/12" »
		Et le fichier « planning.html » contient « <span class="summary p-name">La matinale</span> »
		Et le fichier « planning.html » contient « .calendrier { max-height: none; overflow: visible; } »
		Et le fichier « planning.html » contient « .semaine { break-after: page; break-inside: avoid; margin: 0; } »
		Et le fichier « planning.html » ne contient pas « <script »
		Et le fichier « planning.html » ne contient pas « class="maintenant" »

	Scénario: Par semaine, chaque émission a sa couleur, une session annulée est hachurée, et les métadonnées sous le nom
		https://github.com/dascritch/machincast/issues/715 : les options de l'export valent pour la grille horaire.

		Étant donné un plugin qui colore « Matinale » en « #3d3d3d »
		Et un plugin qui donne les métadonnées « podcast », avec « podcast » à « https://radio.example/matinale » pour « Matinale »
		Quand la fenêtre du calendrier se rouvre, le « 2026-12-01 10:00 »
		Et je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 13/12/2026 »
		Et je coche « Inclure les sessions annulées, marquées « (annulée) » »
		Et je coche « podcast »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « <rect class="antenne" y="0.0000%" height="100.0000%" width="100%" fill="#3d3d3d"/> »
		Et le fichier « planning.html » contient « <span class="summary p-name">La matinale (annulée)</span> »
		Et le fichier « planning.html » contient « <rect class="hachures" width="100%" height="100%" fill="url(#s2-hachures-1)"/> »
		Et le fichier « planning.html » contient « <div class="details"><a href="https://radio.example/matinale">https://radio.example/matinale</a></div> »

	Scénario: Par semaine, un bloc ne dit que son nom, sauf avec « Heures et priorité dans les blocs »
		https://github.com/dascritch/machincast/issues/717 : l'infobulle les donne toujours.

		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 06/12/2026 »
		Et j'exporte le planning dans « sans.html »
		Alors le fichier « sans.html » ne contient pas « p-category »
		Quand je coche « Heures et priorité dans les blocs, par semaine »
		Et j'exporte le planning dans « avec.html »
		Alors le fichier « avec.html » contient « <span class="category p-category">émission</span> »
		Quand la fenêtre du calendrier se rouvre, le « 2026-12-01 10:00 »
		Alors « Heures et priorité dans les blocs, par semaine » est cochée

	Scénario: Par semaine, sans les couleurs, aucun bloc n'a la couleur d'un plugin
		Étant donné un plugin qui colore « Matinale » en « #3d3d3d »
		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 06/12/2026 »
		Et je décoche « Couleurs des émissions, quand un plugin les donne »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » ne contient pas « #3d3d3d »

	Scénario: En PDF, le planning s'imprime, et le fichier s'inscrit à la liste des fichiers de MachinCast
		Étant donné la liste des fichiers de MachinCast du scénario
		Quand je choisis le format « PDF, pour l'imprimer », du « 30/11/2026 » au « 06/12/2026 »
		Et j'exporte le planning dans « planning »
		Alors le fichier « planning.pdf » est un PDF
		Et « planning.pdf » est dans la liste des fichiers de MachinCast

	Scénario: Avec un plugin de tableur, le CSV peut devenir un classeur, l'émission à sa couleur
		https://github.com/dascritch/machincast/issues/391 : un plugin ajoute son format, et reçoit le même tableau.

		Étant donné un plugin qui colore « Matinale » en « #3d3d3d »
		Et un plugin de tableur, qui offre « Essai (*.essai) »
		Quand je choisis le format « CSV, pour un tableur », du « 30/11/2026 » au « 30/11/2026 »
		Et je clique sur « Exporter… », vers « planning », au format « Essai (*.essai) »
		Alors le sélecteur de fichier a proposé « CSV (*.csv) », « Essai (*.essai) »
		Et le fichier « planning.essai » est :
			"""
			Planning du 30/11/2026 au 30/11/2026
			2026-11-30 07:00 09:00 La matinale (#3d3d3d) Émission   #3d3d3d
			"""

	Scénario: Un planning en PDF n'a pas de format de tableur
		Étant donné un plugin de tableur, qui offre « Essai (*.essai) »
		Quand je choisis le format « PDF, pour l'imprimer », du « 30/11/2026 » au « 30/11/2026 »
		Et je clique sur « Exporter… », vers « planning », au format « PDF (*.pdf) »
		Alors le sélecteur de fichier a proposé « PDF (*.pdf) »
		Et le fichier « planning.pdf » est un PDF

	Scénario: Un fichier qui n'est pas de MachinCast n'est pas remplacé
		Étant donné la liste des fichiers de MachinCast du scénario
		Et le fichier « planning.csv », qui n'est pas de MachinCast
		Quand je choisis le format « CSV, pour un tableur », du « 30/11/2026 » au « 06/12/2026 »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » n'a pas changé
		Et la fenêtre dit « Le planning ne peut être exporté »

	Scénario: Une semaine qui commence le dimanche : la fenêtre propose les semaines depuis dimanche, et la grille horaire les dessine
		https://github.com/dascritch/machincast/issues/762 : le premier jour de la semaine réglé, [grid] first_day.

		Étant donné la semaine commence le dimanche
		Quand la fenêtre du calendrier se rouvre, le « 2026-12-03 10:00 »
		Alors les dates proposées vont du « 29/11/2026 » au « 26/12/2026 »
		Et « Garder ces réglages pour les prochains exports » a pour infobulle « Gardés en base, pour tous les postes de la station : la période repart du dimanche de sa semaine »
		Quand je choisis le format « HTML, pour une page web », du « 29/11/2026 » au « 12/12/2026 »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « <section class="semaine"><h2>Semaine du 29/11/2026</h2> »
		Et le fichier « planning.html » contient « <section class="semaine"><h2>Semaine du 06/12/2026</h2> »
		Et le fichier « planning.html » contient « aria-label="samedi 12/12" »

	Scénario: Un jour qui commence à 4 h : par semaine, la grille horaire part de 04:00, et une émission de 2 h est dans la colonne de la veille
		https://github.com/dascritch/machincast/issues/817 : l'heure où commence un jour du calendrier, [grid] day_start,
		vaut aussi pour l'export, comme pour l'interface et la page /calendar de l'intranet. PDF et HTML sortent du même
		document.

		Étant donné un jour du calendrier commence à 4 h
		Et les événements :
			| nom    | nom public | priorité | début            | fin              | jours |
			| Aurore |            | special  | 2026-12-07 02:00 | 2026-12-07 03:00 |       |
		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 13/12/2026 »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « y="0.0000%" dominant-baseline="hanging" text-anchor="end">04:00</text> »
		Et le fichier « planning.html » contient « <svg class="bloc special" x="0.0000%" y="91.6667%" »

	Scénario: Un jour qui commence à 4 h : par jour, une session de 2 h le lundi est du dimanche
		https://github.com/dascritch/machincast/issues/817

		Étant donné un jour du calendrier commence à 4 h
		Et les événements :
			| nom    | nom public | priorité | début            | fin              | jours |
			| Aurore |            | special  | 2026-12-07 02:00 | 2026-12-07 03:00 |       |
		Quand je choisis le format « HTML, pour une page web », du « 06/12/2026 » au « 06/12/2026 »
		Et je choisis « Par jour »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « <h2>Dimanche 06/12/2026</h2> »
		Et le fichier « planning.html » contient « Aurore »

	Scénario: Un jour qui commence à 4 h : en CSV, la session de 2 h du lundi est du dimanche
		https://github.com/dascritch/machincast/issues/817 : la colonne « Jour » est le jour du calendrier, l'heure de la
		session reste celle de l'horloge.

		Étant donné un jour du calendrier commence à 4 h
		Et les événements :
			| nom    | nom public | priorité | début            | fin              | jours |
			| Aurore |            | special  | 2026-12-07 02:00 | 2026-12-07 03:00 |       |
		Quand je choisis le format « CSV, pour un tableur », du « 30/11/2026 » au « 06/12/2026 »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » est :
			"""
			Jour;Début;Fin;Émission;Priorité;Rediffusion du;Annulée;Couleur
			2026-11-30;07:00;09:00;La matinale;Émission;;;
			2026-12-01;20:00;22:00;La matinale;Émission;2026-11-30;;
			2026-12-02;20:00;21:00;Sonia, la voix;Émission;;;
			2026-12-05;21:00;22:00;Concert;Spécial;;;
			2026-12-06;02:00;03:00;Aurore;Spécial;;;
			"""

	Scénario: En HTML, la semaine type donne à un bloc seul la part de son créneau que lui donne un plugin
		https://github.com/dascritch/machincast/issues/856 : la part de largeur que donnent les plugins va jusqu'à la grille
		de l'export ; le plugin calendrier ne la décide pas.

		Quand la semaine type est exportée avec « Matinale » à la moitié de son créneau, et « Sonia » en entier
		Alors dans le document, « Matinale » occupe 50.0000 % de la largeur de sa colonne, et « Sonia » 100.0000 %

	Scénario: Un jour qui commence à 4 h : la semaine type part aussi de 04:00
		https://github.com/dascritch/machincast/issues/817

		Étant donné un jour du calendrier commence à 4 h
		Et la semaine type du cœur :
			| nom   | nom public | priorité | jour  | début | fin   | rythme         |
			| Aube  |            | show     | lundi | 05:00 | 06:00 | Chaque semaine |
		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 13/12/2026 »
		Et je choisis « Semaine type »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « y="0.0000%" dominant-baseline="hanging" text-anchor="end">04:00</text> »

	Scénario: En PDF, la semaine type s'imprime, comme le planning par semaine
		https://github.com/dascritch/machincast/issues/817

		Quand je choisis le format « PDF, pour l'imprimer », du « 30/11/2026 » au « 06/12/2026 »
		Et je choisis « Semaine type »
		Et j'exporte le planning dans « planning.pdf »
		Alors le fichier « planning.pdf » est un PDF
		Et « planning.pdf » est dans la liste des fichiers de MachinCast

	Scénario: Les dates reviennent quand on quitte la semaine type
		https://github.com/dascritch/machincast/issues/817

		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 13/12/2026 »
		Et je choisis « Semaine type »
		Et je choisis « Par semaine »
		Alors les dates se choisissent

	Scénario: Sans les garder, la fenêtre propose de nouveau les réglages par défaut
		Quand je choisis le format « CSV, pour un tableur », du « 07/12/2026 » au « 20/12/2026 »
		Et je choisis « Noms internes »
		Et je décoche « Garder ces réglages pour les prochains exports »
		Et j'exporte le planning dans « planning.csv »
		Et la fenêtre du calendrier se rouvre, le « 2026-12-03 10:00 »
		Alors elle propose « PDF, pour l'imprimer », « Noms publics », « Par semaine », sans les sessions annulées, avec les rediffusions et les couleurs
		Et les dates proposées vont du « 30/11/2026 » au « 27/12/2026 »
		Et « Garder ces réglages pour les prochains exports » n'est pas cochée

	Scénario: Un CSV n'a pas de présentation à choisir
		Quand je choisis le format « CSV, pour un tableur », du « 30/11/2026 » au « 06/12/2026 »
		Alors la présentation ne se choisit pas

	Scénario: La semaine type ne garde que les émissions et les spéciaux, sous leur nom public, avec leur rythme
		Étant donné la semaine type du cœur :
			| nom      | nom public  | priorité               | jour     | début | fin   | rythme         |
			| Matinale | La matinale | show                   | lundi    | 07:00 | 09:00 | Chaque semaine |
			| Rock     |             | show                   | mardi    | 20:00 | 21:00 | semaine paire  |
			| Nuit     |             | background_programming | mercredi | 00:00 | 23:59 | Chaque semaine |
		Quand je choisis le format « HTML, pour une page web », du « 30/11/2026 » au « 13/12/2026 »
		Et je choisis « Semaine type »
		Et j'exporte le planning dans « planning.html »
		Alors le fichier « planning.html » contient « <span class="summary p-name">La matinale</span> »
		Et le fichier « planning.html » contient « semaine paire »
		Et le fichier « planning.html » ne contient pas « Nuit »
		Et la fenêtre dit « 2 sessions exportées dans »

	Scénario: Sans les demander, les sessions annulées n'y sont pas ; un imprévu n'y est jamais, et à la même heure, l'ordre est celui des noms
		Étant donné les événements :
			| nom    | nom public | priorité | début            | fin              | jours |
			| Zoé    |            | show     | 2026-12-08 07:00 | 2026-12-08 08:00 |       |
			| Agathe |            | show     | 2026-12-08 07:00 | 2026-12-08 08:00 |       |
			| Alerte |            | breaking | 2026-12-08 09:00 | 2026-12-08 10:00 |       |
		Quand je choisis le format « CSV, pour un tableur », du « 07/12/2026 » au « 08/12/2026 »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » est :
			"""
			Jour;Début;Fin;Émission;Priorité;Rediffusion du;Annulée;Couleur
			2026-12-08;07:00;08:00;Agathe;Émission;;;
			2026-12-08;07:00;08:00;Zoé;Émission;;;
			"""

	Scénario: Un spécial supprimé depuis garde ses sessions d'avant sa suppression
		Étant donné « Concert » est supprimé le « 2026-12-05 21:30 »
		Quand je choisis le format « CSV, pour un tableur », du « 05/12/2026 » au « 06/12/2026 »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » contient « Concert »

	Scénario: Sans base, la fenêtre s'ouvre avec les réglages par défaut, et l'export dit pourquoi il échoue
		Étant donné une base injoignable
		Quand la fenêtre du calendrier se rouvre, le « 2026-12-01 10:00 »
		Alors les dates proposées vont du « 30/11/2026 » au « 27/12/2026 »
		Quand j'exporte le planning dans « planning.pdf »
		Alors la fenêtre dit « Le planning ne peut être exporté : connexion refusée »
		Et le fichier « planning.pdf » n'existe pas

	Scénario: Des réglages que la base refuse de garder n'empêchent pas l'export
		Étant donné une base qui ne garde pas les réglages
		Quand je choisis le format « CSV, pour un tableur », du « 30/11/2026 » au « 06/12/2026 »
		Et j'exporte le planning dans « planning.csv »
		Alors le fichier « planning.csv » contient « La matinale »
		Et la fenêtre dit « Les réglages ne sont pas gardés : droit refusé »

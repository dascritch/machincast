# language: fr
Fonctionnalité: Calendrier de l'intranet, en API, en hCalendar et en page, et lien vers la documentation
	En tant que membre de l'équipe connecté à l'intranet,
	je veux voir le calendrier de la semaine, et le lire par l'API, y compris en hCalendar,
	afin de préparer l'antenne à distance, et de retrouver la documentation.

	https://github.com/dascritch/machincast/issues/542, ticket enfant de
	https://github.com/dascritch/machincast/issues/524. Le calendrier vient de la grille, passé comme à venir, même
	les occurrences qu'un événement de priorité plus haute couvre. Les requêtes passent directement à l'application
	ASGI (tests/asgi_client.py), sur la base de test ; le jeton de la session en « Authorization: Bearer ».
	La page montre la semaine en grille horaire, comme le calendrier de l'interface
	(https://github.com/dascritch/machincast/issues/580), en SVG : la politique de sécurité du contenu refuse tout
	attribut style.

	Contexte:
		Étant donné les comptes de l'intranet :
			| nom   | mot de passe    | rôle      | état  |
			| regie | tisane-au-micro | consulter | actif |
		Et une session valide de « regie », de jeton « jeton-de-regie »
		Et l'API de l'intranet sur la base de test, à « 2026-11-20 10:00:00 »
		Et les événements :
			| name        | public_name | priority               | starts_at        | ends_at          | days |
			| Fil de jour |             | background_programming |                  |                  |      |
			| Matinale    |             | show                   | 2026-11-18 07:00 | 2026-11-18 09:00 |      |
			| Chronique   |             | show                   | 2026-11-18 07:45 | 2026-11-18 08:00 |      |
			| Spécial     |             | special                | 2026-11-18 07:30 | 2026-11-18 08:30 |      |

	Scénario: L'API donne le calendrier d'une période passée, même les occurrences couvertes par un autre événement
		Quand je demande à l'API « GET /api/v1/calendar?from=2026-11-18&to=2026-11-19 »
		Alors l'API répond 200, avec le calendrier du « 2026-11-18 » au « 2026-11-19 » : « Fil de jour », « Matinale », « Spécial », « Chronique »
		Et « Matinale » est à l'antenne de « 2026-11-18 07:00 » à « 2026-11-18 07:30 », et de « 2026-11-18 08:30 » à « 2026-11-18 09:00 »
		Et « Spécial » est à l'antenne de « 2026-11-18 07:30 » à « 2026-11-18 08:30 »
		Et « Chronique », de « 2026-11-18 07:45 » à « 2026-11-18 08:00 », est couverte, sans moment à l'antenne

	Scénario: Sans période, l'API donne la semaine en cours
		Quand je demande à l'API « GET /api/v1/calendar »
		Alors l'API répond 200, avec le calendrier du « 2026-11-16 » au « 2026-11-23 » : « Fil de jour », « Matinale », « Spécial », « Chronique »

	Plan du scénario: Une période illisible, à l'envers ou trop longue est refusée
		Quand je demande à l'API « GET /api/v1/calendar?<période> »
		Alors l'API répond 400, avec l'erreur « from et to sont des dates, from avant to, à 62 jours au plus l'une de l'autre. »

		Exemples:
			| période                       |
			| from=2026-11-20&to=2026-11-19 |
			| from=2026-11-20&to=2026-11-20 |
			| from=demain                   |
			| from=2026-01-01&to=2026-06-01 |

	Scénario: L'API donne aussi le calendrier en HTML hCalendar
		Quand je demande à l'API « GET /api/v1/calendar?from=2026-11-18&to=2026-11-19&format=html »
		Alors l'API répond 200, une page hCalendar de 4 occurrences
		Et l'occurrence hCalendar « Chronique » est de « 2026-11-18 07:45 » à « 2026-11-18 08:00 », « émission », couverte

	Scénario: La page du calendrier montre une semaine en grille horaire, avec la précédente et la suivante
		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors l'API répond 200, une page « Calendrier » du gabarit de « Radio Thune », « À l'arrêt », pour « regie »
		Et le bandeau mène à « /calendar » « Calendrier », la page en cours, et permet de se déconnecter
		Et la page est titrée « Semaine du 16/11 au 22/11/2026 »
		Et la page mène à la semaine précédente « /calendar?week=2026-11-09 » et à la suivante « /calendar?week=2026-11-23 »
		Et la grille a pour jours « lundi 16/11 », « mardi 17/11 », « mercredi 18/11 », « jeudi 19/11 », « vendredi 20/11 », « samedi 21/11 », « dimanche 22/11 »
		Et la grille a pour heures « 00:00 » à « 23:00 », et s'ouvre à 07:00
		Et le « vendredi 20/11 » est aujourd'hui, l'heure actuelle à 10:00
		Et la page n'a aucun attribut style
		Et la page charge la feuille de style de la grille horaire

	Scénario: La semaine de la page et de l'API commence au premier jour réglé, le dimanche par exemple
		https://github.com/dascritch/machincast/issues/762

		Étant donné la semaine commence le dimanche
		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors la page est titrée « Semaine du 15/11 au 21/11/2026 »
		Et la page mène à la semaine précédente « /calendar?week=2026-11-08 » et à la suivante « /calendar?week=2026-11-22 »
		Et la grille a pour jours « dimanche 15/11 », « lundi 16/11 », « mardi 17/11 », « mercredi 18/11 », « jeudi 19/11 », « vendredi 20/11 », « samedi 21/11 »
		Quand je demande à l'API « GET /api/v1/calendar »
		Alors l'API répond 200, avec le calendrier du « 2026-11-15 » au « 2026-11-22 » : « Fil de jour », « Matinale », « Spécial », « Chronique »

	# ─── Le début d'un jour (https://github.com/dascritch/machincast/issues/787) ───

	Scénario: Les jours de la page commencent à l'heure réglée, 4 h par exemple ; les émissions gardent leurs heures
		Un réglage d'affichage seulement : une émission du mardi à 2 h se dessine dans la colonne du lundi, et commence
		toujours le mardi à 2 h ; l'API garde des jours de minuit à minuit.

		Étant donné un jour du calendrier commence à 4 h
		Et les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days |
			| Nocturne |             | show     | 2026-11-24 02:00 | 2026-11-24 03:00 |      |
			| Veillée  |             | show     | 2026-11-24 23:00 | 2026-11-25 01:00 |      |
		Quand je demande à l'API « GET /calendar?week=2026-11-23&details=1 »
		Alors la grille a pour heures « 04:00 » à « 03:00 », et s'ouvre à 07:00
		Et les heures du « lundi 23/11 » montrent « Nocturne »
		Et les heures du « mardi 24/11 » montrent « Veillée »
		Et le bloc « Nocturne » du « lundi 23/11 » commence le « 2026-11-24 02:00 », en hCalendar
		Et le bloc « Veillée » du « mardi 24/11 » dit ses heures « 23:00–01:00 » et sa priorité « émission »
		Quand je demande à l'API « GET /api/v1/calendar?from=2026-11-24&to=2026-11-25 »
		Alors l'API répond 200, avec le calendrier du « 2026-11-24 » au « 2026-11-25 » : « Fil de jour », « Nocturne », « Veillée »

	Scénario: À 2 h 30 un lundi, quand un jour commence à 4 h, la page montre encore la semaine du dimanche
		Étant donné un jour du calendrier commence à 4 h
		Quand l'horloge de l'intranet avance de 64 h 30
		Et je demande à l'API « GET /calendar »
		Alors la page est titrée « Semaine du 16/11 au 22/11/2026 »
		Et le « dimanche 22/11 » est aujourd'hui, l'heure actuelle à 02:30

	# ─── La lisibilité de la grille (https://github.com/dascritch/machincast/issues/717) ───

	Scénario: Chaque jour est une colonne à lui, que l'adresse désigne, sans script ni attribut style
		https://github.com/dascritch/machincast/issues/758 : une section par jour, que la feuille de style range côte à côte,
		ou montre seule, d'après l'ancre de l'adresse, sans nouvelle requête.

		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors la grille a pour colonnes « jour-1 », « jour-2 », « jour-3 », « jour-4 », « jour-5 », « jour-6 », « jour-7 »
		Et le nom de chaque jour mène à l'ancre de sa colonne
		Et la page n'a aucun attribut style

	Scénario: Un écran étroit montre d'abord aujourd'hui
		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors la colonne montrée d'abord sur un écran étroit est celle du « vendredi 20/11 »

	Scénario: Sans aujourd'hui dans la semaine, un écran étroit montre d'abord son premier jour
		Quand je demande à l'API « GET /calendar?week=2026-11-09 »
		Alors la colonne montrée d'abord sur un écran étroit est celle du « lundi 09/11 »

	Scénario: Le jour précédent et le suivant mènent à l'ancre de l'autre colonne, ou à la semaine voisine
		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors la colonne du « mercredi 18/11 » mène au jour précédent « #jour-2 » et au suivant « #jour-4 »
		Et la colonne du « lundi 16/11 » mène au jour précédent « /calendar?week=2026-11-09#jour-7 » et au suivant « #jour-2 »
		Et la colonne du « dimanche 22/11 » mène au jour précédent « #jour-6 » et au suivant « /calendar?week=2026-11-23#jour-1 »

	Scénario: Les liens de jour gardent le détail des blocs d'une semaine à l'autre
		Quand je demande à l'API « GET /calendar?week=2026-11-18&details=1 »
		Alors la colonne du « lundi 16/11 » mène au jour précédent « /calendar?week=2026-11-09&details=1#jour-7 » et au suivant « #jour-2 »

	Scénario: La feuille de style n'en montre qu'un jour sous 40 rem, ou celui de l'adresse à toute largeur
		Alors la feuille de style de la grille horaire contient « @media screen and (max-width: 40rem) »
		Et la feuille de style de la grille horaire contient « .calendrier .colonne:not(.ouverture) { display: none; } »
		Et la feuille de style de la grille horaire contient « .calendrier:has(.colonne:is(:target, :has(:target))) .colonne:not(:target, :has(:target)) { display: none; } »

	Scénario: Chaque jour a son ancre, chaque heure de chaque jour la sienne, et sa propre frise des heures
		https://github.com/dascritch/machincast/issues/887 : « #jour-3 » et « #jour-3-heure-07 » montrent ce jour, la grille
		défilant à cette heure.

		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors la colonne du « mercredi 18/11 » a une ancre pour chacune de ses 24 heures, de « 00 » à « 23 »
		Et la colonne du « mercredi 18/11 » a sa propre frise des heures
		Et la colonne du « dimanche 22/11 » a sa propre frise des heures

	Scénario: Sur un écran étroit, la page propose le jour montré d'abord et la semaine empilée
		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors la page propose les vues « Aujourd'hui » et « Toute la semaine »
		Et la vue « Aujourd'hui » mène à l'ancre de la colonne du « vendredi 20/11 »

	Scénario: Sans aujourd'hui dans la semaine, la vue d'un jour s'appelle « Premier jour »
		Quand je demande à l'API « GET /calendar?week=2026-11-09 »
		Alors la page propose les vues « Premier jour » et « Toute la semaine »
		Et la vue « Premier jour » mène à l'ancre de la colonne du « lundi 09/11 »

	Scénario: La feuille de style empile les sept jours sur un écran étroit, avec « #semaine »
		Alors la feuille de style de la grille horaire contient « .calendrier:target { display: block; max-height: none; overflow: visible; } »
		Et la feuille de style de la grille horaire contient « .calendrier:target .corps { grid-column: 2; grid-row: 2; } »

	Scénario: Le milieu du texte de chaque heure est sur la ligne de cette heure ; « 00:00 », en haut, sous la sienne
		Quand je demande à l'API « GET /calendar?week=2026-11-18 »
		Alors l'heure « 07:00 » de la grille est centrée sur sa ligne, à « 29.1667% »
		Et l'heure « 23:00 » de la grille est centrée sur sa ligne, à « 95.8333% »
		Et l'heure « 00:00 » de la grille pend sous sa ligne, à « 0.0000% »

	Scénario: Par défaut, un bloc ne dit que son nom ; ?details=1 y ajoute ses heures et sa priorité
		Étant donné les événements :
			| name    | public_name | priority | starts_at        | ends_at          | days |
			| Journal |             | show     | 2026-11-23 07:00 | 2026-11-23 09:00 |      |
		Quand je demande à l'API « GET /calendar?week=2026-11-23 »
		Alors le bloc « Journal » du « lundi 23/11 » ne dit ni ses heures ni sa priorité
		Et la page mène aux heures et priorités par « /calendar?week=2026-11-23&details=1 », « Montrer les heures et les priorités »
		Quand je demande à l'API « GET /calendar?week=2026-11-23&details=1 »
		Alors le bloc « Journal » du « lundi 23/11 » dit ses heures « 07:00–09:00 » et sa priorité « émission »
		Et la page mène aux heures et priorités par « /calendar?week=2026-11-23 », « Cacher les heures et les priorités »
		Et la page mène à la semaine précédente « /calendar?week=2026-11-16&details=1 » et à la suivante « /calendar?week=2026-11-30&details=1 »

	# ─── L'agenda : une seule couche d'événements à venir (https://github.com/dascritch/machincast/issues/599) ───

	Scénario: L'agenda ne montre que ce qui passera à l'antenne, une seule couche, en morceaux
		Étant donné les événements :
			| name      | public_name | priority | starts_at        | ends_at          | days |
			| Journal   |             | show     | 2026-11-23 07:00 | 2026-11-23 09:00 |      |
			| Flash     |             | special  | 2026-11-23 07:30 | 2026-11-23 08:30 |      |
			| Revue     |             | show     | 2026-11-23 07:45 | 2026-11-23 08:00 |      |
			| Nuit      |             | show     | 2026-11-24 22:00 |                  |      |
		Et l'événement de secours « Attente »
		Quand je demande à l'API « GET /calendar?week=2026-11-23 »
		Alors les heures du « lundi 23/11 » ont pour blocs :
			| nom     | priorité | heures        | colonne | à l'antenne   | estompé |
			| Journal | show     | 07:00 – 07:30 | 1 sur 1 | 07:00 – 07:30 | non     |
			| Flash   | special  | 07:30 – 08:30 | 1 sur 1 | 07:30 – 08:30 | non     |
			| Journal | show     | 08:30 – 09:00 | 1 sur 1 | 08:30 – 09:00 | non     |
		Et les heures du « mardi 24/11 » ne montrent rien
		Et la bande de la journée entière du « lundi 23/11 » ne montre rien

	Scénario: L'agenda ne montre pas ce qui est passé, mais montre l'en cours
		Étant donné les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days |
			| Réveil   |             | show     | 2026-11-20 06:00 | 2026-11-20 08:00 |      |
			| Débat    |             | show     | 2026-11-20 09:30 | 2026-11-20 11:00 |      |
			| Soirée   |             | show     | 2026-11-20 20:00 | 2026-11-20 22:00 |      |
		Quand je demande à l'API « GET /calendar?week=2026-11-20 »
		Alors les heures du « vendredi 20/11 » montrent « Débat », « Soirée »
		Et les heures du « mercredi 18/11 » ne montrent rien

	Scénario: Une session sautée n'est pas dans l'agenda
		Étant donné les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days                                     |
			| Magazine |             | show     | 2026-11-23 18:00 | 2026-11-23 19:00 | monday,tuesday,wednesday,thursday,friday |
		Et la session du 2026-11-24 de l'événement « Magazine » est sautée
		Quand je demande à l'API « GET /calendar?week=2026-11-23 »
		Alors les heures du « lundi 23/11 » montrent « Magazine »
		Et les heures du « mardi 24/11 » ne montrent rien
		Et les heures du « mercredi 25/11 » montrent « Magazine »

	Scénario: L'API garde le calendrier entier, toutes les couches, passées comme à venir
		Quand je demande à l'API « GET /api/v1/calendar?from=2026-11-18&to=2026-11-19 »
		Alors l'API répond 200, avec le calendrier du « 2026-11-18 » au « 2026-11-19 » : « Fil de jour », « Matinale », « Spécial », « Chronique »

	Scénario: Un plugin reprend l'agenda à un autre usage
		Étant donné les événements :
			| name    | public_name | priority | starts_at        | ends_at          | days |
			| Journal |             | show     | 2026-11-23 07:00 | 2026-11-23 09:00 |      |
		Alors l'agenda de la semaine du « 2026-11-23 », pour un plugin, est « Journal » de « 2026-11-23 07:00 » à « 2026-11-23 09:00 »
		Et son HTML est une section « agenda », en grille horaire

	Scénario: La page de la documentation mène au guide de l'antenne et à la spécification de l'intranet, à la version installée
		Quand je demande à l'API « GET /documentation »
		Alors l'API répond 200, une page « Documentation » du gabarit de « Radio Thune », « À l'arrêt », pour « regie »
		Et la page mène au guide de l'antenne et à la spécification de l'intranet, à la version installée

	Plan du scénario: Sans session valide, les pages mènent à la connexion
		Quand je demande à l'API « GET <page> », sans jeton
		Alors l'API répond 303, vers « /login »

		Exemples:
			| page           |
			| /calendar      |
			| /documentation |

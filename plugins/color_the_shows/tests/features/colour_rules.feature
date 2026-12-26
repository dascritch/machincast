# language: fr
Fonctionnalité: Les règles des couleurs des émissions, sans base
	En tant que responsable d'antenne,
	je veux régler les genres et leurs couleurs, et donner son genre à chaque émission,
	afin de lire d'un coup d'œil le calendrier interne, celui de l'intranet et les tableaux d'airplay.

	https://github.com/dascritch/machincast/issues/913 : la palette, la section de la fiche et la fenêtre du plugin, sur des
	genres en mémoire. color_the_shows.feature les montre dans MachinCast, sur la base de test.

	Contexte:
		Étant donné des genres et des couleurs en mémoire
		Et les événements en mémoire :
			| nom        | priorité |
			| Jazz à FIP | show     |
			| Le débat   | show     |

	# ─── La palette ────────────────────────────────────────

	Scénario: La palette répond de mémoire, et relit la base après 30 secondes ou un enregistrement
		Étant donné une palette lue
		Quand le genre « jazz » est donné à « Le débat », sans passer par la palette
		Alors la palette donne encore « #8fd19e » à « Le débat »
		Quand 30 secondes passent
		Alors la palette donne « #5b8def » à « Le débat »
		Quand le genre « talk » est donné à « Le débat », sans passer par la palette
		Et la palette apprend un enregistrement
		Alors la palette donne « #f2c14e » à « Le débat »

	Scénario: Une base injoignable laisse la palette telle qu'elle était
		Étant donné une palette lue
		Quand la base devient injoignable et que 30 secondes passent
		Alors la palette donne encore « #8fd19e » à « Le débat »

	# ─── La section de la fiche ────────────────────────────

	Scénario: La section de la fiche propose aucun genre, puis les genres par nom, chacun avec sa couleur
		Quand la section « Genre » de « Jazz à FIP » s'ouvre
		Alors elle propose « aucun genre », « jazz », « metal », « reggae », « talk »
		Et elle montre « aucun genre »
		Et « jazz » a un carré « #5b8def »

	Scénario: Choisir un genre le donne à l'événement
		Quand la section « Genre » de « Jazz à FIP » s'ouvre
		Et je choisis le genre « jazz »
		Alors la fiche est modifiée
		Quand la section s'enregistre
		Alors « Jazz à FIP » a le genre « jazz »

	Scénario: Choisir « aucun genre » retire le genre de l'événement
		Étant donné le genre « jazz » de « Jazz à FIP »
		Quand la section « Genre » de « Jazz à FIP » s'ouvre
		Alors elle montre « jazz »
		Quand je choisis le genre « aucun genre »
		Et la section s'enregistre
		Alors « Jazz à FIP » n'a pas de genre

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre montre les genres et les couleurs des priorités
		Quand j'ouvre les réglages des couleurs
		Alors le tableau des genres est « jazz #5b8def », « metal #3d3d3d », « reggae #e07b39 », « talk #f2c14e »
		Et la cellule de « metal » est sur « #3d3d3d », en texte blanc
		Et la couleur « Émission » est « #8fd19e »

	Scénario: Les priorités ont les noms et l'ordre des cases du calendrier
		https://github.com/dascritch/machincast/issues/981
		Quand j'ouvre les réglages des couleurs
		Alors les couleurs des événements sans genre sont celles de « Spécial », « Émission », « Fil musical », comme les cases du calendrier

	Scénario: Les boutons du tableau des genres disent s'ils ajoutent ou retirent une ligne
		https://github.com/dascritch/machincast/issues/981
		Quand j'ouvre les réglages des couleurs
		Alors les boutons sous le tableau des genres sont « ➕ Ajouter un genre » et « ➖ Retirer le genre »

	Scénario: Ajouter un genre, changer une couleur de priorité, et enregistrer
		Quand j'ouvre les réglages des couleurs
		Et j'ajoute le genre « rock », « #aa0000 »
		Et j'écris « #ffcc00 » pour « Spécial »
		Et j'enregistre les couleurs
		Alors le message dit « Enregistré. »
		Et les genres sont :
			| nom    | couleur |
			| jazz   | #5b8def |
			| metal  | #3d3d3d |
			| reggae | #e07b39 |
			| rock   | #aa0000 |
			| talk   | #f2c14e |
		Et la couleur de la priorité « special » est « #ffcc00 »

	Scénario: « Enregistrer » est grisé tant qu'une couleur n'a pas changé, et le redevient une fois enregistré
		https://github.com/dascritch/machincast/issues/959
		Quand j'ouvre les réglages des couleurs
		Alors le bouton « Enregistrer » des couleurs est grisé
		Quand j'écris « #ffcc00 » pour « Spécial »
		Alors le bouton « Enregistrer » des couleurs est disponible
		Quand j'enregistre les couleurs
		Alors le bouton « Enregistrer » des couleurs est grisé
		Quand j'ajoute le genre « rock », « #aa0000 »
		Alors le bouton « Enregistrer » des couleurs est disponible

	Scénario: Un clic sur la cellule d'une couleur ouvre le sélecteur de couleur
		Quand j'ouvre les réglages des couleurs
		Et je clique sur la couleur de « talk », et choisis « #123456 » dans le sélecteur
		Alors la cellule de « talk » est sur « #123456 », en texte blanc
		Quand j'enregistre les couleurs
		Alors le genre « talk » est « #123456 »

	Scénario: Entrée, sur la cellule d'une couleur, ouvre aussi le sélecteur
		Quand j'ouvre les réglages des couleurs
		Et j'appuie sur Entrée sur la couleur de « jazz », et choisis « #00aa00 » dans le sélecteur
		Et j'enregistre les couleurs
		Alors le genre « jazz » est « #00aa00 »

	Scénario: Abandonner le sélecteur garde la couleur
		Quand j'ouvre les réglages des couleurs
		Et je clique sur la couleur de « talk », et abandonne le sélecteur
		Alors le tableau des genres est « jazz #5b8def », « metal #3d3d3d », « reggae #e07b39 », « talk #f2c14e »

	Scénario: La couleur d'un genre ne s'écrit pas : seul son nom s'écrit
		Quand j'ouvre les réglages des couleurs
		Alors seule la cellule du nom de « talk » s'écrit

	Scénario: Deux genres peuvent échanger leurs noms
		Quand j'ouvre les réglages des couleurs
		Et je renomme « jazz » en « metal », et « metal » en « jazz »
		Et j'enregistre les couleurs
		Alors le genre « jazz » est « #3d3d3d »
		Et le genre « metal » est « #5b8def »

	Plan du scénario: Un réglage invalide est refusé, et rien n'est enregistré
		Quand j'ouvre les réglages des couleurs
		Et <réglage>
		Et j'enregistre les couleurs
		Alors le message dit « <message> »
		Et les genres sont toujours les quatre de l'installation

		Exemples:
			| réglage                                    | message                                              |
			| j'ajoute le genre « jazz », « #000000 »    | Deux genres s'appellent « jazz ».                    |
			| j'ajoute le genre « Jazz », « #000000 »    | Deux genres s'appellent « Jazz ».                    |
			| j'ajoute le genre « », « #000000 »         | Un genre n'a pas de nom.                             |
			| j'écris « #abcde » pour « Fil musical »    | « #abcde » n'est pas une couleur #rrggbb, pour « Fil musical ». |

	Scénario: Retirer un genre le retire des événements qui l'avaient
		Étant donné le genre « jazz » de « Jazz à FIP »
		Et le genre « talk » de « Le débat »
		Quand j'ouvre les réglages des couleurs
		Et je choisis la ligne « jazz »
		Et j'appuie sur « ➖ Retirer le genre »
		Et j'enregistre les couleurs
		Alors « Jazz à FIP » n'a pas de genre
		Et « Le débat » a le genre « talk »

	Scénario: Sans base, la fenêtre le dit
		Quand j'ouvre les réglages des couleurs, sans base
		Alors le message dit, entre autres, « Les couleurs ne peuvent être lues ni enregistrées »

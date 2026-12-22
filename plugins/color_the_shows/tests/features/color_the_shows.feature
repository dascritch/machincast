# language: fr
Fonctionnalité: Les couleurs des émissions, par genre, dans les calendriers et les tableaux d'airplay
	En tant que responsable d'antenne,
	je veux colorer les émissions selon leur genre, talk, jazz, metal, reggae…,
	afin de lire d'un coup d'œil le calendrier interne, celui de l'intranet et les tableaux d'airplay.

	https://github.com/dascritch/machincast/issues/628, par le point du cœur « grid.event_colour »
	(https://github.com/dascritch/machincast/issues/635). Un événement a un genre au plus, rangé dans sa colonne
	properties, sous la clé « color_the_shows » ; sans genre, il prend la couleur de sa priorité. Les genres et les
	couleurs se règlent dans la fenêtre du plugin, menu « Plugins » de Machin interface.

	Contexte:
		Étant donné les tables du plugin des couleurs des émissions
		Et les événements :
			| nom         | priorité               |
			| Jazz à FIP  | show                   |
			| Le débat    | show                   |
			| Nuit blanche | special                |
			| Musiques    | background_programming |
			| Imprévu     | breaking               |
			| Panne       | fallback               |

	# ─── Les valeurs par défaut ────────────────────────────

	Scénario: À l'installation, quatre genres, et gris, vert et rouge pour les fils musicaux, les émissions et les spéciaux
		Alors les genres sont :
			| nom    | couleur |
			| jazz   | #5b8def |
			| metal  | #3d3d3d |
			| reggae | #e07b39 |
			| talk   | #f2c14e |
		Et les couleurs des priorités sont :
			| priorité               | couleur |
			| background_programming | #b4b4b4 |
			| show                   | #8fd19e |
			| special                | #f08c8c |

	# ─── La palette ────────────────────────────────────────

	Scénario: Un événement prend la couleur de son genre, sinon celle de sa priorité
		Étant donné le genre « jazz » de « Jazz à FIP »
		Et le plugin des couleurs des émissions, chargé dans « Machin_interface »
		Alors la couleur de « Jazz à FIP » est « #5b8def »
		Et la couleur de « Le débat » est « #8fd19e »
		Et la couleur de « Nuit blanche » est « #f08c8c »
		Et la couleur de « Musiques » est « #b4b4b4 »
		Et « Imprévu » et « Panne » gardent la couleur du cœur
		Et le bloc de « Jazz à FIP » du calendrier est « #5b8def », son nom en noir à l'antenne

	Scénario: La grille horaire de l'intranet a la couleur du genre, au rôle de Machin webserver
		https://github.com/dascritch/machincast/issues/715 : la vue que reprennent le planning exporté et la grille poussée.

		L'imprévu, aux mêmes heures, couvre les autres : ils sont estompés, leur nom sur leur fond clair.

		Étant donné le genre « metal » de « Nuit blanche »
		Et le genre « jazz » de « Jazz à FIP »
		Et le plugin des couleurs des émissions, chargé dans « Machin_webserver »
		Alors la grille horaire de l'intranet du 23/11/2026 dessine « Nuit blanche » estompé de « #3d3d3d », son nom en sombre
		Et la grille horaire de l'intranet du 23/11/2026 dessine « Jazz à FIP » estompé de « #5b8def », son nom en sombre
		Et la grille horaire de l'intranet du 23/11/2026 dessine « Le débat » estompé de « #8fd19e », son nom en sombre

	Scénario: Machin player lit les couleurs, pour la grille que publie le plugin « push »
		Étant donné le genre « jazz » de « Jazz à FIP »
		Et le plugin des couleurs des émissions, chargé dans « Machin_player »
		Alors la couleur de « Jazz à FIP » est « #5b8def »
		Et la couleur de « Le débat » est « #8fd19e »

	Scénario: Dans un tableau d'airplay, seul un événement qui a un genre a un trait
		Étant donné le genre « reggae » de « Jazz à FIP »
		Et le plugin des couleurs des émissions, chargé dans « Machin_interface »
		Alors sans sa priorité, la couleur de « Jazz à FIP » est « #e07b39 »
		Et sans sa priorité, « Le débat » n'a pas de couleur

	Scénario: La palette répond de mémoire, et relit la base après 30 secondes ou un enregistrement
		Étant donné une palette lue
		Quand le genre « jazz » est donné à « Le débat », directement en base
		Alors la palette donne encore « #8fd19e » à « Le débat »
		Quand 30 secondes passent
		Alors la palette donne « #5b8def » à « Le débat »
		Quand le genre « talk » est donné à « Le débat », directement en base
		Et la palette apprend un enregistrement
		Alors la palette donne « #f2c14e » à « Le débat »

	Scénario: Une base injoignable laisse la palette telle qu'elle était
		Étant donné une palette lue
		Quand la base devient injoignable et que 30 secondes passent
		Alors la palette donne encore « #8fd19e » à « Le débat »

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin des couleurs des émissions s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                                         |
			| Machin_interface | « grid.event_colour », « interface.event_card », « interface.list_columns », « interface.plugin_window » |
			| Machin_webserver  | « grid.event_colour »                                                          |
			| Machin_player    | « grid.event_colour »                                                          |

	# ─── La section de la fiche ────────────────────────────

	Scénario: La section de la fiche propose aucun genre, puis les genres par nom, chacun avec sa couleur
		Quand la section « Genre » de « Jazz à FIP » s'ouvre
		Alors elle propose « aucun genre », « jazz », « metal », « reggae », « talk »
		Et elle montre « aucun genre »
		Et « jazz » a un carré « #5b8def »

	Scénario: Choisir un genre le range dans les propriétés de l'événement, sans toucher aux autres clés
		Étant donné les propriétés de « Jazz à FIP » : {"alternation": {"mode": "monthly"}}
		Quand la section « Genre » de « Jazz à FIP » s'ouvre
		Et je choisis le genre « jazz »
		Alors la fiche est modifiée
		Quand la section s'enregistre
		Alors les propriétés de « Jazz à FIP » ont « alternation », et le genre « jazz »

	Scénario: Choisir « aucun genre » retire la clé du plugin
		Étant donné le genre « jazz » de « Jazz à FIP »
		Quand la section « Genre » de « Jazz à FIP » s'ouvre
		Alors elle montre « jazz »
		Quand je choisis le genre « aucun genre »
		Et la section s'enregistre
		Alors les propriétés de « Jazz à FIP » sont {}

	Scénario: Le genre enregistré par la fiche fait relire la palette
		Étant donné le plugin des couleurs des émissions, chargé dans « Machin_interface »
		Et la couleur de « Le débat » est « #8fd19e »
		Quand la section « Genre » de « Le débat » du plugin chargé s'ouvre
		Et je choisis le genre « jazz »
		Et la section s'enregistre
		Alors la couleur de « Le débat » est « #5b8def »

	Scénario: Dans la fiche de l'événement, le genre est la ligne sous « Secours d'un stream tombé », sans décaler la liste
		Étant donné le plugin des couleurs des émissions, chargé dans « Machin_interface »
		Quand j'ouvre la fiche de l'événement « Jazz à FIP »
		Alors la ligne sous « Secours d'un stream tombé » est « Genre », qui montre « aucun genre »
		Et la section du plugin est cachée : la liste de lecture n'est pas décalée
		Quand je choisis le genre « jazz » dans la fiche
		Alors la fiche de l'événement est modifiée
		Quand j'enregistre la fiche de l'événement
		Alors la couleur de « Jazz à FIP » est « #5b8def »

	# ─── L'onglet Événements ───────────────────────────────

	Scénario: L'onglet Événements a une colonne « Genre », le nom du genre de chaque événement, vide sans genre
		https://github.com/dascritch/machincast/issues/711 : par le point du cœur « interface.list_columns », pour la
		seule liste des événements ; elle se relit avec la liste.

		Étant donné le plugin des couleurs des émissions, chargé dans « Machin_interface »
		Et le genre « jazz » de « Jazz à FIP »
		Quand la liste des événements s'ouvre
		Alors la liste des événements montre, dans sa dernière colonne « Genre » :
			| événement   | genre |
			| Jazz à FIP  | jazz  |
			| Le débat    |       |
		Quand le genre « talk » est donné à « Le débat », directement en base
		Et la liste des événements se relit
		Alors la liste des événements montre, dans sa dernière colonne « Genre » :
			| événement   | genre |
			| Jazz à FIP  | jazz  |
			| Le débat    | talk  |
		Et les autres listes n'ont pas de colonne « Genre »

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
		Alors les propriétés de « Jazz à FIP » sont {}
		Et « Le débat » a toujours le genre « talk »

	Scénario: L'enregistrement des réglages fait relire la palette
		Étant donné le plugin des couleurs des émissions, chargé dans « Machin_interface »
		Et la couleur de « Le débat » est « #8fd19e »
		Quand j'ouvre les réglages des couleurs du plugin chargé
		Et j'écris « #00aa00 » pour « Émission »
		Et j'enregistre les couleurs
		Alors la couleur de « Le débat » est « #00aa00 »

	Scénario: Sans base, la fenêtre le dit
		Quand j'ouvre les réglages des couleurs, sans base
		Alors le message dit, entre autres, « Les couleurs ne peuvent être lues ni enregistrées »

# language: fr
Fonctionnalité: Les couleurs des émissions, par genre, dans les calendriers et les tableaux d'airplay
	En tant que responsable d'antenne,
	je veux colorer les émissions selon leur genre, talk, jazz, metal, reggae…,
	afin de lire d'un coup d'œil le calendrier interne, celui de l'intranet et les tableaux d'airplay.

	https://github.com/dascritch/machincast/issues/628, par le point du cœur « grid.event_colour »
	(https://github.com/dascritch/machincast/issues/635). Un événement a un genre au plus, rangé dans sa colonne
	properties, sous la clé « color_the_shows » ; sans genre, il prend la couleur de sa priorité. Les genres et les
	couleurs se règlent dans la fenêtre du plugin, menu « Plugins » de Machin interface. Les règles de la palette, de la
	section et de la fenêtre sont dans colour_rules.feature, et celles de la base dans tests/contrat.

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

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin des couleurs des émissions s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                                         |
			| Machin_interface | « grid.event_colour », « interface.event_card », « interface.list_columns », « interface.plugin_window » |
			| Machin_webserver  | « grid.event_colour »                                                          |
			| Machin_player    | « grid.event_colour »                                                          |

	# ─── La section de la fiche ────────────────────────────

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

	Scénario: L'enregistrement des réglages fait relire la palette
		Étant donné le plugin des couleurs des émissions, chargé dans « Machin_interface »
		Et la couleur de « Le débat » est « #8fd19e »
		Quand j'ouvre les réglages des couleurs du plugin chargé
		Et j'écris « #00aa00 » pour « Émission »
		Et j'enregistre les couleurs
		Alors la couleur de « Le débat » est « #00aa00 »

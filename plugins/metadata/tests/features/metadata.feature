# language: fr
Fonctionnalité: Les métadonnées des émissions et de la radio
	En tant que responsable d'antenne,
	je veux pousser les logos de la radio et des émissions, et les liens de leurs podcasts,
	afin de proposer une expérience plus complète de nos émissions à nos auditeurs.

	https://github.com/dascritch/machincast/issues/649. Chaque champ a un nom interne, un type (lien, texte, image,
	adresse e-mail), la valeur de la radio, et s'il la prend quand une émission n'a pas la sienne : des paramètres de la
	table parameters du cœur. Les valeurs d'une émission ou d'un spécial sont dans sa colonne properties, sous la clé
	« metadata ». Le plugin les donne au point du cœur « grid.event_metadata », que lisent le push et les calendriers.

	Contexte:
		Étant donné les événements :
			| nom      | priorité               |
			| Matinale | show                   |
			| Le débat | show                   |
			| Musiques | background_programming |

	Plan du scénario: Le plugin s'abonne aux points du binaire qui le charge
		Quand le plugin des métadonnées s'enregistre dans « <binaire> »
		Alors il s'abonne seulement à <points>

		Exemples:
			| binaire          | points                                                                            |
			| Machin_interface | « grid.event_metadata », « interface.event_card », « interface.plugin_window » |
			| Machin_player    | « grid.event_metadata »                                                           |
			| Machin_webserver |                                                                                   |

	# ─── Ce que le plugin répond ───────────────────────────

	Scénario: Une émission a ses valeurs, sinon celle de la radio pour un champ qui la prend ; un fil musical n'en a pas
		Étant donné les champs :
			| nom      | type  | radio si manquante | valeur de la radio              |
			| podcast  | url   | oui                | https://radio.example/podcasts  |
			| facebook | url   | non                | https://facebook.example/radio  |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale", "facebook": "https://facebook.example/matinale"}
		Et les métadonnées de « Musiques » : {"podcast": "https://radio.example/musiques"}
		Et le plugin des métadonnées, chargé dans « Machin_interface »
		Alors les métadonnées de « Matinale » sont {"podcast": "https://radio.example/matinale", "facebook": "https://facebook.example/matinale"}
		Et les métadonnées de « Le débat » sont {"podcast": "https://radio.example/podcasts"}
		Et les métadonnées de « Musiques » sont {}
		Et les champs de métadonnées sont {"podcast": "https://radio.example/podcasts", "facebook": "https://facebook.example/radio"}

	# ─── L'encadré de la fiche ─────────────────────────────

	Scénario: L'encadré de la fiche range les valeurs dans les propriétés, sans toucher aux autres clés
		Étant donné les champs :
			| nom     | type  | radio si manquante | valeur de la radio             |
			| podcast | url   | oui                | https://radio.example/podcasts |
			| sponsor | text  | non                |                                |
		Et les propriétés de « Matinale » : {"color_the_shows": {"genre": 2}}
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Alors il a les lignes « podcast », « sponsor »
		Et « podcast » montre, grisée, « Valeur de la radio : https://radio.example/podcasts »
		Quand je saisis « https://radio.example/matinale » dans « podcast »
		Et je saisis « Boulangerie du coin » dans « sponsor »
		Alors la fiche est modifiée
		Quand l'encadré s'enregistre
		Alors les propriétés de « Matinale » sont {"color_the_shows": {"genre": 2}, "metadata": {"podcast": "https://radio.example/matinale", "sponsor": "Boulangerie du coin"}}

	Scénario: Un lien ou une adresse e-mail invalide est refusé
		Étant donné les champs :
			| nom     | type  | radio si manquante | valeur de la radio |
			| podcast | url   | non                |                    |
			| contact | email | non                |                    |
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je saisis « radio.example/matinale » dans « podcast »
		Alors l'encadré refuse l'enregistrement : « « radio.example/matinale » n'est pas un lien : il commence par http:// ou https://. »
		Quand je saisis « https://radio.example/matinale » dans « podcast »
		Et je saisis « matinale(at)radio » dans « contact »
		Alors l'encadré refuse l'enregistrement : « « matinale(at)radio » n'est pas une adresse e-mail. »

	Scénario: Vider les valeurs retire la clé du plugin
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio |
			| podcast | url  | non                |                    |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale"}
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je saisis « » dans « podcast »
		Et l'encadré s'enregistre
		Alors les propriétés de « Matinale » sont {}

	Scénario: Une image choisie est copiée dans le répertoire des documents, l'original intact, et inscrite comme créée
		Étant donné les champs :
			| nom  | type  | radio si manquante | valeur de la radio |
			| logo | image | non                |                    |
		Et le répertoire des documents réglé
		Et la liste des fichiers créés par MachinCast
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je choisis l'image « logo-matinale.png » pour « logo »
		Et l'encadré s'enregistre
		Alors « Matinale » a pour « logo » la copie « logo-<Matinale>.png » du répertoire des documents
		Et la copie est identique à l'image choisie, qui n'a pas changé
		Et la copie est dans la liste des fichiers créés par MachinCast

	Scénario: Sans répertoire des documents, une image est refusée
		Étant donné les champs :
			| nom  | type  | radio si manquante | valeur de la radio |
			| logo | image | non                |                    |
		Quand l'encadré « Métadonnées » de « Matinale » s'ouvre
		Et je choisis l'image « logo-matinale.png » pour « logo »
		Alors l'encadré refuse l'enregistrement : « Choisissez le répertoire des documents dans la fenêtre du plugin des métadonnées, avant une image. »

	Scénario: Dans la fiche, l'encadré est la ligne sous « Secours d'un stream tombé », pour une émission seulement
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio |
			| podcast | url  | non                |                    |
		Et le plugin des métadonnées, chargé dans « Machin_interface »
		Quand j'ouvre la fiche de l'événement « Matinale »
		Alors la ligne sous « Secours d'un stream tombé » est l'encadré « Métadonnées », montré
		Et la section du plugin est cachée : la liste de lecture n'est pas décalée
		Quand je choisis la priorité « Fil musical » dans la fiche
		Alors l'encadré « Métadonnées » est caché

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre règle les champs, la valeur de la radio et le répertoire des documents
		Quand j'ouvre la fenêtre des métadonnées
		Et j'ajoute le champ « podcast », de type « Lien », qui prend la valeur de la radio « https://radio.example/podcasts »
		Et j'ajoute le champ « sponsor », de type « Texte », sans valeur de la radio
		Et je choisis le répertoire des documents
		Et j'enregistre la fenêtre des métadonnées
		Alors la fenêtre dit « Enregistré. »
		Et les champs en base sont :
			| nom     | type | radio si manquante | valeur de la radio             |
			| podcast | url  | oui                | https://radio.example/podcasts |
			| sponsor | text | non                |                                |
		Et le répertoire des documents est en base

	Scénario: « Enregistrer » est grisé tant qu'un champ n'a pas changé, et le redevient une fois enregistré
		https://github.com/dascritch/machincast/issues/959
		Quand j'ouvre la fenêtre des métadonnées
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est grisé
		Quand j'ajoute le champ « sponsor », de type « Texte », sans valeur de la radio
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est disponible
		Quand j'enregistre la fenêtre des métadonnées
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est grisé
		Quand je retire le champ « sponsor »
		Alors le bouton « Enregistrer » de la fenêtre des métadonnées est disponible

	Plan du scénario: La fenêtre refuse un nom interne invalide ou en double, et une valeur de la radio invalide
		Quand j'ouvre la fenêtre des métadonnées
		Et j'ajoute le champ « <premier> », de type « <type> », qui prend la valeur de la radio « <valeur> »
		Et j'ajoute le champ « <second> », de type « Texte », sans valeur de la radio
		Et j'enregistre la fenêtre des métadonnées
		Alors la fenêtre dit « <message> »
		Et aucun champ n'est en base

		Exemples:
			| premier | second  | type  | valeur                | message                                                                                                                 |
			| Podcast | sponsor | Lien  | https://radio.example | Champ « Podcast » : un nom interne n'a que des lettres minuscules sans accent, des chiffres et _, et commence par une lettre. |
			| podcast | podcast | Lien  | https://radio.example | Deux champs s'appellent « podcast ».                                                                                    |
			| contact | sponsor | Adresse e-mail | contact | « contact » n'est pas une adresse e-mail.                                                                     |

	Scénario: Retirer un champ le retire des émissions qui avaient une valeur pour lui
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio |
			| podcast | url  | non                |                    |
			| sponsor | text | non                |                    |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale", "sponsor": "Boulangerie"}
		Et les métadonnées de « Le débat » : {"podcast": "https://radio.example/debat"}
		Quand j'ouvre la fenêtre des métadonnées
		Et je retire le champ « podcast »
		Et j'enregistre la fenêtre des métadonnées
		Alors les propriétés de « Matinale » sont {"metadata": {"sponsor": "Boulangerie"}}
		Et les propriétés de « Le débat » sont {}

	Scénario: Une image de la radio est copiée dans le répertoire des documents
		Étant donné le répertoire des documents réglé
		Quand j'ouvre la fenêtre des métadonnées
		Et j'ajoute le champ « logo », de type « Image », sans valeur de la radio
		Et je choisis l'image « logo-radio-source.png » pour la radio
		Et j'enregistre la fenêtre des métadonnées
		Alors le champ « logo » a pour valeur de la radio la copie « logo-radio.png » du répertoire des documents

	Scénario: L'enregistrement des réglages fait relire le catalogue
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio             |
			| podcast | url  | oui                | https://radio.example/podcasts |
		Et le plugin des métadonnées, chargé dans « Machin_interface »
		Alors les métadonnées de « Le débat » sont {"podcast": "https://radio.example/podcasts"}
		Quand j'ouvre la fenêtre des métadonnées du plugin chargé
		Et je retire le champ « podcast »
		Et j'enregistre la fenêtre des métadonnées
		Alors les métadonnées de « Le débat » sont {}

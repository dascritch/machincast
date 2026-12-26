# language: fr
Fonctionnalité: Les métadonnées des émissions et de la radio
	En tant que responsable d'antenne,
	je veux pousser les logos de la radio et des émissions, et les liens de leurs podcasts,
	afin de proposer une expérience plus complète de nos émissions à nos auditeurs.

	https://github.com/dascritch/machincast/issues/649. Chaque champ a un nom interne, un type (lien, texte, image,
	adresse e-mail), la valeur de la radio, et s'il la prend quand une émission n'a pas la sienne : des paramètres de la
	table parameters du cœur. Les valeurs d'une émission ou d'un spécial sont dans sa colonne properties, sous la clé
	« metadata ». Le plugin les donne au point du cœur « grid.event_metadata », que lisent le push et les calendriers. Les
	règles du catalogue, de l'encadré et de la fenêtre sont dans metadata_rules.feature, et celles de la base dans
	tests/contrat.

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

	# ─── Ce que le plugin répond ───────────────────────────

	Plan du scénario: Le plugin donne les métadonnées des émissions, au rôle du binaire qui le charge
		Étant donné les champs :
			| nom      | type  | radio si manquante | valeur de la radio              |
			| podcast  | url   | oui                | https://radio.example/podcasts  |
		Et les métadonnées de « Matinale » : {"podcast": "https://radio.example/matinale"}
		Et les métadonnées de « Musiques » : {"podcast": "https://radio.example/musiques"}
		Et le plugin des métadonnées, chargé dans « <binaire> »
		Alors les métadonnées de « Matinale » sont {"podcast": "https://radio.example/matinale"}
		Et les métadonnées de « Le débat » sont {"podcast": "https://radio.example/podcasts"}
		Et les métadonnées de « Musiques » sont {}
		Et les champs de métadonnées sont {"podcast": "https://radio.example/podcasts"}

		Exemples:
			| binaire          |
			| Machin_interface |
			| Machin_player    |

	# ─── L'encadré de la fiche ─────────────────────────────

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

	Scénario: Les valeurs s'enregistrent avec la fiche, et font relire le catalogue
		Étant donné les champs :
			| nom     | type | radio si manquante | valeur de la radio             |
			| podcast | url  | oui                | https://radio.example/podcasts |
		Et le plugin des métadonnées, chargé dans « Machin_interface »
		Et les métadonnées de « Matinale » sont {"podcast": "https://radio.example/podcasts"}
		Quand j'ouvre la fiche de l'événement « Matinale »
		Et je saisis « https://radio.example/matinale » dans « podcast »
		Et j'enregistre la fiche de l'événement
		Alors les métadonnées de « Matinale » sont {"podcast": "https://radio.example/matinale"}

	# ─── La fenêtre du plugin ──────────────────────────────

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

# language: fr
Fonctionnalité: Fiches vierges
	En tant qu'administrateur de la station,
	je veux régler, dans les préférences de l'interface, les valeurs par défaut des fiches vierges,
	afin que chaque nouvel élément parte des réglages de la station.

	https://github.com/dascritch/machincast/issues/667. L'onglet « Réglages par défaut » des préférences de l'interface
	règle la section [blank_cards] de machincast.toml (configuration.feature la lit). Une nouvelle fiche
	d'événement, de séquence, de banque ou de stream en prend les valeurs ; une fiche existante ne change pas. Un
	nouveau fichier qu'indexe Machin indexer prend celles des sonores (directories.feature).

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-19 15:30:00 »

	# ─── Onglet des préférences ─────────────────────────────────

	Scénario: Les préférences de l'interface ont un onglet « Réglages par défaut », pas les paramètres du service
		Quand les préférences de l'interface s'ouvrent sur les fiches vierges par défaut
		Alors elles ont un onglet « Réglages par défaut »
		Et l'onglet « Réglages par défaut » montre :
			| champ                                     | valeur                                    |
			| Événement : Artiste et titre              | Selon la séquence, la banque ou le sonore |
			| Événement : Fin de la liste               | Rejouer la liste de lecture               |
			| Séquence : Artiste et titre               | Selon la banque ou le sonore              |
			| Banque : Mode                             | Ordre descendant du tableau des sonores   |
			| Banque : Artiste et titre                 | Hérité du sonore                          |
			| Banque : Détection de silence             | décochée                                  |
			| Banque : Durée minimale des sonores       | 2,0 s                                     |
			| Banque : Durée maximale des sonores       | sans limite                               |
			| Sonore : Toujours jouer sans les silences en début et en fin | décochée                                  |
			| Sonore : Crossfade de début               | décoché                                   |
			| Sonore : Crossfade de fin                 | décoché                                   |
		Quand les paramètres du service s'ouvrent
		Alors ils n'ont pas d'onglet « Réglages par défaut »

	Scénario: Les crossfades d'une nouvelle fiche ne dépassent pas le maximum des paramètres du service
		https://github.com/dascritch/machincast/issues/1019

		Quand les préférences de l'interface s'ouvrent sur les fiches vierges par défaut, au maximum des fondus de 4 secondes
		Alors les crossfades de l'onglet « Réglages par défaut » vont jusqu'à 4 secondes

	Scénario: Un trait vertical sépare les deux colonnes de l'onglet « Réglages par défaut »
		https://github.com/dascritch/machincast/issues/996

		Quand les préférences de l'interface s'ouvrent sur les fiches vierges par défaut
		Alors un trait vertical sépare « Événement », « Séquence » et « Sonore » de « Banque »

	Scénario: L'onglet « Réglages par défaut » donne les valeurs choisies
		Quand les préférences de l'interface s'ouvrent sur les fiches vierges par défaut
		Et je règle dans l'onglet « Réglages par défaut » :
			| champ                                     | valeur                                  |
			| Événement : Artiste et titre              | Masqué par le nom public de l'événement |
			| Événement : Fin de la liste               | Prêter son nom au fil musical           |
			| Séquence : Artiste et titre               | Affichés                                |
			| Banque : Mode                             | Aléatoire                               |
			| Banque : Artiste et titre                 | Masqué par le nom public de la banque   |
			| Banque : Détection de silence             | cochée                                  |
			| Banque : Durée minimale des sonores       | 5,0 s                                   |
			| Banque : Durée maximale des sonores       | 600,0 s                                 |
			| Sonore : Toujours jouer sans les silences en début et en fin | cochée                                  |
			| Sonore : Crossfade de début               | 1,5 s                                   |
		Alors les préférences donnent les fiches vierges :
			| clé                     | valeur    |
			| event_hiding            | hidden    |
			| event_end_of_list       | lend_name |
			| sequence_hiding         | shown     |
			| bank_mode               | random    |
			| bank_hiding             | hidden    |
			| bank_silence_detection  | True      |
			| bank_minimum_duration   | 5.0       |
			| bank_maximum_duration   | 600.0     |
			| sound_silence_detection | True      |
			| sound_start_crossfade   | 1.5       |
			| sound_end_crossfade     | None      |

	# ─── machincast.toml ──────────────────────────────────────

	Scénario: Les fiches vierges s'écrivent dans la section [blank_cards], ses commentaires gardés
		Étant donné un fichier de configuration avec :
			"""
			[blank_cards]
			# Les jingles de la station durent au moins 3 secondes.
			bank_minimum_duration = 3.0
			sound_end_crossfade = 2.0
			"""
		Quand j'enregistre les fiches vierges d'une banque aléatoire, avec 1,5 s de crossfade de début
		Alors la section [blank_cards] du fichier contient :
			"""
			[blank_cards]
			# Les jingles de la station durent au moins 3 secondes.
			bank_minimum_duration = 2.0
			event_hiding = "inherited"
			event_end_of_list = "replay"
			sequence_hiding = "inherited"
			bank_mode = "random"
			bank_hiding = "inherited"
			bank_silence_detection = false
			bank_maximum_duration = 0.0
			sound_silence_detection = false
			sound_start_crossfade = 1.5
			"""

	Scénario: Les fiches vierges par défaut ne s'écrivent pas dans un fichier qui n'a pas de section [blank_cards]
		Étant donné un fichier de configuration avec :
			"""
			"""
		Quand j'enregistre les fiches vierges par défaut
		Alors le fichier n'a pas de section [blank_cards]

	# ─── Nouvelles fiches ────────────────────────────────────

	Scénario: Une nouvelle fiche prend les valeurs des fiches vierges, une fiche existante garde les siennes
		Étant donné le fichier de configuration de l'interface, avec :
			"""
			[blank_cards]
			event_hiding = "hidden"
			event_end_of_list = "lend_name"
			sequence_hiding = "shown"
			bank_mode = "random"
			bank_hiding = "hidden"
			bank_silence_detection = true
			bank_minimum_duration = 5
			bank_maximum_duration = 600
			sound_start_crossfade = 1.5
			"""
		Et les sonores :
			| artist | title  | type | state  | duration | location            |
			|        | Jingle | file | active | 5        | /srv/jingles/a.flac |
		Et la banque « Jingles », séquentielle, sans nom public, avec « Jingle »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Événements »
		Et je clique sur « Nouvel événement »
		Alors la fiche vierge montre le masquage « Masqué par le nom public de l'événement », et son début et sa fin cochés, la fin de liste « Prêter son nom au fil musical »
		Quand j'ouvre l'onglet « Séquences »
		Et je clique sur « Nouvelle séquence »
		Alors la fiche vierge montre le masquage « Affichés »
		Quand j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Alors la fiche vierge montre le mode « Aléatoire », le masquage « Masqué par le nom public de la banque », la détection de silence cochée, et les durées des sonores de 00:00:05 à 00:10:00
		Quand j'ouvre l'onglet « Sonores »
		Et je clique sur « Nouveau stream »
		Alors la fiche vierge montre un crossfade de début de 1,5 s, et pas de crossfade de fin
		Quand j'ouvre la fiche de la banque « Jingles »
		Alors la fiche existante montre le mode « Ordre descendant du tableau des sonores », le masquage « Hérité du sonore », la détection de silence décochée, et pas de durées des sonores

# language: fr
Fonctionnalité: Icônes des genres, uniformes dans toute l'interface
	En tant que programmateur de l'antenne,
	je veux qu'une même icône désigne partout un même genre d'élément,
	afin de reconnaître d'un coup d'œil un sonore, une séquence, une banque, un événement, la grille ou la simulation.

	https://github.com/dascritch/machincast/issues/215. Chaque genre a son icône monochrome, dessinée pour MachinCast
	(machincast.interface.icons) : une croche pour un sonore, une feuille et sa liste à puces pour une séquence, un
	dossier pour une banque, une montre pour un événement, un calendrier pour la grille, une boule de divination pour la
	simulation. Elle prend la couleur du texte du thème, clair ou sombre. Elle désigne le genre dans les onglets (listes,
	fiches, grille, simulation), le menu « Affichage », la colonne « Type » de la recherche et les relations de la fiche
	d'un sonore, et les boutons « Fiche… » de l'onglet Antenne. Les onglets Antenne, Incidents et Recherche n'en ont pas ; les feeds ont un poste de radio
	(https://github.com/dascritch/machincast/issues/530), comme les entrées qui pilotent ou modifient l'antenne.

	Contexte:
		Étant donné l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et la grille a un événement borné

	Plan du scénario: Chaque icône est monochrome, de la couleur du texte du thème
		Alors l'icône « <genre> », dessinée en <couleur>, n'a que cette couleur, et se voit à 16, 24, 32 et 48 pixels

		Exemples:
			| genre      | couleur |
			| sonore     | #2a2a2a |
			| séquence   | #2a2a2a |
			| banque     | #2a2a2a |
			| événement  | #2a2a2a |
			| grille     | #2a2a2a |
			| simulation | #2a2a2a |
			| pré-écoute | #2a2a2a |
			| airplay    | #2a2a2a |
			| feed       | #2a2a2a |
			| start      | #2a2a2a |
			| stop       | #2a2a2a |
			| restart    | #2a2a2a |
			| skip       | #2a2a2a |
			| insert     | #2a2a2a |
			| cut        | #2a2a2a |
			| api        | #2a2a2a |
			| help       | #2a2a2a |
			| filter     | #2a2a2a |
			| filter_on  | #2a2a2a |
			| sonore     | #f0f0f0 |
			| simulation | #f0f0f0 |

	Scénario: Les seize icônes sont différentes les unes des autres
		Alors les icônes « sonore », « séquence », « banque », « événement », « grille », « simulation », « pré-écoute », « airplay », « feed », « start », « stop », « restart », « skip », « insert », « cut » et « api » sont toutes différentes

	Scénario: L'icône suit la couleur du texte du thème de l'application
		Quand le thème de l'application écrit en #f0f0f0
		Alors l'icône « banque » de l'application est dessinée en #f0f0f0

	Scénario: Une icône inactive prend la couleur du texte inactif du thème, quel que soit le thème
		https://github.com/dascritch/machincast/issues/793 : un bouton qui ne mène à rien, comme celui de la séquence d'un
		sonore hors séquence, se voit grisé.
		Quand le thème de l'application écrit en #202020, et en #a0a0a0 ce qui est inactif
		Alors l'icône « séquence » inactive de l'application est dessinée en #a0a0a0

	Scénario: Les onglets portent l'icône de leur genre
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location               |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/cafe.flac |
		Et la banque « Rotation », aléatoire, sans nom public, avec « Café à minuit »
		Et la séquence « Passage pub », sans nom public, avec le sonore « Café à minuit »
		Et les événements :
			| name        | public_name | priority               | starts_at | ends_at | days |
			| Fil de jour |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la fiche de la banque « Rotation »
		Et j'ouvre la fiche de la séquence « Passage pub »
		Et j'ouvre la fiche de l'événement « Fil de jour »
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je choisis « Ouvrir l'onglet Grille horaire » dans le menu « Affichage »
		Et je choisis « Ouvrir l'onglet Simulation » dans le menu « Affichage »
		Et je choisis « Ouvrir l'onglet Airplay » dans le menu « Affichage »
		Et j'appuie sur « Ctrl+F »
		Alors les onglets portent les icônes :
			| onglet                   | icône      |
			| Antenne                  | aucune     |
			| Sonores                  | sonore     |
			| Feeds                    | feed       |
			| Sonore : Café à minuit   | sonore     |
			| Calendrier               | grille     |
			| Simulation               | simulation |
			| Airplay                  | airplay    |
			| Recherche                | aucune     |
			| Événements               | événement  |
			| Événement : Fil de jour  | événement  |
			| Séquences                | séquence   |
			| Séquence : Passage pub   | séquence   |
			| Banques                  | banque     |
			| Banque : Rotation        | banque     |
			| Incidents                | aucune     |

	Scénario: Les boutons de l'onglet Antenne qui ouvrent une fiche portent l'icône de son genre
		Pour le sonore en cours de diffusion comme pour le suivant, chaque bouton « Fiche… » ouvre la fiche d'un sonore,
		d'un événement, d'une séquence ou d'une banque : il en porte l'icône, et non une icône du thème du poste.

		Quand la fenêtre de l'interface s'ouvre
		Alors les boutons de l'onglet Antenne portent les icônes :
			| bouton                    | icône     |
			| open_ongoing_sound    | sonore    |
			| open_ongoing_event | événement |
			| open_ongoing_sequence  | séquence  |
			| open_ongoing_bank    | banque    |
			| open_next_sound    | sonore    |
			| open_next_event | événement |
			| open_next_sequence  | séquence  |
			| open_next_bank    | banque    |

	Scénario: Chaque bouton de pré-écoute porte le casque
		https://github.com/dascritch/machincast/issues/223 : le casque de MachinCast, et non une icône du thème du poste,
		qui peut manquer.

		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location               |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/musique/cafe.flac |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Alors le bouton « preview » de la fiche ouverte porte l'icône « pré-écoute »
		Et le bouton « preview_next » de l'onglet Antenne porte l'icône « pré-écoute »
		Et les entrées du menu « Diffusion » portent les icônes :
			| entrée                  | icône      |
			| Moniteur de l'antenne | pré-écoute |

	Scénario: Les écrans n'emploient d'icônes du thème du poste que pour ce qui n'est pas un genre
		Les écrans dessinés avec Qt Widgets Designer ne prennent pas d'icône du thème pour un genre : celle-ci se pose dans
		le code, par machincast.interface.icons. Seul reste « Dossier… », le dossier du fichier sur le disque, dans la
		fiche d'un sonore.

		Alors les icônes du thème des écrans sont seulement :
			| écran           | bouton         | icône du thème |
			| sound_card.ui | open_folder | folder-open    |

	Scénario: Une nouvelle fiche porte l'icône de son genre dès son ouverture
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Banques »
		Et je clique sur « Nouvelle banque »
		Alors l'onglet « Nouvelle banque » porte l'icône « banque »

	Scénario: Le menu « Affichage » donne aux onglets à ouvrir l'icône de leur genre
		Quand la fenêtre de l'interface s'ouvre
		Alors les entrées du menu « Affichage » portent les icônes :
			| entrée                          | icône      |
			| Rechercher…                     | aucune     |
			| Ouvrir l'onglet Sonores         | sonore     |
			| Ouvrir l'onglet Feeds   | feed       |
			| Ouvrir l'onglet Grille horaire  | grille     |
			| Ouvrir l'onglet Simulation      | simulation |
			| Ouvrir l'onglet Airplay         | airplay    |
			| Ouvrir l'onglet API             | api        |
			| Pré-écoute…                     | pré-écoute |

	Scénario: La colonne « Type » de la recherche porte l'icône de chaque genre
		Étant donné les sonores :
			| artist | title | type | state  | duration | location        |
			|        | Matin | file | active | 214      | /srv/matin.flac |
		Et la banque « Matin calme », aléatoire, sans nom public, avec « Matin »
		Et la séquence « Matin pub », sans nom public, avec le sonore « Matin »
		Et les événements :
			| name     | public_name | priority               | starts_at | ends_at | days |
			| Matinale |             | background_programming |           |         |      |
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « matin » dans le champ de recherche
		Alors les résultats de la recherche portent les icônes :
			| type      | nom         | icône     |
			| Événement | Matinale    | événement |
			| Séquence  | Matin pub   | séquence  |
			| Banque    | Matin calme | banque    |
			| Sonore    | Matin       | sonore    |

	Scénario: Les relations de la fiche d'un sonore portent l'icône de chaque genre
		Étant donné les sonores :
			| artist | title | type | state  | duration | location        |
			|        | Matin | file | active | 214      | /srv/matin.flac |
		Et la banque « Matin calme », aléatoire, sans nom public, avec « Matin »
		Et la séquence « Matin pub », sans nom public, avec le sonore « Matin »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Matin »
		Alors les relations de la fiche portent les icônes :
			| genre    | nom         | icône    |
			| séquence | Matin pub   | séquence |
			| banque   | Matin calme | banque   |

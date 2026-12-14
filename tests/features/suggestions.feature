# language: fr
Fonctionnalité: Suggestions au lancement de l'interface
	En tant que technicien radio,
	je veux qu'au lancement de l'interface graphique, celle-ci me suggère de créer quelques éléments,
	afin d'accélérer la mise en place de l'outil pour démarrer.

	https://github.com/dascritch/machincast/issues/119. Au lancement, si les suggestions sont actives
	(interface.suggestions) et qu'il manque un fil musical, l'une des banques suggérées, ou la carte son de l'antenne
	sur une vraie sortie, une fenêtre modale propose de les créer : chaque élément manquant est une ligne à cocher,
	cochée par défaut. Tant que l'antenne n'a pas de carte son, la fenêtre propose d'abord, en tête, le bloc des cartes
	son des préférences (https://github.com/dascritch/machincast/issues/339). Elle remplace la création automatique du fil musical au lancement
	(https://github.com/dascritch/machincast/issues/39), qui reste quand les suggestions sont éteintes. Ici, la fenêtre
	des suggestions est remplacée par les réponses du scénario ; la vraie fenêtre s'ouvre à la fin, hors de l'écran.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 10:00:00 »
		Et les suggestions au lancement sont actives

	# ─── Ce qui est proposé ────────────────────────────────────

	Scénario: Sur une base vide, tout est proposé
		Étant donné les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions ont proposé :
			| élément                          |
			| Fil musical                      |
			| Banque « Identifiant station »   |
			| Banque « Musique rotation lourde » |
			| Banque « Musique rotation normale » |
			| Banque « Musique rotation rare »   |
			| Banque « Musique rotation de nuit » |
			| Banque « Partenariats »             |
			| Banque « Publicités »               |
			| Banque « Bande-annonce émissions »  |
		Et les suggestions n'ont pas proposé les cartes son
		Et il n'y a aucun événement en base
		Et il n'y a aucune banque en base

	Scénario: Ce qui existe déjà n'est pas proposé, sans tenir compte des majuscules
		Étant donné les événements :
			| name | public_name | priority               | starts_at | ends_at | days |
			| Fond |             | background_programming |           |         |      |
		Et la banque « identifiant STATION », séquentielle, sans nom public, avec rien
		Et la banque « Musique rotation lourde », séquentielle, sans nom public, avec rien
		Et les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions ont proposé :
			| élément                          |
			| Banque « Musique rotation normale » |
			| Banque « Musique rotation rare »   |
			| Banque « Musique rotation de nuit » |
			| Banque « Partenariats »             |
			| Banque « Publicités »               |
			| Banque « Bande-annonce émissions »  |

	# https://github.com/dascritch/machincast/issues/825 : l'assistant marque ce qu'il crée du nom canonique, en anglais, qu'il
	# remplace (properties.automatically_created_for) : ni la langue, ni un renommage à la main ne le font recréer.

	Scénario: Une banque créée par l'assistant, puis renommée à la main, n'est pas proposée de nouveau
		Étant donné la banque « Jingles de la maison », séquentielle, sans nom public, avec rien, créée par l'assistant pour « Station identifier »
		Et les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions n'ont pas proposé « Banque « Identifiant station » »
		Et les suggestions ont proposé « Banque « Musique rotation lourde » »

	Scénario: Une banque créée par l'assistant dans une autre langue n'est pas proposée sous son nom traduit
		Étant donné la banque « Station identifier », séquentielle, sans nom public, avec rien, créée par l'assistant pour « Station identifier »
		Et les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions n'ont pas proposé « Banque « Identifiant station » »

	Scénario: Une banque d'avant le marquage, au nom d'une autre langue, n'est pas proposée sous son nom traduit
		Étant donné la banque « Music heavy rotation », séquentielle, sans nom public, avec rien
		Et les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions n'ont pas proposé « Banque « Musique rotation lourde » »
		Et les suggestions ont proposé « Banque « Musique rotation normale » »

	Scénario: Une banque supprimée n'empêche pas l'assistant de la proposer de nouveau
		Étant donné la banque « Station identifier », séquentielle, sans nom public, avec rien, créée par l'assistant pour « Station identifier », puis supprimée
		Et les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions ont proposé « Banque « Identifiant station » »

	Scénario: Quand rien ne manque, aucune suggestion n'est faite
		Étant donné les événements :
			| name | public_name | priority               | starts_at | ends_at | days |
			| Fond |             | background_programming |           |         |      |
		Et les banques suggérées existent déjà
		Quand la fenêtre de l'interface s'ouvre
		Alors aucune suggestion n'a été faite

	Scénario: Suggestions éteintes, rien n'est proposé, et le fil musical est recréé comme avant
		Étant donné les suggestions au lancement sont éteintes dans le fichier de configuration
		Quand la fenêtre de l'interface s'ouvre
		Alors aucune suggestion n'a été faite
		Et la barre d'état annonce « Aucun fil musical : « Fil musical » est créé, permanent et sans élément ; sa liste se remplit dans sa fiche. »
		Et il n'y a aucune banque en base

	# ─── Création ──────────────────────────────────────────────

	Scénario: « Créer » crée ce qui est coché, et remplit le fil musical d'une rotation type
		https://github.com/dascritch/machincast/issues/231 : les musiques durent 15 minutes au plus ; l'identifiant
		station, les partenariats, les publicités et les bandes-annonces, 2 minutes, ces trois derniers séquentiels et
		enchaînés sans crossfade, imposé à 0 seconde à tous leurs sonores ; une bande-annonce ne passe jamais deux fois
		de suite.

		Étant donné les suggestions seront acceptées par « Créer », sans « Banque « Musique rotation rare » »
		Quand la fenêtre de l'interface s'ouvre
		Alors le fil musical « Fil musical » est en base, permanent
		Et la liste de l'événement « Fil musical » est en base « Identifiant station », « Musique rotation lourde », « Musique rotation normale », « Musique rotation lourde »
		Et les banques en base sont :
			| nom                      | mode       | ne pas répéter | durée maximale | crossfade de début | crossfade de fin |
			| Bande-annonce émissions  | sequential | oui            | 0:02:00        | imposé, 0 s        | imposé, 0 s      |
			| Identifiant station      | random     | oui            | 0:02:00        | des sonores        | des sonores      |
			| Musique rotation de nuit | random     | non            |                | des sonores        | des sonores      |
			| Musique rotation lourde  | random     | non            | 0:15:00        | des sonores        | des sonores      |
			| Musique rotation normale | random     | non            | 0:15:00        | des sonores        | des sonores      |
			| Partenariats             | sequential | non            | 0:02:00        | imposé, 0 s        | imposé, 0 s      |
			| Publicités               | sequential | non            | 0:02:00        | imposé, 0 s        | imposé, 0 s      |
		Et la barre d'état annonce « Créés : le fil musical « Fil musical », les banques « Identifiant station », « Musique rotation lourde », « Musique rotation normale », « Musique rotation de nuit », « Partenariats », « Publicités », « Bande-annonce émissions ». »

	Scénario: Ce que l'assistant crée porte la marque du nom canonique qu'il remplace
		Étant donné les suggestions seront acceptées par « Créer »
		Quand la fenêtre de l'interface s'ouvre
		Alors la banque « Identifiant station » en base est créée par l'assistant pour « Station identifier »
		Et la banque « Musique rotation de nuit » en base est créée par l'assistant pour « Music night rotation »
		Et le fil musical « Fil musical » en base est créé par l'assistant pour « Background programming »

	Scénario: La rotation type retrouve les banques de l'assistant, quel que soit leur nom
		Étant donné les événements :
			| name | public_name | priority               | starts_at | ends_at | days |
			| Fond |             | background_programming |           |         |      |
		Et la banque « Jingles de la maison », séquentielle, sans nom public, avec rien, créée par l'assistant pour « Station identifier »
		Et la banque « Music heavy rotation », séquentielle, sans nom public, avec rien
		Et les suggestions seront acceptées par « Créer »
		Quand la fenêtre de l'interface s'ouvre
		Alors la liste de l'événement « Fond » est en base « Jingles de la maison », « Music heavy rotation », « Musique rotation normale », « Music heavy rotation », « Musique rotation rare »

	Scénario: La rotation rare dure aussi 15 minutes au plus
		Étant donné les suggestions seront acceptées par « Créer »
		Quand la fenêtre de l'interface s'ouvre
		Alors la banque « Musique rotation rare » en base a pour durée maximale « 0:15:00 », sans durée minimale

	Scénario: Un fil musical existant, encore vide, reçoit la rotation type ; un fil déjà rempli est gardé tel quel
		Étant donné les événements :
			| name | public_name | priority               | starts_at | ends_at | days |
			| Fond |             | background_programming |           |         |      |
		Et les suggestions seront acceptées par « Créer »
		Quand la fenêtre de l'interface s'ouvre
		Alors la liste de l'événement « Fond » est en base « Identifiant station », « Musique rotation lourde », « Musique rotation normale », « Musique rotation lourde », « Musique rotation rare »
		Et les fils musicaux en base sont « Fond »

	Scénario: Sans fil musical créé, « Plus tard » ne crée rien, et la suggestion revient au lancement suivant
		Étant donné les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors il n'y a aucun événement en base
		Et le fichier de configuration n'a pas changé
		Quand je ferme la fenêtre de l'interface
		Et la fenêtre de l'interface s'ouvre
		Alors les suggestions ont été faites 2 fois

	Scénario: « Ne plus proposer au lancement » éteint les suggestions dans le fichier de configuration
		Étant donné les suggestions seront refermées par « Plus tard », en cochant « Ne plus proposer au lancement »
		Quand la fenêtre de l'interface s'ouvre
		Alors le fichier de configuration contient la ligne « suggestions = false »
		Et le fichier de configuration contient encore « # Configuration utilisée par les tests »

	# ─── Cartes son (https://github.com/dascritch/machincast/issues/339) ───

	Scénario: Sans carte son d'antenne sur une vraie sortie, les cartes son sont proposées, et s'enregistrent
		Étant donné la configuration audio sortie « pipewire », sans périphérique d'antenne
		Et les banques suggérées existent déjà
		Et les événements :
			| name | public_name | priority               | starts_at | ends_at | days |
			| Fond |             | background_programming |           |         |      |
		Et les suggestions seront acceptées par « Créer », avec la sortie « pulseaudio », l'antenne « carte-1 » et la pré-écoute « casque-usb »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions ont proposé les cartes son de la sortie « pipewire », l'antenne non renseignée et la pré-écoute « preecoute-factice »
		Et le fichier de configuration contient la ligne « output = "pulseaudio" »
		Et le fichier de configuration contient la ligne « device = "carte-1" »
		Et le fichier de configuration contient la ligne « preview = "casque-usb" »
		Et la barre d'état annonce « Cartes son : antenne carte-1, pré-écoute casque-usb ; Machin player prendra l'antenne à son prochain démarrage. »
		Et la barre d'état ne signale pas « Périphérique de l'antenne à renseigner »

	Scénario: Sur l'entrée « sortie factice », l'antenne n'est plus à renseigner : les cartes son ne sont pas proposées
		Étant donné la configuration audio sortie « pipewire », avec le périphérique d'antenne « dummy »
		Et les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors les suggestions n'ont pas proposé les cartes son

	Scénario: « Plus tard » n'enregistre pas les cartes son, qui reviennent au lancement suivant
		Étant donné la configuration audio sortie « pipewire », sans périphérique d'antenne
		Et les suggestions seront refermées par « Plus tard »
		Quand la fenêtre de l'interface s'ouvre
		Alors le fichier de configuration n'a pas changé
		Et la barre d'état signale « Périphérique de l'antenne à renseigner »

	# ─── Vraie fenêtre ─────────────────────────────────────────

	Scénario: La fenêtre des suggestions met les cartes son en tête, coche tout, et donne ce qui est choisi
		Étant donné les périphériques audio du poste :
			| identifiant       | nom           |
			| carte-1           | Carte 1       |
			| casque-usb        | Casque USB    |
			| preecoute-factice | Haut-parleurs |
		Quand la fenêtre des suggestions s'ouvre sur le fil musical et la banque « Identifiant station », avec les cartes son de la sortie « pipewire », sans service de diffusion
		Alors elle s'intitule « Pour bien démarrer »
		Et elle montre les cartes son en tête, avant ce qui est à créer
		Et elle propose, cochés, « Fil musical », « Banque « Identifiant station » »
		Et son choix de l'antenne propose « (à renseigner) », « Carte 1 », « Casque USB », « Haut-parleurs », « Sortie factice »
		Et son bouton « Créer » est actif
		Quand j'y décoche « Fil musical »
		Et j'y choisis pour l'antenne « Casque USB »
		Et j'y coche « Ne plus proposer au lancement »
		Et j'y clique sur « Créer »
		Alors elle a donné : la banque « Identifiant station », la sortie « pipewire », l'antenne « casque-usb », la pré-écoute « preecoute-factice », ne plus proposer

	Scénario: Avec les seules cartes son à choisir, la fenêtre ne propose rien à créer, et les enregistre
		Étant donné les périphériques audio du poste :
			| identifiant       | nom           |
			| carte-1           | Carte 1       |
			| preecoute-factice | Haut-parleurs |
		Quand la fenêtre des suggestions s'ouvre sur les seules cartes son de la sortie « pipewire », sans service de diffusion
		Alors elle ne propose rien à créer
		Et son bouton « Enregistrer » est actif
		Quand j'y choisis pour la pré-écoute « Haut-parleurs »
		Et j'y choisis pour l'antenne « Haut-parleurs »
		Alors son bouton « Enregistrer » est inactif
		Quand j'y choisis pour l'antenne « Carte 1 »
		Et j'y clique sur « Enregistrer »
		Alors elle a donné : la sortie « pipewire », l'antenne « carte-1 », la pré-écoute « preecoute-factice »

	Scénario: La fenêtre des suggestions suit le service de diffusion : installé, l'antenne ne prend pas la sortie factice
		Étant donné les périphériques audio du poste :
			| identifiant       | nom           |
			| carte-1           | Carte 1       |
			| preecoute-factice | Haut-parleurs |
		Quand la fenêtre des suggestions s'ouvre sur les seules cartes son de la sortie « pipewire », service de diffusion à l'arrêt
		Alors dans son choix de l'antenne, « Sortie factice » est inactive

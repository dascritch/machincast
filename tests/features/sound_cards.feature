# language: fr
Fonctionnalité: Choix des cartes son de l'antenne et de la pré-écoute
	En tant que technicien radio,
	je veux choisir et tester les cartes son de l'antenne et de la pré-écoute, dès le premier lancement,
	afin d'aller à l'essentiel pour la suite.

	https://github.com/dascritch/machincast/issues/339 : un même bloc « Cartes son » (machincast.interface.sound_cards)
	sert à la page « Audio » des préférences et à la fenêtre « Pour bien démarrer ». Il choisit le type de sortie
	(audio.output), puis la carte son de l'antenne (audio.device) et celle de la pré-écoute (audio.preview),
	parmi les périphériques du poste et l'entrée « Sortie factice » (configuration.DUMMY). La carte choisie pour l'une
	est grisée dans l'autre. L'antenne ne prend la sortie factice que sans service de diffusion installé : c'est une
	installation provisoire. Service en marche, la carte de l'antenne ne se choisit ni ne se teste. « Tester » joue
	2 secondes de sinusoïde à 1000 Hz, à -3 dB, sur la carte choisie ; les scénarios remplacent sa sortie par une sortie
	factice, et raccourcissent le son.

	Contexte:
		Étant donné les périphériques audio du poste :
			| identifiant | nom        |
			| carte-1     | Carte 1    |
			| casque-usb  | Casque USB |

	# ─── Choix ─────────────────────────────────────────────────

	Scénario: Le bloc propose le type de sortie, puis pour chaque carte les périphériques du poste et la sortie factice
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Alors son type de sortie est « PipeWire », parmi « PipeWire », « PulseAudio », « ALSA »
		Et son choix de l'antenne propose :
			| carte          | état     |
			| Carte 1        | active   |
			| Casque USB     | inactive |
			| Sortie factice | active   |
		Et son choix de la pré-écoute propose :
			| carte          | état     |
			| Casque USB     | active   |
			| Carte 1        | inactive |
			| Sortie factice | active   |
		Et il donne la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb »

	Scénario: La sortie factice choisie pour l'antenne est grisée pour la pré-écoute, et inversement
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Et j'y choisis pour l'antenne « Sortie factice »
		Alors son choix de la pré-écoute propose :
			| carte          | état     |
			| Casque USB     | active   |
			| Carte 1        | active   |
			| Sortie factice | inactive |
		Et il donne la sortie « pipewire », l'antenne « dummy » et la pré-écoute « casque-usb »
		Quand j'y choisis pour la pré-écoute « Carte 1 »
		Alors son choix de l'antenne propose :
			| carte          | état     |
			| Carte 1        | inactive |
			| Casque USB     | active   |
			| Sortie factice | active   |

	Scénario: Une configuration sur la sortie factice se montre sur l'entrée « Sortie factice »
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « dummy », sans service de diffusion
		Alors son choix de la pré-écoute propose :
			| carte          | état     |
			| Sortie factice | active   |
			| Carte 1        | inactive |
			| Casque USB     | active   |
		Et il donne la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « dummy »

	Scénario: Le type de sortie factice des essais n'est proposé que s'il est déjà configuré
		Quand le bloc des cartes son s'ouvre sur la sortie « dummy », l'antenne non renseignée et la pré-écoute « casque-usb », sans service de diffusion
		Alors son type de sortie est « Factice, aucun son », parmi « PipeWire », « PulseAudio », « ALSA », « Factice, aucun son »

	Scénario: Changer de type de sortie relit les cartes du poste ; l'antenne reste à renseigner, la pré-écoute garde la sienne si elle y est
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Et j'y choisis le type de sortie « PulseAudio »
		Alors son choix de l'antenne propose :
			| carte          | état     |
			| (à renseigner) | active   |
			| Carte 1        | active   |
			| Casque USB     | inactive |
			| Sortie factice | active   |
		Et il donne la sortie « pulseaudio », l'antenne non renseignée et la pré-écoute « casque-usb »

	Scénario: L'antenne sur la sortie factice y reste quand le type de sortie change
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « dummy » et la pré-écoute « casque-usb », sans service de diffusion
		Et j'y choisis le type de sortie « ALSA »
		Alors il donne la sortie « alsa », l'antenne « dummy » et la pré-écoute « casque-usb »

	# ─── Service de diffusion ──────────────────────────────────

	Scénario: Un plugin qui fait quelque chose de l'antenne sans carte son permet la « Sortie virtuelle (streaming) », même avec le service de diffusion
		https://github.com/dascritch/machincast/issues/822 : propriété générique, virtual_output du manifest du plugin ;
		la pré-écoute garde sa « Sortie factice », qui ne joue aucun son.

		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », service de diffusion à l'arrêt, avec la sortie virtuelle du plugin « streaming »
		Alors son choix de l'antenne propose :
			| carte                         | état     |
			| Carte 1                       | active   |
			| Casque USB                    | inactive |
			| Sortie virtuelle (streaming)  | active   |
		Et son choix de la pré-écoute propose :
			| carte          | état     |
			| Casque USB     | active   |
			| Carte 1        | inactive |
			| Sortie factice | active   |

	Scénario: Avec une seule carte son, l'antenne passe en sortie virtuelle, puis la pré-écoute prend la carte
		https://github.com/dascritch/machincast/issues/1103 : la pré-écoute, désactivée faute de carte, ne grise pas la
		sortie virtuelle de l'antenne, qui n'est pas une carte non plus.

		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « dummy », service de diffusion à l'arrêt, avec la sortie virtuelle du plugin « streaming »
		Alors son choix de l'antenne propose :
			| carte                         | état     |
			| Carte 1                       | active   |
			| Casque USB                    | active   |
			| Sortie virtuelle (streaming)  | active   |
		Quand j'y choisis pour l'antenne « Sortie virtuelle (streaming) »
		Alors il donne la sortie « pipewire », l'antenne « dummy » et la pré-écoute « dummy »
		Et ses choix peuvent s'enregistrer
		Quand j'y choisis pour la pré-écoute « Carte 1 »
		Alors il donne la sortie « pipewire », l'antenne « dummy » et la pré-écoute « carte-1 »
		Et ses choix peuvent s'enregistrer

	Scénario: Service de diffusion installé, l'antenne ne prend plus la sortie factice ; la pré-écoute, si
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », service de diffusion à l'arrêt
		Alors son choix de l'antenne propose :
			| carte          | état     |
			| Carte 1        | active   |
			| Casque USB     | inactive |
			| Sortie factice | inactive |
		Et dans son choix de l'antenne, « Sortie factice » a pour infobulle « Seulement sans service de diffusion installé : l'antenne d'un poste dédié joue toujours sur une carte son. »
		Et son choix de la pré-écoute propose :
			| carte          | état     |
			| Casque USB     | active   |
			| Carte 1        | inactive |
			| Sortie factice | active   |
		Et le choix de l'antenne, son bouton « Tester » et le type de sortie sont actifs

	Scénario: Service de diffusion en marche, la carte de l'antenne ne se choisit ni ne se teste
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », service de diffusion en marche
		Alors le choix de l'antenne, son bouton « Tester » et le type de sortie sont inactifs, avec l'infobulle « Arrêter la diffusion pour choisir la carte son de l'antenne. »
		Et le choix de la pré-écoute et son bouton « Tester » sont actifs

	# ─── Tester ────────────────────────────────────────────────

	Scénario: Le son de test est une sinusoïde à 1000 Hz, à -3 dB, de 2 secondes
		Quand je construis le son de test de la sortie « pipewire », carte « carte-1 »
		Alors c'est une sinusoïde à 1000 Hz, à -3 dB, de 2 secondes
		Et il joue sur l'élément « pipewiresink », carte « carte-1 », présenté comme « MachinCast interface », flux « Son de test »

	Scénario: « Tester » joue le son de test sur la carte choisie, et le dit
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Et je clique sur « Tester » de l'antenne
		Alors le bloc dit « Son de test sur « Carte 1 »… »
		Et ses boutons « Tester » sont inactifs
		Et le son de test a été demandé sur la sortie « pipewire », carte « carte-1 », celle de l'antenne
		Quand le son de test a été joué jusqu'au bout
		Alors le bloc dit « Son de test joué sur « Carte 1 ». »
		Et le son de test est arrêté
		Et ses boutons « Tester » sont actifs
		Quand je clique sur « Tester » de la pré-écoute
		Alors le son de test a été demandé sur la sortie « pipewire », carte « casque-usb »
		Quand le son de test a été joué jusqu'au bout
		Alors le bloc dit « Son de test joué sur « Casque USB ». »

	Scénario: Un son de test impossible le dit
		Étant donné des sons de test refusés : « sortie introuvable »
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Et je clique sur « Tester » de l'antenne
		Alors le bloc dit « Son de test impossible sur « Carte 1 » : sortie introuvable »
		Et ses boutons « Tester » sont actifs

	Scénario: Un son de test que la carte interrompt le dit
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Et je clique sur « Tester » de l'antenne
		Et la carte interrompt le son de test : « périphérique débranché »
		Alors le bloc dit « Son de test impossible sur « Carte 1 » : périphérique débranché »
		Et le son de test est arrêté
		Et ses boutons « Tester » sont actifs

	Scénario: Un son de test qui ne finit pas est abandonné, 5 secondes après sa fin attendue
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Et je clique sur « Tester » de l'antenne
		Et 6 secondes passent, sans fin du son de test
		Alors le bloc dit « Son de test sur « Carte 1 »… »
		Quand 8 secondes passent, sans fin du son de test
		Alors le bloc dit « Son de test impossible sur « Carte 1 » : la carte ne répond pas. »
		Et le son de test est arrêté
		Et ses boutons « Tester » sont actifs

	Plan du scénario: « Tester » ne sert qu'à une vraie carte
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne <antenne> et la pré-écoute « casque-usb », sans service de diffusion
		Alors le bouton « Tester » de l'antenne est inactif, avec l'infobulle « <infobulle> »

		Exemples:
			| antenne        | infobulle                            |
			| non renseignée | Choisir d'abord une carte son.       |
			| « dummy »    | La sortie factice ne joue aucun son. |

	# ─── Lignes des plugins (https://github.com/dascritch/machincast/issues/386) ─────────

	Scénario: Un plugin ajoute ses lignes sous l'antenne, cachées avec elle
		Le point « interface.on_air_outputs » : un plugin y répond des sorties de l'antenne, chacune un intitulé et un
		texte, en lecture seule, sous la ligne de l'antenne et son niveau, au-dessus de la pré-écoute.

		Étant donné un plugin qui ajoute la ligne « Stream » : « relais.example (MP3, 128 kb/s) » sous l'antenne
		Quand le bloc des cartes son s'ouvre sur la sortie « pipewire », l'antenne « carte-1 » et la pré-écoute « casque-usb », sans service de diffusion
		Alors ses lignes sont « Type de sortie », « Antenne », « Stream », « Pré-écoute »
		Et la ligne « Stream » montre « relais.example (MP3, 128 kb/s) »
		Quand il ne garde que la pré-écoute
		Alors ses lignes sont « Pré-écoute »

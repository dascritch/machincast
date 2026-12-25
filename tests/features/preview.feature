# language: fr
Fonctionnalité: Pré-écoute d'un sonore
	En tant que technicien radio,
	je veux pré-écouter un sonore, fichier ou stream, sur une sortie distincte de l'antenne,
	afin de m'assurer qu'il est correct sans le diffuser.

	https://github.com/dascritch/machincast/issues/116 et https://github.com/dascritch/machincast/issues/29, spec § 8.3.
	La fiche d'un sonore a un bouton « Pré-écoute… », qui ouvre la fenêtre de pré-écoute : une fenêtre indépendante,
	une seule pour toute l'interface, avec son lecteur (lecture et pause, arrêt, position), son VU-mètre et des
	informations techniques. La position d'un fichier se règle sur sa frise (https://github.com/dascritch/machincast/issues/224,
	timeline.feature), qui ne sert que pendant sa lecture, ou sa pause ; un stream n'a ni frise ni barre de position. Elle
	joue sur le périphérique de pré-écoute de la configuration (audio.preview), jamais
	sur celui de l'antenne ; son choix de sortie liste les périphériques du poste, celui de l'antenne grisé, et
	s'enregistre dans le fichier de configuration. Le menu « Affichage » l'ouvre aussi, pour choisir sa sortie.
	L'écoute de l'antenne viendra avec le VU-mètre de la sortie (https://github.com/dascritch/machincast/issues/24).

	Les scénarios jouent sur la sortie factice de la configuration des tests, en temps réel ; les périphériques du poste
	sont ceux que donne le scénario. Le libellé du format vient de GStreamer, et change avec sa version : un scénario
	n'en vérifie que le nom court, « FLAC » ou « MP3 » (https://github.com/dascritch/machincast/issues/187).

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-20 19:10:00 »
		Et le sonore « Café à minuit » de « Les Gaufres », pour une copie du fichier de test « sain.flac »
		Et le sonore « Jingle », pour une copie du fichier de test « sain.mp3 »

	# ─── Ouverture ─────────────────────────────────────────────

	Scénario: La fiche d'un sonore ouvre sa pré-écoute, à l'arrêt, sur la sortie de pré-écoute
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Alors la fenêtre de pré-écoute est ouverte, titrée « Pré-écoute : Les Gaufres – Café à minuit »
		Et la pré-écoute montre la source « …/sain.flac »
		Et la pré-écoute est « À l'arrêt », à « 0:00 / 0:01 »
		Et la sortie de la pré-écoute est « preecoute-factice »
		Et les commandes de la pré-écoute sont : lecture active, position inactive

	Scénario: Une seule pré-écoute : la fenêtre passe au sonore demandé, à l'arrêt
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Et j'ouvre la fiche du sonore « Jingle »
		Et je clique sur « Pré-écoute… »
		Alors il n'y a qu'une fenêtre de pré-écoute, titrée « Pré-écoute : Jingle »
		Et la pré-écoute est « À l'arrêt », à « 0:00 / 0:01 »

	Scénario: Le menu « Affichage » ouvre la pré-écoute, sans sonore, pour choisir sa sortie
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Alors la fenêtre de pré-écoute est ouverte, titrée « Pré-écoute »
		Et la pré-écoute est « Aucun sonore », à « — »
		Et les commandes de la pré-écoute sont : lecture inactive, position inactive
		Et la pré-écoute n'a ni frise ni barre de position

	Scénario: Le menu « Affichage » ramène au premier plan la pré-écoute ouverte, avec son sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Alors la fenêtre de pré-écoute est ouverte, titrée « Pré-écoute : Les Gaufres – Café à minuit »

	Scénario: La fenêtre de pré-écoute est une fenêtre à part, qui n'est pas toujours au premier plan
		https://github.com/dascritch/machincast/issues/325 : sans fenêtre parente, le bureau lui donne sa propre entrée
		dans le gestionnaire des tâches, et la range derrière l'interface quand on revient à celle-ci.

		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Alors la fenêtre de pré-écoute est une fenêtre à part, sans fenêtre parente ni premier plan imposé
		Quand je ferme la fenêtre de l'interface
		Alors la fenêtre de pré-écoute est fermée avec elle

	Plan du scénario: La fenêtre de pré-écoute s'ouvre assez large pour sa frise, quels que soient les noms des cartes son
		https://github.com/dascritch/machincast/issues/1052
		Étant donné les périphériques audio du poste :
			| identifiant       | nom   |
			| preecoute-factice | <nom> |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Alors la fenêtre de pré-écoute a 700 pixels de large

		Exemples:
			| nom                                                                                    |
			| Casque USB                                                                             |
			| 500 Series Chipset Family On-Package High Definition Audio HDMI / DisplayPort 1 Output |

	Scénario: Rétrécie à la main, la fenêtre de pré-écoute le reste pour un autre sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je rétrécis la fenêtre de pré-écoute à 500 pixels de large
		Et j'ouvre la fiche du sonore « Jingle »
		Et je clique sur « Pré-écoute… »
		Alors la fenêtre de pré-écoute a 500 pixels de large

	Scénario: Sur un petit écran, la fenêtre de pré-écoute ne déborde pas
		Étant donné un écran de 640 pixels de large
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Alors la fenêtre de pré-écoute a 608 pixels de large

	Scénario: Un nouveau stream, pas encore enregistré, ne se pré-écoute pas
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Sonores »
		Et je clique sur « Nouveau stream »
		Alors le bouton « Pré-écoute… » de la fiche est inactif

	# ─── Lecteur ───────────────────────────────────────────────

	Scénario: Le VU-mètre de la pré-écoute montre la crête de chaque canal, comme celui de l'imprévu vers un flux
		https://github.com/dascritch/machincast/issues/796 : le même VU-mètre (machincast.interface.vu_meter), nourri des
		mêmes relevés de l'élément level, le VU et, par-dessus, le bargraph de crête et son repère.
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Alors le VU-mètre de la pré-écoute montre bientôt une crête au-dessus du VU de chaque canal

	Scénario: La pré-écoute joue le fichier, avec son VU-mètre et ses informations techniques
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et la pré-écoute lit par l'élément GStreamer « playbin3 »
		Et le VU-mètre de la pré-écoute montre bientôt du son
		Et la pré-écoute montre bientôt les informations :
			| information     | valeur           |
			| Format          | contient « FLAC » |
			| Échantillonnage | 44 100 Hz        |
		Et le débit de la pré-écoute est bientôt donné en kbit/s
		Et les commandes de la pré-écoute sont : arrêt actif, position active

	Scénario: « Arrêt » met un fichier en pause : « Lecture » reprend, « Recommencer » relance du début
		https://github.com/dascritch/machincast/issues/732 : « Lecture » est caché pendant la lecture, « Arrêt » à sa
		place ; en pause, « Recommencer » le suit.
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Et la pré-écoute est bientôt « En lecture »
		Alors les commandes de la pré-écoute sont : arrêt actif, position active
		Quand je mets la pré-écoute en pause
		Alors la pré-écoute est bientôt « En pause »
		Et les commandes de la pré-écoute sont : lecture active, recommencer actif, position active
		Quand je recommence la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et la position de la pré-écoute est bientôt entre 0,0 et 0,5 seconde
		Et les commandes de la pré-écoute sont : arrêt actif, position active

	Scénario: Arrêter la pré-écoute d'un fichier la met en pause, sa position gardée
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Et la pré-écoute est bientôt « En lecture »
		Et le VU-mètre de la pré-écoute montre bientôt du son
		Et j'arrête la pré-écoute
		Alors la pré-écoute est bientôt « En pause »

	Scénario: Un clic sur la frise déplace la lecture dans le fichier
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Et je mets la pré-écoute en pause
		Et la pré-écoute est bientôt « En pause »
		Et je clique sur la frise de la pré-écoute à 60 % de sa largeur
		Alors la position de la pré-écoute est bientôt entre 0,5 et 0,7 seconde

	Scénario: À la fin du fichier, la pré-écoute revient à l'arrêt
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Alors la pré-écoute est bientôt « À l'arrêt », à « 0:00 / 0:01 »

	Scénario: Un lecteur bloqué à son lancement est relancé, et le fichier joue jusqu'au bout
		Étant donné un délai de garde de la pré-écoute d'une demi-seconde
		Et le premier lecteur de la pré-écoute bloqué à son lancement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je décoche « Écouter comme à l'antenne » dans la pré-écoute
		Et je lance la pré-écoute
		Alors la pré-écoute est bientôt « À l'arrêt », à « 0:00 / 0:01 »
		Et la pré-écoute ne signale rien
		Et le journal de la pré-écoute note « pré-écoute : aucun son 0,5 s après son lancement, lecture relancée (1/2) »

	Scénario: Un lecteur bloqué puis mis en pause est relancé en pause, et garde le déplacement demandé sur la frise
		Étant donné un délai de garde de la pré-écoute d'une demi-seconde
		Et le premier lecteur de la pré-écoute bloqué à son lancement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je décoche « Écouter comme à l'antenne » dans la pré-écoute
		Et je lance la pré-écoute
		Et je mets la pré-écoute en pause
		Et je clique sur la frise de la pré-écoute à 60 % de sa largeur
		Alors la position de la pré-écoute est bientôt entre 0,5 et 0,7 seconde
		Et la pré-écoute est « En pause »
		Et le journal de la pré-écoute note « pré-écoute : aucun son 0,5 s après son lancement, lecture relancée (1/2) »

	Scénario: Un lecteur toujours bloqué est signalé, après deux relances
		Étant donné un délai de garde de la pré-écoute d'une demi-seconde
		Et tous les lecteurs de la pré-écoute bloqués à leur lancement
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je décoche « Écouter comme à l'antenne » dans la pré-écoute
		Et je lance la pré-écoute
		Alors la pré-écoute signale bientôt « Lecture impossible : aucun son 0,5 s après son lancement, après 2 relances »
		Et la pré-écoute est « À l'arrêt »
		Et le journal de la pré-écoute note « pré-écoute : aucun son 0,5 s après son lancement, lecture relancée (2/2) »

	Scénario: Fermer la fenêtre arrête la pré-écoute
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Et la pré-écoute est bientôt « En lecture »
		Et je ferme la fenêtre de pré-écoute
		Alors la pré-écoute ne joue plus rien
		Et la pré-écoute ne calcule plus de forme d'onde
		Et la pré-écoute ne relève plus rien

	Scénario: Rouverte, la fenêtre de pré-écoute relève de nouveau son lecteur
		https://github.com/dascritch/machincast/issues/627 : fermée, elle n'occupe plus l'interface toutes les 50 ms.
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je ferme la fenêtre de pré-écoute
		Et je clique sur « Pré-écoute… »
		Alors la pré-écoute relève son lecteur

	Scénario: Un fichier introuvable est signalé
		Étant donné le fichier du sonore « Jingle » supprimé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Jingle »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Alors la pré-écoute signale « Lecture impossible : fichier introuvable, …/sain.mp3 »
		Et la pré-écoute est « À l'arrêt », à « 0:00 / 0:01 »

	# ─── Frise (https://github.com/dascritch/machincast/issues/224) ───

	Scénario: La frise d'un fichier montre ses silences et ses crossfades enregistrés, et dessine sa forme d'onde en tâche de fond
		Étant donné le sonore « Respiration », pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors la pré-écoute a une frise
		Et la frise de la pré-écoute montre les zones « silence de début », « fondu d'entrée », « fondu de sortie », « silence de fin »
		Et la frise de la pré-écoute résume « Joué à l'antenne : 0:00,30 → 0:01,80 (0:01,50) »
		Et la forme d'onde de la pré-écoute est bientôt complète, silencieuse au début et sonore au milieu

	Scénario: Un crossfade non paramétré montre celui de la configuration, marqué « (défaut) »
		Étant donné le sonore « Respiration », pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades non paramétrés
		Et le crossfade de début par défaut de 0,4 seconde dans la configuration
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors l'infobulle « fondu d'entrée » de la frise de la pré-écoute est « Crossfade de début : 0,40 s (défaut), se termine au début détecté, montée si le sonore précédent a un crossfade de fin »

	Scénario: Écoutée comme à l'antenne, la pré-écoute ne joue que la partie jouée, en montant depuis le silence
		Étant donné le sonore « Respiration », pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je coche « Écouter comme à l'antenne » dans la pré-écoute
		Et je lance la pré-écoute
		Alors le volume de la pré-écoute est sous 25 %, au début de la montée
		Et la position de la pré-écoute passe d'emblée au début de la partie jouée, 0,3 seconde, le fade-in se terminant au début détecté
		Et le volume de la pré-écoute est bientôt de 100 %
		Et la pré-écoute est bientôt « À l'arrêt »
		Et la pré-écoute s'est arrêtée avant 1,9 seconde, à la fin de la partie jouée

	Scénario: Décocher l'écoute comme à l'antenne rend aussitôt le plein volume
		Étant donné le sonore « Respiration », pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je coche « Écouter comme à l'antenne » dans la pré-écoute
		Et je lance la pré-écoute
		Et je décoche « Écouter comme à l'antenne » dans la pré-écoute
		Alors le volume de la pré-écoute est de 100 %

	Scénario: Sans l'écoute comme à l'antenne, cochée à l'ouverture, la pré-écoute joue tout le fichier, à plein volume
		Étant donné le sonore « Respiration », pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je décoche « Écouter comme à l'antenne » dans la pré-écoute
		Et je lance la pré-écoute
		Alors le volume de la pré-écoute est de 100 %
		Et la position de la pré-écoute est bientôt entre 0 et 0,4 seconde
		Et la pré-écoute est bientôt « À l'arrêt »
		Et la pré-écoute s'est arrêtée après 1,8 seconde

	Scénario: « Début joué » lance la lecture au début de la partie jouée
		Étant donné le sonore « Respiration », pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je clique sur « Début joué » dans la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et la position de la pré-écoute est bientôt entre 0,3 et 0,6 seconde

	Scénario: Un fichier introuvable n'a pas de forme d'onde
		Étant donné le fichier du sonore « Jingle » supprimé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Jingle »
		Et je clique sur « Pré-écoute… »
		Alors la frise de la pré-écoute dit « Forme d'onde indisponible : fichier introuvable, …/sain.mp3 »

	# ─── Stream ────────────────────────────────────────────────

	Scénario: La pré-écoute d'un stream montre sa mémoire tampon, sans barre de position
		https://github.com/dascritch/machincast/issues/803 : la jauge de l'onglet Antenne, « 1,2 s sur 5 s » ; 5 secondes
		pour un stream sans feed.
		Étant donné un serveur de flux local, avec le flux « direct » en ligne
		Et le stream « Radio » à l'adresse du flux « direct »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Radio »
		Et je clique sur « Pré-écoute… »
		Alors la pré-écoute est « À l'arrêt », à « — »
		Et les commandes de la pré-écoute sont : lecture active, position inactive
		Et la pré-écoute n'a ni frise ni barre de position
		Et la mémoire tampon de la pré-écoute est « 0,0 s sur 5 s »
		Quand je lance la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et les commandes de la pré-écoute sont : arrêt actif, position inactive
		Et la pré-écoute n'a ni frise ni barre de position
		Et le VU-mètre de la pré-écoute montre bientôt du son
		Et la mémoire tampon de la pré-écoute se remplit bientôt, sur 5 s
		Et le débit de la pré-écoute est bientôt donné en kbit/s
		Et la pré-écoute montre bientôt les informations :
			| information | valeur           |
			| Format      | contient « MP3 » |
		Quand j'arrête la pré-écoute
		Alors la pré-écoute est bientôt « À l'arrêt »
		Et les commandes de la pré-écoute sont : lecture active, position inactive

	Scénario: La pré-écoute du stream d'un feed vise la mémoire tampon du feed
		Étant donné un serveur de flux local, avec le flux « direct » en ligne
		Et le feed « Studio mobile » à l'adresse du flux « direct » du serveur local, de 7 secondes de mémoire tampon
		Et le stream « Mobile » à l'adresse « https://ancienne.exemple/live »
		Et le stream « Mobile » suit le feed « Studio mobile »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Mobile »
		Et je clique sur « Pré-écoute… »
		Alors la mémoire tampon de la pré-écoute est « 0,0 s sur 7 s »

	Scénario: La pré-écoute du stream d'un feed s'authentifie comme son feed le règle
		https://github.com/dascritch/machincast/issues/804 : son mot de passe déchiffré par la clé parameters.key.
		Étant donné un serveur de flux local, avec le flux « prive » en ligne
		Et le flux « prive » du serveur local exige l'en-tête « Authorization » à « Basic cmFkaW86aGFja21l »
		Et le feed « Studio mobile » à l'adresse du flux « prive » du serveur local, de 2 secondes de mémoire tampon
		Et le feed « Studio mobile » qui s'authentifie par le compte « radio » et le mot de passe « hackme »
		Et le stream « Mobile » à l'adresse « https://ancienne.exemple/live »
		Et le stream « Mobile » suit le feed « Studio mobile »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Mobile »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et la mémoire tampon de la pré-écoute se remplit bientôt, sur 2 s

	Scénario: Une réponse HTTP en erreur : la pré-écoute dit son code et son message
		https://github.com/dascritch/machincast/issues/803 : le serveur de flux local répond « 503 flux hors ligne » pour
		un flux hors ligne.
		Étant donné un serveur de flux local, avec le flux « direct » en ligne
		Et le stream « Radio » à l'adresse du flux « hors-ligne »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Radio »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Alors la pré-écoute signale bientôt « Lecture impossible : connexion à {flux hors-ligne} impossible : HTTP 503 flux hors ligne »

	Scénario: Un serveur qui refuse la connexion : la pré-écoute le dit, après avoir cherché la cause
		https://github.com/dascritch/machincast/issues/803 : GStreamer ne dit qu'« Internal data stream error. » ; la
		pré-écoute interroge le réseau elle-même, sans bloquer l'interface.
		Étant donné le stream « Radio » à l'adresse « http://127.0.0.1:1/radio »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Radio »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Alors la pré-écoute signale bientôt « Lecture impossible : connexion à http://127.0.0.1:1/radio impossible : connexion refusée par 127.0.0.1:1 »

	Scénario: Le stream d'une entrée audio se pré-écoute en captant l'entrée, comme un direct, sans pause
		https://github.com/dascritch/machincast/issues/732 : sur la sortie factice des scénarios, l'entrée donne le
		signal de test.
		Étant donné le stream « Studio A » de l'entrée audio « alsa_input.usb-studio »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Studio A »
		Et je clique sur « Pré-écoute… »
		Alors la pré-écoute montre « Entrée audio : alsa_input.usb-studio »
		Et les commandes de la pré-écoute sont : lecture active, position inactive
		Quand je lance la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et le VU-mètre de la pré-écoute montre bientôt du son
		Et les commandes de la pré-écoute sont : arrêt actif, position inactive
		Et la pré-écoute ne montre pas de mémoire tampon
		Quand j'arrête la pré-écoute
		Alors la pré-écoute est bientôt « À l'arrêt »
		Et les commandes de la pré-écoute sont : lecture active, position inactive

	Scénario: Le temps de la pré-écoute s'écrit dans la police des horloges, avec un « Lecture » au triangle vert
		https://github.com/dascritch/machincast/issues/732 : DSEG7 Classic, en italique, livrée avec MachinCast.
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Alors le temps de la pré-écoute est dans la police « DSEG7 Classic », en italique
		Et « Lecture » porte un triangle vert, et « Arrêt » un carré de la hauteur du triangle

	# ─── Sortie ────────────────────────────────────────────────

	Scénario: Le choix de sortie liste les périphériques du poste, celui de la diffusion grisé
		Étant donné les périphériques audio du poste :
			| identifiant       | nom                 |
			| antenne-factice   | Carte de l'antenne  |
			| casque-usb        | Casque USB          |
			| preecoute-factice | Haut-parleurs       |
		Et le périphérique de l'antenne « antenne-factice »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Alors la pré-écoute propose les sorties :
			| sortie                         | état     |
			| Haut-parleurs                  | active   |
			| Carte de l'antenne (diffusion) | inactive |
			| Casque USB                     | active   |
		Et la sortie de la pré-écoute est « preecoute-factice »

	Scénario: La sortie de la diffusion ne peut pas être choisie, même au clavier
		Étant donné les périphériques audio du poste :
			| identifiant       | nom                 |
			| antenne-factice   | Carte de l'antenne  |
			| preecoute-factice | Haut-parleurs       |
		Et le périphérique de l'antenne « antenne-factice »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Et je force la sortie « Carte de l'antenne (diffusion) » pour la pré-écoute
		Alors la sortie de la pré-écoute est « preecoute-factice »
		Et la pré-écoute signale « Le périphérique de la diffusion ne peut pas servir à la pré-écoute. »
		Et le fichier de configuration a toujours pour pré-écoute « preecoute-factice »

	Scénario: La sortie configurée, absente du poste, reste proposée
		Étant donné les périphériques audio du poste :
			| identifiant | nom        |
			| casque-usb  | Casque USB |
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Alors la pré-écoute propose les sorties « preecoute-factice (introuvable) », « Casque USB »

	Scénario: Choisir une sortie l'enregistre dans le fichier de configuration
		Étant donné les périphériques audio du poste :
			| identifiant       | nom           |
			| casque-usb        | Casque USB    |
			| preecoute-factice | Haut-parleurs |
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Café à minuit »
		Et je clique sur « Pré-écoute… »
		Et je lance la pré-écoute
		Et je choisis la sortie « Casque USB » pour la pré-écoute
		Alors la sortie de la pré-écoute est « casque-usb »
		Et la pré-écoute est « À l'arrêt », à « 0:00 / 0:01 »
		Et la pré-écoute signale « Sortie de pré-écoute enregistrée dans …/machincast.toml. »
		Et le fichier de configuration a pour pré-écoute « casque-usb », avec ses commentaires

	Scénario: La pré-écoute suit les périphériques réglés dans les préférences
		Étant donné les périphériques audio du poste :
			| identifiant       | nom           |
			| carte-2           | Carte 2       |
			| casque-usb        | Casque USB    |
			| preecoute-factice | Haut-parleurs |
		Et les préférences régleront l'antenne « carte-2 » et la pré-écoute « casque-usb »
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Et je choisis « Paramètres du service… » dans le menu « Fichier »
		Et je choisis « Pré-écoute… » dans le menu « Affichage »
		Alors la sortie de la pré-écoute est « casque-usb »
		Et la pré-écoute propose les sorties :
			| sortie              | état     |
			| Casque USB          | active   |
			| Carte 2 (diffusion) | inactive |
			| Haut-parleurs       | active   |

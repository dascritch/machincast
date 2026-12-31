# language: fr
Fonctionnalité: Règles du lecteur de la pré-écoute
	En tant que programmateur musical,
	je veux qu'une pré-écoute qui ne part pas se relance ou me dise pourquoi, et s'entende comme à l'antenne,
	afin de vérifier un sonore sans me demander si c'est l'outil ou le sonore qui a un défaut.

	https://github.com/dascritch/machincast/issues/1015 : ces règles se vérifient sans GStreamer ni attente, sur une
	lecture en mémoire. preview.feature les montre dans la fenêtre, sur de vrais fichiers et un vrai serveur de flux.

	Contexte:
		Étant donné un lecteur de pré-écoute, sur des lectures en mémoire

	Plan du scénario: Une lecture qui ne reçoit aucun son est relancée au bout de deux secondes, dans son état
		Étant donné une prochaine lecture sans aucun son
		Et un fichier de 10 secondes
		Quand le lecteur est <état>
		Et 1,9 seconde passe
		Alors 1 lecture a été ouverte
		Quand 0,1 seconde passe
		Alors 2 lectures ont été ouvertes
		Et la première est fermée, et la dernière <état>
		Et le lecteur est <état>, sans erreur

		Exemples:
			| état       |
			| en lecture |
			| en pause   |

	Scénario: Une lecture toujours sans son est signalée, après deux relances
		Étant donné 3 prochaines lectures sans aucun son
		Et un fichier de 10 secondes
		Quand le lecteur est en lecture
		Et 2 secondes passent
		Et 2 secondes passent
		Et 2 secondes passent
		Alors 3 lectures ont été ouvertes
		Et le lecteur est à l'arrêt, sur l'erreur « aucun son 2 s après son lancement, après 2 relances »

	Scénario: Une lecture qui a reçu du son n'est plus jamais relancée
		Étant donné un fichier de 10 secondes
		Quand le lecteur est en lecture
		Et 60 secondes passent
		Alors 1 lecture a été ouverte

	Plan du scénario: Une lecture qui n'avance pas s'arrête au bout de trois secondes, et nomme la sortie
		https://github.com/dascritch/machincast/issues/1279 : sur un périphérique absent, le serveur de son accepte la
		lecture, qui reste au début sans rien faire entendre.
		Étant donné <son>
		Quand le lecteur est en lecture
		Et 2,9 secondes passent
		Alors le lecteur est en lecture, sans erreur
		Quand 0,1 seconde passe
		Alors le lecteur est à l'arrêt, sur l'erreur « aucun son ne sort sur « casque » : vérifier que ce périphérique est branché, ou choisir une autre sortie dans la fenêtre de pré-écoute »

		Exemples:
			| son                               |
			| un fichier de 10 secondes         |
			| un son calculé de 10 secondes     |

	Scénario: Une lecture qui avance ne s'arrête pas, même lentement
		Étant donné un fichier de 10 secondes
		Quand le lecteur est en lecture
		Et 2 secondes passent
		Et la lecture arrive à 1 seconde
		Et 2 secondes passent
		Et la lecture arrive à 2 secondes
		Et 2 secondes passent
		Alors le lecteur est en lecture, sans erreur

	Plan du scénario: Une pause, un flux et l'antenne ne passent jamais pour une lecture qui n'avance pas
		Étant donné <son>
		Quand le lecteur est <état>
		Et 60 secondes passent
		Alors le lecteur est <état>, sans erreur

		Exemples:
			| son                                               | état       |
			| un fichier de 10 secondes                         | en pause   |
			| un flux à l'adresse « https://un.exemple/direct » | en lecture |
			| l'antenne d'une sortie PipeWire                   | en lecture |

	Scénario: Reprise après une pause, la lecture a de nouveau trois secondes pour avancer
		Étant donné un fichier de 10 secondes
		Quand le lecteur est en pause
		Et 60 secondes passent
		Et le lecteur est en lecture
		Alors le lecteur est en lecture, sans erreur

	Scénario: Un flux qui tarde à donner du son n'est pas relancé : il a son propre délai de connexion
		Étant donné une prochaine lecture sans aucun son
		Et un flux à l'adresse « https://un.exemple/direct »
		Quand le lecteur est en lecture
		Et 60 secondes passent
		Alors 1 lecture a été ouverte

	Scénario: Un déplacement demandé avant tout son attend que la lecture relancée en ait
		Étant donné une prochaine lecture sans aucun son
		Et un fichier de 10 secondes
		Quand le lecteur est en lecture
		Et je demande la position 6 secondes
		Et 2 secondes passent
		Et 0,1 seconde passe
		Alors le lecteur joue à 6 secondes

	Scénario: Un déplacement reste dans le fichier
		Étant donné un fichier de 10 secondes
		Quand le lecteur est en lecture
		Et je demande la position 25 secondes
		Alors le lecteur joue à 10 secondes

	Scénario: Écouté comme à l'antenne, un fichier ne joue que sa partie jouée, à l'enveloppe de ses fondus
		Étant donné un fichier de 10 secondes, joué à l'antenne de 2 à 8 secondes, avec des fondus de 2 secondes
		Et l'écoute comme à l'antenne
		Quand le lecteur est en lecture
		Alors le lecteur joue à 2 secondes
		Et la lecture est à 0 % de son volume
		Quand la lecture arrive à 5 secondes
		Alors la lecture est à 100 % de son volume
		Quand je demande la position 1 seconde
		Alors le lecteur joue à 2 secondes
		Quand la lecture arrive à 8 secondes
		Alors le lecteur est à l'arrêt, sans erreur
		Et la dernière lecture est fermée

	Scénario: Le même fichier, sans l'écoute comme à l'antenne, joue en entier, à plein volume
		Étant donné un fichier de 10 secondes, joué à l'antenne de 2 à 8 secondes, avec des fondus de 2 secondes
		Quand le lecteur est en lecture
		Alors le lecteur joue à 0 seconde
		Et la lecture est à 100 % de son volume
		Quand la lecture arrive à 9 secondes
		Alors le lecteur est en lecture, sans erreur

	Scénario: Une adresse qui ne donne aucun son laisse la place à celle de secours, et la fenêtre le dit
		Étant donné un flux à l'adresse « https://un.exemple/direct », de secours « https://deux.exemple/direct »
		Quand le lecteur est en lecture
		Et la lecture échoue : « Not Found », réponse « HTTP 404 Not Found »
		Alors le lecteur est en lecture, sans erreur
		Et la dernière lecture joue « https://deux.exemple/direct »
		Et le lecteur annonce « Adresse de secours jouée : https://deux.exemple/direct (https://un.exemple/direct : HTTP 404 Not Found) »
		Quand la lecture échoue : « Forbidden », réponse « HTTP 403 Forbidden »
		Alors le lecteur est à l'arrêt, sur l'erreur « connexion à https://deux.exemple/direct impossible : HTTP 403 Forbidden »

	Scénario: Relancé après cet échec, le lecteur repart de la première adresse
		Étant donné un flux à l'adresse « https://un.exemple/direct », de secours « https://deux.exemple/direct »
		Quand le lecteur est en lecture
		Et la lecture échoue : « Not Found », réponse « HTTP 404 Not Found »
		Et la lecture échoue : « Forbidden », réponse « HTTP 403 Forbidden »
		Et le lecteur est en lecture
		Alors la dernière lecture joue « https://un.exemple/direct »
		Et le lecteur n'annonce rien

	Scénario: Un flux qui a déjà donné du son ne passe pas à l'adresse de secours
		Étant donné un flux à l'adresse « https://un.exemple/direct », de secours « https://deux.exemple/direct »
		Quand le lecteur est en lecture
		Et la lecture arrive à 3 secondes
		Et la lecture échoue : « Gone », réponse « HTTP 410 Gone »
		Alors 1 lecture a été ouverte
		Et le lecteur est à l'arrêt, sur l'erreur « connexion à https://un.exemple/direct impossible : HTTP 410 Gone »

	Scénario: Une antenne sans port de monitoring dit pourquoi elle ne s'écoute pas
		Étant donné l'antenne d'une sortie ALSA, sans boucle
		Quand le lecteur est lancé
		Alors aucune lecture n'a été ouverte
		Et le lecteur est à l'arrêt, sur une erreur

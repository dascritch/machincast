# language: fr
Fonctionnalité: Règles du test d'un flux
	En tant que programmateur musical,
	je veux savoir si un flux répond, et sinon pourquoi,
	afin de ne pas programmer un flux muet.

	https://github.com/dascritch/machincast/issues/1015 : ces règles se vérifient sans GStreamer ni réseau, sur
	un flux en mémoire. sound_card.feature les montre dans la fiche, sur un vrai serveur de flux.

	Contexte:
		Étant donné un test de flux, sur un flux en mémoire

	Plan du scénario: Une seconde de son prouve que le flux répond ; le verdict dit ce qu'on sait du flux
		Quand le test est lancé sur « https://flux.exemple/direct »
		Et le flux a donné 0,9 seconde de son, de type <type>, à <débit>
		Alors le test est en cours
		Quand le flux a donné 1 seconde de son, de type <type>, à <débit>
		Alors le flux répond : « <détail> »
		Et le test est fini, sa connexion fermée

		Exemples:
			| type         | débit         | détail                                              |
			| « AAC »      | 128000 bit/s  | du son arrive, en AAC à 128 kbit/s.                 |
			| « AAC »      | débit inconnu | du son arrive, en AAC à débit inconnu.              |
			| inconnu      | 96000 bit/s   | du son arrive, de type inconnu à 96 kbit/s.         |
			| inconnu      | débit inconnu | du son arrive, de type inconnu à débit inconnu.     |

	Scénario: Sans une seconde de son au bout du délai, le flux ne répond pas
		Quand le test est lancé sur « https://flux.exemple/direct »
		Et le flux a donné 0,5 seconde de son, de type inconnu, à débit inconnu
		Et le délai du test est passé
		Alors le flux ne répond pas : « le son n'arrive pas en 10 s. »
		Et le test est fini, sa connexion fermée

	Scénario: Un flux qui s'arrête sur une erreur ne répond pas, et dit pourquoi
		Quand le test est lancé sur « https://flux.exemple/direct »
		Et le flux s'arrête sur l'erreur « Service indisponible. »
		Alors le flux ne répond pas : « Service indisponible. »
		Et le test est fini, sa connexion fermée

	Scénario: Une adresse refusée ne lance rien
		Quand le test est lancé sur « pas une adresse »
		Alors le flux ne répond pas : « « pas une adresse » n'est pas une adresse. »
		Et aucun flux n'a été écouté

	Scénario: Un test arrêté ferme sa connexion, sans verdict
		Quand le test est lancé sur « https://flux.exemple/direct »
		Et le test est arrêté
		Alors le test est fini, sa connexion fermée
		Et le test n'a rendu aucun verdict

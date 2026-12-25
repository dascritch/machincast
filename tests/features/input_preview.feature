# language: fr
Fonctionnalité: Règles de la pré-écoute d'une entrée audio
	En tant que technicien d'antenne,
	je veux savoir pourquoi la pré-écoute d'une entrée s'arrête,
	afin de distinguer un câble débranché d'un studio silencieux.

	https://github.com/dascritch/machincast/issues/1015 : ces règles se vérifient sans GStreamer, sur une lecture en
	mémoire. input_monitoring.feature montre la pré-écoute d'une entrée dans les Paramètres du service.

	Contexte:
		Étant donné un poste dont la seule entrée audio est « studio »

	Scénario: Une entrée s'écoute jusqu'à ce qu'on l'arrête
		Quand la pré-écoute de l'entrée « studio » est lancée
		Alors la pré-écoute de l'entrée dure
		Quand la pré-écoute de l'entrée est arrêtée
		Alors la pré-écoute de l'entrée est finie, sans rien dire

	Plan du scénario: Une pré-écoute que l'entrée interrompt s'arrête et dit pourquoi
		Quand la pré-écoute de l'entrée « studio » est lancée
		Et l'entrée <incident>
		Alors la pré-écoute de l'entrée est finie, et dit « <message> »

		Exemples:
			| incident                                      | message                                       |
			| se ferme                                      | Pré-écoute arrêtée : l'entrée s'est fermée.   |
			| échoue sur l'erreur « Périphérique disparu. » | Pré-écoute arrêtée : Périphérique disparu.    |

	Scénario: Une entrée introuvable ne lance rien
		Quand la pré-écoute de l'entrée « régie » est lancée
		Alors la pré-écoute de l'entrée est refusée : « Introuvable : le poste ne voit pas cette entrée audio. »

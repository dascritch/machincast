# language: fr
Fonctionnalité: Fenêtre de pré-écoute et ses paramètres fins, sans base de données
	En tant que programmateur,
	je veux savoir pourquoi un sonore ne se pré-écoute pas, et retrouver ce que j'ai réglé,
	afin de ne pas croire un fichier abîmé quand c'est la base qui ne répond plus.

	https://github.com/dascritch/machincast/issues/1159. La fenêtre et son tableau lisent la base par deux
	ports, machincast.interface.preview_repository et machincast.interface.fine_settings_repository : ces scénarios leur en
	donnent les doublures, et celles des ports du son. Leur suite, sur la base de test, est dans preview.feature et
	fine_settings.feature.

	Contexte:
		Étant donné un fichier « Neige » de 60 secondes, aux fondus de 3 s et de 2 s, à pré-écouter

	Scénario: Un fichier se montre avec sa frise et ses paramètres fins
		Quand la fenêtre pré-écoute « Neige »
		Alors la fenêtre a pour titre « Pré-écoute : Neige », et sa frise un fondu de 3 s au début et de 2 s à la fin
		Et les paramètres fins de lecture sont ouverts à la saisie

	Scénario: Le stream d'un feed garde son authentification, sa mémoire tampon et ses adresses de secours
		Étant donné le stream « Direct » d'un feed, à pré-écouter
		Quand la fenêtre pré-écoute « Direct »
		Alors le lecteur reçoit l'adresse, l'authentification, la mémoire tampon et l'adresse de secours du feed
		Et les paramètres fins de lecture sont grisés

	Scénario: Sans la base, la fenêtre dit pourquoi elle ne joue rien
		Étant donné la base ne répond plus à la pré-écoute
		Quand la fenêtre pré-écoute « Neige »
		Alors la fenêtre dit « Lecture impossible : connexion perdue »
		Et les paramètres fins de lecture sont grisés
		Quand la base répond de nouveau à la pré-écoute
		Et la fenêtre pré-écoute « Neige »
		Alors la fenêtre ne dit plus rien
		Et les paramètres fins de lecture sont ouverts à la saisie

	Scénario: Un fondu changé s'enregistre seul, et ne sera plus changé par l'indexeur
		Quand la fenêtre pré-écoute « Neige »
		Et je règle le fondu de fin à 4 s, puis je quitte le tableau
		Alors seul le fondu de fin de « Neige » est enregistré, à 4 s, et saisi à la main

	Scénario: Revenir aux valeurs automatiques rend les silences à l'indexeur
		Étant donné le début joué de « Neige » saisi à la main
		Quand la fenêtre pré-écoute « Neige »
		Et je demande les valeurs automatiques de la lecture
		Alors le début joué de « Neige » n'est plus saisi à la main, et son audit est demandé

	# ─── Pré-écouter ne règle rien (https://github.com/dascritch/machincast/issues/1222) ───

	Plan du scénario: Pré-écouter un sonore sans toucher à ses paramètres fins n'enregistre rien
		Étant donné « Neige » a un fondu de début <fondu> et un silence de début <silence>
		Et le fondu par défaut des paramètres du service est <défaut>
		Quand la fenêtre pré-écoute « Neige »
		Et <geste>
		Alors rien n'est enregistré pour « Neige »

		Exemples:
			| fondu     | silence   | défaut    | geste                              |
			| non réglé | de 1 s    | non réglé | je ferme la fenêtre de pré-écoute  |
			| non réglé | de 1 s    | non réglé | la fenêtre passe à un autre sonore |
			| non réglé | de 1 s    | de 2 s    | je ferme la fenêtre de pré-écoute  |
			| de 0 s    | de 1 s    | de 2 s    | je ferme la fenêtre de pré-écoute  |
			| de 3 s    | de 0 s    | non réglé | je ferme la fenêtre de pré-écoute  |
			| de 3 s    | de 0,04 s | non réglé | je ferme la fenêtre de pré-écoute  |
			| de 3 s    | non réglé | non réglé | je ferme la fenêtre de pré-écoute  |

	Plan du scénario: Décocher un fondu l'enregistre à zéro, qu'il soit réglé ou non
		Étant donné « Neige » a un fondu de début <fondu> et un silence de début de 1 s
		Et le fondu par défaut des paramètres du service est de 2 s
		Quand la fenêtre pré-écoute « Neige »
		Et je clique sur la case du fondu de début
		Et je ferme la fenêtre de pré-écoute
		Alors le fondu de début de « Neige » est enregistré de 0 s, saisi à la main

		Exemples:
			| fondu     |
			| non réglé |
			| de 3 s    |

	Scénario: Cocher un fondu nul et non réglé ouvre aussitôt sa durée à la saisie
		Étant donné « Neige » a un fondu de début non réglé et un silence de début de 1 s
		Et le fondu par défaut des paramètres du service est non réglé
		Quand la fenêtre pré-écoute « Neige »
		Et je clique sur la case du fondu de début
		Alors la durée du fondu de début est ouverte à la saisie

	Plan du scénario: « Valeurs défaut » rend les fondus à la banque et à la configuration
		Étant donné « Neige » a un fondu de début <fondu> et un silence de début de 1 s
		Et le fondu par défaut des paramètres du service est de 2 s
		Quand la fenêtre pré-écoute « Neige »
		Et je demande les durées par défaut des fondus
		Alors le tableau montre un fondu de début de 2 s, en auto
		Quand je ferme la fenêtre de pré-écoute
		Alors le fondu de début de « Neige » n'est plus réglé

		Exemples:
			| fondu  |
			| de 0 s |
			| de 3 s |

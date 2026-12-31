# language: fr
Fonctionnalité: Le plugin virtuel « crossfades » : essayer un enchaînement
	En tant que technicien radio,
	je veux n'offrir l'onglet Enchaînements qu'à la radio qui s'en sert,
	afin de garder une interface simple.

	https://github.com/dascritch/machincast/issues/1006. Le plugin n'a pas de code : la fonction reste dans le cœur. Ce que
	fait l'onglet est dans tests/features/transitions.feature.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »

	Scénario: Sans le plugin, l'onglet Enchaînements n'est pas offert
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » n'offre pas l'entrée « Ouvrir l'onglet Enchaînements »
		Et le manifest du plugin « crossfades » est virtuel

	Scénario: Sans le plugin, un onglet Enchaînements retenu n'est pas rouvert
		Étant donné les onglets retenus « transitions »
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre n'a pas d'onglet « Enchaînements »

	Scénario: Avec le plugin, un onglet Enchaînements retenu est rouvert
		Étant donné que le plugin « crossfades » est activé
		Et les onglets retenus « transitions »
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a un onglet « Enchaînements »

	Scénario: L'écoute d'un enchaînement et la pré-écoute s'arrêtent l'une l'autre
		Étant donné que le plugin « crossfades » est activé
		Et le fichier « sain.flac » en base
		Quand la fenêtre de l'interface s'ouvre
		Et ce sonore se joue dans la fenêtre de pré-écoute
		Et l'onglet Enchaînements, ouvert par le menu « Affichage », joue son enchaînement
		Alors la fenêtre de pré-écoute est arrêtée
		Quand ce sonore se joue dans la fenêtre de pré-écoute
		Alors l'onglet Enchaînements est arrêté

	Plan du scénario: L'onglet s'écoute sur la sortie choisie dans la fenêtre de pré-écoute, ouvert avant ou après ce choix
		https://github.com/dascritch/machincast/issues/1279
		Étant donné que le plugin « crossfades » est activé
		Quand la fenêtre de l'interface s'ouvre
		Et <premier>
		Et <second>
		Et l'onglet Enchaînements, ouvert par le menu « Affichage », joue son enchaînement
		Alors l'enchaînement joue sur la sortie « casque-usb »

		Exemples:
			| premier                                                            | second                                                             |
			| l'onglet Enchaînements s'ouvre                                     | la sortie « casque-usb » est choisie dans la fenêtre de pré-écoute |
			| la sortie « casque-usb » est choisie dans la fenêtre de pré-écoute | l'onglet Enchaînements s'ouvre                                     |

	Scénario: Un sonore de la base s'essaie avec les réglages de sa banque
		Étant donné que le plugin « crossfades » est activé
		Et le fichier « sain.flac » en base
		Et la banque « Jingles », qui lui impose un crossfade de début de 2 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et ce sonore est choisi pour l'entrant de l'onglet Enchaînements
		Alors l'entrant propose « Réglages du sonore », « Réglages de la banque « Jingles » », « Réglages par défaut »

	Scénario: Un crossfade par défaut se change sans administrateur ni redémarrage, et la diffusion le prend en marche
		Étant donné que le plugin « crossfades » est activé
		Quand la fenêtre de l'interface s'ouvre
		Et un crossfade de début de 4 secondes est enregistré par défaut depuis l'onglet Enchaînements
		Alors le fichier de configuration donne un crossfade de début par défaut de 4 secondes, et garde le reste
		Et Machin player a reçu la demande d'un crossfade de début par défaut de 4 secondes
		Et aucun administrateur n'est demandé, et systemctl n'est pas appelé

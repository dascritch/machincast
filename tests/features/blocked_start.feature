# language: fr
Fonctionnalité: Un sonore bloqué à son démarrage finit par s'entendre
	En tant que responsable de l'antenne,
	je veux que chaque lecteur relance de lui-même un sonore qui ne démarre pas,
	afin qu'aucun ne reste muet sans que personne le voie.

	https://github.com/dascritch/machincast/issues/1212. Sur un poste très chargé, playbin3 ne branche parfois jamais de
	décodeur, sans erreur ni son. La sortie factice retient ici tout ce qui lui arrive, et ce blocage ne cesse que si le
	lecteur repart de zéro. Le reste est réel : GStreamer, le fichier et le code de l'antenne ou de la pré-écoute.
	code_rules.feature tient la liste des modules que ces exemples doivent couvrir.

	Plan du scénario: Bloqué à son premier démarrage, un sonore est relancé une fois et joue jusqu'à sa fin
		Étant donné <lecteur>, dont le premier démarrage se bloque
		Quand le sonore « sain.flac » y démarre
		Et 1,9 seconde passe
		Alors aucune relance n'est notée au journal
		Quand 0,1 seconde passe
		Alors le sonore joue jusqu'à sa fin
		Et une relance est notée au journal

		Exemples:
			| lecteur       |
			| l'antenne     |
			| la pré-écoute |

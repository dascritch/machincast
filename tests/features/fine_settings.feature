# language: fr
Fonctionnalité: Paramètres fins de lecture dans la pré-écoute
	En tant que technicien radio,
	je veux régler les fondus d'un sonore pendant que je l'écoute, avec des curseurs sur sa frise et un tableau,
	afin de caler son fade-in et son fade-out sans ouvrir sa fiche.

	https://github.com/dascritch/machincast/issues/823. Sous la frise de la fenêtre de pré-écoute, un tableau
	« Paramètres fins de lecture », replié, a pour colonnes le début (fade-in) et la fin (fade-out), et pour lignes la
	lecture (début et fin détectés), le fade (coché : crossfade non nul), le fade avec son auto (coché : crossfade non réglé à la
	main, ce qui grise le point, la position et la durée), le point de fade, la position du fade et sa durée. Un fade décoché grise les cellules dessous. La frise suit
	chaque changement, avant tout enregistrement, et deux curseurs, la fin du fade-in et le début du fade-out, se
	glissent sur elle. Il n'a pas de bouton « Enregistrer » : les réglages changés s'enregistrent quand la souris quitte le
	tableau, avant de passer à un autre sonore et à la fermeture de la fenêtre ; les crossfades et les silences sont des
	colonnes, les points et les positions des properties. L'écoute comme à l'antenne suit les réglages aussitôt, sans
	recharger la pré-écoute. « Revenir aux précédents réglages » remet ceux de l'ouverture.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-20 19:10:00 »
		Et le sonore « Respiration » de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin

	Scénario: « Écouter comme à l'antenne » est cochée à l'ouverture, et le bouton du tableau est à sa gauche
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors « Écouter comme à l'antenne » est cochée dans la pré-écoute
		Et le bouton du tableau des paramètres fins est juste à gauche de « Écouter comme à l'antenne »

	Scénario: Le tableau est replié, puis se déplie, et montre les réglages du sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors le tableau des paramètres fins est replié
		Quand je déplie le tableau des paramètres fins
		Alors le tableau des paramètres fins montre le fade-in coché de 0,2 s, et le fade-out coché de 0,3 s
		Et le tableau des paramètres fins montre le fade auto décoché des deux côtés

	Scénario: Décocher le fade grise les cellules dessous, et la frise perd ce fondu
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je décoche le fade-in du tableau des paramètres fins
		Alors les cellules du fade-in du tableau des paramètres fins sont grisées
		Et le fade auto du fade-in du tableau des paramètres fins est grisé
		Et la frise de la pré-écoute montre les zones « silence de début », « fondu de sortie », « silence de fin »

	Scénario: Cocher le fade auto grise le point, la position et la durée de sa colonne, mais pas l'autre
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je coche le fade auto du fade-out du tableau des paramètres fins
		Alors les cellules du fade-out du tableau des paramètres fins sont grisées
		Et le fade auto du fade-out du tableau des paramètres fins n'est pas grisé
		Et les cellules du fade-in du tableau des paramètres fins ne sont pas grisées

	Scénario: La durée d'un fade ne dépasse jamais 10 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Alors la durée la plus longue du tableau des paramètres fins est de 10 s

	Scénario: Changer la durée du fade-out, avant d'enregistrer, change la frise sans toucher la base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle la durée du fade-out du tableau des paramètres fins à 0,5 s
		Alors la frise de la pré-écoute a un fade-out de 0,5 s
		Et le sonore « Respiration » a toujours un crossfade de fin de 0,3 s en base

	Scénario: Quand la souris quitte le tableau, il écrit les crossfades et le point du fade-in
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle la durée du fade-out du tableau des paramètres fins à 0,5 s
		Et je règle le point du fade-in du tableau des paramètres fins à 1,0 s
		Et la souris quitte le tableau des paramètres fins
		Alors le sonore « Respiration » a un crossfade de fin de 0,5 s en base, saisi à la main
		Et le sonore « Respiration » a un point de fade-in à 1 s en base

	Scénario: Sans changement, le tableau n'écrit rien quand la souris le quitte
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et la souris quitte le tableau des paramètres fins
		Alors le sonore « Respiration » n'a aucun champ saisi à la main

	Plan du scénario: Pré-écouter un sonore sans toucher à ses paramètres fins n'enregistre rien
		https://github.com/dascritch/machincast/issues/1222

		Étant donné le crossfade de début de « Respiration » est <crossfade> en base, et son silence de début <silence>
		Quand la fenêtre de l'interface s'ouvre
		Et le crossfade de début par défaut des paramètres du service est <défaut>
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je ferme la fenêtre de pré-écoute
		Alors le sonore « Respiration » n'a aucun champ saisi à la main

		Exemples:
			| crossfade | silence   | défaut    |
			| non réglé | de 0,5 s  | non réglé |
			| non réglé | de 0,5 s  | de 1 s    |
			| de 0 s    | de 0,5 s  | de 1 s    |
			| de 0,2 s  | de 0 s    | non réglé |
			| de 0,2 s  | de 0,04 s | non réglé |
			| de 0,2 s  | non réglé | non réglé |

	Plan du scénario: Décocher un fade l'enregistre à zéro, qu'il soit réglé ou non
		Étant donné le crossfade de début de « Respiration » est <crossfade> en base, et son silence de début de 0,5 s
		Quand la fenêtre de l'interface s'ouvre
		Et le crossfade de début par défaut des paramètres du service est de 1 s
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je décoche le fade-in du tableau des paramètres fins
		Et je ferme la fenêtre de pré-écoute
		Alors le crossfade de début de « Respiration » est de 0 s en base

		Exemples:
			| crossfade |
			| non réglé |
			| de 0,2 s  |

	Scénario: « Valeurs défaut » rend un fade décoché à la banque et à la configuration
		Étant donné le crossfade de début de « Respiration » est de 0 s en base, et son silence de début de 0,5 s
		Quand la fenêtre de l'interface s'ouvre
		Et le crossfade de début par défaut des paramètres du service est de 1 s
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je demande les durées par défaut du tableau des paramètres fins
		Alors le fade-in du tableau des paramètres fins est coché, en auto, de 1,0 s
		Quand je ferme la fenêtre de pré-écoute
		Alors le crossfade de début de « Respiration » est non réglé en base

	Scénario: La pré-écoute écoute comme à l'antenne le plan réglé, avant même qu'il soit enregistré
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle la durée du fade-out du tableau des paramètres fins à 0,5 s
		Alors le lecteur de la pré-écoute a le plan de la frise

	Scénario: Passer à un autre sonore enregistre les réglages changés
		Étant donné le sonore « Autre » de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, retirés à l'antenne, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle la durée du fade-out du tableau des paramètres fins à 0,5 s
		Et j'ouvre la fiche du sonore « Autre »
		Et je clique sur « Pré-écoute… »
		Alors le sonore « Respiration » a un crossfade de fin de 0,5 s en base, saisi à la main

	Scénario: « Revenir aux précédents réglages » relit la base
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle la durée du fade-out du tableau des paramètres fins à 0,5 s
		Et je clique sur « Revenir aux précédents réglages » dans le tableau des paramètres fins
		Alors le tableau des paramètres fins montre le fade-in coché de 0,2 s, et le fade-out coché de 0,3 s

	Scénario: Glisser le curseur de fin du fade-in sur la frise règle son point
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Alors la frise de la pré-écoute a les curseurs « start », « fade_in », « fade_out » et « end »
		Quand je glisse le curseur « fin du fade-in » de la frise de la pré-écoute à 1,0 s
		Alors le point du fade-in du tableau des paramètres fins est de 1,0 s
		Et la frise de la pré-écoute a un fade-in qui finit à 1,0 s

	Scénario: Un stream n'a pas de réglages fins
		Étant donné un serveur de flux local, avec le flux « direct » en ligne
		Et le stream « Radio » à l'adresse du flux « direct »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Radio »
		Et je clique sur « Pré-écoute… »
		Alors le tableau des paramètres fins est grisé

	Scénario: Les débuts et fins joués réglés à la main dans la fiche sont ceux de la pré-écoute comme à l'antenne
		Étant donné que le sonore « Respiration » a son début joué réglé à la main à 0,8 s et sa fin jouée à 0,7 s
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors la partie jouée de la pré-écoute va de 0,8 s à 1,3 s

	Scénario: Les curseurs « Début » et « Fin » de la frise règlent les silences de la ligne Lecture
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Alors la frise de la pré-écoute a les curseurs « start », « fade_in », « fade_out » et « end »
		Quand je glisse le curseur « start » de la frise à 0,8 s
		Et je glisse le curseur « end » de la frise à 1,2 s
		Alors le tableau des paramètres fins montre les silences de 0,8 s et 0,8 s
		Et la partie jouée de la pré-écoute va de 0,8 s à 1,2 s

	Scénario: Passer la souris sur le tableau ne change pas des valeurs plus fines que ses dixièmes de seconde
		Étant donné le sonore « Respiration » a son début joué réglé à la main à 0,234 s et sa fin jouée à 0,321 s
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et la souris quitte le tableau des paramètres fins
		Alors le sonore « Respiration » garde son début joué à 0,234 s et sa fin jouée à 0,321 s

	Scénario: Un sonore fourni par une banque qui retire les silences est joué sans eux dans la pré-écoute
		Étant donné que le sonore « Respiration » ne retire pas ses silences, mais sa banque « Archives » le fait
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors la partie jouée de la pré-écoute va de 0,3 s à 1,8 s

	Scénario: Une banque qui retire les silences donne à la frise de la fiche les mêmes curseurs que la pré-écoute
		Étant donné que le sonore « Respiration » ne retire pas ses silences, mais sa banque « Archives » le fait
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors la frise de la fiche du sonore et celle de la pré-écoute ont les mêmes curseurs

	Scénario: La case « Toujours jouer sans les silences en début et en fin » est juste au-dessus du tableau et règle le sonore
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Alors la case « Toujours jouer sans les silences en début et en fin » est cochée au-dessus du tableau des paramètres fins
		Quand je décoche « Toujours jouer sans les silences en début et en fin » dans la pré-écoute
		Alors la partie jouée de la pré-écoute va de 0,0 s à 2,0 s
		Quand la souris quitte le tableau des paramètres fins
		Alors le sonore « Respiration » ne retire plus ses silences

	Scénario: La fiche du sonore se met à jour à la fermeture de la pré-écoute
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle le silence de début du tableau des paramètres fins à 0,8 s
		Et la souris quitte le tableau des paramètres fins
		Alors la fiche du sonore « Respiration » montre encore un début détecté de 0,5 s
		Quand je ferme la fenêtre de pré-écoute
		Alors la fiche du sonore « Respiration » montre un début détecté de 0,8 s

	Scénario: La fiche du sonore se met à jour quand le focus revient sur la fenêtre principale
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle le silence de début du tableau des paramètres fins à 0,8 s
		Et la souris quitte le tableau des paramètres fins
		Quand le focus revient sur la fenêtre principale
		Alors la fiche du sonore « Respiration » montre un début détecté de 0,8 s

	# https://github.com/dascritch/machincast/issues/939
	Scénario: Une ré-analyse du sonore grise le tableau et verrouille les curseurs, avec une pastille, jusqu'à la fin de l'audit
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et je règle le silence de début du tableau des paramètres fins à 0,8 s
		Et la souris quitte le tableau des paramètres fins
		Alors le tableau des paramètres fins n'est pas verrouillé
		Quand j'appuie sur « Valeurs auto » de la ligne Lecture du tableau des paramètres fins
		Alors le tableau des paramètres fins est grisé, avec la pastille « Un instant, recalculs en cours »
		Et les curseurs de la frise de la pré-écoute ne se prennent pas
		Quand l'audit complet du sonore se termine
		Alors le tableau des paramètres fins n'est pas verrouillé
		Et le tableau des paramètres fins montre les silences de 0,5 s et 0,5 s
		Et les curseurs de la frise de la pré-écoute se prennent

	Scénario: Un appui sur « Valeurs auto » d'une autre ligne ne verrouille rien
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Et je déplie le tableau des paramètres fins
		Et j'appuie sur « Valeurs auto » de la ligne Point de fade du tableau des paramètres fins
		Alors le tableau des paramètres fins n'est pas verrouillé

	# La fiche du sonore et la pré-écoute posent les mêmes curseurs, gain appliqué compris.
	Scénario: Un gain appliqué décale les pics : la frise de la fiche a les mêmes curseurs que la pré-écoute
		Étant donné que le sonore « Respiration » a des crêtes de fin à -12 dB, et un gain appliqué de 5 dB
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors la frise de la fiche du sonore et celle de la pré-écoute ont les mêmes curseurs
		Et le curseur « fade_out » de la frise de la pré-écoute est après 1,50 s

	Scénario: Les positions propres des fondus sont celles de la frise de la fiche comme de la pré-écoute
		Étant donné que le sonore « Respiration » a pour positions de fondus « starts » et « ends »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Respiration »
		Et je clique sur « Pré-écoute… »
		Alors la frise de la fiche du sonore et celle de la pré-écoute ont les mêmes curseurs

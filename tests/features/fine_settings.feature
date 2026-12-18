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
		Alors la frise de la pré-écoute a les curseurs « fin du fade-in » et « début du fade-out »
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

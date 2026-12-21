# language: fr
Fonctionnalité: Machin player prioritaire
	En tant que responsable de l'antenne,
	je veux que Machin player passe devant les tâches de fond de MachinCast,
	afin qu'une indexation exigeante ne fasse jamais attendre l'antenne sur un poste de faible capacité.

	https://github.com/dascritch/machincast/issues/514. Installé en service, les unités systemd règlent les priorités
	(tests/features/installation.feature) : Machin player et le PipeWire du service devant, l'indexation et les tâches
	régulières derrière. Hors de systemd, Machin indexer s'efface lui-même, y compris quand Machin player le lance pour
	analyser un sonore : sans cela, il hériterait de sa priorité.

	Scénario: Machin indexer lancé en commande passe en tâche de fond
		Quand Machin indexer est lancé en commande, d'une gentillesse de 0
		Alors Machin indexer tourne d'une gentillesse de 10, ses entrées-sorties en classe « idle »

	Scénario: Machin indexer lancé plus gentil encore le reste
		Quand Machin indexer est lancé en commande, d'une gentillesse de 15
		Alors Machin indexer tourne d'une gentillesse de 15, ses entrées-sorties en classe « idle »

	Scénario: Machin indexer appelé depuis Python, par les scénarios, ne change pas la priorité de son processus
		Quand Machin indexer est appelé depuis Python avec ses arguments
		Alors le processus garde sa gentillesse et sa classe d'entrées-sorties

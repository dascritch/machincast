# language: fr
Fonctionnalité: Un écran fermé ne s'efface que dans le fil de l'interface (https://github.com/dascritch/machincast/issues/1140)
	En tant qu'animateur,
	je veux que l'interface ne s'arrête jamais d'un coup,
	afin de garder mes fiches ouvertes et de surveiller l'antenne.

	Scénario: Un autre fil qui travaille n'efface pas un écran fermé
		Étant donné l'interface, qui ramasse ses objets dans son fil
		Et un écran fermé, avec son minuteur
		Quand un autre fil crée 100000 objets
		Alors aucun ramassage n'a eu lieu dans un autre fil
		Et l'écran fermé s'efface dans le fil de l'interface

	Scénario: L'interface coupe le ramassage automatique dès son lancement
		Quand un programme crée l'application de l'interface
		Alors le ramassage automatique y est coupé

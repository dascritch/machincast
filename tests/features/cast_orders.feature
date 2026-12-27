# language: fr
Fonctionnalité: L'interface donne des ordres à Machin cast (https://github.com/dascritch/machincast/issues/1153)
	En tant que technicien radio,
	je veux que ce que je commande dans l'interface soit fait par Machin cast, sous son compte et avec ses droits,
	afin qu'un essai prouve ce que fera l'envoi.

	Contexte:
		Étant donné Machin cast, qui reçoit les ordres
		Et un plugin « facteur », qui rend la lettre qu'il reçoit

	Scénario: Le plugin nommé suit l'ordre, et sa réponse revient
		Quand j'ordonne à « facteur » de porter « bonjour »
		Alors la réponse est « bonjour, portée »
		Et rien de ce que le plugin a reçu ne peut être changé

	Scénario: Une longue lettre passe en entier
		Quand j'ordonne à « facteur » de porter 3000000 lettres « é »
		Alors la réponse a 3000008 caractères

	Scénario: Un plugin que Machin cast n'a pas chargé se dit
		Quand j'ordonne à « pigeon » de porter « bonjour »
		Alors l'ordre n'est pas suivi : « le plugin « pigeon » n'est pas chargé par Machin cast : l'activer, puis relancer la diffusion »

	Scénario: Un plugin qui échoue se dit, et l'ordre suivant est suivi
		Quand j'ordonne à « facteur » de porter « rien »
		Alors l'ordre n'est pas suivi : « le plugin « facteur » a échoué, le journal de Machin cast dit pourquoi »
		Quand j'ordonne à « facteur » de porter « bonjour »
		Alors la réponse est « bonjour, portée »

	Scénario: Un ordre qui dure ne retient pas le suivant
		Étant donné un premier ordre, que le plugin n'a pas fini de suivre
		Quand j'ordonne à « facteur » de porter « bonjour »
		Alors la réponse est « bonjour, portée »
		Et le premier ordre est suivi à son tour

	Scénario: Des octets illisibles ont leur réponse, et n'arrêtent rien
		Quand des octets illisibles arrivent sur la socket des ordres
		Alors l'ordre n'est pas suivi : « ordre illisible »
		Quand j'ordonne à « facteur » de porter « bonjour »
		Alors la réponse est « bonjour, portée »

	Scénario: Sans Machin cast, l'ordre n'est pas suivi
		Quand Machin cast s'arrête
		Et j'ordonne à « facteur » de porter « bonjour »
		Alors l'ordre n'est pas suivi : « Machin cast ne tourne pas : lancer la diffusion »
		Et la socket des ordres a disparu

	Scénario: La socket est réservée au compte, et remplace celle d'un arrêt brutal
		Alors la socket des ordres est au mode « 600 »
		Quand Machin cast est tué, puis relancé
		Et j'ordonne à « facteur » de porter « bonjour »
		Alors la réponse est « bonjour, portée »

	Scénario: Dans le répertoire du service, la socket est à son groupe
		Quand Machin cast est relancé dans le répertoire du service
		Alors la socket des ordres est au mode « 660 »

	Scénario: Une socket qui ne s'ouvre pas n'empêche pas de suivre l'antenne
		Quand Machin cast est relancé où il ne peut pas ouvrir sa socket
		Alors il continue, et le journal dit « les ordres de l'interface ne peuvent être reçus »

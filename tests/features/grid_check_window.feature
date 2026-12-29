# language: fr
Fonctionnalité: Fenêtre « Vérifier la grille », sans base de données
	En tant que programmateur,
	je veux que les restes périmés se retirent tous ensemble, ceux des plugins compris,
	afin de ne jamais laisser une grille à moitié nettoyée.

	https://github.com/dascritch/machincast/issues/1159. La fenêtre lit la base par un port,
	machincast.interface.grid_check_repository, et interroge les plugins sans voir la connexion : ces scénarios lui donnent
	la doublure du premier, et une fonction pour les seconds. Son entrée de menu, sur la base de test, est dans
	grid_check.feature.

	Contexte:
		Étant donné la vérification de la grille le lundi « 2026-10-19 12:00 », de l'émission « Débat » du lundi
		Et la session de « Débat » annulée le « 2026-10-20 »
		Et la session de « Débat » annulée le « 2026-10-26 »

	Scénario: Les restes de la base, puis ceux des plugins, se montrent et se retirent ensemble
		Étant donné un plugin qui signale le reste « Choix oublié »
		Quand la fenêtre de vérification de la grille s'ouvre
		Alors elle montre les restes « Session annulée du 20/10/2026 de « Débat », qui n'a plus de session ce jour-là » et « Choix oublié »
		Quand je les retire
		Alors elle ne montre plus aucun reste, et la grille est à relire
		Et il ne reste d'annulée que la session du « 2026-10-26 »

	Scénario: Un reste de plugin qui ne se retire pas laisse tous les autres
		Étant donné un plugin qui signale le reste « Choix oublié », impossible à retirer
		Quand la fenêtre de vérification de la grille s'ouvre
		Et je les retire, ce qui échoue
		Alors les sessions du « 2026-10-20 » et du « 2026-10-26 » sont toujours annulées, et la grille n'est pas à relire

	Scénario: Un plugin qui répond autre chose est laissé, et le journal le dit
		Étant donné un plugin qui répond n'importe quoi
		Quand la fenêtre de vérification de la grille s'ouvre
		Alors elle montre les restes « Session annulée du 20/10/2026 de « Débat », qui n'a plus de session ce jour-là »
		Et le journal dit « plugin « essai » : une liste de restes de la grille est attendue »

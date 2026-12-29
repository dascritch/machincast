# language: fr
Fonctionnalité: Écran de la simulation, sans base de données
	En tant que programmateur,
	je veux lire ma simulation même quand la base ne répond plus,
	afin de ne pas perdre une simulation déjà faite.

	https://github.com/dascritch/machincast/issues/1159. L'écran lit la base par un port,
	machincast.interface.simulated_events_repository : ces scénarios lui en donnent la doublure. Son onglet, dans la fenêtre
	de l'interface et sur la base de test, est dans le plugin « simulation ».

	Contexte:
		Étant donné l'événement « Débat » en base, pour l'écran de la simulation

	Scénario: Un passage simulé mène à son événement, s'il est en base
		Quand l'écran de la simulation lit un passage de « Débat » et un autre de « Essai »
		Alors le passage de « Débat » mène à son événement
		Et le passage de « Essai » ne mène à rien

	Scénario: Sans la base, les passages simulés se montrent quand même, et le journal dit la panne
		Étant donné la base ne répond plus à l'écran de la simulation
		Quand l'écran de la simulation lit un passage de « Débat » et un autre de « Essai »
		Alors le passage de « Débat » ne mène à rien
		Et le journal dit « liste des événements illisible : connexion perdue »

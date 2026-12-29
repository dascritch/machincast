# language: fr
Fonctionnalité: Fiche d'une banque, sans base de données
	En tant que programmateur de l'antenne,
	je veux que la fiche garde les sonores qu'une indexation ajoute pendant que je la modifie,
	afin de ne jamais vider une banque en changeant son nom.

	https://github.com/dascritch/machincast/issues/1159. La fiche lit et écrit la base par ses ports,
	machincast.interface.banks_repository, bank_sounds_repository et sound_states_repository : ces scénarios lui en
	donnent les doublures. La fiche, dans la fenêtre de l'interface et sur la base de test, est dans bank_card.feature.

	Contexte:
		Étant donné en mémoire, la banque « Titres », de « Neige », « Pluie », « Vent »
		Et en mémoire, le sonore « Soleil », dans aucune banque

	Scénario: Changer le nom d'une banque ne réécrit pas ses sonores
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et je nomme la banque « Titres du soir » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire de la banque
		Alors la banque « Titres du soir » a en mémoire « Neige », « Pluie », « Vent »
		Et les sonores de la banque n'ont pas été réécrits en mémoire

	Scénario: Les sonores qu'une indexation ajoute entre-temps sont gardés, en fin de liste
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et une indexation ajoute en mémoire « Soleil » à la banque « Titres »
		Et je retire « Neige » de la fiche en mémoire de la banque
		Et j'enregistre la fiche en mémoire de la banque
		Alors la banque « Titres » a en mémoire « Pluie », « Vent », « Soleil »

	Scénario: Un sonore effacé entre-temps est oublié
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et « Pluie » est effacé en mémoire
		Et je retire « Neige » de la fiche en mémoire de la banque
		Et j'enregistre la fiche en mémoire de la banque
		Alors la banque « Titres » a en mémoire « Vent »

	Scénario: Une longue banque se lit par pages, et se complète avant un ajout
		Étant donné la fiche d'une banque lit 2 sonores à la fois
		Et en mémoire, « Vent » est défectueux
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Alors la fiche en mémoire de la banque montre « Neige », « Pluie »
		Et la fiche en mémoire de la banque avertit d'un sonore en anomalie
		Quand j'ajoute « Pluie », « Soleil » à la fiche en mémoire de la banque
		Alors la fiche en mémoire de la banque montre « Neige », « Pluie », « Vent », « Soleil »
		Quand j'enregistre la fiche en mémoire de la banque
		Alors la banque « Titres » a en mémoire « Neige », « Pluie », « Vent », « Soleil »

	Scénario: Une copie garde les réglages, sans les sonores
		Quand la fiche en mémoire copie la banque « Titres »
		Et j'enregistre la fiche en mémoire de la banque
		Alors la banque « Titres (copie) » a en mémoire les réglages de « Titres »
		Et la banque « Titres (copie) » n'a en mémoire aucun sonore

	Scénario: Un état choisi ne s'écrit qu'à l'enregistrement
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et je désactive « Pluie » depuis la fiche en mémoire de la banque
		Alors « Pluie » est « active » en mémoire
		Quand j'enregistre la fiche en mémoire de la banque
		Alors « Pluie » est « disabled » en mémoire

	Scénario: Un sonore réactivé est à revérifier, un défectueux reste écarté
		Étant donné en mémoire, « Vent » est défectueux
		Et en mémoire, « Pluie » est désactivé
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et j'active maintenant tous les sonores depuis la fiche en mémoire de la banque
		Et j'enregistre la fiche en mémoire de la banque
		Alors « Pluie » est « active » en mémoire
		Et « Vent » est « corrupt » en mémoire
		Et la fiche en mémoire de la banque demande de revérifier « Pluie »

	Scénario: Un sonore laissé en attente est programmé jusqu'à sa date
		Étant donné en mémoire, « Pluie » est désactivé, et ne commence que demain
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et j'active maintenant tous les sonores depuis la fiche en mémoire de la banque, en laissant attendre ceux de plus tard
		Et j'enregistre la fiche en mémoire de la banque
		Alors « Pluie » est « scheduled » en mémoire
		Et « Neige » est « active » en mémoire

	Scénario: Le nom d'une autre banque est refusé, et rien ne s'écrit
		Étant donné en mémoire, la banque « Jingles », de « Soleil »
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et je nomme la banque « Jingles » dans la fiche en mémoire
		Et je retire « Neige » de la fiche en mémoire de la banque
		Et j'enregistre la fiche en mémoire de la banque
		Alors la fiche en mémoire de la banque dit en erreur « Une autre banque s'appelle déjà « Jingles ». »
		Et la banque « Titres » a en mémoire « Neige », « Pluie », « Vent »

	Scénario: La base perdue, la fiche dit pourquoi elle n'enregistre pas, et garde la saisie
		Quand la fiche en mémoire de la banque « Titres » s'ouvre
		Et je nomme la banque « Titres du soir » dans la fiche en mémoire
		Et la base en mémoire des banques ne répond plus, « connexion perdue »
		Et j'enregistre la fiche en mémoire de la banque
		Alors la fiche en mémoire de la banque dit en erreur « Enregistrement impossible : connexion perdue »
		Et la fiche en mémoire de la banque a toujours le nom « Titres du soir »

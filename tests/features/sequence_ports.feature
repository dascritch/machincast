# language: fr
Fonctionnalité: Fiche d'une séquence, sans base de données
	En tant que programmateur de l'antenne,
	je veux retrouver dans une séquence exactement les éléments que j'y ai mis, dans leur ordre,
	afin de lui faire confiance à l'antenne.

	https://github.com/dascritch/machincast/issues/1159. La fiche lit et écrit la base par ses ports,
	machincast.interface.sequences_repository, items_repository et elements_repository : ces scénarios lui en donnent les
	doublures. La fiche, dans la fenêtre de l'interface et sur la base de test, est dans sequence_card.feature.

	Contexte:
		Étant donné en mémoire, les sonores « Neige » et « Pluie », la banque « Titres », et la banque « Jingles », « ne pas répéter »
		Et en mémoire, la séquence « Habillage », de « Neige », « Jingles », « Pluie »

	Scénario: Une ligne gardée reste la même en base, à sa nouvelle place, et une ligne ajoutée se crée
		Quand la fiche en mémoire de « Habillage » s'ouvre
		Et je retire « Jingles » de la fiche en mémoire
		Et j'ajoute la banque « Titres » à la fiche en mémoire
		Et j'enregistre la fiche en mémoire
		Alors la séquence « Habillage » a en mémoire « Neige », « Pluie », « Titres »
		Et « Neige », « Pluie » ont gardé leur ligne en mémoire

	Scénario: Sans toucher à ses éléments, enregistrer la fiche ne les réécrit pas
		Quand la fiche en mémoire de « Habillage » s'ouvre
		Et je nomme la séquence « Habillage du soir » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire
		Alors la séquence « Habillage du soir » a en mémoire « Neige », « Jingles », « Pluie »
		Et la liste n'a pas été réécrite en mémoire

	Scénario: Un élément effacé pendant la modification est oublié à l'enregistrement
		Quand la fiche en mémoire de « Habillage » s'ouvre
		Et j'ajoute la banque « Titres » à la fiche en mémoire
		Et la banque « Titres » est effacée en mémoire
		Et j'enregistre la fiche en mémoire
		Alors la séquence « Habillage » a en mémoire « Neige », « Jingles », « Pluie »

	Scénario: Un feed que rien ne suit donne un stream, à l'enregistrement seulement, et un seul
		Étant donné en mémoire, le feed « Infos », que ne suit aucun stream
		Quand la fiche en mémoire de « Habillage » s'ouvre
		Et je colle dans la fiche en mémoire le feed « Infos », copié d'un événement
		Et je colle dans la fiche en mémoire le feed « Infos », copié d'un événement
		Alors aucun stream ne suit le feed « Infos » en mémoire
		Quand j'enregistre la fiche en mémoire
		Alors la séquence « Habillage » a en mémoire « Neige », « Jingles », « Pluie », « Infos », « Infos »

	Scénario: Le nom d'une autre séquence est refusé, et rien ne s'écrit
		Étant donné en mémoire, la séquence « Nuit », de « Pluie »
		Quand la fiche en mémoire de « Habillage » s'ouvre
		Et je nomme la séquence « Nuit » dans la fiche en mémoire
		Et je retire « Neige » de la fiche en mémoire
		Et j'enregistre la fiche en mémoire
		Alors la fiche en mémoire dit en erreur « Une autre séquence s'appelle déjà « Nuit ». »
		Et la séquence « Habillage » a en mémoire « Neige », « Jingles », « Pluie »

	Scénario: Une banque « ne pas répéter » appelée deux fois de suite est signalée
		Quand la fiche en mémoire de « Habillage » s'ouvre
		Et je retire « Pluie » de la fiche en mémoire
		Et j'ajoute la banque « Jingles » à la fiche en mémoire
		Alors la fiche en mémoire avertit de la ligne 3 et de « Jingles »

	Scénario: Une longue liste se lit par pages, et se complète avant de s'écrire
		Étant donné la fiche lit 2 lignes à la fois
		Quand la fiche en mémoire de « Habillage » s'ouvre
		Alors la fiche en mémoire montre « Neige », « Jingles »
		Quand je retire « Neige » de la fiche en mémoire
		Et j'enregistre la fiche en mémoire
		Alors la séquence « Habillage » a en mémoire « Jingles », « Pluie »

	Scénario: Une copie s'enregistre à côté de l'original, avec ses propres lignes
		Quand la fiche en mémoire copie « Habillage »
		Et j'enregistre la fiche en mémoire
		Alors la séquence « Habillage (copie) » a en mémoire « Neige », « Jingles », « Pluie »
		Et la séquence « Habillage » a en mémoire « Neige », « Jingles », « Pluie »

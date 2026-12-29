# language: fr
Fonctionnalité: Socle des fiches, sans base de données
	En tant que programmateur de l'antenne,
	je veux qu'une fiche s'enregistre tout entière ou pas du tout, et garde ma saisie si elle ne le peut pas,
	afin de ne jamais retrouver un élément à moitié enregistré.

	https://github.com/dascritch/machincast/issues/1159. Toute fiche lit et écrit la base par deux ports,
	machincast.interface.card_repository et machincast.interface.deletion_repository : ces scénarios en donnent les doublures
	à une fiche d'essai, qui n'a qu'un nom. Les fiches elles-mêmes, sur la base de test, ont leurs propres scénarios.

	Contexte:
		Étant donné « Habillage » dans la base de la fiche d'essai

	Scénario: Enregistrée, la fiche prévient les plugins, avec la ligne écrite
		Quand la fiche d'essai s'ouvre
		Et je nomme l'élément « Habillage du matin » dans la fiche d'essai
		Et j'enregistre la fiche d'essai
		Alors la base de la fiche d'essai a « Habillage du matin »
		Et les plugins sont prévenus de l'enregistrement de « Habillage du matin »

	Scénario: Un plugin qui refuse annule tout l'enregistrement, et la fiche dit pourquoi
		Étant donné un plugin qui refuse l'enregistrement de la fiche d'essai : « Nom réservé »
		Quand la fiche d'essai s'ouvre
		Et je nomme l'élément « Habillage du matin » dans la fiche d'essai
		Et j'enregistre la fiche d'essai
		Alors la base de la fiche d'essai a « Habillage »
		Et la fiche d'essai dit en erreur « Nom réservé », et garde le nom « Habillage du matin »
		Et les plugins ne sont prévenus d'aucun enregistrement

	Scénario: La section d'un plugin s'écrit avec la fiche, ou rien ne s'écrit
		Étant donné la section d'un plugin qui échoue à s'écrire dans la fiche d'essai : « Réglage impossible »
		Quand la fiche d'essai s'ouvre
		Et je nomme l'élément « Habillage du matin » dans la fiche d'essai
		Et j'enregistre la fiche d'essai
		Alors la base de la fiche d'essai a « Habillage »
		Et la fiche d'essai dit en erreur « Réglage impossible », et garde le nom « Habillage du matin »

	Scénario: Sans la base, la fiche garde sa saisie et dit pourquoi elle ne s'enregistre pas
		Quand la fiche d'essai s'ouvre
		Et la base ne répond plus à la fiche d'essai
		Et je nomme l'élément « Habillage du matin » dans la fiche d'essai
		Et j'enregistre la fiche d'essai
		Alors la fiche d'essai dit en erreur « Enregistrement impossible : connexion perdue », et garde le nom « Habillage du matin »

	Scénario: Une copie prend le premier nom libre
		Étant donné la base de la fiche d'essai a aussi « Habillage (copie) »
		Quand la fiche d'essai s'ouvre
		Alors la copie de la fiche d'essai s'appelle « Habillage (copie 2) »

	Scénario: Un élément dont le nom a été repris ne se restaure pas
		Étant donné « Habillage » supprimé dans la base de la fiche d'essai, et son nom repris
		Quand la fiche d'essai s'ouvre
		Et je clique sur « Restaurer » dans la fiche d'essai
		Alors la fiche d'essai dit en erreur « Restauration impossible : une autre séquence s'appelle déjà « Habillage ». », et garde le nom « Habillage »
		Et l'élément de la fiche d'essai est toujours supprimé

	Scénario: Supprimer pose la question composée de ce que dit la base
		Étant donné « Habillage » dans l'événement « Matinale », seul, pour la fiche d'essai
		Quand la fiche d'essai s'ouvre
		Et je clique sur « ❌ Supprimer… » dans la fiche d'essai, et confirme
		Alors la question de la fiche d'essai dit « • de l'événement « Matinale », qui n'aura plus rien à jouer. »
		Et l'élément de la fiche d'essai est supprimé, et la fiche demande à se fermer

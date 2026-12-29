# language: fr
Fonctionnalité: Base de données inaccessible
	En tant que technicien d'antenne,
	je veux voir partout dans l'interface que la base est inaccessible, et ne plus pouvoir lancer ce qui échouerait,
	afin de comprendre la panne du premier coup d'œil, sans rien perdre de ce que j'avais ouvert.

	https://github.com/dascritch/machincast/issues/1230, https://github.com/dascritch/machincast/issues/1229. PostgreSQL
	coupe pour de vrai la connexion de l'interface ; jusqu'à son retour, il en refuse une nouvelle.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et les événements :
			| name     | public_name | priority | starts_at        | ends_at          | days                       |
			| Matinale |             | show     | 2026-10-05 07:00 | 2026-10-05 09:00 | monday, wednesday, tuesday |
		Et la séquence « Un », sans nom public, avec rien
		Et la séquence « Deux », sans nom public, avec rien

	Scénario: Tant que la base répond, rien ne change
		Quand la fenêtre de l'interface s'ouvre
		Alors aucun cadre rouge ne parle de la base
		Et les menus actifs sont « Fichier », « Affichage », « Onglets », « Tableau », « Diffusion », « Plugins », « Maintenance », « Aide »

	Scénario: PostgreSQL coupe la connexion : l'interface le dit d'elle-même, une fois au journal
		Quand la fenêtre de l'interface s'ouvre
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Et le journal dit une seule fois « base de données inaccessible : un essai toutes les 2 secondes jusqu'à son retour »

	Scénario: Champs, boutons et menus sont grisés, sauf les onglets, « Quitter » et l'aide
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la séquence « Un »
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Et le contenu de chaque onglet est grisé
		Et les menus actifs sont « Fichier », « Onglets », « Aide »
		Et du menu « Fichier », seul « Quitter » est actif

	Scénario: On circule entre les onglets ouverts, qui gardent ce qu'ils montraient
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la séquence « Un »
		Et je saisis le nom interne « Un et demi »
		Et j'ouvre la fiche de la séquence « Deux »
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand j'appuie sur « Shift+F2 »
		Alors l'onglet ouvert est « Calendrier »
		Quand j'appuie sur « Ctrl+PgUp »
		Alors l'onglet ouvert est « Antenne »
		Quand j'ouvre l'onglet « Séquence : Un »
		Alors la fiche ouverte montre toujours le nom interne « Un et demi »
		Quand j'ouvre l'onglet « Séquence : Deux »
		Alors la fiche ouverte montre toujours le nom interne « Deux »

	Plan du scénario: Un raccourci n'enregistre pas la fiche grisée, et ne perd pas sa saisie
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la séquence « Un »
		Et je saisis le nom interne « Un et demi »
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand j'appuie sur « <touches> »
		Alors l'onglet ouvert est « Séquence : Un »
		Et la fiche ouverte montre toujours le nom interne « Un et demi »
		Et la fiche ouverte n'a pas d'erreur

		Exemples:
			| touches     |
			| Ctrl+S      |
			| Ctrl+Return |
			| Ctrl+Escape |
			| F5          |
			| Ctrl+F      |

	Scénario: L'interface se ferme, en demandant quoi faire d'une fiche modifiée
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la séquence « Un »
		Et je saisis le nom interne « Un et demi »
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand je choisis « Quitter » dans le menu « Fichier »
		Alors la fenêtre de l'interface est fermée, après la question sur « Séquence : Un »

	# ─── Le retour de la base (https://github.com/dascritch/machincast/issues/1229) ───

	Scénario: PostgreSQL revient : l'interface le retrouve d'elle-même, et le dit une fois
		Quand la fenêtre de l'interface s'ouvre
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand PostgreSQL revient
		Alors le cadre rouge disparaît bientôt
		Et la barre d'état annonce « Base de données retrouvée. »
		Et le journal dit une seule fois « base de données retrouvée »
		Et les menus actifs sont « Fichier », « Affichage », « Onglets », « Tableau », « Diffusion », « Plugins », « Maintenance », « Aide »

	Scénario: Seul ce que la perte avait grisé se dégrise
		Quand la fenêtre de l'interface s'ouvre sans fichier de configuration
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand PostgreSQL revient
		Alors le cadre rouge disparaît bientôt
		Et du menu « Fichier », seul « Quitter » est actif

	Scénario: Une fiche modifiée garde sa saisie pendant la panne, et s'enregistre ensuite
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la séquence « Un »
		Et je saisis le nom interne « Un et demi »
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand PostgreSQL revient
		Alors le cadre rouge disparaît bientôt
		Et la fiche ouverte montre toujours le nom interne « Un et demi »
		Quand j'enregistre la fiche
		Alors les séquences en base sont « Deux », « Un et demi »

	Scénario: Un enregistrement coupé en route n'est pas rejoué : c'est à l'utilisateur de recommencer
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche de la séquence « Un »
		Et je saisis le nom interne « Un et demi »
		Et PostgreSQL coupe la connexion de l'interface
		Et j'enregistre la fiche
		Alors la fiche signale un enregistrement impossible
		Et un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand PostgreSQL revient
		Alors le cadre rouge disparaît bientôt
		Et les séquences en base sont « Deux », « Un »
		Et la fiche ouverte montre toujours le nom interne « Un et demi »

	Scénario: L'onglet affiché se relit au retour
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Séquences »
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand la séquence « Trois » s'ajoute en base pendant la panne
		Et PostgreSQL revient
		Alors le cadre rouge disparaît bientôt
		Et la liste montre bientôt « Deux », « Trois », « Un »

	Scénario: Une nouvelle panne se dit et se répare de même
		Quand la fenêtre de l'interface s'ouvre
		Et PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand PostgreSQL revient
		Alors le cadre rouge disparaît bientôt
		Quand PostgreSQL coupe la connexion de l'interface
		Alors un cadre rouge dit bientôt « Base de données inaccessible. », au-dessus des onglets
		Quand PostgreSQL revient
		Alors le cadre rouge disparaît bientôt

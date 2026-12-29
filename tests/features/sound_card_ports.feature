# language: fr
Fonctionnalité: Fiche d'un sonore, sans base de données
	En tant que programmateur de l'antenne,
	je veux que la fiche n'écrive que ce que j'ai changé,
	afin que l'indexeur et la diffusion gardent la main sur tout le reste.

	https://github.com/dascritch/machincast/issues/1159. La fiche lit et écrit la base par ses ports,
	machincast.interface.sounds_repository, sound_uses_repository et sound_states_repository : ces scénarios lui en
	donnent les doublures. La fiche, dans la fenêtre de l'interface et sur la base de test, est dans sound_card.feature.

	Contexte:
		Étant donné en mémoire, le fichier « Neige », des « Gaufres », de 3 minutes
		Et en mémoire, la banque « Jingles », qui indexe « /srv » et joue « Neige » sans ses silences

	Scénario: Un champ changé s'enregistre, et ce que l'indexeur écrit entre-temps est gardé
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et l'indexeur donne en mémoire l'artiste « Les Gaufres » à « Neige »
		Et je tape le titre « Neige d'été » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du sonore
		Alors le sonore « Neige d'été » a en mémoire l'artiste « Les Gaufres »
		Et le sonore « Neige d'été » a en mémoire pour champs saisis à la main « title »

	Scénario: Un fichier désactivé qu'on réactive est à revérifier, et son état reste à l'indexeur
		Étant donné en mémoire, « Neige » est à l'état « disabled »
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et je choisis l'état « active » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du sonore
		Alors le sonore « Neige » a en mémoire l'état « active »
		Et la fiche en mémoire demande de revérifier « Neige »
		Et le sonore « Neige » n'a en mémoire aucun champ saisi à la main

	Scénario: Changer un titre ne fait rien revérifier
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et je tape le titre « Neige d'été » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du sonore
		Alors la fiche en mémoire ne demande de revérifier aucun sonore

	Scénario: Un sonore actif à diffuser plus tard attend sa date
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et je fais commencer « Neige » demain dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du sonore
		Alors le sonore « Neige » a en mémoire l'état « scheduled »

	Scénario: Un nouveau stream suit un feed ; sans adresse, il est refusé
		Étant donné en mémoire, le feed « Direct » à « https://direct.exemple »
		Quand une fiche en mémoire s'ouvre pour un nouveau stream
		Et j'enregistre la fiche en mémoire du sonore
		Alors la fiche en mémoire du sonore dit en erreur « L'adresse du stream est obligatoire. »
		Quand je fais suivre à la fiche en mémoire le feed « Direct »
		Et je tape le titre « Antenne » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du sonore
		Alors le stream « Antenne » suit en mémoire le feed « Direct »

	Scénario: Des silences saisis ne couvrent pas tout le fichier
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et je saisis 100 secondes de silence au début et 80 à la fin dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du sonore
		Alors la fiche en mémoire du sonore dit en erreur « Les silences détectés doivent laisser du son : ensemble, plus courts que la durée du sonore. »
		Et le sonore « Neige » n'a en mémoire aucun champ saisi à la main

	Scénario: Un sonore retiré d'une banque qui l'indexe ne la quitte qu'à l'enregistrement, une fois prévenu
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Alors la fiche en mémoire dit « Joué sans ses silences détectés par la banque « Jingles ». »
		Quand je retire « Neige » de la banque « Jingles » depuis la fiche en mémoire
		Alors la fiche en mémoire a prévenu du répertoire « /srv »
		Et la banque « Jingles » cite en mémoire « Neige »
		Quand j'enregistre la fiche en mémoire du sonore
		Alors plus rien ne cite en mémoire « Neige »

	Scénario: Revenir aux valeurs du fichier les rend à l'indexeur, et demande la vérification complète
		Étant donné en mémoire, le titre et le maximum de lectures de « Neige » sont saisis à la main
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et je reviens aux valeurs du fichier dans la fiche en mémoire
		Alors le sonore « Neige » a en mémoire pour champs saisis à la main « max_plays »
		Et la fiche en mémoire demande la vérification complète, forcée, de « Neige »

	Scénario: Les derniers passages disent leurs incidents
		Étant donné en mémoire, « Neige » a joué à 07:00 avec l'incident « Coupure », et joue depuis 09:00
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Alors les passages de la fiche en mémoire commencent à « 09:00:00 », « 07:00:00 »
		Et le premier passage de la fiche en mémoire est en cours
		Et le second passage de la fiche en mémoire détaille « Coupure »

	Scénario: Un sonore effacé entre-temps ne s'enregistre pas
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et « Neige » quitte la base en mémoire
		Et je tape le titre « Neige d'été » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du sonore
		Alors la fiche en mémoire du sonore dit en erreur « Ce sonore n'est plus en base. »

	Scénario: La base perdue, la fiche dit pourquoi elle n'enregistre pas, et garde la saisie
		Quand la fiche en mémoire du sonore « Neige » s'ouvre
		Et je tape le titre « Neige d'été » dans la fiche en mémoire
		Et la base en mémoire des sonores ne répond plus, « connexion perdue »
		Et j'enregistre la fiche en mémoire du sonore
		Alors la fiche en mémoire du sonore dit en erreur « Enregistrement impossible : connexion perdue »
		Et la fiche en mémoire a toujours le titre « Neige d'été »

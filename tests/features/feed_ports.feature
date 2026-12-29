# language: fr
Fonctionnalité: Fiche d'un feed, sans base de données
	En tant que programmateur de l'antenne,
	je veux que le mot de passe d'un flux ne sorte de la base que lorsque je le demande,
	afin qu'ouvrir une fiche ne le donne à personne.

	https://github.com/dascritch/machincast/issues/1159. La fiche lit et écrit la base par ses ports,
	machincast.interface.feeds_repository : ces scénarios lui en donnent les doublures. La fiche, dans la fenêtre de
	l'interface et sur la base de test, est dans feed_card.feature, du plugin « Feeds ».

	Contexte:
		Étant donné en mémoire, le feed « Radio Machin », au compte « radio » et au mot de passe « hackme »
		Et en mémoire, le feed « Radio Bidule », sans authentification

	Scénario: Ouvrir ou enregistrer la fiche ne demande pas le secret ; l'œil, si
		Quand la fiche en mémoire du feed « Radio Machin » s'ouvre
		Alors le secret de la fiche en mémoire est vide, marqué « inchangé »
		Quand je nomme le feed « Radio Truc » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du feed
		Alors aucun secret n'a été demandé à la base
		Et le feed « Radio Truc » garde en mémoire le secret « hackme »
		Quand je clique sur l'œil de la fiche en mémoire
		Alors la fiche en mémoire révèle « hackme »

	Scénario: La pré-écoute demande le secret en base, que la fiche ne montre pas
		Quand la fiche en mémoire du feed « Radio Machin » s'ouvre
		Alors la pré-écoute de la fiche en mémoire s'authentifie par « radio » et « hackme »
		Et le secret de la fiche en mémoire est vide, marqué « inchangé »
		Quand je tape le secret « autre » dans la fiche en mémoire
		Alors la pré-écoute de la fiche en mémoire s'authentifie par « radio » et « autre »

	Scénario: Changer de sorte d'authentification demande un nouveau secret
		Quand la fiche en mémoire du feed « Radio Machin » s'ouvre
		Et je choisis l'authentification « En-tête HTTP à jeton » dans la fiche en mémoire
		Alors le secret de la fiche en mémoire est vide, marqué «  »
		Quand j'enregistre la fiche en mémoire du feed
		Alors la fiche en mémoire du feed dit en erreur « Le secret est obligatoire. »
		Et le feed « Radio Machin » garde en mémoire le secret « hackme »

	Scénario: Une clé qui ne déchiffre pas le secret laisse la fiche servir, et l'avertit
		Étant donné en mémoire, une autre clé des secrets
		Quand la fiche en mémoire du feed « Radio Machin » s'ouvre
		Et je clique sur l'œil de la fiche en mémoire
		Alors la fiche en mémoire cache le secret, et avertit de « parameters.key »
		Et la pré-écoute de la fiche en mémoire s'authentifie par « radio » et «  »

	Scénario: Sans clé, un nouveau secret est refusé, et rien ne s'écrit
		Étant donné en mémoire, aucune clé des secrets
		Quand la fiche en mémoire du feed « Radio Bidule » s'ouvre
		Et je nomme le feed « Radio Truc » dans la fiche en mémoire
		Et je choisis l'authentification « En-tête HTTP à jeton » dans la fiche en mémoire
		Et je tape le secret « Bearer abc123 » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du feed
		Alors la fiche en mémoire du feed dit en erreur « aucune clé pour chiffrer les secrets : la clé parameters.key manque dans machincast.toml, ./install.sh en écrit une »
		Et les feeds en mémoire sont « Radio Machin », « Radio Bidule »

	Scénario: La base perdue, l'œil dit pourquoi le secret reste caché
		Quand la fiche en mémoire du feed « Radio Machin » s'ouvre
		Et la base en mémoire des feeds ne répond plus, « connexion perdue »
		Et je clique sur l'œil de la fiche en mémoire
		Alors la fiche en mémoire cache le secret, et avertit de « connexion perdue »

	Scénario: Un nouveau feed prend le premier nom libre qu'on lui donne
		Quand une fiche en mémoire s'ouvre pour un nouveau feed
		Et je nomme le feed « Radio Bidule » dans la fiche en mémoire
		Et je tape l'adresse « https://truc.exemple/live » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du feed
		Alors la fiche en mémoire du feed dit en erreur « Un autre feed s'appelle déjà « Radio Bidule ». »
		Quand je nomme le feed « Radio Truc » dans la fiche en mémoire
		Et j'enregistre la fiche en mémoire du feed
		Alors les feeds en mémoire sont « Radio Machin », « Radio Bidule », « Radio Truc »

	Scénario: Enregistrer un feed d'entrée audio n'écrit rien
		Étant donné en mémoire, le feed « Studio » de l'entrée audio « alsa_input.usb-studio »
		Quand la fiche en mémoire du feed « Studio » s'ouvre
		Et j'enregistre la fiche en mémoire du feed
		Alors aucun feed n'a été écrit en mémoire

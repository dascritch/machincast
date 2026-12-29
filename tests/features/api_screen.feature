# language: fr
Fonctionnalité: Écran des comptes de l'intranet, sans base de données
	En tant que technicien d'antenne,
	je veux garder les comptes à l'écran quand la base ne répond plus,
	afin de ne pas croire qu'ils ont disparu.

	https://github.com/dascritch/machincast/issues/1159. L'écran lit et écrit la base par trois ports,
	machincast.interface.accounts_repository, account_sessions_repository et authenticators_repository : ces scénarios lui en
	donnent les doublures. L'onglet, dans la fenêtre de l'interface et sur la base de test, est dans api_users.feature, celle
	du plugin « api », et dans api_authenticator.feature.

	Contexte:
		Étant donné l'écran des comptes « alix » et « zoe », « alix » choisi

	Scénario: Un compte se désactive puis se réactive, et l'écran dit combien de sessions se terminent
		Étant donné 2 sessions ouvertes du compte choisi
		Quand je désactive ou réactive le compte choisi
		Alors l'écran des comptes annonce « alix désactivé : il ne peut plus se connecter. 2 sessions terminées. »
		Quand je désactive ou réactive le compte choisi
		Alors l'écran des comptes annonce « alix réactivé. »

	Scénario: Relu, l'écran garde ses comptes si la base ne répond pas, et le journal le dit
		Quand la base ne répond plus à l'écran des comptes
		Et l'écran des comptes se relit
		Alors l'écran des comptes montre « alix », « zoe »
		Et le journal dit « comptes de l'intranet illisibles : connexion perdue »

	Scénario: Un compte choisi pendant la panne n'a pas de session à l'écran, et le journal dit pourquoi
		Étant donné une session générée pour chaque compte
		Alors l'écran des comptes montre 1 session
		Quand la base ne répond plus à l'écran des comptes
		Et je choisis le compte « zoe » à l'écran des comptes
		Alors l'écran des comptes montre 0 session
		Et le journal dit « sessions de l'intranet illisibles : connexion perdue »

	Scénario: Le nom d'un compte existant est refusé
		Quand je saisis un nouveau compte « zoe »
		Alors la fenêtre du compte dit « Un autre compte porte déjà ce nom. »
